"""LiquiBook - giao diện Streamlit: rủi ro thanh khoản của danh mục cổ phiếu (dữ liệu ngày từ SSI).

Chạy:  python3 -m streamlit run app.py
Công cụ học thuật, không phải khuyến nghị đầu tư.
"""
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

import demo_data
import liquidity as L

st.set_page_config(page_title="LiquiBook · Rủi ro thanh khoản", layout="wide")

# ------------------------------------------------------------------ bảng màu (sửa tại đây)
PAL = dict(accent="#08786D", ink="#102D35", ink2="#38535D", mute="#526C75", canvas="#F3F7F8", card="#FFFFFF",
           line="#D8E6E8", soft="#EAF3F2", good="#23794F", warn="#A76516", gray="#AEC7CB", mid="#557692")
BRAND, GOOD, WARN = PAL["accent"], PAL["good"], PAL["warn"]
INK, GRAY, MID = PAL["ink"], PAL["gray"], PAL["mid"]

CSS = """
<style>
html, body, .stApp, [data-testid="stSidebar"] { font-synthesis: none; font-variant-numeric: tabular-nums; }
.stApp { background: __canvas__; }
[data-testid="stHeader"] { background: __canvas__; }
.block-container { padding-top: 3.3rem; max-width: 1520px; }
[data-testid="stSidebar"] { background: __card__; border-right: 1px solid __line__; }
.side-brand { display:flex; gap: 11px; align-items:center; padding-bottom: 14px; border-bottom: 1px solid __line__; }
.side-logo { display:grid; place-items:center; width:38px; height:38px; border-radius: 11px; background: #DDF4EE; color: __accent__;
  font-size: 13px; font-weight: 800; letter-spacing: -.04em; }
.side-brand strong { display:block; color:__ink__; font-size: 16px; line-height:1.2; }
.side-brand small { color:__mute__; font-size:12px; }
.side-label, .section-kicker { color: __accent__; font-size: 11px; font-weight: 700; letter-spacing: .12em; text-transform: uppercase; }
.side-label { padding-top: 4px; }
.side-label.divided { border-top:1px solid __line__; padding-top: 14px; }
.hero { position:relative; isolation:isolate; overflow:hidden; margin-bottom:10px; padding: clamp(22px, 3vw, 42px);
  border-radius: 24px; background: radial-gradient(ellipse at 90% 14%, #165B57 0%, transparent 56%),
    linear-gradient(120deg, #102C36, #0A413D); box-shadow:0 12px 26px #0F414524; color:#F5FCFA; }
.hero-graphic { position:absolute; z-index:-1; right:0; top:0; height:100%; width:min(48%, 36rem); opacity:.72; pointer-events:none; }
.hero-copy { max-width: 37rem; }
.hero .eyebrow { color:#A8EFE0; font-size: 11px; font-weight: 700; letter-spacing: .17em; text-transform:uppercase; }
.hero .wm { margin: 6px 0 2px; padding: 0; color:#F5FCFA; font-size:clamp(38px, 5vw, 64px); font-weight:750;
  letter-spacing:-.06em; line-height:1.07; }
.hero .sub { color:#D1E9E6; font-size: 14px; line-height:1.55; margin: 8px 0 0; }
.chips { display:flex; flex-wrap:wrap; gap: 7px; margin-top: 20px; }
.chip { display:inline-flex; align-items:center; gap:7px; border:1px solid #C8EBE74D; background:#D9FFFA14; color:#F4FFFC;
  border-radius:999px; padding: 5px 11px; font-size:11px; font-weight:700; letter-spacing:.025em; }
.chip i { width:7px; height:7px; border-radius:50%; background:#74EDBD; }
.chip.sample i, .chip.offline i { background:#FFD48E; }
.hero .state { color:#CAE5E0; font-size:12px; margin-top:9px; }
[data-testid="stTabs"] [role="tablist"] { gap: 4px; background: #E5EFF0; padding: 4px;
  border-radius: 13px; scrollbar-width: thin; }
[data-testid="stTabs"] button[role="tab"] { border-radius: 9px; padding-inline: clamp(11px, 1.5vw, 22px); min-height: 42px; font-weight: 650; }
[data-testid="stTabs"] button[aria-selected="true"] { background: __card__; color: __accent__; box-shadow: 0 1px 4px #16494B1C; }
[data-testid="stTabs"] [data-baseweb="tab-highlight"] { display:none; }
[data-testid="stTabs"] [role="tabpanel"] { padding-top: 10px; }
.stMarkdown h2, .stMarkdown h3 { color: __ink__; letter-spacing: -.025em; }
.stMarkdown h3 { font-size: 1.08rem; font-weight: 700; }
.section-head h2 { margin: 2px 0; padding:0; font-size: clamp(24px, 3vw, 33px); }
.section-head p { color:__mute__; font-size:14px; margin: 5px 0 8px; }
[data-testid="stVerticalBlockBorderWrapper"], [data-testid="stVerticalBlock"][class*="st-key-panel-"] { background: __card__; }
.cap { color: __mute__; font-size: 12px; margin: 2px 0 10px 0; }
.src { color: __mute__; font-size: 12px; margin: -4px 0 4px 0; }
.kpi-grid { display:grid; grid-template-columns:repeat(auto-fit, minmax(min(100%, 195px), 1fr)); gap:12px; align-items:stretch; margin-bottom:12px; }
.kpi-grid.six { grid-template-columns:repeat(3, minmax(0, 1fr)); }
.kpi { position:relative; background:__card__; border:1px solid __line__; border-radius:17px; padding:15px 17px; min-height:114px;
  overflow:hidden; box-shadow:0 3px 12px #15384308; }
.kpi .lab { position:relative; z-index:1; display:flex; justify-content:space-between; gap:6px; font-size:11px; font-weight:700; letter-spacing:.06em;
  text-transform: uppercase; color: __ink2__; }
.kpi .val { font-size: clamp(21px, 2.4vw, 33px); font-weight:750; letter-spacing:-.04em; color:__ink__; margin-top:9px; line-height:1.13;
  overflow-wrap:anywhere; }
.kpi .unit { font-size: 13px; font-weight: 500; color: __mute__; margin-left: 4px; }
.kpi .sub { font-size: 12px; color: __mute__; margin-top: 4px; }
.kpi.accent { border-color:#A9D9CF; background:linear-gradient(140deg,#F1FCF8,#FFFFFF 80%); }
.kpi.accent .val { color: __accent__; }
.kpi.hl { border-color:#176859; background:linear-gradient(140deg,#103F40,#126052); }
.kpi.hl :is(.val,.lab) { color:#F5FFFC; }
.kpi.hl :is(.unit,.sub,.info) { color:#B9E9DD; }
.kpi.hl .info { border-color:#A7DFD0; }
.kpi.hl .tag { background:#DBF7EF; color:#154E47; }
.kpi .bar { height: 6px; background: __soft__; border-radius: 3px; margin-top: 10px; position: relative; overflow: hidden; }
.kpi .bar span { display: block; height: 100%; }
.kpi .bar i { position: absolute; top: 0; bottom: 0; width: 2px; background: __ink__; opacity: .55; }
.kpi.sample::after { content:"MẪU"; position:absolute; right:12px; bottom:-3px; font-size:26px; font-weight:800;
  color:#13695C16; pointer-events:none; }
.kpi.hl.sample::after { color:#E1FDF326; }
.info { display: inline-block; width: 14px; height: 14px; border: 1px solid __mute__; border-radius: 50%; font-size: 10px; text-align: center;
  line-height: 12px; color: __mute__; cursor: help; font-weight: 600; flex: none; }
.tag { display: inline-block; padding: 1px 8px; border-radius: 999px; font-size: 11px; font-weight: 600; background: __soft__; color: __ink2__; margin-top: 6px; }
.banner { border-radius: 12px; padding: 11px 15px; font-size: 13px; border: 1px solid; }
.banner.warn { background: #FBF4E6; border-color: #E2C98F; color: #6F4C10; }
.banner.info { background: #F2F6F7; border-color: #C5D4D8; color: __ink2__; }
.empty { background: __card__; border: 1px solid __line__; border-radius: 8px; padding: 28px; text-align: center; max-width: 640px; margin: 24px auto 8px auto; }
.empty h4 { margin: 0 0 6px 0; font-size: 17px; color: __ink__; }
.empty p { color: __ink2__; font-size: 13px; }
.code { background: __ink__; color: #FFFFFF; border-radius: 6px; padding: 10px 12px; font-family: ui-monospace, Menlo, Consolas, monospace; font-size: 12.5px; text-align: left; }
.fcard { background: __card__; border: 1px solid __line__; border-radius: 15px; padding: 15px 17px; }
.fcard .t { font-weight: 600; font-size: 14px; color: __ink__; }
.fcard .n { display: inline-block; min-width: 26px; text-align: center; background: __soft__; color: __ink2__; border-radius: 4px; font-size: 11px;
  font-weight: 600; padding: 1px 6px; margin-right: 8px; }
.fcard .d { color: __ink2__; font-size: 13px; margin: 6px 0; line-height: 1.5; }
.fx { background: __soft__; border: 1px solid __line__; border-radius: 4px; padding: 8px 10px; font-family: ui-monospace, Menlo, Consolas, monospace;
  font-size: 12.5px; color: __ink__; white-space: pre-wrap; }
.limit { border-left: 3px solid __warn__; background: #FFFFFF; border-radius: 0 6px 6px 0; padding: 8px 12px; margin-bottom: 8px; font-size: 13px; color: __ink2__; }
.limit b { color: __ink__; }
.disclaimer { display: block; margin-top: 28px; padding-top: 10px; border-top: 1px solid __line__; color: __mute__; font-size: 12px; text-align: center; }
@media (max-width: 700px) {
  .block-container { padding-inline: 1rem; }
  .hero { border-radius: 17px; }
  .hero-graphic { opacity:.27; width:68%; }
  .kpi-grid { grid-template-columns:repeat(auto-fit, minmax(min(100%, 145px), 1fr)); gap:8px; }
  .kpi-grid.six { grid-template-columns:repeat(2, minmax(0, 1fr)); }
  .kpi { padding: 12px; min-height: 93px; }
}
@media (max-width: 475px) {
  .kpi-grid > .kpi:last-child:nth-child(odd) { grid-column:1 / -1; }
}
</style>
"""
for _k, _v in PAL.items():
    CSS = CSS.replace(f"__{_k}__", _v)
st.markdown(CSS, unsafe_allow_html=True)


# ------------------------------------------------------------------ định dạng số kiểu Việt Nam (dấu phẩy thập phân, dấu chấm nghìn)
def _vn(s: str) -> str:
    return s.replace(",", "\u0000").replace(".", ",").replace("\u0000", ".")


def fnum(x, nd: int = 2) -> str:
    return "—" if x is None or pd.isna(x) else _vn(f"{x:,.{nd}f}")


def fint(x) -> str:
    return fnum(x, 0)


def fpct(x, nd: int = 2) -> str:
    return "—" if x is None or pd.isna(x) else _vn(f"{x * 100:,.{nd}f}") + "%"


def fsigned(x, nd: int = 2) -> str:
    return "—" if x is None or pd.isna(x) else _vn(f"{x:+.{nd}f}").replace("-", "−")


def f_int(v):
    return fint(v)


def f_dec(nd):
    return lambda v: fnum(v, nd)


def f_pct(nd, scale=1):
    return lambda v: "—" if pd.isna(v) else _vn(f"{v * scale:,.{nd}f}") + "%"


# ------------------------------------------------------------------ thành phần giao diện
def kpi(label, value, unit="", help_="", cls="", sub="", bar=None, tag=""):
    info = f'<span class="info" title="{help_}">i</span>' if help_ else ""
    sub_html = f'<div class="sub">{sub}</div>' if sub else ""
    tag_html = f'<div><span class="tag">{tag}</span></div>' if tag else ""
    bar_html = ""
    if bar:
        width, color, mark = bar
        mark_html = f'<i style="left:{mark}%"></i>' if mark is not None else ""
        bar_html = f'<div class="bar"><span style="width:{width:.1f}%;background:{color}"></span>{mark_html}</div>'
    unit_html = f'<span class="unit">{unit}</span>' if unit else ""
    extra = " sample" if IS_SAMPLE else ""
    return (f'<div class="kpi {cls}{extra}"><div class="lab"><span>{label}</span>{info}</div>'
            f'<div class="val">{value}{unit_html}</div>{sub_html}{tag_html}{bar_html}</div>')


def kpi_grid(*cards: str) -> None:
    layout = " six" if len(cards) == 6 else ""
    st.markdown(f'<div class="kpi-grid{layout}">' + "".join(cards) + '</div>', unsafe_allow_html=True)


def section(kicker: str, title: str, description: str) -> None:
    st.markdown(f'<div class="section-head"><div class="section-kicker">{kicker}</div>'
                f'<h2>{title}</h2><p>{description}</p></div>', unsafe_allow_html=True)


def hero(source: str, state: str, tone: str, *details: str) -> None:
    graphic = (
        '<svg class="hero-graphic" viewBox="0 0 470 250" preserveAspectRatio="xMaxYMid slice" aria-hidden="true">'
        '<g fill="none" stroke="#C1F8E8" opacity=".24">'
        '<path d="M30 60h440M30 110h440M30 160h440M30 210h440M100 0v250M180 0v250M260 0v250M340 0v250M420 0v250"/>'
        '<circle cx="348" cy="121" r="98"/><circle cx="348" cy="121" r="73"/><circle cx="348" cy="121" r="47"/></g>'
        '<path d="M30 195C91 173 120 201 176 156S251 166 287 129 340 144 379 95 433 102 470 47" '
        'fill="none" stroke="#7BE0C5" stroke-width="3" stroke-linecap="round"/>'
        '<path d="M30 218C103 200 132 213 181 185S258 199 307 164 372 180 400 144 442 160 470 117" '
        'fill="none" stroke="#7BE0C5" stroke-width="2" stroke-dasharray="5 8" opacity=".6"/></svg>'
    )
    chips = "".join(f'<span class="chip">{item}</span>' for item in details)
    st.markdown(
        f'<div class="hero">{graphic}<div class="hero-copy"><div class="eyebrow">Phân tích danh mục cổ phiếu Việt Nam</div>'
        '<h1 class="wm">LiquiBook</h1><p class="sub">Ước tính thời gian thanh lý, chi phí thoát vị thế và rủi ro giá '
        'cho nhà đầu tư quản lý danh mục cổ phiếu.</p></div>'
        f'<div class="chips"><span class="chip {tone}"><i></i>{source}</span>{chips}</div><div class="state">{state}</div></div>',
        unsafe_allow_html=True,
    )


def tidy(chart):
    return (chart.configure(background="transparent", font="sans-serif")
             .configure_axis(labelColor=PAL["ink2"], titleColor=PAL["ink2"], gridColor=PAL["soft"], domainColor=PAL["line"],
                             tickColor=PAL["line"], titleFontWeight=600, labelPadding=6, titlePadding=10,
                             labelFontSize=11, titleFontSize=11)
             .configure_view(stroke=None)
             .configure_legend(labelColor=PAL["ink2"], labelFontSize=11, orient="bottom", title=None))


def show_chart(chart) -> None:
    st.altair_chart(tidy(chart), theme=None)


def source_note(text: str) -> None:
    st.markdown(f'<div class="src">{text}</div>', unsafe_allow_html=True)


def banner(kind: str, text: str) -> None:
    st.markdown(f'<div class="banner {kind}">{text}</div>', unsafe_allow_html=True)


BUCKET_VN = {"Rat cao (<=1 ngay)": "Rất cao (≤ 1 ngày)", "Cao (<=3 ngay)": "Cao (≤ 3 ngày)",
             "Trung binh (<=7 ngay)": "Trung bình (≤ 7 ngày)", "Thap (<=15 ngay)": "Thấp (≤ 15 ngày)",
             "Rat thap (>15 ngay)": "Rất thấp (> 15 ngày)", "Khong du du lieu": "Không đủ dữ liệu"}
BUCKET_TONE = {"Rất cao (≤ 1 ngày)": "background-color:#E6F1EA;color:#1F5A38", "Cao (≤ 3 ngày)": "background-color:#EEF4E6;color:#43601F",
               "Trung bình (≤ 7 ngày)": "background-color:#FBF4E6;color:#6F4C10", "Thấp (≤ 15 ngày)": "background-color:#FBEBDD;color:#7A3D10",
               "Rất thấp (> 15 ngày)": "background-color:#FBEDEA;color:#7A241B", "không có dữ liệu": "color:#7B8190;font-style:italic"}

REAL, SAMPLE = Path("data_ssi/daily_ohlc.csv"), Path("data_sample/daily_ohlc.csv")
SRC_REAL, SRC_SAMPLE = "Dữ liệu SSI (data_ssi/)", "Dữ liệu mẫu (ngẫu nhiên)"


@st.cache_data(show_spinner="Đang tính chỉ báo...")
def load(path: str, mtime: float, summary_mtime: float, window: int):
    daily = L.load_daily(path)
    return daily, L.all_metrics(daily, window)


def _use_sample():
    st.session_state["source"] = SRC_SAMPLE


# ------------------------------------------------------------------ thanh bên
if "source" not in st.session_state:
    st.session_state["source"] = SRC_REAL if REAL.exists() else SRC_SAMPLE
with st.sidebar:
    st.markdown('<div class="side-brand"><span class="side-logo" aria-hidden="true">LB</span>'
                '<div><strong>LiquiBook</strong><small>Bảng điều khiển rủi ro</small></div></div>', unsafe_allow_html=True)
    st.markdown('<div class="side-label">Nguồn dữ liệu</div>', unsafe_allow_html=True)
    st.radio("Nguồn dữ liệu", [SRC_REAL, SRC_SAMPLE], key="source", label_visibility="collapsed")
    IS_SAMPLE = st.session_state["source"] == SRC_SAMPLE
    st.markdown('<div class="side-label divided">Thiết lập kịch bản</div>', unsafe_allow_html=True)
    window = st.slider("Cửa sổ chỉ báo (phiên)", 10, 60, 20, 5)
    participation = st.slider("Tỷ lệ tham gia thanh lý (% ADV)", 5, 50, 20, 5) / 100
    confidence = st.selectbox("Độ tin cậy VaR", [0.90, 0.95, 0.975, 0.99], index=1,
                              format_func=lambda c: _vn(f"{c:.1%}").replace(",0%", "%"))
    with st.expander("Giả định chi phí"):
        method = st.radio("Cách tính chi phí spread", ["cs", "tick"], index=0,
                          format_func=lambda m: "Corwin-Schultz (thận trọng)" if m == "cs" else "Theo bước giá (lạc quan)")
        k = st.slider("Hệ số k (độ lệch chuẩn spread)", 0.0, 2.0, 0.0, 0.5, disabled=(method == "tick"))
        impact_y = st.slider("Hệ số tác động giá Y (căn bậc hai)", 0.0, 1.5, 0.5, 0.25,
                             help="Chi phí tác động = Y × σ × √(tỷ lệ tham gia) × giá trị vị thế. Y chưa hiệu chỉnh cho Việt Nam.")
    st.caption("Công cụ học thuật, không phải khuyến nghị đầu tư.")

# ------------------------------------------------------------------ nạp dữ liệu
if IS_SAMPLE and not SAMPLE.exists():
    demo_data.generate()
path = SAMPLE if IS_SAMPLE else REAL

if not path.exists():
    hero("CHƯA CÓ DỮ LIỆU SSI", "Tải lịch sử hoặc chuyển sang dữ liệu mẫu.", "offline")
    st.markdown('<div class="empty"><h4>Chưa có dữ liệu</h4>'
                '<p>Chạy lệnh dưới đây để tải dữ liệu từ SSI, hoặc chọn dữ liệu mẫu để xem thử giao diện.</p>'
                '<div class="code">python3 fetch_history.py --index VN30 --days 400</div></div>', unsafe_allow_html=True)
    _, mid, _ = st.columns([1, 1, 1])
    mid.button("Chuyển sang dữ liệu mẫu", on_click=_use_sample)
    st.stop()

try:
    summ = path.with_name("daily_summary.csv")
    daily, metrics = load(str(path), path.stat().st_mtime, summ.stat().st_mtime if summ.exists() else 0.0, window)
except Exception as e:  # noqa: BLE001
    hero("LỖI ĐỌC DỮ LIỆU", "Không thể hiển thị kết quả từ tệp đã chọn.", "offline")
    st.error(f"Không đọc được dữ liệu: {type(e).__name__}: {e}")
    st.stop()
last = L.latest(metrics)
symbols = sorted(last.index)

latest_date = daily["trading_date"].max()
age = (pd.Timestamp.now().normalize() - latest_date.normalize()).days
state = "Dữ liệu giả lập để khám phá giao diện." if IS_SAMPLE else "Bản lưu CSV theo ngày, không phải dữ liệu thời gian thực."
if not IS_SAMPLE and age > 3:
    state += f" Phiên mới nhất cách đây {age} ngày."
hero("DỮ LIỆU MẪU" if IS_SAMPLE else "DỮ LIỆU SSI", state, "sample" if IS_SAMPLE else "",
     f"{len(symbols)} MÃ", f"ĐẾN {latest_date:%d/%m/%Y}")

att = daily.attrs
off = (att.get("ref_debug") or {}).get("official")
if IS_SAMPLE:
    banner("warn", "Đang dùng dữ liệu mẫu sinh ngẫu nhiên: các con số không có ý nghĩa tài chính.")
if not IS_SAMPLE and not (off and off["used"]) and not att.get("adjusted"):
    banner("warn", "Không xác nhận được giá lịch sử đã liên tục: dữ liệu SSI không có giá tham chiếu dùng được và lợi suất chính thức "
                   "không khớp giá nến (chạy <b>python3 liquidity.py</b> để xem chi tiết). Các ngày giá nhảy vượt biên độ bị loại khỏi "
                   "độ biến động và spread; cổ tức nhỏ vẫn có thể còn trong dữ liệu.")
if att.get("value_fallback"):
    banner("info", "Cột giá trị giao dịch không khớp đơn vị đồng; đã dùng khối lượng × giá đóng cửa thay thế.")
if not IS_SAMPLE:
    with st.expander("Chất lượng và cập nhật dữ liệu"):
        if off and off["used"]:
            n_mis = int(metrics["ret_mismatch"].sum())
            st.caption(f"Giá nến khớp biến động chính thức ở {fnum(off['agreement'] * 100, 1)}% số dòng. "
                       f"{n_mis} ngày lệch đã bị loại khỏi tính độ biến động và spread.")
        elif att.get("adjusted"):
            st.caption(f"Đã điều chỉnh giá theo {att['adjust_events']} sự kiện quyền; khối lượng chưa điều chỉnh.")
        n_jump = int(metrics["jump_flag"].sum())
        if n_jump:
            st.caption(f"{n_jump} ngày giá nhảy vượt mọi biên độ đã bị loại khỏi tính độ biến động và spread.")
        st.code("python fetch_history.py --index VN30 --days 400", language="bash")

tab1, tab2, tab3, tab4, tab5 = st.tabs(["Thị trường", "Danh mục", "Độ nhạy quy mô", "Kiểm chứng", "Giải thích"])

# ================================================================== TAB 1: THỊ TRƯỜNG
with tab1:
    section("01 / Thị trường", "Bức tranh thanh khoản", "So sánh thanh khoản giữa các mã trên cùng một cửa sổ quan sát.")
    show = pd.DataFrame({"close": last["close_price"], "adv": last["adv_shares"], "advv": last["adv_value"], "vol": last["vol"],
                         "amihud": last["amihud_avg"], "cs": last["cs_spread_avg"] * 100, "ar": last["ar_spread_avg"] * 100,
                         "tick": last["close_price"].map(L.tick_spread_pct)})
    ranked = show["amihud"].dropna().nlargest(10)
    kpi_grid(
        kpi("Mã theo dõi", str(len(symbols)), sub=f"Cửa sổ chỉ báo: {window} phiên"),
        kpi("Spread CS trung vị", fpct(show["cs"].median() / 100),
            help_="Ước lượng Corwin-Schultz, không phải spread chào thực tế.", sub="Ước lượng từ giá cao và thấp"),
        kpi("Amihud cao nhất", ranked.index[0] if not ranked.empty else "—", cls="accent",
            help_="Amihud cao hơn cho thấy giá biến động nhiều hơn trên mỗi tỷ đồng giao dịch.",
            sub=f"{fnum(ranked.iloc[0])} bps trên mỗi tỷ đồng giao dịch" if not ranked.empty else "Chưa đủ dữ liệu"),
    )
    left, right = st.columns(2)
    with left, st.container(border=True, key="panel-amihud"):
        st.subheader("Nhóm kém thanh khoản nhất")
        d = ranked.reset_index()
        d.columns = ["symbol", "v"]
        d["top"] = d["v"].rank(ascending=False) <= 5
        d["lab"] = d["v"].map(lambda x: fnum(x, 2))
        base = alt.Chart(d).encode(y=alt.Y("symbol:N", sort="-x", title=None, axis=alt.Axis(labelOverlap=False, labelLimit=80)),
                                   x=alt.X("v:Q", title="bps biến động giá trên mỗi tỷ đồng giao dịch"))
        bars = base.mark_bar(cornerRadiusEnd=5).encode(color=alt.condition("datum.top", alt.value(BRAND), alt.value(GRAY)),
                                      tooltip=["symbol", alt.Tooltip("lab:N", title="Amihud")])
        labels = base.mark_text(align="left", dx=4, fontSize=11, color=INK).encode(text="lab:N")
        show_chart((bars + labels).properties(width="container", height=282))
        source_note(f"Xếp tối đa 10 mã theo Amihud trung bình {window} phiên; 5 mã cao nhất được tô đậm.")
    with right, st.container(border=True, key="panel-spread"):
        d2 = pd.DataFrame({"symbol": show.index, "tick": show["tick"].to_numpy(), "cs": show["cs"].to_numpy()})
        d2["ratio"] = d2["cs"] / d2["tick"]
        st.subheader("Spread so với bước giá")
        mx = float(d2[["cs", "tick"]].max().max()) * 1.1
        sx = alt.Scale(domain=[0, mx])
        pts = alt.Chart(d2).mark_circle(size=73, color=BRAND, opacity=0.82, stroke="#FFFFFF", strokeWidth=1).encode(
            x=alt.X("tick:Q", title="Cận dưới theo bước giá (%)", scale=sx), y=alt.Y("cs:Q", title="Spread Corwin-Schultz (%)", scale=sx),
            tooltip=["symbol", alt.Tooltip("cs:Q", title="Spread CS %", format=".2f"), alt.Tooltip("tick:Q", title="Cận dưới %", format=".2f")])
        names = alt.Chart(d2.nlargest(5, "ratio")).mark_text(align="left", dx=6, dy=-4, fontSize=11, color=INK).encode(
            x="tick:Q", y="cs:Q", text="symbol:N")
        diag = alt.Chart(pd.DataFrame({"x": [0, mx], "y": [0, mx]})).mark_line(strokeDash=[4, 4], color=MID).encode(x="x:Q", y="y:Q")
        show_chart((diag + pts + names).properties(width="container", height=282))
        source_note(f"Trung vị: {fnum(d2['ratio'].median(), 1)}× cận dưới. Nét đứt: spread bằng cận dưới bước giá.")

    st.subheader("Bảng chỉ báo cả rổ")
    fc1, fc2 = st.columns([3, 1])
    q = fc1.text_input("Lọc theo mã", placeholder="Lọc theo mã (ví dụ: VCB, HPG)", label_visibility="collapsed")
    tokens = [t.strip().upper() for t in q.replace(";", ",").split(",") if t.strip()]
    view = show[show.index.isin(tokens)] if tokens else show
    names_vn = {"close": "Giá đóng cửa (đ)", "adv": "ADV (cp)", "advv": "ADV (đồng)", "vol": "Độ biến động ngày",
                "amihud": "Amihud (bps/tỷ)", "cs": "Spread CS (%)", "ar": "Spread AR (%)", "tick": "Cận dưới bước giá (%)"}
    table = view.sort_values("amihud", ascending=False).rename(columns=names_vn)
    fc2.download_button("Xuất CSV", data=table.reset_index().rename(columns={"symbol": "Mã"}).to_csv(index=False).encode("utf-8-sig"),
                        file_name="liquibook_chi_bao.csv", mime="text/csv", icon=":material/download:")
    fmt = {"Giá đóng cửa (đ)": f_int, "ADV (cp)": f_int, "ADV (đồng)": f_int, "Độ biến động ngày": f_pct(2, 100),
           "Amihud (bps/tỷ)": f_dec(2), "Spread CS (%)": f_dec(2), "Spread AR (%)": f_dec(2), "Cận dưới bước giá (%)": f_dec(2)}
    st.dataframe(table.style.format(fmt, na_rep="n/a"))
    source_note("n/a ở cột Spread AR: ước lượng Abdi-Ranaldo không xác định khi trung bình bình phương trong cửa sổ không dương. "
                "Đây không phải spread bằng 0.")

# ================================================================== TAB 2: DANH MỤC
with tab2:
    section("02 / Danh mục", "Rủi ro danh mục", "Nhập vị thế để biết mã nào mất nhiều thời gian nhất để bán và chi phí ước tính.")
    default = pd.DataFrame({"symbol": symbols[:3], "shares": [int(last["adv_shares"].fillna(0).loc[s] * f) // 100 * 100
                                                              for s, f in zip(symbols[:3], (1.0, 3.0, 6.0))]})
    pf_in = st.data_editor(default, num_rows="dynamic", key="pf", hide_index=True, width="stretch",
                           column_config={"symbol": st.column_config.SelectboxColumn("Mã", options=symbols, required=True),
                                          "shares": st.column_config.NumberColumn("Số cổ phiếu", min_value=0, step=100)})
    pf = L.normalize_portfolio(pf_in)
    missing = pf.loc[~pf["symbol"].isin(symbols), "symbol"].tolist()
    st.caption("Nếu nhập một mã ở nhiều dòng, ứng dụng sẽ cộng số cổ phiếu trước khi tính.")
    if pf.empty:
        banner("info", "Nhập ít nhất một mã và số cổ phiếu.")
    elif missing:
        st.warning(f"Không tính tổng danh mục vì thiếu dữ liệu cho: {', '.join(missing)}. "
                   "Hãy tải dữ liệu cho các mã này hoặc sửa danh mục.")
    else:
        rep = L.portfolio_report(pf, metrics, participation, confidence, k, method, impact_y)
        body, tot = rep[rep["symbol"] != "TONG"], rep[rep["symbol"] == "TONG"].iloc[0]
        has_div = pd.notna(tot.get("var_div"))
        var_main = tot["var_div"] if has_div else tot["var"]
        costs = tot["liquidity_cost"] + tot["impact_cost"]
        kpi_grid(
            kpi("Ngày thanh lý tối đa", fnum(tot["days_to_liquidate"], 1), "ngày", "Thời gian của vị thế thanh lý chậm nhất.",
                cls="accent", sub=f"Tỷ lệ tham gia: {participation:.0%} ADV"),
            kpi("LVaR (tổng rủi ro)", fint((var_main + costs) / 1e6), "tr", "LVaR = VaR + chi phí spread + chi phí tác động giá.",
                cls="hl", sub=f"Độ tin cậy: {fpct(confidence, 1).replace(',0%', '%')}"),
            kpi("Giá trị danh mục", fnum(tot["value"] / 1e9), "tỷ", "Số cổ phiếu × giá đóng cửa gần nhất, cộng theo mã."),
            kpi("VaR (đa dạng hóa)" if has_div else "VaR (cộng gộp)", fint(var_main / 1e6), "tr",
                "Rủi ro giá ở độ tin cậy đang chọn và chân trời thanh lý."),
            kpi("Chi phí spread", fint(tot["liquidity_cost"] / 1e6), "tr", "Nửa spread × giá trị vị thế (theo cách tính spread đang chọn)."),
            kpi("Chi phí tác động giá", fint(tot["impact_cost"] / 1e6), "tr", "Y × σ × √(tỷ lệ tham gia) × giá trị vị thế. Y là giả định."),
        )
        if has_div:
            st.markdown(f'<div class="cap">• VaR: cộng gộp {fint(tot["var"] / 1e6)} tr, đa dạng hóa theo tương quan {fint(tot["var_div"] / 1e6)} tr, '
                        f'mô phỏng lịch sử {fint(tot["var_hist"] / 1e6)} tr. Tương quan tính trên {int(tot["var_obs"])} phiên gần nhất.</div>',
                        unsafe_allow_html=True)
        st.markdown(f'<div class="cap">• Khoảng LVaR (cộng gộp) giữa hai cách tính spread: {fint(tot["lvar_tick"] / 1e6)} tr (bước giá) đến '
                    f'{fint(tot["lvar_cs"] / 1e6)} tr (Corwin-Schultz). Đã gồm chi phí tác động giá với Y = {fnum(impact_y)}.</div>',
                    unsafe_allow_html=True)
        l1, r1 = st.columns(2)
        chart_height = max(235, min(700, 36 * len(body)))
        with l1, st.container(border=True, key="panel-horizon"):
            ok_days = body["days_to_liquidate"].notna()
            if ok_days.any():
                worst_row = body.loc[body.loc[ok_days, "days_to_liquidate"].idxmax()]
                st.subheader(f"{worst_row['symbol']} cần nhiều ngày nhất để thanh lý: {fnum(worst_row['days_to_liquidate'], 1)} ngày")
            else:
                st.subheader("Số ngày thanh lý theo mã")
            bb = body[ok_days].copy()
            bb["lab"] = bb["days_to_liquidate"].map(lambda x: fnum(x, 1))
            base = alt.Chart(bb).encode(y=alt.Y("symbol:N", sort="-x", title=None),
                                        x=alt.X("days_to_liquidate:Q", title="Số ngày thanh lý"))
            bars = base.mark_bar(color=BRAND, cornerRadiusEnd=5).encode(tooltip=["symbol", alt.Tooltip("lab:N", title="Ngày"), "bucket"])
            labels = base.mark_text(align="left", dx=4, fontSize=11, color=INK).encode(text="lab:N")
            show_chart((bars + labels).properties(width="container", height=chart_height))
            source_note(f"Tỷ lệ tham gia {int(participation * 100)}% ADV mỗi ngày.")
        with r1, st.container(border=True, key="panel-costs"):
            _tot = float(body["var"].sum() + body["liquidity_cost"].sum() + body["impact_cost"].sum())
            _liq = float(body["liquidity_cost"].sum() + body["impact_cost"].sum())
            st.subheader(f"Chi phí thanh khoản chiếm {fnum((_liq / _tot if _tot else 0) * 100, 0)}% LVaR (cộng gộp)")
            long = body.melt(id_vars="symbol", value_vars=["var", "liquidity_cost", "impact_cost"], var_name="phần", value_name="đồng")
            long["phần"] = long["phần"].map({"var": "VaR", "liquidity_cost": "Chi phí spread", "impact_cost": "Chi phí tác động giá"})
            long["tr"] = long["đồng"] / 1e6
            ch2 = (alt.Chart(long).mark_bar().encode(
                x=alt.X("symbol:N", title=None), y=alt.Y("tr:Q", title="triệu đồng"),
                color=alt.Color("phần:N", scale=alt.Scale(domain=["VaR", "Chi phí spread", "Chi phí tác động giá"], range=[BRAND, WARN, MID]),
                                legend=alt.Legend(title=None)),
                tooltip=["symbol", "phần", alt.Tooltip("tr:Q", title="triệu đồng", format=",.0f")]).properties(width="container", height=chart_height))
            show_chart(ch2)
            source_note("Ba thành phần của LVaR theo từng mã (cộng gộp, chưa tính đa dạng hóa).")

        st.subheader("Chi tiết rủi ro thanh khoản theo mã")
        d_ = body.copy()
        d_["bucket_vn"] = d_["bucket"].map(BUCKET_VN)
        d_["bucket_vn"] = d_["bucket_vn"].where(d_["bucket_vn"].notna(), "không có dữ liệu")
        out = pd.DataFrame({"Mã": d_["symbol"], "Số cp": d_["shares"], "Giá trị (tr)": d_["value"] / 1e6, "% ADV": d_["pct_of_adv"],
                            "Ngày thanh lý": d_["days_to_liquidate"], "Nhóm": d_["bucket_vn"], "Spread CS (%)": d_["cs_spread_pct"],
                            "Spread AR (%)": d_["ar_spread_pct"], "Spread bước giá (%)": d_["tick_spread_pct"], "VaR (tr)": d_["var"] / 1e6,
                            "Chi phí spread (tr)": d_["liquidity_cost"] / 1e6, "Chi phí tác động (tr)": d_["impact_cost"] / 1e6,
                            "LVaR (tr)": d_["lvar"] / 1e6})
        tong = {"Mã": "TỔNG", "Số cp": body["shares"].sum(), "Giá trị (tr)": tot["value"] / 1e6, "Ngày thanh lý": tot["days_to_liquidate"],
                "Nhóm": None, "VaR (tr)": tot["var"] / 1e6, "Chi phí spread (tr)": tot["liquidity_cost"] / 1e6,
                "Chi phí tác động (tr)": tot["impact_cost"] / 1e6, "LVaR (tr)": tot["lvar"] / 1e6}
        out = pd.concat([out, pd.DataFrame([tong])], ignore_index=True)
        fmt2 = {"Số cp": f_int, "Giá trị (tr)": f_int, "% ADV": f_pct(1, 100), "Ngày thanh lý": f_dec(1), "Spread CS (%)": f_dec(2),
                "Spread AR (%)": f_dec(2), "Spread bước giá (%)": f_dec(2), "VaR (tr)": f_int, "Chi phí spread (tr)": f_int,
                "Chi phí tác động (tr)": f_int, "LVaR (tr)": f_int}
        amber = lambda v: "color:#B7791F;font-weight:600" if pd.notna(v) and v > 1 else ""  # noqa: E731
        styled = (out.style.format(fmt2, na_rep="—")
                  .map(lambda v: BUCKET_TONE.get(v, ""), subset=["Nhóm"])
                  .map(amber, subset=["Ngày thanh lý"])
                  .apply(lambda r: ["font-weight:700;background-color:#EFEFEA"] * len(r) if r["Mã"] == "TỔNG" else [""] * len(r), axis=1))
        st.dataframe(styled, hide_index=True)
        source_note("Đơn vị: triệu đồng (tr). Dòng TỔNG: cộng gộp theo từng mã.")
        with st.expander("Độ nhạy của số ngày thanh lý theo tỷ lệ tham gia"):
            sens = L.participation_sensitivity(pf, metrics, (0.1, 0.2, 0.3, 0.4)).rename(columns={"symbol": "Mã"})
            st.dataframe(sens.style.format({c: f_dec(2) for c in sens.columns if c != "Mã"}), hide_index=True)
            source_note("Nếu nhóm thanh khoản của một mã đổi theo tỷ lệ tham gia, kết luận về mã đó phụ thuộc vào giả định này.")

# ================================================================== TAB 3: ĐỘ NHẠY QUY MÔ
with tab3:
    section("03 / Độ nhạy", "Thử các quy mô vị thế", "So sánh thời gian thanh lý và LVaR khi vị thế tăng so với ADV.")
    sym = st.selectbox("Mã cổ phiếu phân tích", symbols)
    row = last.loc[sym]
    one_adv_days = 1.0 / participation
    kpi_grid(
        kpi("Giá đóng cửa", fint(row["close_price"]), "đ"),
        kpi(f"ADV ({window} phiên)", fint(row["adv_shares"]), "cp", sub=f"{fnum(row['adv_value'] / 1e9, 1)} tỷ đồng mỗi phiên"),
        kpi("Nhóm thanh khoản · vị thế 1 ADV", BUCKET_VN[L.liquidity_bucket(one_adv_days)], cls="accent",
            sub=f"Giả định tỷ lệ tham gia {participation:.0%} ADV mỗi phiên"),
    )
    st_ = L.stress_table(row, multiples=(0.1, 0.25, 0.5, 1, 2, 5, 10, 20, 50), participation=participation,
                         confidence=confidence, k=k, spread_method=method, impact_y=impact_y)
    lc, rc = st.columns(2)
    with lc, st.container(border=True, key="panel-scale-time"):
        st.subheader("Số ngày thanh lý theo quy mô vị thế")
        ch = (alt.Chart(st_).mark_line(point=alt.OverlayMarkDef(size=55, filled=True), strokeWidth=3, color=BRAND).encode(
            x=alt.X("multiple_of_adv:Q", scale=alt.Scale(type="log"), title="Quy mô vị thế (bội số ADV, thang log)"),
            y=alt.Y("days_to_liquidate:Q", title="Số ngày thanh lý"),
            tooltip=[alt.Tooltip("multiple_of_adv:Q", title="× ADV"), alt.Tooltip("days_to_liquidate:Q", format=".1f")])
              .properties(width="container", height=280))
        show_chart(ch)
        source_note(f"Tăng tuyến tính theo quy mô vị thế (tỷ lệ tham gia {int(participation * 100)}% ADV mỗi ngày).")
    with rc, st.container(border=True, key="panel-scale-risk"):
        st.subheader("LVaR trên giá trị vị thế")
        ch = (alt.Chart(st_).mark_line(point=alt.OverlayMarkDef(size=55, filled=True), strokeWidth=3, color=WARN).encode(
            x=alt.X("multiple_of_adv:Q", scale=alt.Scale(type="log"), title="Quy mô vị thế (bội số ADV, thang log)"),
            y=alt.Y("lvar_pct:Q", title="LVaR / giá trị vị thế", axis=alt.Axis(format="%")),
            tooltip=[alt.Tooltip("multiple_of_adv:Q", title="× ADV"), alt.Tooltip("lvar_pct:Q", format=".2%")])
              .properties(width="container", height=280))
        show_chart(ch)
        source_note("Tăng khi vị thế lớn dần, chủ yếu do chân trời rủi ro dài ra (VaR nhân √số ngày thanh lý).")
    stv = pd.DataFrame({"× ADV": st_["multiple_of_adv"], "Số cp": st_["shares"], "Giá trị (tr)": st_["value"] / 1e6,
                        "Ngày thanh lý": st_["days_to_liquidate"], "VaR (tr)": st_["var"] / 1e6,
                        "Chi phí spread (tr)": st_["liquidity_cost"] / 1e6, "Chi phí tác động (tr)": st_["impact_cost"] / 1e6,
                        "LVaR (tr)": st_["lvar"] / 1e6, "LVaR/giá trị": st_["lvar_pct"]})
    fmt3 = {"× ADV": lambda v: _vn(f"{v:g}"), "Số cp": f_int,
            "Giá trị (tr)": f_int, "Ngày thanh lý": f_dec(1), "VaR (tr)": f_int, "Chi phí spread (tr)": f_int,
            "Chi phí tác động (tr)": f_int, "LVaR (tr)": f_int, "LVaR/giá trị": f_pct(2, 100)}
    hl = lambda r: ["background-color:#FBEDEA"] * len(r) if r["Ngày thanh lý"] > 15 else [""] * len(r)  # noqa: E731
    st.dataframe(stv.style.format(fmt3).apply(hl, axis=1), hide_index=True)
    source_note(f"Mã {sym}. Giả định tỷ lệ tham gia {int(participation * 100)}% ADV mỗi ngày; chi phí tác động theo quy luật căn bậc hai với "
                f"Y = {fnum(impact_y)}. Dòng tô nền: vị thế cần trên 15 ngày để thanh lý.")

# ================================================================== TAB 4: KIỂM CHỨNG
with tab4:
    section("04 / Kiểm chứng", "Đọc kết quả kiểm định", "Đối chiếu VaR một phiên và so sánh các thước đo thanh khoản.")
    st.subheader("Backtest VaR (kiểm định Kupiec)")
    bt = L.backtest_all(metrics, 60, confidence)
    expected = 1 - confidence
    rate = float(bt["rate"].mean())
    passed = int((bt["p_value"] > 0.05).sum())
    near = abs(rate - expected) <= 0.01
    pass_share = passed / len(bt) * 100 if len(bt) else None
    kpi_grid(
        kpi("Tỷ lệ vượt VaR trung bình", fpct(rate, 1), help_="Tỷ lệ ngày lỗ vượt VaR, trung bình các mã.",
            sub=f"Kỳ vọng {fpct(expected, 1)}", tag=("Sát kỳ vọng" if near else "Lệch kỳ vọng") if pd.notna(rate) else "Không đủ dữ liệu",
            bar=(min(rate / (2 * expected), 1) * 100, GOOD if near else WARN, 50) if pd.notna(rate) else None),
        kpi("Mã không bị bác bỏ (p > 0,05)", f"{passed}/{len(bt)}" if len(bt) else "—", "mã",
            help_="Số mã mà kiểm định Kupiec không bác bỏ tỷ lệ vượt kỳ vọng.",
            sub=f"{fnum(pass_share, 1)}% số mã" if pass_share is not None else "",
            bar=(pass_share, BRAND, None) if pass_share is not None else None),
        kpi("Số quan sát TB / mã", fint(bt["n"].mean()), "ngày", "Số ngày dùng để backtest, sau cửa sổ ước lượng 60 phiên."),
    )
    kt = pd.DataFrame({"Mã": bt["symbol"], "Số ngày": bt["n"], "Số lần vượt": bt["exceptions"], "Tỷ lệ vượt": bt["rate"], "LR": bt["lr"],
                       "p-value": bt["p_value"]})
    pv_tone = lambda v: ("background-color:#E6F1EA;color:#1F5A38;font-weight:600" if v > 0.05 else  # noqa: E731
                         "background-color:#FBEDEA;color:#7A241B;font-weight:600") if pd.notna(v) else ""
    st.dataframe(kt.style.format({"Số ngày": f_int, "Số lần vượt": f_int, "Tỷ lệ vượt": f_pct(2, 100), "LR": f_dec(2), "p-value": f_dec(3)},
                                 na_rep="—").map(pv_tone, subset=["p-value"]), hide_index=True)
    source_note("p-value xanh: không bác bỏ (p > 0,05). p-value đỏ: bác bỏ tỷ lệ vượt kỳ vọng. Nguồn: SSI API, tính toán của tác giả.")

    st.subheader("Kiểm tra chéo các thước đo thanh khoản")
    cc = L.cross_check(last)

    def strength(x):
        if pd.isna(x):
            return "Không đủ dữ liệu"
        return "Tương quan yếu" if abs(x) < 0.3 else ("Tương quan vừa" if abs(x) < 0.6 else "Tương quan cao")

    kpi_grid(
        kpi("Spearman: CS với Amihud", fsigned(cc["spearman_cs_vs_amihud"]), tag=strength(cc["spearman_cs_vs_amihud"])),
        kpi("Spearman: CS với giá trị khớp", fsigned(cc["spearman_cs_vs_adv_value"]), tag=strength(cc["spearman_cs_vs_adv_value"])),
        kpi("Spearman: CS với AR", fsigned(cc["spearman_cs_vs_ar"]), cls="accent", tag=strength(cc["spearman_cs_vs_ar"]),
            sub=f"{cc['n_ar_valid']} mã có AR hợp lệ"),
        kpi("CS so với cận dưới bước giá", fnum(cc["median_cs_over_tick"], 1), "×", "Trung vị tỷ số giữa spread CS và cận dưới theo bước giá."),
        kpi("AR so với cận dưới bước giá", fnum(cc["median_ar_over_tick"], 1), "×", "Trung vị tỷ số giữa spread AR và cận dưới theo bước giá."),
    )
    banner("info", "<b>Lưu ý phương pháp:</b> chưa có giá chào mua/bán thực để đối chiếu. Ước lượng spread từ dữ liệu ngày nhiễu khi bước giá lớn. "
                   "Hai ước lượng Corwin-Schultz và Abdi-Ranaldo dùng chung đầu vào (giá cao, thấp, đóng cửa), nên việc chúng tương quan với nhau "
                   "không phải bằng chứng độc lập; cả hai gần như không tương quan với cận dưới theo bước giá hay Amihud. Vì vậy đồ án "
                   "báo cáo một khoảng LVaR thay vì một con số.")

# ================================================================== TAB 5: GIẢI THÍCH
with tab5:
    section("05 / Giải thích", "Cách LiquiBook tính rủi ro", "Công thức, giả định và cách đọc các chỉ số trên bảng điều khiển.")
    ITEMS = [
        ("ADV", "Khối lượng giao dịch bình quân", "Trung bình khối lượng khớp trong cửa sổ chỉ báo (mặc định 20 phiên). Dùng để quy vị thế ra số ngày thanh lý.",
         "ADV = trung bình(khối lượng, w phiên)"),
        ("Amihud", "Chỉ số phi thanh khoản (Amihud, 2002)", "Mức biến động giá trên mỗi đơn vị giá trị giao dịch. Càng lớn càng kém thanh khoản.",
         "Amihud = trung bình( |r_t| tính bằng bps / giá trị khớp_t tính bằng tỷ đồng )"),
        ("CS", "Spread Corwin-Schultz (2012)", "Ước lượng spread từ giá cao và thấp của hai ngày liên tiếp. Giá trị âm đặt bằng 0, rồi lấy trung bình cửa sổ.",
         "β = [ln(H_t/L_t)]² + [ln(H_t+1/L_t+1)]²\nγ = [ln(max(H_t,H_t+1) / min(L_t,L_t+1))]²\nα = (√(2β) − √β)/(3 − 2√2) − √(γ/(3 − 2√2))\nS = 2(e^α − 1)/(1 + e^α)"),
        ("AR", "Spread Abdi-Ranaldo (2017)", "Ước lượng spread từ giá đóng cửa, cao, thấp. Không xác định (n/a) khi trung bình bình phương không dương.",
         "s²_t = 4 (c_t − η_t)(c_t − η_t+1)\nS = √max( trung bình(s²), 0 )     với c = ln(đóng cửa), η = [ln(H) + ln(L)]/2"),
        ("Bước giá", "Cận dưới theo bước giá", "Spread chào tối thiểu là một bước giá. HOSE: 10, 50 hoặc 100 đồng theo mức giá (cần đối chiếu quy chế hiện hành).",
         "spread_tối_thiểu (%) = bước giá / giá × 100"),
        ("DTL", "Số ngày thanh lý", "Số ngày cần để bán hết vị thế nếu mỗi ngày chỉ chiếm một tỷ lệ p của ADV.",
         "DTL = số cổ phiếu / (p × ADV)"),
        ("VaR", "Value at Risk", "Rủi ro giá ở độ tin cậy đang chọn, nhân căn bậc hai của số ngày thanh lý (tối thiểu 1). Với danh mục: cộng gộp, đa dạng hóa theo tương quan, "
         "và mô phỏng lịch sử có chuẩn hóa độ biến động (không giả định phân phối chuẩn).",
         "VaR = z × σ × √max(1, DTL) × V"),
        ("Spread", "Chi phí spread", "Mỗi lệnh bán trả khoảng nửa spread. Hệ số k cộng thêm k độ lệch chuẩn của spread để thận trọng hơn.",
         "Chi phí spread = 0,5 × V × (spread + k × σ_spread)"),
        ("Tác động", "Chi phí tác động giá", "Quy luật căn bậc hai. Hệ số Y là giả định, chưa hiệu chỉnh cho Việt Nam; hãy xem độ nhạy theo Y.",
         "Chi phí tác động = Y × σ × √p × V"),
        ("LVaR", "VaR điều chỉnh thanh khoản", "Rủi ro giá cộng chi phí thanh lý.", "LVaR = VaR + chi phí spread + chi phí tác động giá"),
        ("Kupiec", "Kiểm định Kupiec (1995)", "Kiểm tra tỷ lệ ngày lỗ vượt VaR có khớp tỷ lệ kỳ vọng. p-value lớn hơn 0,05 nghĩa là không bác bỏ.",
         "LR = −2 ln[(1−p)^(N−x) p^x] + 2 ln[(1−x/N)^(N−x) (x/N)^x]"),
    ]
    for i, (code, title, desc, formula) in enumerate(ITEMS, 1):
        st.markdown(f'<div class="fcard"><div class="t"><span class="n">{i:02d}</span>{title}</div><div class="d">{desc}</div>'
                    f'<div class="fx">{formula}</div></div>', unsafe_allow_html=True)
    st.subheader("Hạn chế còn lại")
    for head, text in [
        ("Chỉ có dữ liệu ngày:", "spread là ước lượng gián tiếp, không có giá chào thực để đối chiếu, nên báo cáo cả khoảng LVaR."),
        ("Hệ số tác động giá Y là giả định:", "chưa hiệu chỉnh cho thị trường Việt Nam."),
        ("Khối lượng chưa điều chỉnh khi chia tách hoặc cổ phiếu thưởng:", "ADV quanh ngày sự kiện có thể lệch."),
        ("Tương quan lấy từ lịch sử:", "có thể tăng mạnh khi thị trường căng thẳng; VaR đa dạng hóa có thể quá lạc quan lúc đó."),
        ("Ngưỡng phân nhóm thanh khoản và tỷ lệ tham gia là lựa chọn của tác giả:", "xem bảng độ nhạy trong tab Danh mục."),
        ("Mô hình giả định bán đều theo tỷ lệ tham gia cố định:", "không tối ưu hóa lịch bán."),
    ]:
        st.markdown(f'<div class="limit"><b>{head}</b> {text}</div>', unsafe_allow_html=True)
    banner("info", "<b>Sản phẩm phục vụ học tập.</b> Không phải khuyến nghị đầu tư và không gửi lệnh giao dịch.")

st.markdown('<div class="disclaimer">Sản phẩm phục vụ học tập, không phải khuyến nghị đầu tư. Nguồn dữ liệu: SSI API.</div>',
            unsafe_allow_html=True)
