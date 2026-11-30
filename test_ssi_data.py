from datetime import date
from types import SimpleNamespace

import pytest
from ssi_sdk.models import OHLCData, SecuritiesInfo, SecuritiesSummary

import ssi_data


class FakeMarket:
    def __init__(self):
        self.calls = []

    def get_securities_info_by_index(self, index):
        self.calls.append(("info", index))
        return [SecuritiesInfo(symbol="HPG"), SecuritiesInfo(symbol="ACB"), SecuritiesInfo(symbol="HPG")]

    def get_ohlc_all(self, symbol, timeframe, from_date, to_date, size=1000, ascending=False):
        self.calls.append(("ohlc", symbol, str(timeframe), from_date, to_date, ascending))
        return [OHLCData(symbol=symbol, trading_date="2026/11/02", open_price=1, high_price=2,
                         low_price=0.5, close_price=1.5, volume=100, value=150)]

    def get_securities_summary_historical(self, symbol, from_date, to_date):
        self.calls.append(("summary", symbol, from_date, to_date))
        return [SecuritiesSummary(symbol=symbol, trading_date="2026/11/02", price_change=0, price_change_percent=0,
                                  open_price=1, high_price=2, low_price=0.5, close_price=1.5, average_price=1.2,
                                  total_match=100, total_match_value=150, total_buy=1, total_trade_buy=1,
                                  total_sell=1, total_trade_sell=1)]


@pytest.fixture
def data():
    return SimpleNamespace(market_data=FakeMarket())


def test_missing_credentials(monkeypatch):
    monkeypatch.delenv("SSI_API_KEY", raising=False)
    monkeypatch.delenv("SSI_API_SECRET", raising=False)
    with pytest.raises(ssi_data.MissingCredentials):
        ssi_data.make_config()


def test_config_from_env(monkeypatch):
    monkeypatch.setenv("SSI_API_KEY", "k")
    monkeypatch.setenv("SSI_API_SECRET", "s")
    cfg = ssi_data.make_config()
    assert cfg.api_key == "k" and cfg.api_secret == "s" and cfg.rate_limit_per_second == 5


def test_index_symbols_dedup_sorted(data):
    assert ssi_data.index_symbols(data, "VN30") == ["ACB", "HPG"]


def test_daily_ohlc_dates_and_frame(data):
    df = ssi_data.daily_ohlc(data, "HPG", date(2026, 10, 1), date(2026, 11, 2))
    call = [c for c in data.market_data.calls if c[0] == "ohlc"][0]
    assert call[3] == "2026/10/01 00:00:00" and call[4] == "2026/11/02 00:00:00" and call[5] is True
    assert list(df["symbol"]) == ["HPG"] and str(df["trading_date"].iloc[0].date()) == "2026-11-02"
    assert df["close_price"].iloc[0] == 1.5


def test_daily_summary_dates(data):
    df = ssi_data.daily_summary(data, "HPG", date(2026, 10, 1), date(2026, 11, 2))
    call = [c for c in data.market_data.calls if c[0] == "summary"][0]
    assert call[2:] == ("2026/10/01", "2026/11/02")
    assert "total_foreign_buy" in df.columns


def test_empty_frame():
    assert ssi_data.to_frame([]).empty


def test_to_frame_parses_day_first_dates_and_keeps_raw():
    rows = [SecuritiesInfo(symbol="X")]                                    # khong dung, chi de co import
    day = [OHLCData(symbol="HPG", trading_date=d, open_price=1, high_price=2, low_price=0.5, close_price=1.5,
                    volume=1, value=1) for d in ("15/10/2025", "16/10/2025", "01/11/2025")]
    df = ssi_data.to_frame(day)
    assert list(df["trading_date"].dt.strftime("%Y-%m-%d")) == ["2025-10-15", "2025-10-16", "2025-11-01"]
    assert list(df["trading_date_raw"])[0] == "15/10/2025"
