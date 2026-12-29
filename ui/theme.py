"""Colors and CSS. Colors for controls are in .streamlit/config.toml."""

import streamlit as st

INCOME_COLOR = "#008573"
EXPENSE_COLOR = "#e8703a"
INK = "#17302b"
MUTED = "#5d706b"
LINE = "#dfe7e4"

_CSS = """
<style>
/* Right to left. The page frame stays left to right so that Streamlit's own
   open/close animation of the side panel keeps working. */
[data-testid="stMain"], [data-testid="stSidebarContent"],
[data-baseweb="popover"], [data-testid="stToast"] {
  direction: rtl; text-align: right;
}
[data-testid="stMainBlockContainer"] { max-width: 1080px; padding-top: 4.4rem; }
.st-key-screens { gap: .4rem; margin-bottom: .6rem; }
.st-key-screens a { padding: .3rem .9rem; }
.st-key-screens a p { font-size: 1.05rem; font-weight: 600; }
.num { direction: ltr; unicode-bidi: isolate; font-variant-numeric: tabular-nums; }
.neg { color: #c43333; }

/* Page title and sample-numbers note */
.page-title { font-size: 1.9rem; font-weight: 700; line-height: 1.2; }
.sample { color: %(muted)s; font-size: .9rem; margin-top: .2rem; }

/* Category tables */
.sheet { background: #fff; border: 1px solid %(line)s; border-radius: 14px;
  overflow-x: auto; margin-bottom: .6rem; }
.sheet-inner { min-width: var(--min); }
.row { display: grid; grid-template-columns: minmax(9rem, 1.7fr) repeat(var(--cols), minmax(4.6rem, 1fr));
  align-items: center; column-gap: .75rem; padding: .62rem 1.4rem; }
.row > .num { text-align: right; }
.head { color: %(muted)s; font-size: .88rem; border-bottom: 1px solid %(line)s; }
.head > :first-child { color: %(ink)s; font-size: 1.1rem; font-weight: 700; }
.sheet details + details { border-top: 1px solid #edf2f0; }
.sheet summary { cursor: pointer; list-style: none; }
.sheet summary::-webkit-details-marker { display: none; }
.sheet summary:hover { background: #f5f8f7; }
.sheet summary:focus-visible { outline: 2px solid #008573; outline-offset: -2px; }
.sheet summary > :first-child::before { content: ""; display: inline-block;
  width: .4rem; height: .4rem; margin-inline-end: .7rem; vertical-align: .12rem;
  border-left: 1.5px solid %(muted)s; border-bottom: 1.5px solid %(muted)s;
  transform: rotate(45deg); transition: transform .15s; }
.sheet details[open] summary > :first-child::before { transform: rotate(-45deg); }
.strong { font-weight: 700; }
.soft { color: %(muted)s; }
.detail { background: #f5f8f7; color: %(muted)s; font-size: .95rem; padding: .8rem 2.5rem; }
.total { font-weight: 700; border-top: 1px solid %(line)s; }
.grand { background: #fff; border: 1px solid %(line)s; border-radius: 14px; overflow-x: auto; }
.grand .row { font-weight: 700; font-size: 1.08rem; padding-block: .95rem; }

@media (max-width: 640px) {
  .sheet-inner { min-width: 0; }
  .row { grid-template-columns: minmax(5.6rem, 1.5fr) repeat(var(--cols), minmax(2.9rem, 1fr));
    column-gap: .5rem; padding-inline: .8rem; font-size: .92rem; }
  .grand .row { font-size: .95rem; }
  /* Five columns do not fit a phone, so the monthly average is left out. */
  .cols-5 { --cols: 4 !important; }
  .cols-5 .average { display: none; }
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
""" % {"ink": INK, "muted": MUTED, "line": LINE}


def apply_theme() -> None:
    st.html(_CSS)
