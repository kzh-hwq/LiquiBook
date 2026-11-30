"""Tai du lieu lich su tu SSI ve thu muc data_ssi/ (CSV), dung SDK chinh thuc `ssi-sdk`.

Vi du:  python3 fetch_history.py --symbols HPG --days 60      (thu 1 ma)
        python3 fetch_history.py --index VN30 --days 400       (ca ro VN30)
"""
from __future__ import annotations

import argparse
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

import ssi_data


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--index", default="VN30", help="Ma chi so de lay danh sach ma (mac dinh VN30)")
    ap.add_argument("--symbols", default="", help="Danh sach ma, cach nhau dau phay (uu tien hon --index)")
    ap.add_argument("--days", type=int, default=400, help="So ngay LICH quay lai (400 ~ 270 phien)")
    ap.add_argument("--out", default="data_ssi")
    ap.add_argument("--skip-summary", action="store_true", help="Bo qua tong hop giao dich (khoi ngoai, tran/san)")
    a = ap.parse_args()

    from ssi_sdk import Auth, Data
    cfg = ssi_data.make_config()
    with Auth(cfg) as auth:
        auth.authenticate()                      # du lieu thi truong: khong can OTP
        print("Xac thuc SSI thanh cong.")
        with Data(auth) as data:
            symbols = [s.strip().upper() for s in a.symbols.split(",") if s.strip()] \
                or ssi_data.index_symbols(data, a.index)
            if not symbols:
                raise SystemExit("Khong lay duoc danh sach ma.")
            end, start = date.today(), date.today() - timedelta(days=a.days)
            print(f"{len(symbols)} ma, tu {start} den {end}")

            ohlc, summary, failed = [], [], []
            for i, s in enumerate(symbols, 1):
                try:
                    d1 = ssi_data.daily_ohlc(data, s, start, end)
                    ohlc.append(d1)
                    if not a.skip_summary:
                        summary.append(ssi_data.daily_summary(data, s, start, end))
                    print(f"[{i}/{len(symbols)}] {s}: {len(d1)} phien")
                except Exception as e:  # noqa: BLE001
                    failed.append(s)
                    print(f"[{i}/{len(symbols)}] {s}: LOI {type(e).__name__}: {e}")

    out = Path(a.out); out.mkdir(exist_ok=True)
    for name, frames in (("daily_ohlc", ohlc), ("daily_summary", summary)):
        if not frames:
            continue
        big = pd.concat([x for x in frames if not x.empty], ignore_index=True)
        bad = int(big["trading_date"].isna().sum())
        mau = big["trading_date_raw"].head(2).tolist() if "trading_date_raw" in big.columns else []
        print(f"{name}: {len(big)} dong, mau ngay tho {mau}" + (f"  <-- {bad} ngay KHONG doc duoc" if bad else ""))
        big.to_csv(out / f"{name}.csv", index=False)
    print("Xong. Ma loi:", failed or "khong")


if __name__ == "__main__":
    main()
