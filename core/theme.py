"""Shikayat Saathi v7 dark-room theme.

One visual idea: a complaint travels along a rail to the right authority.
The palette is intentionally restrained for a projector: near-black green
background, readable off-white text, emerald for primary/done, amber for
active/attention, and coral only for errors.
"""
from __future__ import annotations

import html
from typing import Iterable, Mapping, Sequence

import streamlit as st

PALETTE: dict[str, str] = {
    "bg": "#06110D",
    "surface": "#0C1D17",
    "card": "#12291F",
    "border": "#2A4A3C",
    "text": "#F2F8F5",
    "text-mid": "#C3D6CC",
    "text-low": "#C3D6CC",
    "primary": "#2EE6A8",
    "amber": "#FFB84D",
    "coral": "#FF7A7A",
    "paper": "#EFEBDD",
}

# Inter is used for both headings and body. Noto Naskh Arabic is clearer for
# Urdu UI text at projector sizes; Gulzar gives the Urdu letter a Nastaliq
# character. Noto Nastaliq Urdu remains a fallback.
FONT_IMPORT = (
    "@import url('https://fonts.googleapis.com/css2?"
    "family=Inter:wght@400;500;600;700;800;900"
    "&family=Noto+Naskh+Arabic:wght@400;500;600;700"
    "&family=Gulzar"
    "&family=Noto+Nastaliq+Urdu:wght@400;600;700&display=swap');"
)

_STATIC_CSS = """
html,body,.stApp{font-family:'Inter',system-ui,'Segoe UI',sans-serif!important;}
.stApp{
  background:
    radial-gradient(760px 420px at 92% -12%,rgba(46,230,168,.14),transparent 64%),
    var(--bg)!important;
  color:var(--text)!important;
}
[data-testid="stAppViewContainer"],[data-testid="stMain"]{background:transparent!important;color:var(--text)!important;}
.block-container{max-width:min(1240px,96vw)!important;padding:.85rem clamp(.8rem,2vw,2rem) 2.6rem!important;}
footer,#MainMenu,[data-testid="stToolbar"]{visibility:hidden;height:0;}
header[data-testid="stHeader"]{background:transparent!important;}
h1,h2,h3,h4{font-family:'Inter',system-ui,sans-serif!important;color:var(--text)!important;letter-spacing:-.025em;}
h1{font-size:clamp(2.5rem,5vw,4.4rem)!important;line-height:1.02!important;font-weight:850!important;}
h2{font-size:clamp(1.65rem,2.7vw,2.35rem)!important;line-height:1.14!important;font-weight:820!important;}
h3{font-size:clamp(1.25rem,1.8vw,1.6rem)!important;line-height:1.22!important;font-weight:800!important;}
[data-testid="stMarkdownContainer"] p,li{color:var(--text-mid)!important;font-size:1.08rem;line-height:1.62;}
.stCaption,[data-testid="stCaptionContainer"]{color:var(--text-mid)!important;font-size:1rem!important;line-height:1.55!important;}
label,[data-testid="stWidgetLabel"] p{color:var(--text)!important;font-size:1.05rem!important;font-weight:750!important;}
:focus-visible{outline:3px solid var(--amber)!important;outline-offset:3px!important;}

/* Sidebar: clean, readable, collapse-friendly. */
[data-testid="stSidebar"]{
  background:#0C1D17!important;border-right:1px solid var(--border);
  min-width:286px!important;max-width:330px!important;width:306px!important;
}
[data-testid="stSidebar"]>div:first-child{padding:1.05rem 1rem 1.35rem;}
[data-testid="stSidebar"] *{color:var(--text-mid);}
[data-testid="stSidebar"] [data-testid="stRadio"] label{
  display:flex;align-items:center;width:100%;box-sizing:border-box;
  padding:.68rem .82rem;margin:.24rem 0;border:1px solid transparent;
  border-radius:12px;font-weight:750;cursor:pointer;
}
[data-testid="stSidebar"] [data-testid="stRadio"] label p{
  color:var(--text-mid)!important;font-size:1.04rem!important;font-weight:750!important;line-height:1.3!important;
}
[data-testid="stSidebar"] [data-testid="stRadio"] label:hover{
  background:rgba(46,230,168,.08);border-color:rgba(46,230,168,.38);
}
[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked){
  background:rgba(46,230,168,.16);border-color:var(--primary);
}
[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) p{color:var(--text)!important;}
.ss-sidebar-brand{padding:.25rem 0 1rem;border-bottom:1px solid var(--border);margin-bottom:1rem;}
.ss-sidebar-brand h2{font-size:1.72rem!important;margin:.55rem 0 .25rem;color:var(--text)!important;}
.ss-sidebar-brand p{margin:0;color:var(--text-mid);line-height:1.5;font-weight:600;}
.ss-sidebar-note{
  border:1px solid var(--border);border-radius:14px;padding:.85rem .95rem;
  background:var(--card);color:var(--text-mid);line-height:1.58;font-size:1rem;
}
.ss-sidebar-note strong{color:var(--text);}

/* Buttons and inputs */
.stButton>button,.stDownloadButton>button,.stLinkButton>a{
  min-height:3.05rem;border-radius:12px!important;border:1.5px solid var(--border)!important;
  background:var(--card)!important;color:var(--text)!important;
  font-family:'Inter',system-ui,sans-serif!important;font-weight:800!important;
  font-size:1.04rem!important;line-height:1.28!important;padding:.68rem 1rem!important;
  white-space:normal!important;box-shadow:none!important;
}
.stButton>button p,.stDownloadButton>button p,.stLinkButton>a p{color:inherit!important;font-weight:800!important;}
.stButton>button:hover,.stDownloadButton>button:hover,.stLinkButton>a:hover{
  border-color:var(--primary)!important;color:var(--text)!important;
}
.stButton>button[kind="primary"],.stButton>button[data-testid="stBaseButton-primary"],
.stFormSubmitButton>button[kind="primaryFormSubmit"],button[data-testid="stBaseButton-primaryFormSubmit"]{
  background:var(--primary)!important;color:#04120C!important;border-color:var(--primary)!important;
  font-size:1.12rem!important;box-shadow:0 12px 30px rgba(46,230,168,.22)!important;
}
.stButton>button[kind="primary"] p,.stFormSubmitButton>button[kind="primaryFormSubmit"] p,button[data-testid="stBaseButton-primaryFormSubmit"] [data-testid="stMarkdownContainer"] p,button[data-testid="stBaseButton-primary"] [data-testid="stMarkdownContainer"] p{color:#04120C!important;}
.stTextArea textarea,.stTextInput input,.stSelectbox div[data-baseweb="select"]>div,
.stDateInput input{
  background:var(--surface)!important;color:var(--text)!important;
  border:1.5px solid var(--border)!important;border-radius:14px!important;
  font-size:1.13rem!important;line-height:1.55!important;
}
.stTextArea textarea{padding:1rem!important;min-height:128px;}
.stTextArea textarea::placeholder,.stTextInput input::placeholder{color:var(--text-mid)!important;opacity:.82;}
.stTextArea textarea:focus,.stTextInput input:focus{
  border-color:var(--primary)!important;box-shadow:0 0 0 3px rgba(46,230,168,.18)!important;
}
[data-testid="stForm"]{
  border:1px solid var(--border);border-radius:18px;background:rgba(12,29,23,.72);
  padding:1rem 1.1rem .85rem;
}
[data-testid="stChatMessage"]{
  background:var(--card);border:1px solid var(--border);border-radius:16px;
  padding:.45rem .75rem;margin-bottom:.6rem;
}
[data-testid="stChatMessage"] p{color:var(--text)!important;font-size:1.06rem;}
[data-testid="stMetric"]{
  background:var(--card);border:1px solid var(--border);border-radius:16px;padding:.95rem 1rem;
}
[data-testid="stMetricLabel"] p{color:var(--text-mid)!important;font-weight:750!important;}
[data-testid="stMetricValue"]{color:var(--text)!important;font-weight:850!important;}
[data-testid="stDataFrame"],[data-testid="stTable"]{
  border:1px solid var(--border);border-radius:14px;overflow:hidden;background:var(--surface);
}
.stTabs [data-baseweb="tab-list"]{gap:.4rem;border-bottom:1px solid var(--border);}
.stTabs [data-baseweb="tab"]{color:var(--text-mid)!important;font-weight:800;font-size:1.04rem;padding:.75rem 1rem;}
.stTabs [aria-selected="true"]{color:var(--primary)!important;}
.stTabs [data-baseweb="tab-highlight"]{background:var(--amber)!important;}
[data-testid="stAlert"],[data-testid="stAlert"]>div{background:var(--card)!important;border-radius:14px;border:1px solid var(--border);color:var(--text)!important;}
[data-testid="stAlert"] p{color:var(--text)!important;}
[data-testid="stProgress"]>div>div>div{background:var(--primary)!important;}
hr{border-color:var(--border)!important;}

/* Compact hero with only a subtle emerald glow. */
.ss-hero{
  position:relative;overflow:hidden;border:1px solid var(--border);
  border-radius:24px;padding:clamp(1.05rem,2.1vw,1.65rem);
  background:
    radial-gradient(520px 300px at 96% -25%,rgba(46,230,168,.18),transparent 66%),
    #0C1D17;
  margin-bottom:1rem;
}
.ss-hero h1{margin:0 0 .55rem;color:var(--text)!important;}
.ss-hero .ss-sub{
  color:var(--text-mid);font-size:clamp(1.08rem,1.5vw,1.3rem);
  line-height:1.58;max-width:54rem;font-weight:560;
}
.ss-top-actions{margin:.15rem 0 .85rem;}
.ss-supported{color:var(--text-mid);font-size:1.02rem;line-height:1.55;margin:.65rem 0 0;}
.ss-supported strong{color:var(--text);}

/* Chips: readable on dark, only emerald/amber/coral meanings. */
.ss-chip{
  display:inline-block;padding:.34rem .82rem;border-radius:999px;font-weight:750;
  font-size:.98rem;line-height:1.35;border:1px solid var(--border);
  color:var(--text);background:var(--card);margin:.22rem .38rem .22rem 0;
}
.ss-chip.primary{color:#04120C;background:var(--primary);border-color:var(--primary);}
.ss-chip.amber{color:#2A1A00;background:var(--amber);border-color:var(--amber);}
.ss-chip.coral{color:#2A0505;background:var(--coral);border-color:var(--coral);}
.ss-chip.sky,.ss-chip.violet{color:var(--text);background:var(--card);border-color:var(--border);}

/* Cards */
.ss-card{
  background:var(--card);border:1px solid var(--border);border-radius:18px;
  padding:1.15rem 1.3rem;color:var(--text);margin-bottom:.85rem;
}
.ss-card-title{font-weight:800;font-size:1.2rem;margin-bottom:.4rem;color:var(--text);}
.ss-card-body{color:var(--text-mid);font-size:1.06rem;line-height:1.58;}
.ss-card.amber{border-left:6px solid var(--amber);}
.ss-card.primary{border-left:6px solid var(--primary);}
.ss-card.coral{border-left:6px solid var(--coral);}
.ss-guide-card{background:var(--card);border:1px solid var(--border);border-radius:18px;padding:1.1rem 1.25rem;margin:.5rem 0 1rem;}
.ss-guide-head{display:flex;align-items:center;gap:1rem;flex-wrap:wrap;}
.ss-guide-head h3{margin:.1rem 0 .25rem;}
.ss-guide-head p{margin:0;color:var(--text-mid);line-height:1.55;}

/* Rail / escalation ladder */
.ss-ladder{display:flex;align-items:center;margin:1rem 0 .25rem;}
.ss-stop{display:flex;flex-direction:column;align-items:center;gap:.48rem;min-width:8rem;text-align:center;}
.ss-dot{width:21px;height:21px;border-radius:50%;border:3px solid var(--border);background:var(--bg);}
.ss-stop.done .ss-dot{background:var(--primary);border-color:var(--primary);}
.ss-stop.active .ss-dot{
  background:var(--amber);border-color:var(--amber);
  box-shadow:0 0 0 7px rgba(255,184,77,.22);
}
.ss-stop-label{font-size:1rem;font-weight:750;color:var(--text-mid);line-height:1.35;}
.ss-stop.active .ss-stop-label{color:var(--amber);}
.ss-stop.done .ss-stop-label{color:var(--primary);}
.ss-rail{flex:1;height:4px;background:var(--border);border-radius:2px;min-width:2.2rem;margin-bottom:1.65rem;}
.ss-rail.done{background:var(--primary);}

/* Live pipeline: the main wow moment, large and legible. */
.ss-pipe{display:grid;gap:.6rem;}
.ss-step{
  display:grid;grid-template-columns:2.45rem 1fr auto;align-items:center;gap:.9rem;
  padding:.9rem 1.1rem;border-radius:15px;border:1px solid var(--border);background:var(--surface);
}
.ss-mark{font-size:1.35rem;text-align:center;font-weight:900;color:var(--text-mid);}
.ss-step-label{font-size:1.16rem;font-weight:750;color:var(--text);line-height:1.35;}
.ss-step.pending{opacity:.72;}
.ss-step.done{border-color:rgba(46,230,168,.55);}
.ss-step.done .ss-mark{color:var(--primary);}
.ss-step.active{
  border-color:var(--amber);background:#241C0C;
  animation:ss-pulse 1.4s ease-in-out infinite;
}
.ss-step.active .ss-mark{color:var(--amber);}
.ss-detail{
  font-size:1rem;padding:.28rem .72rem;border-radius:999px;
  background:rgba(46,230,168,.14);color:var(--primary);font-weight:800;line-height:1.35;
}
@keyframes ss-pulse{
  0%,100%{box-shadow:0 0 0 0 rgba(255,184,77,0);}
  50%{box-shadow:0 0 24px 2px rgba(255,184,77,.32);}
}
@media(prefers-reduced-motion:reduce){.ss-step.active{animation:none;}}

/* Urdu: Naskh for UI readability, Gulzar/Nastaliq for the letter. */
.ss-urdu-text,.urdu-text{
  font-family:'Noto Naskh Arabic','Noto Nastaliq Urdu',serif!important;
  direction:rtl;text-align:right;line-height:2.2!important;
  font-size:1.5rem!important;color:var(--text);
}
.ss-paper *,[data-testid="stMarkdownContainer"] .ss-paper p{color:#1A1A17!important;}
.ss-paper{
  background:var(--paper);color:#1A1A17;border-radius:8px 8px 18px 18px;
  padding:2rem 2.35rem;font-family:Georgia,'Times New Roman',serif;
  font-size:1.16rem;line-height:1.72;box-shadow:0 22px 54px rgba(0,0,0,.48);
  white-space:pre-wrap;
}
.ss-paper.ss-urdu{
  font-family:'Gulzar','Noto Nastaliq Urdu','Noto Naskh Arabic',serif;
  direction:rtl;text-align:right;line-height:2.35;font-size:1.55rem;
  white-space:pre-wrap;
}
@media(max-width:900px){
  .block-container{max-width:98vw!important;padding-inline:.75rem!important;}
  [data-testid="stSidebar"]{min-width:262px!important;width:84vw!important;}
  .ss-ladder{flex-wrap:wrap;gap:.65rem;}
  .ss-rail{display:none;}
  .ss-step{grid-template-columns:2.2rem 1fr;}
  .ss-detail{grid-column:2;justify-self:start;}
}
/* Screenshot QA fixes: primary labels and compact first screen */
.stButton>button[kind="primary"] p,
.stButton>button[data-testid="stBaseButton-primary"] p,
.stFormSubmitButton>button[kind="primaryFormSubmit"] p,button[data-testid="stBaseButton-primaryFormSubmit"] [data-testid="stMarkdownContainer"] p,button[data-testid="stBaseButton-primary"] [data-testid="stMarkdownContainer"] p{color:#04120C!important;}
.ss-hero h1{font-size:clamp(2.65rem,4.6vw,4.15rem)!important;}
.ss-ladder{margin-top:.8rem;}
[data-testid="stSidebar"] .ss-chip{white-space:normal;line-height:1.4;}
"""


def _build_css() -> str:
    root = ":root{" + "".join(
        f"--{name}:{value};" for name, value in PALETTE.items()) + "}"
    return FONT_IMPORT + root + _STATIC_CSS


def inject_theme() -> None:
    """Apply the v7 dark theme. Call once near the top of the app."""
    st.markdown(f"<style>{_build_css()}</style>", unsafe_allow_html=True)


def show(markup: str) -> None:
    """Render trusted HTML markup."""
    st.markdown(markup, unsafe_allow_html=True)


_TONES = {"neutral", "primary", "amber", "coral", "sky", "violet"}


def chip_html(text: str, tone: str = "neutral") -> str:
    """Small readable badge. Legacy sky/violet tones map to neutral."""
    tone = tone if tone in _TONES else "neutral"
    return f'<span class="ss-chip {tone}">{html.escape(text)}</span>'


def mode_badge_html(llm_on: bool) -> str:
    if llm_on:
        return chip_html("LLM mode: live", "primary")
    return chip_html("Fallback template mode (LLM available nahi)", "amber")


def mask_badge_html(masked_count: int) -> str:
    if masked_count <= 0:
        return chip_html("PII masking ON", "neutral")
    return chip_html(f"{masked_count} sensitive details chhupayi gayin", "primary")


def rail_icon_html(size: int = 54) -> str:
    """Simple rail wordmark icon: three stations, active station amber."""
    return f"""
    <svg width="{size}" height="{max(24, int(size * .52))}" viewBox="0 0 120 62"
         role="img" aria-label="Shikayat Saathi rail mark">
      <line x1="18" y1="31" x2="102" y2="31" stroke="#2A4A3C" stroke-width="6" stroke-linecap="round"/>
      <line x1="18" y1="31" x2="60" y2="31" stroke="#2EE6A8" stroke-width="6" stroke-linecap="round"/>
      <circle cx="18" cy="31" r="11" fill="#2EE6A8"/>
      <circle cx="60" cy="31" r="13" fill="#FFB84D"/>
      <circle cx="60" cy="31" r="20" fill="none" stroke="rgba(255,184,77,.35)" stroke-width="4"/>
      <circle cx="102" cy="31" r="11" fill="#06110D" stroke="#C3D6CC" stroke-width="4"/>
    </svg>
    """


# Backwards-compatible name used by app.py; now a rail mark, not a mascot.
def guide_mascot_html(size: int = 86) -> str:
    return rail_icon_html(size)


def hero_html(
    title: str,
    subtitle: str,
    chips: Iterable[str] = (),
    ladder: Sequence[str] | None = None,
    active: int = 0,
) -> str:
    """Compact dark hero. Chips are optional and should stay truthful."""
    chip_markup = "".join(chip_html(c, "neutral") for c in chips)
    ladder_markup = ladder_html(ladder, active) if ladder else ""
    return (
        '<div class="ss-hero">'
        f'<h1>{html.escape(title)}</h1>'
        f'<div class="ss-sub">{html.escape(subtitle)}</div>'
        f'{ladder_markup}<div>{chip_markup}</div>'
        '</div>'
    )


def card_html(title: str, body_html: str, tone: str | None = None) -> str:
    """Card with escaped title and trusted body HTML."""
    tone_class = tone if tone in {"primary", "amber", "coral"} else ""
    return (
        f'<div class="ss-card {tone_class}">'
        f'<div class="ss-card-title">{html.escape(title)}</div>'
        f'<div class="ss-card-body">{body_html}</div></div>'
    )


def ladder_html(labels: Sequence[str], active: int) -> str:
    """Escalation rail. Done is emerald; current station is amber."""
    parts: list[str] = []
    for i, label in enumerate(labels):
        state = "done" if i < active else "active" if i == active else ""
        parts.append(
            f'<div class="ss-stop {state}"><div class="ss-dot"></div>'
            f'<div class="ss-stop-label">{html.escape(label)}</div></div>')
        if i < len(labels) - 1:
            parts.append(
                f'<div class="ss-rail {"done" if i < active else ""}"></div>')
    return f'<div class="ss-ladder">{"".join(parts)}</div>'


PIPELINE_STEPS: list[tuple[str, str]] = [
    ("safety_router", "Scope check"),
    ("intake", "Facts nikalna"),
    ("triage", "Category aur severity"),
    ("completeness_check", "Info mukammal hai?"),
    ("clarifier", "Aap se sawal"),
    ("authority_router", "Sahi authority dhoondna"),
    ("drafter", "Letter likhna"),
    ("critic", "Quality review"),
    ("action_planner", "Action plan"),
]


def pipeline_html(
    steps: Sequence[tuple[str, str]] = PIPELINE_STEPS,
    active: str | None = None,
    done: Iterable[str] = (),
    details: Mapping[str, str] | None = None,
) -> str:
    """Large live pipeline with result chips."""
    done_set = set(done)
    details = details or {}
    rows: list[str] = []
    for key, label in steps:
        if key in done_set:
            state, mark = "done", "&#10003;"
        elif key == active:
            state, mark = "active", "&#9679;"
        else:
            state, mark = "pending", "&#9675;"
        detail = details.get(key)
        detail_markup = (
            f'<span class="ss-detail">{html.escape(detail)}</span>'
            if detail else "<span></span>")
        rows.append(
            f'<div class="ss-step {state}"><div class="ss-mark">{mark}</div>'
            f'<div class="ss-step-label">{html.escape(label)}</div>'
            f'{detail_markup}</div>')
    return f'<div class="ss-pipe">{"".join(rows)}</div>'


def paper_html(text: str, urdu: bool = False) -> str:
    """Off-white letter paper that stands out on the dark screen."""
    cls = "ss-paper ss-urdu" if urdu else "ss-paper"
    return f'<div class="{cls}">{html.escape(text)}</div>'


def category_picker(
    categories: Mapping[str, tuple[str, str]],
) -> str | None:
    """Legacy helper kept for compatibility; v7 home uses a supported line."""
    clicked: str | None = None
    columns = st.columns(len(categories))
    for column, (key, (label, description)) in zip(columns, categories.items()):
        with column:
            if st.button(label, key=f"cat_{key}", width="stretch"):
                clicked = key
            st.caption(description)
    return clicked
