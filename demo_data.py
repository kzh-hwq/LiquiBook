"""Sinh du lieu nen ngay GIA (ngau nhien) theo cau truc cua SSI, de chay thu giao dien khi chua co du lieu that.
KHONG co y nghia tai chinh. Ghi vao data_sample/ (khong lan voi data_ssi/)."""
from pathlib import Path

import numpy as np
import pandas as pd

SYMBOLS = {"AAA": 12_000, "BBB": 25_000, "CCC": 48_000, "DDD": 70_000, "EEE": 150_000, "FFF": 18_000}


def generate(folder: str = "data_sample", sessions: int = 300, seed: int = 11) -> Path:
    rng = np.random.default_rng(seed)
    frames = []
    for i, (sym, price) in enumerate(SYMBOLS.items()):
        close = price * np.exp(np.cumsum(rng.normal(0, 0.016, sessions)))
        vol = rng.integers(200_000, 3_000_000, sessions).astype(float) * (1 + i)
        frames.append(pd.DataFrame({
            "symbol": sym, "trading_date": pd.bdate_range(end="2026-11-19", periods=sessions),
            "open_price": close, "high_price": close * (1 + rng.uniform(0.003, 0.02, sessions)),
            "low_price": close * (1 - rng.uniform(0.003, 0.02, sessions)), "close_price": close,
            "volume": vol, "value": close * vol}))
    out = Path(folder); out.mkdir(exist_ok=True)
    path = out / "daily_ohlc.csv"
    pd.concat(frames, ignore_index=True).to_csv(path, index=False)
    return path


if __name__ == "__main__":
    print("Da tao", generate())
