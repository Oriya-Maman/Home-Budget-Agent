"""Colors and CSS. Colors for controls are in .streamlit/config.toml."""

import streamlit as st

INCOME_COLOR = "#eda600"
EXPENSE_COLOR = "#b0672f"
# Pie slices, largest first. Neighbors alternate light and dark on purpose.
SLICE_COLORS = (
    "#e07b1a", "#f5c842", "#b0672f", "#f7ab55", "#d2a679", "#c2560c", "#f9dc85", "#a3764d",
)  # fmt: skip
REST_COLOR = "#e8dccb"
DARK_SLICES = ("#b0672f", "#c2560c", "#a3764d")  # these take white text
INK = "#3b2a1a"
MUTED = "#7a6652"
LINE = "#eee1cd"
TINT = "#fdf6e9"

_CSS = """
<style>
/* Right to left. The page frame stays left to right so that Streamlit's own
   open/close animation of the side panel keeps working. */
[data-testid="stMain"], [data-testid="stSidebarContent"],
[data-baseweb="popover"], [data-testid="stToast"] {
  direction: rtl; text-align: right;
}
[data-testid="stMainBlockContainer"] { max-width: 1180px; padding: 4.4rem 2.5rem 3rem; }
.st-key-screens { gap: .4rem; margin-bottom: .6rem; }
.st-key-screens a { padding: .3rem .9rem; }
.st-key-screens a p { font-size: 1.05rem; font-weight: 600; }
.num { direction: ltr; unicode-bidi: isolate; font-variant-numeric: tabular-nums; }
.neg { color: #c43333; }

/* Page title and sample-numbers note */
.page-title { font-size: 1.9rem; font-weight: 700; line-height: 1.2; }
.sample { color: %(muted)s; font-size: .9rem; margin-top: .2rem; }

/* The switch rounds its outer corners for left to right only. */
.st-key-view [data-testid="stButtonGroup"] { direction: ltr; }
.st-key-view button { min-height: 2.5rem; padding-inline: 1.1rem; }

/* Category tables */
.sheet { background: #fff; border: 1px solid %(line)s; border-radius: 14px;
  overflow-x: auto; margin-bottom: .6rem; }
.row { display: grid; grid-template-columns: minmax(9rem, 1.7fr) repeat(var(--cols), minmax(4.6rem, 1fr));
  align-items: center; column-gap: .75rem; padding: .62rem 1.4rem; background: #fff; }
.row > * { text-align: right; }
.head { color: %(muted)s; font-size: .88rem; border-bottom: 1px solid %(line)s; }
.head > :first-child { color: %(ink)s; font-size: 1.1rem; font-weight: 700; }
.item + .item { border-top: 1px solid %(line)s; }
.item > .row > :first-child { padding-inline-start: 1.1rem; }
.sheet summary { cursor: pointer; list-style: none; }
.sheet summary::-webkit-details-marker { display: none; }
.sheet summary:hover .row, .part { background: %(tint)s; }
.sheet summary:focus-visible, .sheet:focus-visible { outline: 2px solid #c2560c; outline-offset: -2px; }
.sheet summary .row > :first-child::before { content: ""; display: inline-block;
  width: .4rem; height: .4rem; margin-inline-end: .7rem; vertical-align: .12rem;
  border-left: 1.5px solid %(muted)s; border-bottom: 1.5px solid %(muted)s;
  transform: rotate(45deg); transition: transform .15s; }
.sheet details[open] summary .row > :first-child::before { transform: rotate(-45deg); }
.part { padding-block: .42rem; font-size: .95rem; }
.item > .part > :first-child { padding-inline-start: 1.9rem; }
.strong, .c-period, .total, .grand { font-weight: 700; }
.part .c-period, .head > :not(:first-child) { font-weight: 400; }
.soft { color: %(muted)s; }
.sheet:not(.year) :is(.c-average, .c-year_total) { color: %(muted)s; }
.total { border-top: 1px solid %(line)s; }
.grand { font-size: 1.08rem; padding-block: .95rem; }

/* Twelve months side by side. On a narrow screen the table scrolls sideways
   and the category names stay in place. */
.year .sheet-inner { min-width: 64rem; }
.year .row { grid-template-columns: 9.3rem repeat(12, minmax(2.9rem, 1fr)) 3.9rem 3.4rem;
  column-gap: .35rem; padding-inline: 0 .8rem; font-size: .9rem; }
.year .part { font-size: .86rem; }
.year .row > :first-child { position: sticky; right: 0; background: inherit;
  align-self: stretch; padding-inline-end: .3rem; }
.year .head > :not(:first-child) { font-size: .82rem; }
.year .head > :first-child, .year :is(.total, .grand) > :first-child { padding-inline-start: 1rem; }
.year .item .row > :first-child { padding-inline-start: 1rem; }
.year .item > .row > :first-child { padding-inline-start: 2.1rem; }
.year .item > .part > :first-child { padding-inline-start: 2.6rem; }
.year .row:not(.head) > .c-year_total { font-weight: 700; }

@media (max-width: 640px) {
  .sheet:not(.year) .row { grid-template-columns: minmax(5.8rem, 1.5fr) repeat(var(--cols), minmax(2.9rem, 1fr));
    column-gap: .5rem; padding-inline: .8rem; font-size: .92rem; }
  [data-testid="stMainBlockContainer"] { padding-inline: 1rem; }
  .sheet:not(.year) .item > .row > :first-child { padding-inline-start: 0; }
  .sheet:not(.year) .item > .part > :first-child { padding-inline-start: 1rem; }
  .year .row { grid-template-columns: 8.4rem repeat(12, minmax(2.9rem, 1fr)) 3.9rem 3.4rem; }
  .year .sheet-inner { min-width: 60rem; }
  /* Five columns do not fit a phone, so the monthly average is left out. */
  .cols-5 { --cols: 4 !important; }
  .cols-5 .c-average { display: none; }
}

/* Dashboard */
.savings { background: #fff; border: 1px solid %(line)s; border-radius: 14px; padding: 1.5rem 1.7rem; }
.savings .label { font-size: 1.1rem; font-weight: 600; }
.savings .main { display: flex; align-items: baseline; flex-wrap: wrap; column-gap: 1.4rem; }
.savings .big { font-size: clamp(2.7rem, 7vw, 3.9rem); font-weight: 700; line-height: 1.15; }
.savings .second { border-top: 1px solid %(line)s; margin-top: 1rem; padding-top: .9rem;
  display: flex; align-items: baseline; flex-wrap: wrap; column-gap: 1rem; }
.savings .second .value { font-size: 1.35rem; font-weight: 700; }
.tiles { display: grid; grid-template-columns: repeat(4, 1fr); background: #fff;
  border: 1px solid %(line)s; border-radius: 14px; }
.tile { padding: 1.1rem 1.4rem; }
.tile + .tile { border-inline-start: 1px solid %(line)s; }
.tile .value { font-size: 1.55rem; font-weight: 700; display: block; }
.tile .label { color: %(muted)s; font-size: .95rem; }
@media (max-width: 800px) {
  .tiles { grid-template-columns: 1fr 1fr; }
  .tile:nth-child(3) { border-inline-start: 0; }
  .tile:nth-child(n+3) { border-top: 1px solid %(line)s; }
}
.chart-head { display: flex; flex-wrap: wrap; justify-content: space-between; gap: .3rem 1.2rem; }
.chart-title { font-size: 1.1rem; font-weight: 700; }
.legend { display: flex; gap: 1.1rem; color: %(muted)s; }
.legend i { display: inline-block; width: .7rem; height: .7rem; border-radius: 3px; margin-inline-end: .4rem; }
/* Vega draws its own right-to-left layout, so the canvas itself stays LTR. */
[data-testid="stVegaLiteChart"] { direction: ltr; }
.slices { display: grid; gap: .15rem; }
.slices > div { display: grid; grid-template-columns: 1rem 1fr 4.5rem 3rem; align-items: center;
  column-gap: .7rem; padding: .38rem 0; }
.slices i { width: 1rem; height: 1rem; border-radius: 4px; }
.slices .num { text-align: right; }
[class*="st-key-chart-"] { background: #fff; border-radius: 14px; }

/* Agent panel */
[data-testid^="stChatMessageAvatar"] { display: none; }
[data-testid="stSidebar"] { border-right: 1px solid %(line)s; }
.panel-title { font-size: 1.35rem; font-weight: 700; }
.panel-label { font-weight: 700; }
[data-testid="stSidebar"] [data-testid="stChatInput"] textarea { direction: rtl; }
[class*="st-key-example-"] button { justify-content: flex-start; text-align: right; }
[class*="st-key-example-"] button > div { justify-content: flex-start; }
[data-testid="stExpandSidebarButton"]::after { content: "פתיחת הסוכן";
  font-size: .95rem; font-weight: 600; margin-left: .35rem; white-space: nowrap; }
</style>
""" % {"ink": INK, "muted": MUTED, "line": LINE, "tint": TINT}


def apply_theme() -> None:
    st.html(_CSS)
