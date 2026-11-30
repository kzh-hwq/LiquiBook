"""Serve the LiquiBook terminal and its read-only financial analysis API locally."""
import argparse
import errno
import json
import logging
import webbrowser
from functools import lru_cache
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import parse_qs, urlsplit
from urllib.request import urlopen

import pandas as pd

import liquidity as model

ROOT = Path(__file__).resolve().parent
WEB = ROOT / "terminal"
SOURCES = {"ssi": ROOT / "data_ssi/daily_ohlc.csv", "sample": ROOT / "data_sample/daily_ohlc.csv"}
DATASETS = {
    "ssi": ("SSI · CSV", "Toàn bộ mã trong bản lưu cục bộ.", ()),
    "banks": ("SSI · Ngân hàng", "Mẫu thực nghiệm gồm các cổ phiếu ngân hàng trong CSV SSI.", ("ACB", "BID", "CTG", "MBB", "TCB", "VCB", "VPB")),
    "mixed": ("SSI · Đa ngành", "Mẫu thực nghiệm gồm các mã thuộc nhiều ngành trong CSV SSI.", ("FPT", "GAS", "HPG", "MWG", "VCB", "VNM")),
    "sample": ("Dữ liệu giả lập", "Dữ liệu sinh ngẫu nhiên, không phải giao dịch thực tế.", ()),
}
ASSETS = {"/": ("index.html", "text/html"), "/style.css": ("style.css", "text/css"), "/mark.svg": ("mark.svg", "image/svg+xml"),
          **{f"/{name}.js": (f"{name}.js", "text/javascript") for name in ("app", "ui", "charts", "views")}}
ASSETS.update({f"/fonts/{name}.woff2": (f"fonts/{name}.woff2", "font/woff2")
               for name in ("inter-latin", "inter-vi", "jetbrains-latin", "jetbrains-vi")})
LOG = logging.getLogger("liquibook")


class InputError(ValueError):
    pass


def choice(value, allowed, label):
    if value not in allowed:
        raise InputError(f"{label} không hợp lệ.")
    return value


def number(value, low, high, label):
    try:
        value = float(value)
    except (TypeError, ValueError):
        raise InputError(f"{label} không hợp lệ.") from None
    if not low <= value <= high:
        raise InputError(f"{label} ngoài khoảng cho phép.")
    return value


@lru_cache(maxsize=12)
def snapshot(path, window, mtime, summary_mtime, symbols=()):
    daily = model.load_daily(path)
    daily = daily.drop_duplicates(["symbol", "trading_date"], keep="last")
    if symbols:
        daily = daily[daily.symbol.isin(symbols)]
    if daily.empty:
        raise InputError("Tệp dữ liệu không có phiên hợp lệ.")
    metrics = model.all_metrics(daily, window)
    metrics["change"] = metrics.groupby("symbol")["close_price"].pct_change()
    last = model.latest(metrics)
    return daily, metrics, last


def records(frame):
    return json.loads(frame.replace([float("inf"), float("-inf")], None).to_json(
        orient="records", date_format="iso", double_precision=10))


def scalar(value):
    return None if pd.isna(value) or value in (float("inf"), float("-inf")) else float(value)


def analysis(route, params, payload):
    source = choice(params.get("source", "ssi" if SOURCES["ssi"].exists() else "sample"), DATASETS, "Nguồn dữ liệu")
    label, description, symbols = DATASETS[source]
    path = SOURCES["sample" if source == "sample" else "ssi"]
    if not path.exists():
        raise FileNotFoundError
    window = int(choice(params.get("window", "20"), {"10", "20", "30", "40", "60"}, "Cửa sổ"))
    summary = path.with_name("daily_summary.csv")
    daily, metrics, last = snapshot(path, window, path.stat().st_mtime_ns, summary.stat().st_mtime_ns if summary.exists() else 0, symbols)
    p = number(params.get("participation", .2), .05, .5, "Tỷ lệ tham gia")
    confidence = number(params.get("confidence", .95), .9, .99, "Độ tin cậy")
    impact = number(params.get("impact", .5), 0, 1.5, "Hệ số tác động giá")
    k = number(params.get("k", 0), 0, 2, "Hệ số spread")
    method = choice(params.get("spread", "cs"), {"cs", "tick"}, "Phương pháp spread")
    if route == "/api/market":
        cols = ["close_price", "change", "adv_shares", "adv_value", "amihud_avg", "cs_spread_avg", "vol", "trading_date"]
        return {"source": source, "from": daily.trading_date.min().strftime("%Y-%m-%d"),
                "date": daily.trading_date.max().strftime("%Y-%m-%d"), "sessions": int(daily.trading_date.nunique()),
                "rows": records(last[cols].reset_index()), "medianSpread": scalar(last.cs_spread_avg.median()),
                "totalAdv": scalar(last.adv_value.sum(min_count=1)), "window": window,
                "excluded": int(metrics.disc_flag.sum()), "dataset": {"label": label, "description": description,
                    "requested": list(symbols), "missing": sorted(set(symbols) - set(last.index))},
                "hasSsi": SOURCES["ssi"].exists()}
    if route == "/api/symbol":
        symbol = choice(params.get("symbol", ""), last.index, "Mã cổ phiếu")
        row = last.loc[symbol]
        cols = ["trading_date", "open_price", "high_price", "low_price", "close_price", "volume", "change",
                "cs_spread_avg", "amihud_avg", "adv_shares", "disc_flag"]
        data = metrics.loc[metrics.symbol == symbol, cols].tail(126)
        stress = model.stress_table(row, multiples=(.1, .25, .5, 1, 2, 5, 10, 20, 50), participation=p,
                                   confidence=confidence, k=k, spread_method=method, impact_y=impact)
        return {"symbol": symbol, "history": records(data), "stress": records(stress)}
    if route == "/api/verify":
        test_window = int(choice(params.get("test_window", "60"), {"30", "60", "90"}, "Cửa sổ kiểm định"))
        if params.get("symbol"):
            symbol = choice(params["symbol"], last.index, "Mã cổ phiếu")
            r = metrics.loc[metrics.symbol == symbol].set_index("trading_date")["ret"].sort_index()
            series = model.backtest_series(r, test_window, confidence)
            return {"symbol": symbol, "series": records(series.reset_index())}
        bt = model.backtest_all(metrics, test_window, confidence)
        return {"rows": records(bt), "rate": scalar(bt.rate.mean()), "expected": 1-confidence,
                "passed": int((bt.p_value > .05).sum()), "observations": int(bt.n.sum()), "window": test_window}
    if not isinstance(payload, dict) or not isinstance(payload.get("positions"), list) or len(payload["positions"]) > 100:
        raise InputError("Danh mục hợp lệ có tối đa 100 dòng.")
    positions = []
    for row in payload["positions"]:
        if not isinstance(row, dict) or not isinstance(row.get("symbol"), str) or not 1 <= len(row["symbol"].strip()) <= 16:
            raise InputError("Mỗi vị thế cần có mã cổ phiếu.")
        shares = number(row.get("shares"), 1, 1_000_000_000_000, "Số cổ phiếu")
        if not shares.is_integer():
            raise InputError("Số cổ phiếu phải là số nguyên.")
        positions.append({"symbol": row["symbol"], "shares": int(shares)})
    pf = pd.DataFrame(positions, columns=["symbol", "shares"])
    normalized = model.normalize_portfolio(pf)
    missing = normalized.loc[~normalized.symbol.isin(last.index), "symbol"].tolist()
    report = model.portfolio_report(normalized, metrics, p, confidence, k, method, impact)
    result = records(report)
    rows = [r for r in result if r["symbol"] != "TONG"]
    insufficient = [r["symbol"] for r in rows if r["symbol"] not in missing and
                    any(r.get(col) is None for col in ("days_to_liquidate", "lvar"))]
    return {"total": None if insufficient else next((r for r in result if r["symbol"] == "TONG"), None),
            "rows": rows, "missing": missing, "insufficient": insufficient, "participation": p,
            "sensitivity": records(model.participation_sensitivity(normalized, metrics, rates=(.1, .2, .3, .4)))}


class Handler(BaseHTTPRequestHandler):
    def respond(self, code, data, content_type):
        self.send_response(code)
        self.send_header("Content-Type", f"{content_type}; charset=utf-8" if not content_type.startswith("font/") else content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(data)

    def json(self, code, body):
        self.respond(code, json.dumps(body, ensure_ascii=False, allow_nan=False).encode(), "application/json")

    def dispatch(self, method):
        url = urlsplit(self.path)
        if method == "GET" and url.path in ASSETS:
            filename, content_type = ASSETS[url.path]
            self.respond(200, (WEB / filename).read_bytes(), content_type)
            return
        get_routes = {"/api/market", "/api/symbol", "/api/verify"}
        if not ((method == "GET" and url.path in get_routes) or (method == "POST" and url.path == "/api/portfolio")):
            self.json(404, {"error": "Không tìm thấy tài nguyên."})
            return
        try:
            try:
                params = {k: v[-1] for k, v in parse_qs(url.query, max_num_fields=20).items()}
            except ValueError:
                raise InputError("Tham số truy vấn không hợp lệ.") from None
            payload = None
            if method == "POST":
                length = int(self.headers.get("Content-Length", "0"))
                if self.headers.get_content_type() != "application/json" or not 0 < length <= 16_384:
                    raise InputError("Yêu cầu danh mục không hợp lệ.")
                payload = json.loads(self.rfile.read(length))
            self.json(200, analysis(url.path, params, payload))
        except FileNotFoundError:
            self.json(404, {"error": "Chưa có dữ liệu cho nguồn này. Tải lịch sử SSI hoặc chuyển sang dữ liệu mẫu."})
        except InputError as exc:
            self.json(400, {"error": str(exc)})
        except (json.JSONDecodeError, UnicodeDecodeError):
            self.json(400, {"error": "Dữ liệu JSON không hợp lệ."})
        except Exception:
            LOG.exception("Analysis failed: %s", url.path)
            self.json(500, {"error": "Không thể xử lý dữ liệu. Kiểm tra tệp CSV hoặc chọn nguồn mẫu."})

    def do_GET(self):
        self.dispatch("GET")

    def do_POST(self):
        self.dispatch("POST")


def is_liquibook(port):
    try:
        with urlopen(f"http://127.0.0.1:{port}/", timeout=1) as response:
            return b'<title>LiquiBook / Terminal' in response.read(4096)
    except OSError:
        return False


def open_browser(url):
    if not webbrowser.open(url, new=2):
        LOG.info("Không tự mở được trình duyệt. Mở %s", url)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true", help="Không tự mở trình duyệt.")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    try:
        server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    except OSError as exc:
        if exc.errno != errno.EADDRINUSE:
            raise
        if is_liquibook(args.port):
            url = f"http://localhost:{args.port}"
            print(f"LiquiBook đang chạy: {url}", flush=True)
            if not args.no_browser:
                open_browser(url)
            parser.exit()
        alternative = 8767 if args.port == 8766 else 8766
        parser.exit(1, f"Cổng {args.port} đang được dùng bởi tiến trình khác.\n"
                       f"Để chạy trên cổng khác: .venv/bin/python serve.py --port {alternative}\n")
    with server:
        url = f"http://localhost:{server.server_port}"
        print(f"LiquiBook: {url}", flush=True)
        if not args.no_browser:
            Thread(target=open_browser, args=(url,), daemon=True).start()
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
