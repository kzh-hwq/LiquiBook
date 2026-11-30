"""Doc cot ngay thang khong phu thuoc dinh dang: thu nhieu dinh dang, chon cai khop nhieu nhat."""
from __future__ import annotations

import pandas as pd

FORMATS = ("ISO8601", "%Y/%m/%d", "%d/%m/%Y", "%d-%m-%Y", "%Y%m%d", "%Y/%m/%d %H:%M:%S", "%d/%m/%Y %H:%M:%S")


def smart_dates(values: pd.Series, reference: pd.Series | None = None) -> pd.Series:
    """Chuyen chuoi ngay sang datetime. Neu co `reference` (cac ngay da biet), chon dinh dang cho nhieu ngay trung nhat
    voi reference; neu khong, chon dinh dang parse duoc nhieu gia tri nhat. Khong phan biet thang/ngay kieu My."""
    s = values.astype("string").str.strip()
    s = s.where(s.notna() & (s != "") & (s.str.lower() != "nan"))
    ref = None
    if reference is not None:
        ref = set(pd.to_datetime(reference, errors="coerce").dropna().dt.normalize())
    best, best_score = None, 0
    for f in FORMATS:
        try:
            d = pd.to_datetime(s, format=f, errors="coerce")
        except (ValueError, TypeError):
            continue
        score = int(d.notna().sum()) if ref is None else int(d.dt.normalize().isin(ref).sum())
        if score > best_score:
            best, best_score = d, score
    if best is None:
        return pd.to_datetime(s, errors="coerce")
    return best
