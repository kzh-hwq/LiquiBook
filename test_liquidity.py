import math

import numpy as np
import pandas as pd

import liquidity as L


def _daily(n=120, seed=0, price=25000.0, symbol="AAA"):
    rng = np.random.default_rng(seed)
    close = price * np.exp(np.cumsum(rng.normal(0, 0.015, n)))
    high = close * (1 + rng.uniform(0.002, 0.02, n))
    low = close * (1 - rng.uniform(0.002, 0.02, n))
    vol = rng.integers(500_000, 1_500_000, n).astype(float)
    return pd.DataFrame({"symbol": symbol, "trading_date": pd.bdate_range("2026-01-01", periods=n),
                         "open_price": close, "high_price": high, "low_price": low, "close_price": close,
                         "volume": vol, "value": close * vol})


def _metrics(*specs):
    return pd.concat([L.symbol_metrics(_daily(**s)) for s in specs])


# ---------------------------------------------------------------- co ban
def test_days_to_liquidate_and_buckets():
    assert math.isclose(L.days_to_liquidate(1_000_000, 500_000, 0.2), 10.0)
    assert math.isnan(L.days_to_liquidate(1, 0, 0.2))
    assert L.liquidity_bucket(0.5).startswith("Rat cao")
    assert L.liquidity_bucket(2.9).startswith("Cao")
    assert L.liquidity_bucket(20).startswith("Rat thap")
    assert L.liquidity_bucket(float("nan")).startswith("Khong")


def test_var_impact_and_lvar():
    assert math.isclose(L.var_normal(1e6, 0.02, 0.95), 1.6448536 * 0.02 * 1e6, rel_tol=1e-6)
    assert math.isclose(L.var_normal(1e6, 0.02, 0.95, 4), 2 * L.var_normal(1e6, 0.02, 0.95), rel_tol=1e-9)
    imp = L.impact_cost(1e6, 0.02, 0.25, 0.5)
    assert math.isclose(imp, 0.5 * 0.02 * 0.5 * 1e6)                     # sqrt(0.25) = 0.5
    r = L.lvar(1e6, 0.02, 0.004, 0.001, 0.95, 1, k=0, impact=imp)
    assert math.isclose(r["liquidity_cost"], 0.5 * 1e6 * 0.004)
    assert math.isclose(r["lvar"], r["var"] + r["liquidity_cost"] + imp)
    assert L.lvar(1e6, 0.02, 0.004, 0.001, k=2)["liquidity_cost"] > r["liquidity_cost"]


def test_impact_scales_with_sqrt_participation_and_y():
    base = L.impact_cost(1e9, 0.02, 0.1, 0.5)
    assert math.isclose(L.impact_cost(1e9, 0.02, 0.4, 0.5), 2 * base)
    assert math.isclose(L.impact_cost(1e9, 0.02, 0.1, 1.0), 2 * base)


# ---------------------------------------------------------------- spread
def test_corwin_schultz_nonnegative_and_scales_with_range():
    d = _daily()
    s = L.corwin_schultz(d["high_price"], d["low_price"])
    assert (s.dropna() >= 0).all() and np.isfinite(s.dropna()).all()
    assert L.corwin_schultz(d["high_price"], d["low_price"] * 0.9).mean() > s.mean()


def test_abdi_ranaldo_finite_and_responds_to_close_position():
    d = _daily()
    m = L.symbol_metrics(d)
    assert (m["ar_spread_avg"].dropna() >= 0).all()
    # dong cua luon sat gia cao -> (c - eta) > 0 va (c - eta_{t+1}) thuong > 0: spread uoc luong > 0
    up = pd.DataFrame({"high": [11.0] * 30, "low": [9.0] * 30, "close": [10.9] * 30})
    assert L.abdi_ranaldo_sq(up["close"], up["high"], up["low"]).dropna().mean() > 0


def test_symbol_metrics_columns_and_adv():
    d = L.symbol_metrics(_daily(), window=20)
    for c in ("ret", "adv_shares", "amihud_avg", "cs_spread_avg", "ar_spread_avg", "vol"):
        assert c in d.columns
    assert math.isclose(d["adv_shares"].iloc[-1], d["volume"].iloc[-20:].mean())
    assert 0.001 < d["amihud_avg"].dropna().median() < 1000             # bps tren ty dong, doc duoc


# ---------------------------------------------------------------- dieu chinh gia
def _with_ref(drop_at=60, factor=0.9):
    d = _daily(n=120)
    d["ref_price"] = d["close_price"].shift(1)                            # binh thuong: tham chieu = dong cua hom truoc
    # ngay GDKHQ: gia thuc te giam factor lan, san dieu chinh gia tham chieu tuong ung
    d.loc[drop_at:, ["open_price", "high_price", "low_price", "close_price"]] *= factor
    d.loc[drop_at, "ref_price"] = d.loc[drop_at - 1, "close_price"] * factor
    d.loc[drop_at + 1:, "ref_price"] = d["close_price"].shift(1).loc[drop_at + 1:]
    d["ref_price"] = d["ref_price"].fillna(d["close_price"])
    return d


def test_adjustment_removes_exrights_jump():
    d = _with_ref(60, 0.9)
    raw_ret = np.log(d["close_price"] / d["close_price"].shift(1))
    assert raw_ret.iloc[60] < -0.09                                       # chua dieu chinh: lo gia -10%
    adj, events = L.apply_adjustment(d)
    adj_ret = np.log(adj["close_price"] / adj["close_price"].shift(1))
    assert events == 1
    assert abs(adj_ret.iloc[60]) < 0.05                                   # sau dieu chinh: het buoc nhay
    assert math.isclose(adj["close_price"].iloc[-1], d["close_price"].iloc[-1])    # gia hien tai giu nguyen
    assert adj["close_price_raw"].iloc[10] == d["close_price"].iloc[10]


def test_no_events_when_ref_equals_previous_close():
    d = _daily(n=60); d["ref_price"] = d["close_price"].shift(1).fillna(d["close_price"])
    adj, events = L.apply_adjustment(d)
    assert events == 0 and np.allclose(adj["close_price"], d["close_price"])


def test_load_daily_uses_summary_if_present(tmp_path):
    d = _with_ref(60, 0.9)
    d.drop(columns="ref_price").to_csv(tmp_path / "daily_ohlc.csv", index=False)
    d[["symbol", "trading_date", "ref_price"]].to_csv(tmp_path / "daily_summary.csv", index=False)
    out = L.load_daily(tmp_path / "daily_ohlc.csv")
    assert out.attrs["adjusted"] is True and out.attrs["adjust_events"] == 1
    assert L.load_daily(tmp_path / "daily_ohlc.csv", adjust=False).attrs["adjusted"] is False


def test_load_daily_without_summary(tmp_path):
    _daily().to_csv(tmp_path / "daily_ohlc.csv", index=False)
    out = L.load_daily(tmp_path / "daily_ohlc.csv")
    assert out.attrs["adjusted"] is False and out.attrs["adjust_events"] == 0


def test_value_unit_check_and_fallback(tmp_path):
    d = _daily(price=25000.0); p = tmp_path / "a.csv"; d.to_csv(p, index=False)
    ok = L.load_daily(p)
    assert abs(ok.attrs["value_ratio"] - 1) < 1e-9 and ok.attrs["value_fallback"] is False
    d["value"] = d["value"] / 1000
    p2 = tmp_path / "b.csv"; d.to_csv(p2, index=False)
    bad = L.load_daily(p2)
    assert bad.attrs["value_fallback"] is True
    assert np.allclose(bad["value_vnd"], bad["volume"] * bad["close_price"])


def test_load_daily_autoscale(tmp_path):
    p = tmp_path / "d.csv"; _daily(price=25.0).to_csv(p, index=False)
    out = L.load_daily(p)
    assert out.attrs["price_scale"] == 1000.0 and out["close_price"].median() > 5000
    p2 = tmp_path / "d2.csv"; _daily(price=25000.0).to_csv(p2, index=False)
    assert L.load_daily(p2).attrs["price_scale"] == 1.0


# ---------------------------------------------------------------- VaR danh muc
def _rets(n=300, rho=0.0, seed=0, syms=("AAA", "BBB")):
    rng = np.random.default_rng(seed)
    common = rng.normal(0, 0.015, n)
    cols = {s: math.sqrt(rho) * common + math.sqrt(1 - rho) * rng.normal(0, 0.015, n) for s in syms}
    return pd.DataFrame(cols, index=pd.bdate_range("2025-01-01", periods=n))


def _pv(rho, **kw):
    r = _rets(rho=rho)
    vals = pd.Series({"AAA": 1e9, "BBB": 1e9}); hz = pd.Series({"AAA": 1.0, "BBB": 1.0})
    sig = pd.Series({"AAA": 0.015, "BBB": 0.015})
    return L.portfolio_var(vals, hz, sig, r, **kw)


def test_portfolio_var_diversification_and_ordering():
    ind, hi = _pv(0.0), _pv(0.99)
    assert ind["normal"] < 0.8 * ind["sum"]                               # doc lap -> loi ich da dang hoa ro
    assert hi["normal"] > 0.97 * hi["sum"] and hi["normal"] <= hi["sum"] * (1 + 1e-9)
    assert ind["historical"] > 0 and ind["n_obs"] == 250


def test_portfolio_var_single_asset_equals_sum_and_horizon_scaling():
    r = _rets(syms=("AAA",))
    one = L.portfolio_var(pd.Series({"AAA": 1e9}), pd.Series({"AAA": 1.0}), pd.Series({"AAA": 0.015}), r)
    four = L.portfolio_var(pd.Series({"AAA": 1e9}), pd.Series({"AAA": 4.0}), pd.Series({"AAA": 0.015}), r)
    assert math.isclose(one["normal"], one["sum"]) and math.isclose(four["normal"], 2 * one["normal"], rel_tol=1e-9)


def test_portfolio_var_needs_enough_data():
    assert L.portfolio_var(pd.Series({"AAA": 1.0}), pd.Series({"AAA": 1.0}), pd.Series({"AAA": 0.01}),
                           _rets(n=20, syms=("AAA",))) is None


# ---------------------------------------------------------------- bao cao danh muc
def test_portfolio_report_components_and_totals():
    m = _metrics(dict(symbol="AAA"), dict(seed=3, symbol="BBB", price=40000.0))
    pf = pd.DataFrame({"symbol": ["AAA", "BBB"], "shares": [200_000, 5_000_000]})
    r = L.portfolio_report(pf, m, participation=0.2, impact_y=0.5)
    a, b, t = (r[r["symbol"] == s].iloc[0] for s in ("AAA", "BBB", "TONG"))
    assert b["days_to_liquidate"] > a["days_to_liquidate"] and b["lvar"] > 0
    assert math.isclose(a["lvar"], a["var"] + a["liquidity_cost"] + a["impact_cost"])
    assert math.isclose(t["lvar"], a["lvar"] + b["lvar"])
    assert t["var_div"] <= t["var"] * (1 + 1e-9) and t["lvar_div"] <= t["lvar"] * (1 + 1e-9)
    assert t["var_hist"] > 0 and t["lvar_hist"] > t["var_hist"]


def test_portfolio_merges_duplicate_positions_before_computing_risk():
    m = _metrics(dict(symbol="AAA"), dict(symbol="BBB", seed=1))
    split = pd.DataFrame({"symbol": ["AAA", " aaa ", "BBB"], "shares": [100, 200, 400]})
    merged = pd.DataFrame({"symbol": ["AAA", "BBB"], "shares": [300, 400]})
    pd.testing.assert_frame_equal(L.portfolio_report(split, m), L.portfolio_report(merged, m))
    pd.testing.assert_frame_equal(L.participation_sensitivity(split, m), L.participation_sensitivity(merged, m))


def test_portfolio_report_has_no_total_when_any_symbol_is_missing():
    m = _metrics(dict(symbol="AAA"))
    pf = pd.DataFrame({"symbol": ["AAA", "ZZZ"], "shares": [100, 200]})
    r = L.portfolio_report(pf, m).set_index("symbol")
    assert list(r.index) == ["AAA", "ZZZ"]
    assert pd.notna(r.loc["AAA", "lvar"])
    assert r.loc["ZZZ", "note"] == "khong co du lieu"
    assert r.loc["ZZZ", "shares"] == 200
    assert L.portfolio_report(pf.iloc[1:], m)["symbol"].tolist() == ["ZZZ"]


def test_portfolio_report_zero_impact_and_spread_methods():
    m = _metrics(dict(symbol="AAA"))
    pf = pd.DataFrame({"symbol": ["AAA"], "shares": [300_000]})
    no_imp = L.portfolio_report(pf, m, impact_y=0.0).iloc[0]
    imp = L.portfolio_report(pf, m, impact_y=1.0).iloc[0]
    assert no_imp["impact_cost"] == 0 and imp["lvar"] > no_imp["lvar"]
    cs = L.portfolio_report(pf, m, spread_method="cs").iloc[0]
    tk = L.portfolio_report(pf, m, spread_method="tick").iloc[0]
    assert math.isclose(cs["lvar"], cs["lvar_cs"]) and math.isclose(tk["lvar"], tk["lvar_tick"])
    assert math.isclose(cs["lvar_tick"], tk["lvar_tick"]) and cs["tick_spread_pct"] > 0


def test_participation_sensitivity():
    m = _metrics(dict(symbol="AAA"))
    s = L.participation_sensitivity(pd.DataFrame({"symbol": ["AAA", "ZZZ"], "shares": [2_000_000, 1]}), m, (0.1, 0.2, 0.4))
    assert list(s["symbol"]) == ["AAA"]
    assert math.isclose(s["10%"].iloc[0], 2 * s["20%"].iloc[0]) and math.isclose(s["20%"].iloc[0], 2 * s["40%"].iloc[0])


def test_stress_table_monotonic_with_impact():
    last = L.latest(L.symbol_metrics(_daily(symbol="AAA"))).loc["AAA"]
    t = L.stress_table(last, multiples=(0.5, 1, 5, 20), participation=0.2, impact_y=0.5)
    assert t["days_to_liquidate"].is_monotonic_increasing
    assert math.isclose(t["days_to_liquidate"].iloc[1], 5.0)
    assert t["lvar_pct"].iloc[-1] > t["lvar_pct"].iloc[0]
    assert (t["lvar"] >= t["var"] + t["impact_cost"] - 1e-6).all()
    t0 = L.stress_table(last, multiples=(1,), impact_y=0.0)
    assert t0["impact_cost"].iloc[0] == 0


# ---------------------------------------------------------------- kiem chung
def test_kupiec():
    ok = L.kupiec(5, 100, 0.05)
    assert ok["lr"] < 1e-9 and ok["p_value"] > 0.99
    assert L.kupiec(20, 100, 0.05)["p_value"] < 0.001
    assert math.isnan(L.kupiec(0, 0, 0.05)["lr"])


def test_backtest_runs_on_normal_returns():
    rng = np.random.default_rng(1)
    res = L.backtest_var(pd.Series(rng.normal(0, 0.015, 1500)), window=60, confidence=0.95)
    assert res["n"] > 1000 and 0.02 < res["rate"] < 0.09


def test_backtest_all_and_cross_check():
    m = _metrics(*[dict(n=200, seed=i, symbol=f"S{i}", price=10_000 * (i + 1)) for i in range(6)])
    bt = L.backtest_all(m, window=60)
    assert len(bt) == 6 and (bt["n"] > 100).all()
    cc = L.cross_check(L.latest(m))
    assert cc["n_symbols"] == 6 and "spearman_cs_vs_ar" in cc and "median_ar_over_tick" in cc


def test_tick_spread():
    assert L.tick_size(9_000) == 10 and L.tick_size(20_450) == 50 and L.tick_size(60_000) == 100
    assert math.isclose(L.tick_spread_pct(20_000), 0.25)


def test_ar_is_nan_not_zero_when_undefined():
    # Xu huong tang deu: dong cua tren giua bien do hom nay nhung duoi giua bien do hom sau -> s^2 am
    d = _daily(n=60)
    mid = 100.0 + 3.0 * np.arange(60)
    d["high_price"], d["low_price"], d["close_price"] = mid + 2, mid - 2, mid + 1.5
    d["open_price"] = mid
    assert L.abdi_ranaldo_sq(d["close_price"], d["high_price"], d["low_price"]).dropna().mean() < 0
    m = L.symbol_metrics(d)
    assert m["ar_spread_avg"].isna().all()                  # khong xac dinh -> NaN, khong phai 0
    assert not (m["ar_spread_avg"] == 0).any()
    cc = L.cross_check(L.latest(pd.concat([m, L.symbol_metrics(_daily(n=60, seed=5, symbol="BBB"))])))
    assert cc["n_ar_valid"] == 1                            # chi ma BBB co AR hop le (hoac 0 neu BBB cung am)


def test_adjustment_diagnostics(tmp_path):
    d = _with_ref(60, 0.9)
    d.drop(columns="ref_price").to_csv(tmp_path / "daily_ohlc.csv", index=False)
    d[["symbol", "trading_date", "ref_price"]].to_csv(tmp_path / "daily_summary.csv", index=False)
    out = L.load_daily(tmp_path / "daily_ohlc.csv")
    assert out.attrs["ref_coverage"] > 0.99
    det = out.attrs["adjust_detail"]
    assert len(det) == 1 and abs(det[0]["factor"] - 0.9) < 0.01 and det[0]["symbol"] == "AAA"


def test_low_coverage_when_dates_do_not_match(tmp_path):
    d = _with_ref(60, 0.9)
    d.drop(columns="ref_price").to_csv(tmp_path / "daily_ohlc.csv", index=False)
    s = d[["symbol", "trading_date", "ref_price"]].copy()
    s["trading_date"] = s["trading_date"] + pd.Timedelta(days=400)        # lech ngay hoan toan
    s.to_csv(tmp_path / "daily_summary.csv", index=False)
    out = L.load_daily(tmp_path / "daily_ohlc.csv")
    assert out.attrs["ref_coverage"] == 0.0 and out.attrs["adjust_events"] == 0   # dieu chinh "co" nhung khong co tac dung


def _write_pair(tmp_path, ohlc_fmt=None, summary_fmt=None, drop_at=60):
    d = _with_ref(drop_at, 0.9)
    o = d.drop(columns="ref_price").copy(); s = d[["symbol", "trading_date", "ref_price"]].copy()
    if ohlc_fmt: o["trading_date"] = o["trading_date"].dt.strftime(ohlc_fmt)
    if summary_fmt: s["trading_date"] = s["trading_date"].dt.strftime(summary_fmt)
    o.to_csv(tmp_path / "daily_ohlc.csv", index=False); s.to_csv(tmp_path / "daily_summary.csv", index=False)
    return tmp_path / "daily_ohlc.csv"


def test_pipeline_runs_end_to_end_on_adjusted_data(tmp_path):
    """Hoi quy: truoc day concat bi sap vi attrs chua DataFrame khi co su kien quyen."""
    daily = L.load_daily(_write_pair(tmp_path))
    assert daily.attrs["adjust_events"] == 1 and isinstance(daily.attrs["adjust_detail"], list)
    m = L.all_metrics(daily)
    last = L.latest(m)
    pf = pd.DataFrame({"symbol": ["AAA"], "shares": [200_000]})
    rep = L.portfolio_report(pf, m)
    assert "TONG" in set(rep["symbol"]) and len(L.backtest_all(m, 30)) == 1 and len(last) == 1
    assert L.cross_check(last)["n_symbols"] == 1


def test_date_formats_differ_between_files(tmp_path):
    for sfmt in ("%d/%m/%Y", "%Y/%m/%d", "%Y-%m-%d", "%d-%m-%Y"):
        sub = tmp_path / sfmt.replace("/", "_").replace("%", "")
        sub.mkdir()
        daily = L.load_daily(_write_pair(sub, summary_fmt=sfmt))
        assert daily.attrs["ref_coverage"] > 0.9 and daily.attrs["adjust_events"] == 1, sfmt


def test_ohlc_in_day_first_format(tmp_path):
    daily = L.load_daily(_write_pair(tmp_path, ohlc_fmt="%d/%m/%Y", summary_fmt="%d/%m/%Y"))
    assert daily["trading_date"].is_monotonic_increasing and daily.attrs["adjust_events"] == 1


def test_low_coverage_reports_debug_samples(tmp_path):
    p = _write_pair(tmp_path, summary_fmt="%d/%m/%Y")
    s = pd.read_csv(tmp_path / "daily_summary.csv"); s["trading_date"] = "khong phai ngay"
    s.to_csv(tmp_path / "daily_summary.csv", index=False)
    daily = L.load_daily(p)
    assert daily.attrs["ref_coverage"] == 0.0 and daily.attrs["ref_debug"]["summary_unparsed"] > 0
    assert daily.attrs["ref_debug"]["summary_dates_raw"] == ["khong phai ngay"] * 3


def test_zero_ref_price_is_missing_not_an_event(tmp_path):
    p = _write_pair(tmp_path)
    s = pd.read_csv(tmp_path / "daily_summary.csv"); s["ref_price"] = 0.0     # API khong dien gia tham chieu
    s.to_csv(tmp_path / "daily_summary.csv", index=False)
    daily = L.load_daily(p)
    assert daily.attrs["adjusted"] is False and daily.attrs["adjust_events"] == 0     # khong tao su kien gia he so 0
    assert daily.attrs["ref_source"] is None and daily.attrs["ref_candidates"][0]["valid_rows"] == 0
    dbg = daily.attrs["ref_debug"]
    assert dbg["key_overlap"] > 0 and dbg["symbols_in_common"] == 1 and dbg["non_null_non_zero"]["ref_price"] == 0


def test_debug_shows_symbol_mismatch(tmp_path):
    p = _write_pair(tmp_path)
    s = pd.read_csv(tmp_path / "daily_summary.csv"); s["symbol"] = s["symbol"] + ".HO"
    s.to_csv(tmp_path / "daily_summary.csv", index=False)
    daily = L.load_daily(p)
    dbg = daily.attrs["ref_debug"]
    assert dbg["symbols_in_common"] == 0 and dbg["key_overlap"] == 0 and dbg["example_symbols_summary"] == ["AAA.HO"]
    assert daily.attrs["adjusted"] is False


def test_unreadable_summary_dates_reported(tmp_path):
    p = _write_pair(tmp_path)
    s = pd.read_csv(tmp_path / "daily_summary.csv"); s["trading_date"] = "khong phai ngay"
    s.to_csv(tmp_path / "daily_summary.csv", index=False)
    daily = L.load_daily(p)
    assert daily.attrs["adjusted"] is False and daily.attrs["ref_debug"]["summary_unparsed"] > 0
    assert daily.attrs["ref_debug"]["summary_dates_raw"] == ["khong phai ngay"] * 3


# ---------------------------------------------------------------- nguon gia tham chieu thay the
def _pair_with_columns(tmp_path, build):
    """Tao cap tep trong do summary KHONG co ref_price hop le; build(d) tra ve DataFrame summary."""
    d = _with_ref(60, 0.9)
    d.drop(columns="ref_price").to_csv(tmp_path / "daily_ohlc.csv", index=False)
    build(d).to_csv(tmp_path / "daily_summary.csv", index=False)
    return tmp_path / "daily_ohlc.csv"


def test_price_change_source_when_ref_price_empty(tmp_path):
    def build(d):
        s = d[["symbol", "trading_date"]].copy()
        s["ref_price"] = 0.0
        s["price_change"] = d["close_price"] - d["ref_price"]                   # = dong cua - tham chieu
        return s
    daily = L.load_daily(_pair_with_columns(tmp_path, build))
    assert daily.attrs["adjusted"] is True and daily.attrs["ref_source"] == "close - price_change"
    assert daily.attrs["adjust_events"] == 1
    assert [c["usable"] for c in daily.attrs["ref_candidates"]][:2] == [False, True]


def test_ceiling_floor_source_with_tick_rounding(tmp_path):
    def build(d):
        s = d[["symbol", "trading_date"]].copy()
        s["ref_price"] = np.nan
        s["ceiling"] = np.floor(d["ref_price"] * 1.07 / 50) * 50                # lam tron ve buoc gia 50d nhu san that
        s["floor"] = np.ceil(d["ref_price"] * 0.93 / 50) * 50
        return s
    daily = L.load_daily(_pair_with_columns(tmp_path, build))
    assert daily.attrs["adjusted"] is True and daily.attrs["ref_source"].startswith("ceiling/floor")
    assert daily.attrs["adjust_events"] == 1                                    # chi su kien 10%, khong co bao dong gia do lam tron


def test_no_usable_source_leaves_prices_untouched(tmp_path):
    def build(d):
        s = d[["symbol", "trading_date"]].copy(); s["ref_price"] = 0.0
        return s
    p = _pair_with_columns(tmp_path, build)
    daily = L.load_daily(p)
    raw = pd.read_csv(p)
    assert daily.attrs["adjusted"] is False and np.allclose(daily["close_price"].values, raw["close_price"].values)


def test_inconsistent_source_is_rejected(tmp_path):
    def build(d):
        s = d[["symbol", "trading_date"]].copy()
        s["ref_price"] = d["close_price"] * 1.2                                  # co gia tri nhung khong khop dong cua hom truoc
        return s
    daily = L.load_daily(_pair_with_columns(tmp_path, build))
    c = daily.attrs["ref_candidates"][0]
    assert c["valid_rows"] > 0 and c["usable"] is False and daily.attrs["adjusted"] is False


# ---------------------------------------------------------------- luoi an toan: ngay nhay gia qua bien do
def test_jump_days_are_excluded_from_volatility_and_spread():
    d = _daily(n=80)
    d.loc[40:, ["open_price", "high_price", "low_price", "close_price"]] *= 0.8          # nhay -20% khong the do giao dich
    with_mask = L.symbol_metrics(d, window=20)
    no_mask = L.symbol_metrics(d, window=20, jump_limit=None)
    assert with_mask["jump_flag"].sum() == 1 and no_mask["jump_flag"].sum() == 0
    assert pd.isna(with_mask.loc[with_mask["jump_flag"], "ret"]).all()
    assert with_mask["ret_raw"][with_mask["jump_flag"]].iloc[0] < -0.15                  # gia tri tho van duoc giu de bao cao
    assert no_mask["vol"].iloc[41] > with_mask["vol"].iloc[41]                           # khong loai thi bien dong bi thoi phong
    assert with_mask["cs_spread"].isna().sum() >= 2                                      # ngay nhay va ngay ke sau


def test_price_change_zero_on_moved_days_is_treated_as_missing(tmp_path):
    rng = np.random.default_rng(0)
    def build(d):
        s = d[["symbol", "trading_date"]].copy(); s["ref_price"] = 0.0
        pc = d["close_price"] - d["ref_price"]
        pc[rng.random(len(pc)) < 0.08] = 0.0                                # 8% ngay API tra 0 du gia da doi
        s["price_change"] = pc
        return s
    daily = L.load_daily(_pair_with_columns(tmp_path, build))
    assert daily.attrs["ref_source"] == "close - price_change" and daily.attrs["adjust_events"] == 1


def test_diagnostics_when_price_change_is_inconsistent(tmp_path):
    def build(d):
        s = d[["symbol", "trading_date"]].copy(); s["ref_price"] = 0.0
        s["price_change"] = (d["close_price"] - d["ref_price"]) / 1000       # sai don vi
        return s
    daily = L.load_daily(_pair_with_columns(tmp_path, build))
    assert daily.attrs["adjusted"] is False
    dg = daily.attrs["ref_debug"]["price_change_diag"]
    assert dg["mismatch_rows"] > 50 and dg["examples"] and dg["worst_months"] and dg["worst_symbols"][0][0] == "AAA"
    assert {"close", "price_change", "derived_ref", "prev_close", "dev_pct"} <= set(dg["examples"][0])


# ---------------------------------------------------------------- nen ngay da duoc SSI dieu chinh nguoc
def _ssi_adjusted_pair(tmp_path, factor=0.5, event_at=60, adjusted_ohlc=True):
    """Gia GOC nam tren buoc gia 50d, giam `factor` lan tai event_at (co phieu thuong). Nen ngay = gia goc x F
    voi F = factor truoc su kien va 1 sau su kien (dieu chinh nguoc). Tong hop giu gia goc."""
    d = _daily(n=120)
    base = (d["close_price"] / 50).round() * 50
    raw = base.copy(); raw.iloc[event_at:] = ((base.iloc[event_at:] * factor) / 50).round() * 50
    F = np.where(np.arange(len(d)) < event_at, factor, 1.0) if adjusted_ohlc else np.ones(len(d))
    o = d.copy()
    for c in ("open_price", "high_price", "low_price", "close_price"):
        o[c] = (raw * (1.0 + (0.0 if c == "close_price" else 0.005))) * F
    o["close_price"] = raw * F
    o["value"] = raw * o["volume"]                                   # gia tri giao dich theo gia goc
    o.to_csv(tmp_path / "daily_ohlc.csv", index=False)
    pd.DataFrame({"symbol": "AAA", "trading_date": d["trading_date"], "ref_price": 0.0, "ceiling": 0.0, "floor": 0.0,
                  "price_change": 0.0, "close_price": raw}).to_csv(tmp_path / "daily_summary.csv", index=False)
    return tmp_path / "daily_ohlc.csv"


def test_detects_ssi_backward_adjusted_ohlc(tmp_path):
    daily = L.load_daily(_ssi_adjusted_pair(tmp_path))
    at = daily.attrs
    assert at["adjusted"] is True and at["ref_source"].startswith("SSI") and at["adjust_events"] == 1
    ev = at["adjust_detail"][0]
    assert ev["symbol"] == "AAA" and abs(ev["factor"] - 0.5) < 0.01 and str(ev["trading_date"].date()) == "2026-03-26"
    assert at["ref_debug"]["basis"]["ohlc_adjusted_by_ssi"] is True
    # khong dieu chinh hai lan: gia nen giu nguyen, khong co cot adj_factor
    assert "adj_factor" not in daily.columns


def test_no_basis_conclusion_when_both_files_same_basis(tmp_path):
    daily = L.load_daily(_ssi_adjusted_pair(tmp_path, adjusted_ohlc=False))
    bc = daily.attrs["ref_debug"]["basis"]
    assert bc["ohlc_adjusted_by_ssi"] is False and bc["share_same"] > 0.98
    assert daily.attrs["adjusted"] is False                              # khong co nguon tham chieu nao dung duoc


def test_adjusted_ohlc_gives_continuous_returns(tmp_path):
    daily = L.load_daily(_ssi_adjusted_pair(tmp_path))
    m = L.symbol_metrics(daily[daily["symbol"] == "AAA"])
    assert m["ret_raw"].abs().max() < 0.12                               # khong con bat nhay -69% tai ngay co phieu thuong
    assert m["jump_flag"].sum() == 0


def test_default_jump_limit_does_not_remove_upcom_sized_moves():
    d = _daily(n=60)
    d.loc[30:, ["open_price", "high_price", "low_price", "close_price"]] *= 1.10          # +10%: hop le voi ma HNX/UPCoM
    assert L.symbol_metrics(d)["jump_flag"].sum() == 0


# ---------------------------------------------------------------- loi suat chinh thuc cua san (price_change_percent)
def _official_pair(tmp_path, scale=100.0, unadjusted_drop_at=None, drop=0.3, pct_noise=None, zero_on_moved=False):
    """Nen ngay (co the co 1 ngay chua dieu chinh: gia sut `drop`) + tong hop co price_change_percent chinh thuc.
    Loi suat chinh thuc = loi suat 'that' cua chuoi gia lien tuc (khong co cu sut do su kien)."""
    d = _daily(n=120)
    true_close = d["close_price"].copy()                                  # chuoi lien tuc
    shown = true_close.copy()
    if unadjusted_drop_at is not None:
        shown.iloc[unadjusted_drop_at:] = shown.iloc[unadjusted_drop_at:] * (1 - drop)      # nen bi sut vi chua dieu chinh
    o = d.copy()
    for c in ("open_price", "high_price", "low_price", "close_price"):
        o[c] = o[c] * (shown / true_close)
    o.to_csv(tmp_path / "daily_ohlc.csv", index=False)
    official = (true_close / true_close.shift(1) - 1).round(4 if scale == 1.0 else 2) if scale == 1.0 else \
               ((true_close / true_close.shift(1) - 1) * 100).round(2)
    if pct_noise is not None:
        official = pd.Series(np.random.default_rng(1).normal(0, pct_noise, len(d)))
    if zero_on_moved:
        official = official.copy(); official.iloc[10:20] = 0.0
    pd.DataFrame({"symbol": "AAA", "trading_date": d["trading_date"], "price_change_percent": official.fillna(0.0),
                  "ref_price": 0.0}).to_csv(tmp_path / "daily_summary.csv", index=False)
    return tmp_path / "daily_ohlc.csv"


def test_official_returns_used_when_consistent(tmp_path):
    daily = L.load_daily(_official_pair(tmp_path))
    off = daily.attrs["ref_debug"]["official"]
    assert off["used"] is True and off["agreement"] > 0.99 and off["scale"] == 0.01 and off["mismatch"] == 0
    m = L.symbol_metrics(daily)
    assert (m["ret_mismatch"] == False).all()                                  # noqa: E712
    both = m["ret"].notna() & m["ret_official"].notna()
    assert both.sum() > 100 and np.allclose(m.loc[both, "ret"], m.loc[both, "ret_official"], atol=1e-3)


def test_unadjusted_event_day_is_excluded_not_replaced(tmp_path):
    daily = L.load_daily(_official_pair(tmp_path, unadjusted_drop_at=60, drop=0.3))
    off = daily.attrs["ref_debug"]["official"]
    assert off["used"] is True and off["mismatch"] == 1
    assert off["examples"][0]["ret_nen"] < -0.3 and abs(off["examples"][0]["ret_chinh_thuc"]) < 0.1
    assert len(off["examples"]) == off["mismatch"] == 1                          # ve dung so dong lech, khong lan dong khop/rong
    m = L.symbol_metrics(daily)
    day = m[m["ret_mismatch"]].iloc[0]
    assert pd.isna(day["ret"]) and day["ret_raw"] < -0.3                         # ngay lech bi LOAI, ban tho van duoc giu de bao cao
    assert abs(day["ret_official"]) < 0.1                                        # loi suat chinh thuc van duoc luu de doi chieu
    assert m["vol"].iloc[-1] < 0.05                                              # khong bi cu sut -30% thoi phong
    assert m["cs_spread"].isna().sum() >= 2                                      # ngay lech va ngay ke sau bi loai khoi spread


def test_official_returns_rejected_when_inconsistent(tmp_path):
    daily = L.load_daily(_official_pair(tmp_path, pct_noise=2.0))
    off = daily.attrs["ref_debug"]["official"]
    assert off["used"] is False and off["agreement"] < 0.9
    assert "ret_official" not in daily.columns
    assert L.symbol_metrics(daily)["ret_mismatch"].sum() == 0


def test_official_percent_scale_autodetected_for_ratio_units(tmp_path):
    daily = L.load_daily(_official_pair(tmp_path, scale=1.0))
    off = daily.attrs["ref_debug"]["official"]
    assert off["scale"] == 1.0 and off["used"] is True and off["mismatch"] == 0


def test_zero_official_on_moved_days_treated_as_missing(tmp_path):
    daily = L.load_daily(_official_pair(tmp_path, zero_on_moved=True))
    off = daily.attrs["ref_debug"]["official"]
    assert off["used"] is True and off["mismatch"] == 0                          # 10 dong 0 gia khong tinh la lech
    m = L.symbol_metrics(daily)
    assert m["ret"].iloc[10:20].notna().all()                                    # van co loi suat (tinh tu gia nen)
