"""Lop du lieu SSI (nen tang API moi, https://api.ssi.com.vn) dung SDK chinh thuc `ssi-sdk`.

Xac thuc chi can API Key + API Secret (du lieu thi truong khong can OTP).
Khong dung duong dan REST tu viet de tranh sai lech; moi lenh goi di qua SDK cua SSI.
"""
from __future__ import annotations

import dataclasses
import os
from datetime import date
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

from datefmt import smart_dates

load_dotenv(Path(__file__).resolve().parent / ".env")


class MissingCredentials(RuntimeError):
    pass


def make_config():
    from ssi_sdk import Config
    key, secret = os.environ.get("SSI_API_KEY", ""), os.environ.get("SSI_API_SECRET", "")
    if not key or not secret:
        raise MissingCredentials("Thieu SSI_API_KEY / SSI_API_SECRET trong .env")
    return Config(
        client_id=os.environ.get("SSI_CLIENT_ID", ""),
        api_key=key,
        api_secret=secret,
        rate_limit_per_second=int(os.environ.get("SSI_RATE_LIMIT", "5")),
    )


def to_frame(models: list) -> pd.DataFrame:
    """Doi danh sach dataclass cua SDK thanh DataFrame (cot giu nguyen ten snake_case)."""
    if not models:
        return pd.DataFrame()
    rows = [{f.name: getattr(m, f.name) for f in dataclasses.fields(m)} for m in models]
    df = pd.DataFrame(rows)
    if "trading_date" in df.columns:
        df["trading_date_raw"] = df["trading_date"].astype(str)          # giu ban tho de co the doc lai neu sai dinh dang
        df["trading_date"] = smart_dates(df["trading_date"])
    return df


def _d(x: date, with_time: bool) -> str:
    return x.strftime("%Y/%m/%d 00:00:00" if with_time else "%Y/%m/%d")


def index_symbols(data, index_code: str = "VN30") -> list[str]:
    infos = data.market_data.get_securities_info_by_index(index_code)
    return sorted({i.symbol for i in infos if getattr(i, "symbol", None)})


def daily_ohlc(data, symbol: str, start: date, end: date) -> pd.DataFrame:
    from ssi_sdk.enums import Timeframe
    bars = data.market_data.get_ohlc_all(symbol, Timeframe.DAY_1, _d(start, True), _d(end, True), ascending=True)
    return to_frame(bars)


def daily_summary(data, symbol: str, start: date, end: date) -> pd.DataFrame:
    rows = data.market_data.get_securities_summary_historical(symbol, _d(start, False), _d(end, False))
    return to_frame(rows)
