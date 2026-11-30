from pathlib import Path

import pandas as pd
import pytest

import demo_data
import serve


@pytest.fixture(scope="module")
def sample(tmp_path_factory):
    return demo_data.generate(tmp_path_factory.mktemp("terminal"))


@pytest.fixture(autouse=True)
def sources(monkeypatch, sample):
    monkeypatch.setattr(serve, "SOURCES", {"sample": sample, "ssi": Path(sample.parent / "unavailable.csv")})


def test_market_symbol_and_verify():
    market = serve.analysis("/api/market", {}, None)
    assert market["source"] == "sample" and market["sessions"] == 300
    assert {r["symbol"] for r in market["rows"]} == set(demo_data.SYMBOLS)
    symbol = serve.analysis("/api/symbol", {"symbol": "AAA"}, None)
    assert len(symbol["history"]) == 126 and len(symbol["stress"]) == 9
    assert symbol["history"][-1]["close_price"] > 0
    assert {"open_price", "high_price", "low_price", "volume", "disc_flag"} <= symbol["history"][-1].keys()
    verify = serve.analysis("/api/verify", {}, None)
    assert len(verify["rows"]) == 6 and verify["observations"] > 60
    detail = serve.analysis("/api/verify", {"symbol": "AAA", "test_window": "30", "confidence": ".99"}, None)
    comparison = serve.analysis("/api/verify", {"test_window": "30", "confidence": ".99"}, None)
    row = next(r for r in comparison["rows"] if r["symbol"] == "AAA")
    assert len(detail["series"]) == row["n"]
    assert sum(point["breach"] for point in detail["series"]) == row["exceptions"]
    assert detail["series"][0]["trading_date"] < detail["series"][-1]["trading_date"]


def test_portfolio_groups_and_rejects_partial_total():
    rows = [{"symbol": "AAA", "shares": 200}, {"symbol": " aaa ", "shares": 300}]
    result = serve.analysis("/api/portfolio", {}, {"positions": rows})
    assert len(result["rows"]) == 1 and result["rows"][0]["shares"] == 500
    assert result["total"]["value"] > 0
    by_rate = result["sensitivity"][0]
    assert by_rate["10%"] == pytest.approx(by_rate["20%"] * 2)
    result = serve.analysis("/api/portfolio", {}, {"positions": rows + [{"symbol": "ZZZ", "shares": 10}]})
    assert result["missing"] == ["ZZZ"] and result["total"] is None


def test_api_rejects_invalid_parameters():
    with pytest.raises(serve.InputError):
        serve.analysis("/api/market", {"window": "99"}, None)
    with pytest.raises(serve.InputError):
        serve.analysis("/api/portfolio", {}, {"positions": [{"symbol": "AAA", "shares": 1.5}]})
    with pytest.raises(FileNotFoundError):
        serve.analysis("/api/market", {"source": "ssi"}, None)


def test_bundled_study_profiles_filter_source_data_and_report_missing(monkeypatch, sample, tmp_path):
    csv = pd.read_csv(sample)
    csv.symbol = csv.symbol.replace({"AAA": "ACB", "BBB": "HPG", "CCC": "VCB", "DDD": "MWG"})
    path = tmp_path / "daily_ohlc.csv"
    csv.to_csv(path, index=False)
    monkeypatch.setitem(serve.SOURCES, "ssi", path)
    banks = serve.analysis("/api/market", {"source": "banks"}, None)
    mixed = serve.analysis("/api/market", {"source": "mixed"}, None)
    assert {r["symbol"] for r in banks["rows"]} == {"ACB", "VCB"}
    assert {r["symbol"] for r in mixed["rows"]} == {"HPG", "MWG", "VCB"}
    assert "BID" in banks["dataset"]["missing"]
    assert "FPT" in mixed["dataset"]["missing"]


def test_short_history_returns_unavailable_risk_instead_of_zero(monkeypatch, sample, tmp_path):
    csv = pd.read_csv(sample).query("symbol == 'AAA'").head(4)
    path = tmp_path / "short.csv"
    csv.to_csv(path, index=False)
    monkeypatch.setitem(serve.SOURCES, "sample", path)
    portfolio = serve.analysis("/api/portfolio", {}, {"positions": [{"symbol": "AAA", "shares": 1000}]})
    assert portfolio["total"] is None and portfolio["insufficient"] == ["AAA"]
    check = serve.analysis("/api/verify", {}, None)
    assert check["rate"] is None and check["rows"][0]["p_value"] is None
