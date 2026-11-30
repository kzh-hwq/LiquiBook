"""Chi bao rui ro thanh khoan tu du lieu ngay (SSI).

ADV, Amihud, spread (Corwin-Schultz, Abdi-Ranaldo, can duoi theo buoc gia), so ngay thanh ly,
LVaR (VaR + chi phi spread + chi phi tac dong gia), VaR da dang hoa va mo phong lich su, kiem dinh Kupiec.

Cong thuc:
  r_t        = ln(P_t / P_{t-1}) tren gia DA DIEU CHINH theo gia tham chieu cua san (ref_price)
  ADV        = trung binh khoi luong w phien gan nhat
  Amihud     = trung binh( |r_t| bang bps / gia tri giao dich bang TY DONG )                (Amihud, 2002)
  CS spread  : Corwin & Schultz (2012), tu gia cao/thap cua 2 ngay lien tiep
  AR spread  : Abdi & Ranaldo (2017), S = sqrt(max(4 (c_t - eta_t)(c_t - eta_{t+1}), 0)); trung binh s^2 roi lay can
  DTL        = so co phieu / (ty le tham gia x ADV)
  VaR        = z x sigma x gia tri vi the x sqrt(max(1, DTL))
  Chi phi spread = 0.5 x gia tri x (spread TB + k x do lech chuan spread)                   (Bangia va cs., 1999)
  Chi phi tac dong = Y x sigma x sqrt(ty le tham gia) x gia tri      (quy luat can bac hai; Y la THAM SO gia dinh)
  LVaR       = VaR + chi phi spread + chi phi tac dong
  Kupiec POF : kiem dinh ty le vuot VaR
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pandas as pd

from datefmt import smart_dates

_Z = {0.90: 1.2815515655446004, 0.95: 1.6448536269514722, 0.975: 1.959963984540054, 0.99: 2.3263478740408408}
_K = 3 - 2 * math.sqrt(2)
ADJ_TOL = 0.002          # ref_price lech > 0.2% so voi gia dong cua hom truoc -> coi la su kien quyen
_PRICE_COLS = ("open_price", "high_price", "low_price", "close_price")


def z_score(confidence: float) -> float:
    if confidence in _Z:
        return _Z[confidence]
    from statistics import NormalDist
    return NormalDist().inv_cdf(confidence)


# ------------------------------------------------------------------ tai du lieu
def _choose_ref(m: pd.DataFrame) -> tuple[pd.Series | None, float, str | None, list]:
    """Chon nguon gia tham chieu dung duoc. Nguon hop le neu >=50% dong co gia tri va >=90% ngay thuong
    (khong co su kien) ref/dong_cua_hom_truoc xap xi 1. Tra ve (ref, nguong su kien, ten nguon, danh sach ung vien)."""
    prev = m.groupby("symbol")["close_price"].shift(1)
    cands, chosen = [], (None, 0.0, None)

    def check(name, series, tol_consistent, tol_event):
        nonlocal chosen
        if series is None:
            cands.append({"source": name, "valid_rows": 0, "consistent_share": 0.0, "usable": False}); return
        ser = series.where(series > 0)
        valid = ser.notna()
        both = valid & prev.notna()
        cons = float((((ser / prev) - 1).abs() < tol_consistent)[both].mean()) if both.any() else 0.0
        ok = bool(valid.sum() >= 0.5 * len(m) and cons >= 0.9)
        cands.append({"source": name, "valid_rows": int(valid.sum()), "consistent_share": round(cons, 3), "usable": ok})
        if ok and chosen[2] is None:
            chosen = (ser, tol_event, name)

    check("ref_price", m["ref_price"] if "ref_price" in m.columns else None, 0.002, ADJ_TOL)
    pc_ref = None
    if "price_change" in m.columns:
        pc_ref = m["close_price"] - m["price_change"]
        moved = ((m["close_price"] / prev) - 1).abs() > 0.002
        pc_ref = pc_ref.where(~((m["price_change"] == 0) & moved))     # price_change = 0 ma gia da doi -> thieu, khong tin
    check("close - price_change", pc_ref, 0.002, ADJ_TOL)
    cf = ((m["ceiling"] / 1.07 + m["floor"] / 0.93) / 2) if {"ceiling", "floor"} <= set(m.columns) else None
    check("ceiling/floor (bien do +-7% HOSE)", cf, 0.015, 0.015)
    return chosen[0], chosen[1], chosen[2], cands


OFFICIAL_TOL = 0.002     # chenh lech log-loi suat toi da de coi nen ngay va loi suat chinh thuc cua san la khop


def official_returns(m: pd.DataFrame) -> dict | None:
    """Kiem tra loi suat ngay tinh tu gia nen bang loi suat CHINH THUC cua san (price_change_percent, khong phu thuoc
    don vi/dieu chinh gia). Tu nhan dien thang do (phan tram hay ty le). Khop >= 90% ('used') nghia la chuoi gia nen
    lien tuc va dang tin; cac ngay lech duoc danh dau de loai khoi do bien dong/spread."""
    if "pct_official" not in m.columns:
        return None
    prev = m.groupby("symbol")["close_price"].shift(1)
    r_ohlc = np.log(m["close_price"] / prev)
    pct = m["pct_official"]
    moved = ((m["close_price"] / prev) - 1).abs() > 0.002
    pct = pct.where(~((pct == 0) & moved))                          # 0 ma gia da doi -> thieu, khong tin
    best = None
    for scale in (0.01, 1.0):
        with np.errstate(invalid="ignore", divide="ignore"):
            r_off = np.log1p(pct * scale)
        ok = r_off.notna() & r_ohlc.notna()
        if ok.sum() < 0.5 * len(m):
            continue
        agree_mask = (r_off - r_ohlc).abs() < OFFICIAL_TOL
        agree = float(agree_mask[ok].mean())
        if best is None or agree > best["agreement"]:
            best = {"scale": scale, "agreement": agree, "rows": int(ok.sum()),
                    "mismatch": int((~agree_mask[ok]).sum()), "series": r_off, "ok": ok, "diff": (r_off - r_ohlc)}
    if best is None:
        return None
    best["used"] = best["agreement"] >= 0.9
    bad = best["ok"] & (best["diff"].abs() >= OFFICIAL_TOL)
    top = best["diff"].abs().where(bad).dropna().sort_values(ascending=False).head(6).index     # chi cac dong thuc su lech
    best["examples"] = [{"symbol": m.loc[i, "symbol"], "date": m.loc[i, "trading_date"].strftime("%Y-%m-%d"),
                         "ret_nen": round(float(r_ohlc.loc[i]), 4), "ret_chinh_thuc": round(float(best["series"].loc[i]), 4)}
                        for i in top]
    if bad.any():
        g = bad.groupby(m["symbol"]).sum().sort_values(ascending=False).head(5)
        best["worst_symbols"] = [(str(k), int(v)) for k, v in g.items() if v > 0]
    else:
        best["worst_symbols"] = []
    return best


def _on_tick(x: pd.Series) -> pd.Series:
    """Gia niem yet cua co phieu luon la boi so cua 10 dong (buoc gia 10/50/100)."""
    return (x / 10 - (x / 10).round()).abs() < 1e-6


def basis_check(m: pd.DataFrame) -> dict | None:
    """So sanh gia dong cua nen ngay (OHLC) voi gia dong cua trong ban tong hop giao dich (close_summary).
    Neu ban tong hop nam tren buoc gia (gia that) con nen ngay khong nam tren buoc gia o nhieu dong, nen ngay da duoc
    DIEU CHINH NGUOC. Ty so nen/tong hop = he so dieu chinh luy ke; buoc nhay cua he so = su kien quyen."""
    if "close_summary" not in m.columns:
        return None
    ok = m["close_summary"].notna() & (m["close_summary"] > 0) & (m["close_price"] > 0)
    if ok.sum() < 0.5 * len(m):
        return None
    r = (m["close_price"] / m["close_summary"]).where(ok)
    same = (r - 1).abs() < 0.002
    out = {"rows_compared": int(ok.sum()), "share_same": float(same[ok].mean()),
           "summary_on_tick": float(_on_tick(m["close_summary"][ok]).mean()),
           "ohlc_on_tick": float(_on_tick(m["close_price"][ok]).mean())}
    out["ohlc_adjusted_by_ssi"] = bool(out["share_same"] < 0.98 and out["summary_on_tick"] > 0.95
                                       and out["ohlc_on_tick"] < out["summary_on_tick"] - 0.05)
    events = []
    for sym, g in m.assign(_r=r).groupby("symbol"):
        rr = g["_r"]
        a = rr.shift(1) / rr                                   # he so su kien = F_{t-1} / F_t
        for idx in a.index[(a - 1).abs() > 0.002]:
            events.append({"symbol": sym, "trading_date": g.loc[idx, "trading_date"], "factor": float(a.loc[idx])})
    out["events"] = events
    moved = ok & ~same
    if moved.any():
        v = (m["value"] / (m["volume"] * m["close_price"])).where(moved)
        out["volume_adjusted_share"] = float(((v - 1).abs() < 0.02)[moved].mean())
    else:
        out["volume_adjusted_share"] = None
    return out


def diagnose_price_change(m: pd.DataFrame, tol: float = 0.002) -> dict:
    """Mo ta cac dong ma (dong cua - price_change) khong khop dong cua hom truoc. Chi chua kieu co ban (dict/list)."""
    prev = m.groupby("symbol")["close_price"].shift(1)
    dev = ((m["close_price"] - m["price_change"]) / prev - 1)
    bad = (dev.abs() > tol) & prev.notna() & m["price_change"].notna()
    out = {"rows": int(len(m)), "mismatch_rows": int(bad.sum()),
           "price_change_zero_rows": int((m["price_change"] == 0).sum()),
           "zero_but_price_moved": int(((m["price_change"] == 0) & (((m["close_price"] / prev) - 1).abs() > tol)).sum())}
    if bad.any():
        g = bad.groupby(m["trading_date"].dt.to_period("M")).mean().sort_values(ascending=False).head(6)
        out["worst_months"] = [(str(k), round(float(v), 3)) for k, v in g.items()]
        g = bad.groupby(m["symbol"]).mean().sort_values(ascending=False).head(5)
        out["worst_symbols"] = [(str(k), round(float(v), 3)) for k, v in g.items()]
        b = m[bad].assign(prev_close=prev[bad], derived_ref=(m["close_price"] - m["price_change"])[bad], dev=dev[bad])
        b = b.reindex(b["dev"].abs().sort_values(ascending=False).index)
        pick = pd.concat([b.head(3), b.iloc[len(b) // 2 - 1: len(b) // 2 + 2], b.tail(3)]).drop_duplicates()
        out["examples"] = [{"symbol": r["symbol"], "date": r["trading_date"].strftime("%Y-%m-%d"),
                            "close": round(float(r["close_price"]), 2), "price_change": round(float(r["price_change"]), 4),
                            "derived_ref": round(float(r["derived_ref"]), 2), "prev_close": round(float(r["prev_close"]), 2),
                            "dev_pct": round(float(r["dev"]) * 100, 2)} for _, r in pick.iterrows()]
    return out


def load_daily(path: str | Path = "data_ssi/daily_ohlc.csv", price_scale: float | None = None,
               summary_path: str | Path | None = None, adjust: bool = True) -> pd.DataFrame:
    """Doc nen ngay do fetch_history.py luu. price_scale=None: tu nhan dien (gia trung vi < 500 -> nghin dong).
    Neu co daily_summary.csv, thu cac nguon gia tham chieu (ref_price, close - price_change, tran/san) va dieu chinh
    gia lich su theo su kien quyen bang nguon dau tien nhat quan voi gia dong cua hom truoc."""
    df = pd.read_csv(path, dtype={"trading_date": str})
    df["trading_date"] = smart_dates(df["trading_date"])
    df = df.dropna(subset=["close_price", "trading_date"]).sort_values(["symbol", "trading_date"]).reset_index(drop=True)
    if price_scale is None:
        price_scale = 1000.0 if df["close_price"].median() < 500 else 1.0
    for c in _PRICE_COLS:
        df[c] = df[c] * price_scale

    # Kiem tra don vi cot value (voi gia chua dieu chinh)
    proxy = df["volume"] * df["close_price"]
    ratio = float((df["value"] / proxy.replace(0, np.nan)).median())
    fallback = not (0.5 <= ratio <= 2.0)
    df["value_vnd"] = proxy if fallback else df["value"]

    adjusted, events, coverage, detail, debug, source, cands = False, 0, 0.0, None, None, None, []
    sp = Path(summary_path) if summary_path else Path(path).with_name("daily_summary.csv")
    if adjust and sp.exists():
        s_ = pd.read_csv(sp, dtype={"trading_date": str})
        raw_dates = s_["trading_date"].head(3).tolist()
        s_["trading_date"] = smart_dates(s_["trading_date"], reference=df["trading_date"])
        num = [c for c in ("ref_price", "price_change", "ceiling", "floor") if c in s_.columns]
        for c in num:
            s_[c] = pd.to_numeric(s_[c], errors="coerce")
        debug = {"ohlc_dates": df["trading_date"].dt.strftime("%Y-%m-%d").head(3).tolist(), "summary_dates_raw": raw_dates,
                 "summary_rows": int(len(s_)), "summary_unparsed": int(s_["trading_date"].isna().sum()),
                 "symbols_in_summary": int(s_["symbol"].nunique()),
                 "symbols_in_common": len(set(s_["symbol"].astype(str)) & set(df["symbol"].astype(str))),
                 "example_symbols_summary": sorted(set(s_["symbol"].astype(str)))[:3],
                 "example_symbols_ohlc": sorted(df["symbol"].astype(str).unique())[:3],
                 "summary_columns": sorted(s_.columns.tolist()),
                 "non_null_non_zero": {c: int((s_[c].fillna(0) != 0).sum()) for c in num}}
        extra = []
        if "close_price" in s_.columns:
            s_["close_summary"] = pd.to_numeric(s_["close_price"], errors="coerce")
            extra = ["close_summary"]
        if "price_change_percent" in s_.columns:
            s_["pct_official"] = pd.to_numeric(s_["price_change_percent"], errors="coerce")
            extra.append("pct_official")
        s_ = s_[["symbol", "trading_date"] + num + extra].dropna(subset=["trading_date"]).drop_duplicates(["symbol", "trading_date"])
        debug["key_overlap"] = int(len(s_.merge(df[["symbol", "trading_date"]], on=["symbol", "trading_date"])))
        m = df.merge(s_, on=["symbol", "trading_date"], how="left")
        for c in num + [e for e in extra if e != "pct_official"]:
            m[c] = m[c] * price_scale                                   # % thay doi khong chiu he so quy doi gia
        off = official_returns(m)
        if off is not None:
            debug["official"] = {k: off[k] for k in ("scale", "agreement", "rows", "mismatch", "used", "examples",
                                                      "worst_symbols")}
            if off["used"]:
                m["ret_official"] = off["series"]
                df["ret_official"] = off["series"].to_numpy()
        bc = basis_check(m)
        if bc is not None:
            debug["basis"] = bc
        if bc and bc["ohlc_adjusted_by_ssi"]:
            # Nen ngay da duoc SSI dieu chinh nguoc: KHONG nhan he so them (se dieu chinh hai lan)
            adjusted, source = True, "SSI (nen ngay da dieu chinh)"
            events, detail, cands = len(bc["events"]), bc["events"], []
            coverage = bc["rows_compared"] / len(m)
        else:
            ref, tol, source, cands = _choose_ref(m)
            if ref is None and "price_change" in m.columns and (m["price_change"].fillna(0) != 0).any():
                debug["price_change_diag"] = diagnose_price_change(m)
            if ref is not None:
                m["ref_price"] = ref
                coverage = float(m["ref_price"].notna().mean())
                df, events = apply_adjustment(m.drop(columns=[c for c in num if c != "ref_price"] + extra), tol)
                detail = df.attrs.get("adjust_detail")
                adjusted = True

    df.attrs.update(price_scale=price_scale, value_ratio=ratio, value_fallback=fallback, adjusted=adjusted,
                    adjust_events=events, ref_coverage=coverage, adjust_detail=detail, ref_debug=debug,
                    ref_source=source, ref_candidates=cands)
    return df


def apply_adjustment(df: pd.DataFrame, tol: float = ADJ_TOL) -> tuple[pd.DataFrame, int]:
    """Nhan he so de noi gia lich su voi gia tham chieu da dieu chinh cua san.
    a_t = ref_t / dong_cua_{t-1} (thuong = 1; != 1 vao ngay giao dich khong huong quyen).
    He so cho ngay t = tich cac a_s voi s > t. Khoi luong KHONG duoc dieu chinh (khong phan biet duoc co tuc tien mat va chia tach)."""
    df = df.sort_values(["symbol", "trading_date"]).reset_index(drop=True)
    af = pd.Series(1.0, index=df.index)
    events, detail = 0, []
    for sym, g in df.groupby("symbol"):
        a = g["ref_price"] / g["close_price"].shift(1)
        a = a.where(a.notna() & ((a - 1).abs() > tol), 1.0)
        events += int((a != 1.0).sum())
        for idx in a.index[a != 1.0]:
            detail.append({"symbol": sym, "trading_date": g.loc[idx, "trading_date"], "factor": float(a.loc[idx])})
        af.loc[g.index] = a.shift(-1).fillna(1.0).iloc[::-1].cumprod().iloc[::-1].values
    out = df.copy()
    for c in _PRICE_COLS:
        out[c + "_raw"] = out[c]
        out[c] = out[c] * af
    out["adj_factor"] = af
    out.attrs["adjust_detail"] = detail          # list[dict]; khong dung DataFrame vi pandas so sanh attrs khi concat
    return out, events


# ------------------------------------------------------------------ uoc luong spread
def corwin_schultz(high: pd.Series, low: pd.Series) -> pd.Series:
    """Spread tuong doi uoc luong hang ngay (ty le, vd 0.004 = 0.4%). Gia tri am duoc dat ve 0."""
    h, l = high.astype(float), low.astype(float)
    hl = np.log(h / l) ** 2
    beta = hl + hl.shift(1)
    hh, ll = np.maximum(h, h.shift(1)), np.minimum(l, l.shift(1))
    gamma = np.log(hh / ll) ** 2
    alpha = (np.sqrt(2 * beta) - np.sqrt(beta)) / _K - np.sqrt(gamma / _K)
    spread = 2 * (np.exp(alpha) - 1) / (1 + np.exp(alpha))
    return spread.clip(lower=0)


def abdi_ranaldo_sq(close: pd.Series, high: pd.Series, low: pd.Series) -> pd.Series:
    """s^2_t = 4 (c_t - eta_t)(c_t - eta_{t+1}); c = ln(dong cua), eta = (ln cao + ln thap) / 2."""
    c = np.log(close.astype(float))
    eta = (np.log(high.astype(float)) + np.log(low.astype(float))) / 2
    return 4 * (c - eta) * (c - eta.shift(-1))


# ------------------------------------------------------------------ chi bao theo ma
JUMP_LIMIT = 0.155       # log-loi suat ~ +16.8%: vuot moi bien do (HOSE 7%, HNX 10%, UPCoM 15%) -> khong the do giao dich


def symbol_metrics(df: pd.DataFrame, window: int = 20, jump_limit: float | None = JUMP_LIMIT) -> pd.DataFrame:
    """Them cot chi bao theo tung ngay cho MOT ma (df da sap xep theo ngay).
    jump_limit: ngay co |loi suat| lon hon nguong bi loai khoi do bien dong va uoc luong spread (None = khong loai;
    mac dinh 0.155 vuot ca bien do UPCoM +-15%, nen chi bat bat thuong thuc su)."""
    d = df.sort_values("trading_date").copy()
    mp = max(5, window // 2)
    d["ret"] = np.log(d["close_price"] / d["close_price"].shift(1))
    d["ret_raw"] = d["ret"]                                          # loi suat tinh tu gia nen (de bao cao)
    if "ret_official" in d.columns:
        # Ngay gia nen lech loi suat chinh thuc >= OFFICIAL_TOL bi LOAI (khong thay bang loi suat chinh thuc): nguyen nhan co
        # the la su kien quyen chua dieu chinh, hoac san dung gia tham chieu khac gia dong cua (vd gia binh quan o UPCoM)
        d["ret_mismatch"] = ((d["ret"] - d["ret_official"]).abs() >= OFFICIAL_TOL) & d["ret_official"].notna()
        d.loc[d["ret_mismatch"], "ret"] = np.nan
    else:
        d["ret_mismatch"] = False
    d["jump_flag"] = (d["ret"].abs() > jump_limit) if jump_limit else False
    d.loc[d["jump_flag"], "ret"] = np.nan
    d["disc_flag"] = d["jump_flag"] | d["ret_mismatch"]               # ngay co chuoi gia khong lien tuc
    d["adv_shares"] = d["volume"].rolling(window, min_periods=mp).mean()
    val = d["value_vnd"] if "value_vnd" in d.columns else d["value"]
    d["adv_value"] = val.rolling(window, min_periods=mp).mean()
    d["amihud"] = (d["ret"].abs() * 1e4) / (val.replace(0, np.nan) / 1e9)        # bps tren moi 1 ty dong
    d["amihud_avg"] = d["amihud"].rolling(window, min_periods=mp).mean()
    d["cs_spread"] = corwin_schultz(d["high_price"], d["low_price"])
    d.loc[d["disc_flag"] | d["disc_flag"].shift(1, fill_value=False), "cs_spread"] = np.nan
    d["cs_spread_avg"] = d["cs_spread"].rolling(window, min_periods=mp).mean()
    d["cs_spread_std"] = d["cs_spread"].rolling(window, min_periods=mp).std()
    d["ar_sq"] = abdi_ranaldo_sq(d["close_price"], d["high_price"], d["low_price"])
    d.loc[d["disc_flag"] | d["disc_flag"].shift(-1, fill_value=False), "ar_sq"] = np.nan
    ar_mean = d["ar_sq"].rolling(window, min_periods=mp).mean()
    d["ar_spread_avg"] = np.sqrt(ar_mean.where(ar_mean > 0))      # trung binh s^2 <= 0: khong xac dinh (NaN), khong phai 0
    d["vol"] = d["ret"].rolling(window, min_periods=mp).std()
    return d


def all_metrics(daily: pd.DataFrame, window: int = 20) -> pd.DataFrame:
    clean = daily.copy()
    clean.attrs = {}                              # tranh pandas so sanh attrs (chua danh sach/bang) khi concat
    return pd.concat([symbol_metrics(g, window) for _, g in clean.groupby("symbol")], ignore_index=True)


def latest(metrics: pd.DataFrame) -> pd.DataFrame:
    """Dong moi nhat cua tung ma."""
    return metrics.sort_values("trading_date").groupby("symbol").tail(1).set_index("symbol")


def returns_matrix(metrics: pd.DataFrame) -> pd.DataFrame:
    """Loi suat log theo ngay: hang = ngay, cot = ma."""
    return metrics.pivot(index="trading_date", columns="symbol", values="ret").sort_index()


# ------------------------------------------------------------------ so ngay thanh ly, VaR, LVaR
def days_to_liquidate(shares: float, adv_shares: float, participation: float = 0.2) -> float:
    if not adv_shares or adv_shares <= 0 or participation <= 0:
        return float("nan")
    return shares / (participation * adv_shares)


def liquidity_bucket(days: float) -> str:
    """Phan nhom theo so ngay thanh ly (nguong la lua chon cua tac gia, can giai thich khi bao cao)."""
    if math.isnan(days):
        return "Khong du du lieu"
    for limit, name in ((1, "Rat cao (<=1 ngay)"), (3, "Cao (<=3 ngay)"), (7, "Trung binh (<=7 ngay)"),
                        (15, "Thap (<=15 ngay)")):
        if days <= limit:
            return name
    return "Rat thap (>15 ngay)"


def var_normal(position_value: float, sigma: float, confidence: float = 0.95, horizon_days: float = 1.0) -> float:
    """VaR chuan (so duong = muc lo toi da du kien). Can bac hai cua thoi gian."""
    return z_score(confidence) * sigma * math.sqrt(horizon_days) * position_value


def impact_cost(position_value: float, sigma: float, participation: float, y: float = 0.5) -> float:
    """Chi phi tac dong gia (quy luat can bac hai): Y x sigma x sqrt(ty le tham gia) x gia tri vi the.
    Y la tham so gia dinh, CHUA hieu chinh cho thi truong Viet Nam; nen bao cao do nhay theo Y."""
    return y * sigma * math.sqrt(participation) * position_value


def lvar(position_value: float, sigma: float, spread_avg: float, spread_std: float = 0.0,
         confidence: float = 0.95, horizon_days: float = 1.0, k: float = 0.0, impact: float = 0.0) -> dict:
    var = var_normal(position_value, sigma, confidence, horizon_days)
    cost = 0.5 * position_value * (spread_avg + k * spread_std)
    return {"var": var, "liquidity_cost": cost, "impact_cost": impact, "lvar": var + cost + impact}


def portfolio_var(values: pd.Series, horizons: pd.Series, sigmas: pd.Series, rets: pd.DataFrame,
                  confidence: float = 0.95, cov_window: int = 250) -> dict | None:
    """VaR danh muc co tuong quan. Moi vi the duoc nhan sqrt(so ngay thanh ly) (xap xi chan troi thanh ly).
    - sum: cong gop (tuong quan = 1)
    - normal: da dang hoa, gia dinh phan phoi chuan, tuong quan tu `cov_window` phien gan nhat
    - historical: mo phong lich su co chuan hoa do bien dong (giu duoi day va tuong quan thuc nghiem)
    Dung CUNG sigma tung ma cho ca ba nen so sanh duoc; normal <= sum."""
    syms = [s for s in values.index if s in rets.columns]
    if not syms:
        return None
    R = rets[syms].dropna().tail(cov_window)
    if len(R) < 30:
        return None
    sd = R.std(ddof=1).replace(0, np.nan)
    Z = (R - R.mean()) / sd
    Z = Z.dropna(axis=1)
    syms = list(Z.columns)
    if not syms:
        return None
    w = (values[syms] * np.sqrt(horizons[syms].clip(lower=1.0)) * sigmas[syms]).values.astype(float)
    corr = np.corrcoef(Z.values, rowvar=False) if len(syms) > 1 else np.array([[1.0]])
    z = z_score(confidence)
    pnl = Z.values @ w
    return {"sum": z * w.sum(), "normal": z * math.sqrt(float(w @ corr @ w)),
            "historical": max(0.0, float(-np.quantile(pnl, 1 - confidence))), "n_obs": int(len(R))}


def normalize_portfolio(portfolio: pd.DataFrame) -> pd.DataFrame:
    """Bỏ dòng chưa nhập hoặc không hợp lệ, gộp số cổ phiếu theo mã."""
    pf = portfolio[["symbol", "shares"]].copy()
    pf["symbol"] = pf["symbol"].astype("string").str.strip().str.upper()
    pf["shares"] = pd.to_numeric(pf["shares"], errors="coerce")
    valid = pf["symbol"].notna() & pf["symbol"].ne("") & np.isfinite(pf["shares"]) & pf["shares"].gt(0)
    return pf.loc[valid].groupby("symbol", sort=False, as_index=False)["shares"].sum()


def portfolio_report(portfolio: pd.DataFrame, metrics: pd.DataFrame, participation: float = 0.2,
                     confidence: float = 0.95, k: float = 0.0, spread_method: str = "cs",
                     impact_y: float = 0.5, cov_window: int = 250) -> pd.DataFrame:
    """portfolio: cot symbol, shares. Chi tra dong TONG khi tat ca ma co du lieu.
    spread_method: 'cs' (Corwin-Schultz, than trong) hoac 'tick' (can duoi theo buoc gia, lac quan).
    Luon tinh ca hai (lvar_cs, lvar_tick) de bao cao khoang LVaR. Dong TONG co them VaR da dang hoa."""
    last = latest(metrics)
    rows = []
    for _, p in normalize_portfolio(portfolio).iterrows():
        s = p["symbol"]
        if s not in last.index:
            rows.append({"symbol": s, "shares": p["shares"], "note": "khong co du lieu"})
            continue
        m = last.loc[s]
        value = p["shares"] * m["close_price"]
        dtl = days_to_liquidate(p["shares"], m["adv_shares"], participation)
        horizon = 1.0 if math.isnan(dtl) else max(1.0, dtl)
        cs_std = m["cs_spread_std"] if pd.notna(m["cs_spread_std"]) else 0.0
        tick_sp = tick_spread_pct(m["close_price"]) / 100
        imp = impact_cost(value, m["vol"], participation, impact_y)
        r_cs = lvar(value, m["vol"], m["cs_spread_avg"], cs_std, confidence, horizon, k, imp)
        r_tick = lvar(value, m["vol"], tick_sp, 0.0, confidence, horizon, 0.0, imp)
        chosen = r_tick if spread_method == "tick" else r_cs
        rows.append({"symbol": s, "shares": p["shares"], "value": value, "adv_shares": m["adv_shares"],
                     "pct_of_adv": p["shares"] / m["adv_shares"] if m["adv_shares"] else np.nan,
                     "days_to_liquidate": dtl, "bucket": liquidity_bucket(dtl), "sigma_daily": m["vol"],
                     "cs_spread_pct": m["cs_spread_avg"] * 100, "ar_spread_pct": m["ar_spread_avg"] * 100,
                     "tick_spread_pct": tick_sp * 100, "amihud": m["amihud_avg"],
                     "var": chosen["var"], "liquidity_cost": chosen["liquidity_cost"], "impact_cost": imp,
                     "lvar": chosen["lvar"], "lvar_cs": r_cs["lvar"], "lvar_tick": r_tick["lvar"]})
    out = pd.DataFrame(rows) if rows else pd.DataFrame(columns=["symbol", "shares"])
    if not out.empty and "note" not in out.columns:
        body = out.dropna(subset=["value"])
        tot = {"symbol": "TONG", "value": body["value"].sum(), "var": body["var"].sum(),
               "liquidity_cost": body["liquidity_cost"].sum(), "impact_cost": body["impact_cost"].sum(),
               "lvar": body["lvar"].sum(), "lvar_cs": body["lvar_cs"].sum(), "lvar_tick": body["lvar_tick"].sum(),
               "days_to_liquidate": body["days_to_liquidate"].max()}
        pv = portfolio_var(body.set_index("symbol")["value"], body.set_index("symbol")["days_to_liquidate"].fillna(1.0),
                           body.set_index("symbol")["sigma_daily"], returns_matrix(metrics), confidence, cov_window)
        costs = tot["liquidity_cost"] + tot["impact_cost"]
        if pv:
            tot.update(var_div=pv["normal"], var_hist=pv["historical"], lvar_div=pv["normal"] + costs,
                       lvar_hist=pv["historical"] + costs, var_obs=pv["n_obs"])
        out = pd.concat([out, pd.DataFrame([tot])], ignore_index=True)
    return out


def participation_sensitivity(portfolio: pd.DataFrame, metrics: pd.DataFrame,
                              rates=(0.1, 0.2, 0.3, 0.4)) -> pd.DataFrame:
    """So ngay thanh ly cua tung ma theo nhieu ty le tham gia (de bao nhom thanh khoan co on dinh khong)."""
    last = latest(metrics)
    rows = []
    for _, p in normalize_portfolio(portfolio).iterrows():
        if p["symbol"] not in last.index:
            continue
        adv = last.loc[p["symbol"], "adv_shares"]
        rows.append({"symbol": p["symbol"], **{f"{r:.0%}": days_to_liquidate(p["shares"], adv, r) for r in rates}})
    return pd.DataFrame(rows)


def stress_table(row: pd.Series, multiples=(0.1, 0.5, 1, 2, 5, 10, 20, 50), participation: float = 0.2,
                 confidence: float = 0.95, k: float = 0.0, spread_method: str = "cs", impact_y: float = 0.5) -> pd.DataFrame:
    """Do nhay theo quy mo vi the cua MOT ma. multiples = boi so cua ADV (5 = vi the bang 5 ngay ADV)."""
    cs_std = row["cs_spread_std"] if pd.notna(row["cs_spread_std"]) else 0.0
    spread = tick_spread_pct(row["close_price"]) / 100 if spread_method == "tick" else row["cs_spread_avg"]
    std = 0.0 if spread_method == "tick" else cs_std
    out = []
    for mult in multiples:
        shares = mult * row["adv_shares"]
        value = shares * row["close_price"]
        dtl = days_to_liquidate(shares, row["adv_shares"], participation)
        imp = impact_cost(value, row["vol"], participation, impact_y)
        r = lvar(value, row["vol"], spread, std, confidence, max(1.0, dtl), 0.0 if spread_method == "tick" else k, imp)
        out.append({"multiple_of_adv": mult, "shares": shares, "value": value, "days_to_liquidate": dtl,
                    "var": r["var"], "liquidity_cost": r["liquidity_cost"], "impact_cost": imp, "lvar": r["lvar"],
                    "lvar_pct": r["lvar"] / value if value else np.nan})
    return pd.DataFrame(out)


# ------------------------------------------------------------------ kiem chung
def kupiec(exceptions: int, n: int, p: float) -> dict:
    """Kiem dinh Kupiec POF. p = ty le vuot ky vong (vd 0.05). p-value tu chi-binh-phuong 1 bac tu do."""
    if n <= 0:
        return {"n": n, "exceptions": exceptions, "rate": float("nan"), "lr": float("nan"), "p_value": float("nan")}
    x, phat = exceptions, exceptions / n

    def ll(q):
        a = (n - x) * math.log(1 - q) if q < 1 else (0.0 if x == n else -math.inf)
        b = x * math.log(q) if q > 0 else (0.0 if x == 0 else -math.inf)
        return a + b
    lr = max(-2 * (ll(p) - ll(phat)), 0.0)
    return {"n": n, "exceptions": x, "rate": phat, "lr": lr, "p_value": math.erfc(math.sqrt(lr / 2))}


def backtest_series(returns: pd.Series, window: int = 60, confidence: float = 0.95) -> pd.DataFrame:
    """Dự báo VaR từ các lợi suất hợp lệ trước mỗi phiên, giữ lại chỉ mục thời gian."""
    r = returns.dropna()
    sigma = r.shift(1).rolling(window, min_periods=window).std()
    series = pd.DataFrame({"return": r, "limit": -z_score(confidence) * sigma}).dropna()
    series["breach"] = series["return"] < series["limit"]
    return series


def backtest_var(returns: pd.Series, window: int = 60, confidence: float = 0.95) -> dict:
    """Đếm số phiên lỗ vượt ngưỡng VaR và kiểm định Kupiec."""
    series = backtest_series(returns, window, confidence)
    return kupiec(int(series["breach"].sum()), len(series), 1 - confidence)


def backtest_all(metrics: pd.DataFrame, window: int = 60, confidence: float = 0.95) -> pd.DataFrame:
    rows = []
    for sym, g in metrics.groupby("symbol"):
        r = backtest_var(g.sort_values("trading_date")["ret"], window, confidence)
        rows.append({"symbol": sym, **r})
    return pd.DataFrame(rows)


def tick_size(price: float) -> float:
    """Buoc gia co phieu tren HOSE (theo hieu biet cua tac gia, can doi chieu quy che hien hanh):
    <10.000d: 10d ; 10.000-49.950d: 50d ; >=50.000d: 100d."""
    return 10.0 if price < 10_000 else 50.0 if price < 50_000 else 100.0


def tick_spread_pct(price: float) -> float:
    """Can duoi cua spread chao (1 buoc gia / gia), don vi %."""
    return tick_size(price) / price * 100


def rank_corr(a: pd.Series, b: pd.Series) -> float:
    """Tuong quan hang Spearman (tu tinh, khong can scipy)."""
    d = pd.concat([a, b], axis=1).dropna()
    return float(d.iloc[:, 0].rank().corr(d.iloc[:, 1].rank())) if len(d) >= 3 else float("nan")


def cross_check(last: pd.DataFrame) -> dict:
    """Do tin cay cheo giua cac thuoc do (khong co gia chao thuc de doi chieu)."""
    tick = last["close_price"].map(tick_spread_pct) / 100
    return {"spearman_cs_vs_amihud": rank_corr(last["cs_spread_avg"], last["amihud_avg"]),
            "spearman_cs_vs_adv_value": rank_corr(last["cs_spread_avg"], last["adv_value"]),
            "spearman_cs_vs_tick_spread": rank_corr(last["cs_spread_avg"], tick),
            "spearman_cs_vs_ar": rank_corr(last["cs_spread_avg"], last["ar_spread_avg"]),
            "spearman_ar_vs_tick_spread": rank_corr(last["ar_spread_avg"], tick),
            "spearman_cs_vs_vol": rank_corr(last["cs_spread_avg"], last["vol"]),
            "spearman_ar_vs_vol": rank_corr(last["ar_spread_avg"], last["vol"]),
            "median_cs_over_tick": float((last["cs_spread_avg"] / tick).median()),
            "median_ar_over_tick": float((last["ar_spread_avg"] / tick).median()),
            "n_ar_valid": int(last["ar_spread_avg"].notna().sum()),
            "n_symbols": int(len(last))}


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("path", nargs="?", default="data_ssi/daily_ohlc.csv")
    ap.add_argument("--portfolio", default="", help="CSV danh muc (cot symbol, shares)")
    ap.add_argument("--confidence", type=float, default=0.95)
    ap.add_argument("--participation", type=float, default=0.2)
    ap.add_argument("--impact-y", type=float, default=0.5)
    a = ap.parse_args()

    daily = load_daily(a.path)
    at = daily.attrs
    print(f"He so quy doi gia: {at['price_scale']} | so ma: {daily['symbol'].nunique()} | "
          f"tu {daily['trading_date'].min().date()} den {daily['trading_date'].max().date()}")
    print(f"Ty le value / (volume x gia): {at['value_ratio']:.3f}"
          + ("  -> KHONG khop don vi, dung khoi luong x gia thay the" if at["value_fallback"] else "  (khop, value tinh bang dong)"))
    print("Dieu chinh gia theo su kien quyen:", f"CO, nguon '{at['ref_source']}' ({at['adjust_events']} su kien)"
          if at["adjusted"] else "KHONG (khong co nguon gia tham chieu dung duoc)")
    for c in at.get("ref_candidates") or []:
        print(f"  ung vien {c['source']:34} dong hop le: {c['valid_rows']:6} | nhat quan voi dong cua hom truoc: "
              f"{c['consistent_share']:.1%} | dung duoc: {c['usable']}")
    dbg = at.get("ref_debug")
    off = (dbg or {}).get("official")
    if off:
        print(f"  Loi suat chinh thuc cua san (price_change_percent, thang do x{off['scale']}): khop voi gia nen o "
              f"{off['agreement']:.1%} dong; {off['mismatch']} dong lech >= {OFFICIAL_TOL:.1%}")
        print("    ->", "Gia nen khop bien dong chinh thuc: chuoi gia lien tuc. Cac ngay lech BI LOAI khoi do bien dong va spread "
              "(khong thay bang loi suat chinh thuc)" if off["used"] else "Do khop duoi 90%: khong ket luan duoc chuoi gia lien tuc")
        if off["used"] and off["mismatch"]:
            print("      Neu ngay lech tap trung o it ma, nguyen nhan co the la su kien quyen chua dieu chinh hoac san dung gia "
                  "tham chieu khac gia dong cua (vi du UPCoM); can doi chieu thuc te.")
        if off["worst_symbols"]:
            print("    ma co nhieu ngay lech nhat (nghi su kien quyen chua dieu chinh):", off["worst_symbols"])
        for e in off["examples"]:
            print("    ", e)
    bc = (dbg or {}).get("basis")
    if bc:
        print(f"  So sanh gia dong cua nen ngay voi ban tong hop: {bc['share_same']:.1%} dong trung | "
              f"gia tong hop nam tren buoc gia: {bc['summary_on_tick']:.1%} | gia nen nam tren buoc gia: {bc['ohlc_on_tick']:.1%}")
        print("    ->", "NEN NGAY DA DUOC SSI DIEU CHINH NGUOC (khong dieu chinh them)" if bc["ohlc_adjusted_by_ssi"]
              else "khong ket luan duoc nen ngay da dieu chinh hay chua")
        print("    khoi luong cung duoc dieu chinh (trong cac dong lech gia):", None if bc["volume_adjusted_share"] is None
              else f"{bc['volume_adjusted_share']:.1%}")
    if dbg and (not at["adjusted"] or at["ref_coverage"] < 0.9):
        print("  Cot co trong summary:", dbg["summary_columns"])
        print("  So dong khac 0 moi cot:", dbg["non_null_non_zero"])
        print(f"  summary: {dbg['summary_rows']} dong | ma chung: {dbg['symbols_in_common']}/{dbg['symbols_in_summary']} | "
              f"cap (ma, ngay) khop: {dbg['key_overlap']} | ngay khong doc duoc: {dbg['summary_unparsed']}")
    dg = (dbg or {}).get("price_change_diag")
    if dg:
        print(f"  Chan doan price_change: {dg['mismatch_rows']}/{dg['rows']} dong lech | price_change = 0: "
              f"{dg['price_change_zero_rows']} dong (trong do gia da doi: {dg['zero_but_price_moved']})")
        print("    thang lech nhieu nhat:", dg.get("worst_months"))
        print("    ma lech nhieu nhat   :", dg.get("worst_symbols"))
        for e in dg.get("examples", []):
            print("    ", e)
    det = at.get("adjust_detail")
    if det:
        dd = pd.DataFrame(det)
        print(dd.assign(trading_date=dd["trading_date"].dt.date, factor=dd["factor"].round(4)).to_string(index=False))
    m = all_metrics(daily)
    jumps = m[m["jump_flag"]]
    print(f"Ngay nhay gia > {JUMP_LIMIT:.1%} (vuot bien do HOSE, bi loai khoi do bien dong): {len(jumps)}"
          + ("" if jumps.empty else "\n" + jumps[["symbol", "trading_date", "ret_raw"]].assign(
              trading_date=jumps["trading_date"].dt.date, ret_raw=jumps["ret_raw"].round(3)).to_string(index=False)))
    lt = latest(m)
    show = lt[["close_price", "adv_shares", "amihud_avg", "vol"]].copy()
    show["cs_%"] = lt["cs_spread_avg"] * 100
    show["ar_%"] = lt["ar_spread_avg"] * 100
    show["tick_%"] = lt["close_price"].map(tick_spread_pct)
    print(show.round(4).sort_values("cs_%").to_string())
    print("\nKiem tra cheo:", {k: round(v, 3) for k, v in cross_check(lt).items()})
    bt = backtest_all(m, 60, a.confidence)
    print(f"\nBacktest VaR {a.confidence:.0%}: ty le vuot TB {bt['rate'].mean():.1%} (ky vong {1 - a.confidence:.0%}); "
          f"{int((bt['p_value'] > 0.05).sum())}/{len(bt)} ma khong bi bac bo boi Kupiec (p > 0.05)")
    if a.portfolio:
        pf = pd.read_csv(a.portfolio)
        rep_ = portfolio_report(pf, m, a.participation, a.confidence, impact_y=a.impact_y)
        cols = [c for c in ("symbol", "shares", "value", "pct_of_adv", "days_to_liquidate", "bucket", "var", "liquidity_cost",
                            "impact_cost", "lvar", "var_div", "var_hist", "lvar_div", "lvar_hist", "note") if c in rep_.columns]
        print("\nBao cao danh muc:")
        if rep_.empty:
            print("Khong co vi the hop le.")
        elif "note" in rep_.columns:
            missing = rep_.loc[rep_["note"].notna(), "symbol"]
            print(f"Khong tinh tong danh muc vi thieu du lieu cho: {', '.join(missing)}.")
        print(rep_[cols].round(3).to_string(index=False))
