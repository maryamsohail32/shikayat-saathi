"""Shikayat Saathi v11 Urdu Nastaliq bugfix theme: navy ink on warm cream.

Design rule: few things, large, surrounded by space. Cream page, navy
structure, magenta only for the current step or the one main action.
Projector sizes are the default, not an afterthought.
"""
from __future__ import annotations

import html
from typing import Iterable, Mapping, Sequence

import streamlit as st

TOKENS: dict[str, str] = {
    "bg": "#F4EFE6",
    "card": "#FFFFFF",
    "border": "#CFC4B0",
    "text": "#14213D",
    "text-mid": "#4A5675",
    "primary": "#1B2A5C",
    "primary-hover": "#142048",
    "accent": "#B5176B",
    "success": "#1F7A4D",
    "error": "#B3261E",
    "paper": "#FFFDF8",
    "cream": "#F4EFE6",
}
# Backwards-compatible alias.
PALETTE = TOKENS

FONT_IMPORT = (
    "@import url('https://fonts.googleapis.com/css2?"
    "family=Plus+Jakarta+Sans:wght@400;500;600;700;800"
    "&family=Noto+Nastaliq+Urdu:wght@400;600;700&display=swap');"
)

_STATIC_CSS = """
body{font-size:22px;}
html,body,.stApp{font-family:'Plus Jakarta Sans','Noto Nastaliq Urdu',system-ui,'Segoe UI',sans-serif!important;}
.stApp{background:var(--bg)!important;color:var(--text)!important;font-size:22px;}
[data-testid="stAppViewContainer"],[data-testid="stMain"]{background:transparent!important;color:var(--text)!important;}
.block-container{max-width:min(1320px,96vw)!important;padding:1rem clamp(1rem,2.4vw,2.5rem) 4rem!important;}
footer,#MainMenu,[data-testid="stToolbar"]{visibility:hidden;height:0;}
header[data-testid="stHeader"]{background:transparent!important;}
h1,h2,h3,h4{font-family:'Plus Jakarta Sans','Noto Nastaliq Urdu',system-ui,sans-serif!important;color:var(--text)!important;letter-spacing:-.02em;}
h1{font-size:clamp(48px,5vw,64px)!important;line-height:1.05!important;font-weight:800!important;}
h2{font-size:clamp(34px,3vw,40px)!important;line-height:1.15!important;font-weight:800!important;}
h3{font-size:clamp(28px,2.4vw,34px)!important;line-height:1.2!important;font-weight:800!important;}
h4{font-size:24px!important;line-height:1.3!important;font-weight:800!important;}
[data-testid="stMarkdownContainer"] p,[data-testid="stMarkdownContainer"] li{color:var(--text)!important;font-size:22px!important;line-height:1.55!important;}
.stCaption,[data-testid="stCaptionContainer"],[data-testid="stCaptionContainer"] p{color:var(--text-mid)!important;font-size:18px!important;line-height:1.55!important;}
label,[data-testid="stWidgetLabel"] p{color:var(--text)!important;font-size:27px!important;line-height:1.3!important;font-weight:800!important;}
a{color:var(--primary)!important;font-weight:700;}
:focus-visible{outline:4px solid var(--accent)!important;outline-offset:3px!important;}
hr{border-color:var(--border)!important;border-width:2px!important;}

/* Sidebar: navy structure, cream text, only navigation + language + notes. */
[data-testid="stSidebar"]{background:var(--primary)!important;border-right:0;min-width:300px!important;max-width:340px!important;width:318px!important;}
[data-testid="stSidebar"]>div:first-child{padding:28px 24px 32px;}
[data-testid="stSidebar"] [data-testid="stVerticalBlock"]{gap:0.65rem!important;}
[data-testid="stSidebar"] [data-testid="stElementContainer"]{margin-bottom:0!important;}
[data-testid="stSidebar"] *{color:var(--cream);}
[data-testid="stSidebar"] h2{color:var(--cream)!important;font-size:34px!important;}
[data-testid="stSidebar"] p,[data-testid="stSidebar"] label,[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p{color:var(--cream)!important;}
[data-testid="stSidebar"] .stCaption,[data-testid="stSidebar"] [data-testid="stCaptionContainer"]{color:#E8E0D2!important;font-size:18px!important;}
.ss-sidebar-brand{padding:0 0 24px;border-bottom:2px solid rgba(244,239,230,.28);margin-bottom:24px;}
.ss-sidebar-brand h2{margin:14px 0 6px;}
.ss-sidebar-brand p{margin:0;color:#E8E0D2!important;line-height:1.45;font-weight:700;font-size:21px!important;}
.ss-sidebar-note{border:2px solid rgba(244,239,230,.34);border-radius:16px;padding:16px;background:rgba(255,255,255,.07);color:var(--cream);line-height:1.5;font-size:18px;margin-top:24px;}
.ss-sidebar-note strong{color:#fff;}
/* Language pill */
[data-testid="stSidebar"] [data-testid="stRadio"]>label{display:none!important;}
[data-testid="stSidebar"] [data-testid="stRadio"]>div{display:flex!important;gap:6px;flex-wrap:nowrap;}
[data-testid="stSidebar"] [data-testid="stRadio"] label{display:flex;align-items:center;justify-content:center;flex:1;min-height:52px;padding:12px 6px;border:2px solid rgba(244,239,230,.45);border-radius:999px;cursor:pointer;margin:0!important;}
[data-testid="stSidebar"] [data-testid="stRadio"] label p{font-size:20px!important;font-weight:800!important;color:var(--cream)!important;white-space:nowrap;}
[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked){background:var(--cream);border-color:var(--cream);}
[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) p{color:var(--primary)!important;}
[data-testid="stSidebar"] [data-testid="stRadio"] label>div:first-child,[data-testid="stSidebar"] [data-testid="stRadio"] label>span:first-child{display:none!important;}
[data-testid="stSidebar"] [data-testid="stRadio"] input{position:absolute!important;opacity:0!important;width:0!important;height:0!important;}
[data-testid="stSidebar"] [data-testid="stRadio"] label:last-child p{font-family:'Plus Jakarta Sans','Noto Nastaliq Urdu',sans-serif!important;line-height:2!important;padding-block:4px;}
/* Sidebar nav buttons */
[data-testid="stSidebar"] .stButton>button{width:100%;justify-content:flex-start!important;text-align:left!important;background:transparent!important;color:var(--cream)!important;border:2px solid transparent!important;min-height:60px;font-size:21px!important;padding:12px 16px!important;margin:4px 0;}
[data-testid="stSidebar"] .stButton>button:hover{background:rgba(255,255,255,.10)!important;border-color:rgba(244,239,230,.4)!important;color:#fff!important;}
[data-testid="stSidebar"] [class*="st-key-nav_"][class*="_active"] button{background:rgba(255,255,255,.20)!important;color:#fff!important;border-color:rgba(244,239,230,.75)!important;border-left:8px solid var(--accent)!important;}
[data-testid="stSidebar"] .stButton>button>div{justify-content:flex-start!important;text-align:left!important;width:100%;}
[data-testid="stSidebar"] .stButton>button p{text-align:left!important;color:var(--cream)!important;font-size:21px!important;}
[data-testid="stSidebar"] [class*="st-key-nav_"][class*="_active"] button p{color:#fff!important;}

/* Buttons and inputs: projector size. */
.stButton>button,.stDownloadButton>button,.stLinkButton>a{min-height:60px;border-radius:12px!important;border:2px solid var(--primary)!important;background:var(--card)!important;color:var(--primary)!important;font-family:'Plus Jakarta Sans','Noto Nastaliq Urdu',system-ui,sans-serif!important;font-weight:800!important;font-size:21px!important;line-height:1.3!important;padding:14px 22px!important;white-space:normal!important;box-shadow:0 3px 10px rgba(20,33,61,.08)!important;}
.stButton>button p,.stDownloadButton>button p,.stLinkButton>a p{color:inherit!important;font-weight:800!important;font-size:21px!important;line-height:1.3!important;white-space:normal!important;overflow:visible!important;text-overflow:clip!important;}
.stButton>button:hover,.stDownloadButton>button:hover,.stLinkButton>a:hover{background:#EEF0F7!important;border-color:var(--primary-hover)!important;color:var(--primary-hover)!important;}
.stButton>button[kind="primary"],.stButton>button[data-testid="stBaseButton-primary"],.stFormSubmitButton>button[kind="primaryFormSubmit"],button[data-testid="stBaseButton-primaryFormSubmit"]{background:var(--accent)!important;color:#fff!important;border-color:var(--accent)!important;font-size:22px!important;min-height:64px!important;box-shadow:0 10px 24px rgba(181,23,107,.22)!important;}
.stButton>button[kind="primary"]:hover,.stButton>button[data-testid="stBaseButton-primary"]:hover,button[data-testid="stBaseButton-primaryFormSubmit"]:hover{background:#9A1259!important;border-color:#9A1259!important;color:#fff!important;}
.stButton>button[kind="primary"] p,.stFormSubmitButton>button[kind="primaryFormSubmit"] p,button[data-testid="stBaseButton-primaryFormSubmit"] p,button[data-testid="stBaseButton-primary"] p{color:#fff!important;}
.stTextArea textarea,.stTextInput input,.stSelectbox div[data-baseweb="select"]>div,.stDateInput input{background:var(--card)!important;color:var(--text)!important;border:2px solid var(--border)!important;border-radius:16px!important;font-size:22px!important;line-height:1.55!important;}
.stTextArea textarea{padding:22px!important;min-height:190px!important;font-size:22px!important;}
.stTextInput input{padding:14px 18px!important;min-height:60px;height:60px;}
.stTextInput>div,.stTextInput>div>div,.stTextInput .react-aria-TextField,.stTextInput .react-aria-TextField>div,.stTextInput div[data-baseweb="input"]{min-height:60px!important;height:60px!important;border-radius:16px;}
.stTextArea textarea::placeholder,.stTextInput input::placeholder{color:#3F4A6B!important;opacity:1!important;font-size:21px!important;}
.stTextArea textarea:focus,.stTextInput input:focus{border-color:var(--primary)!important;box-shadow:0 0 0 4px rgba(27,42,92,.16)!important;}
[data-testid="stForm"]{border:0;background:transparent;padding:0;}
[data-testid="stChatMessage"]{background:var(--card);border:2px solid var(--border);border-radius:18px;padding:10px 18px;margin-bottom:16px;box-shadow:0 4px 14px rgba(20,33,61,.06);}
[data-testid="stChatMessage"] p{color:var(--text)!important;font-size:22px!important;line-height:1.55!important;}
[data-testid="stMetric"]{background:var(--card);border:2px solid var(--border);border-radius:16px;padding:20px;box-shadow:0 4px 14px rgba(20,33,61,.07);}
[data-testid="stMetricLabel"] p{color:var(--text-mid)!important;font-weight:800!important;font-size:19px!important;}
[data-testid="stMetricValue"]{color:var(--text)!important;font-weight:800!important;font-size:38px!important;line-height:1.15!important;}
[data-testid="stMetricDelta"]{font-size:18px!important;}
[data-testid="stDataFrame"],[data-testid="stTable"]{border:2px solid var(--border);border-radius:14px;overflow:hidden;background:var(--card);font-size:19px;}
.stTabs [data-baseweb="tab-list"]{gap:8px;border-bottom:2px solid var(--border);}
.stTabs [data-baseweb="tab"]{color:var(--text-mid)!important;font-weight:800;font-size:21px;padding:16px 20px;min-height:60px;}
.stTabs [aria-selected="true"]{color:var(--primary)!important;}
.stTabs [data-baseweb="tab-highlight"]{background:var(--accent)!important;height:4px!important;}
[data-testid="stAlert"],[data-testid="stAlert"]>div{background:var(--card)!important;border-radius:16px;border:2px solid var(--border);color:var(--text)!important;}
[data-testid="stAlert"] p{color:var(--text)!important;font-size:20px!important;}
[data-testid="stProgress"]>div>div>div{background:var(--primary)!important;}
[data-testid="stExpander"]{background:var(--card);border:2px solid var(--border);border-radius:16px;margin-bottom:16px;}
[data-testid="stExpander"] summary p{font-size:21px!important;font-weight:800!important;color:var(--text)!important;}
.stCheckbox label p{font-size:21px!important;line-height:1.45!important;}
[data-testid="stRadio"] label p{font-size:21px!important;line-height:1.4!important;}
[data-testid="stRadio"] label{min-height:52px;}

/* Hero: solid navy block, cream text, subtle magenta glow in one corner. */
.ss-hero{position:relative;overflow:hidden;border-radius:24px;padding:clamp(28px,3.4vw,44px);background:radial-gradient(520px 320px at 98% -30%,rgba(181,23,107,.42),transparent 64%),var(--primary);margin:0 0 32px;box-shadow:0 18px 40px rgba(20,33,61,.20);}
.ss-hero h1{margin:0 0 12px;color:var(--cream)!important;}
.ss-hero .ss-sub{color:#EDE6D8;font-size:clamp(22px,2vw,27px);line-height:1.5;max-width:58rem;font-weight:600;}
.ss-hero .ss-stop-label{color:rgba(244,239,230,.78);font-size:20px;}
.ss-hero .ss-stop.active .ss-stop-label{color:#FF9CCB;}
.ss-hero .ss-stop.done .ss-stop-label{color:rgba(244,239,230,.92);}
.ss-hero .ss-dot{border-color:rgba(244,239,230,.55);background:transparent;}
.ss-hero .ss-stop.done .ss-dot{background:var(--cream);border-color:var(--cream);}
.ss-hero .ss-stop.active .ss-dot{background:var(--accent);border-color:#fff;box-shadow:0 0 0 8px rgba(181,23,107,.38);}
.ss-hero .ss-rail{background:rgba(244,239,230,.32);}
.ss-hero .ss-rail.done{background:var(--cream);}
.ss-supported{color:var(--text-mid);font-size:19px;line-height:1.55;margin:18px 0 0;}
.ss-supported strong{color:var(--text);}

/* Chips */
.ss-chip{display:inline-block;padding:8px 16px;border-radius:999px;font-weight:800;font-size:18px;line-height:1.4;border:2px solid var(--border);color:var(--text);background:var(--card);margin:4px 8px 4px 0;}
.ss-chip.primary{color:var(--cream);background:var(--primary);border-color:var(--primary);}
.ss-chip.amber,.ss-chip.accent{color:#fff;background:var(--accent);border-color:var(--accent);}
.ss-chip.coral,.ss-chip.error{color:#fff;background:var(--error);border-color:var(--error);}
.ss-chip.success{color:var(--success);background:#fff;border-color:var(--success);}
.ss-chip.sky,.ss-chip.violet{color:var(--text);background:var(--card);border-color:var(--border);}

/* Cards: white, 2px border, one shadow. No nested boxes. */
.ss-card{background:var(--card);border:2px solid var(--border);border-radius:16px;padding:26px 30px;color:var(--text);margin-bottom:24px;box-shadow:0 5px 16px rgba(20,33,61,.07);}
.ss-card-title{font-weight:800;font-size:26px;margin-bottom:10px;color:var(--text);}
.ss-card-body{color:var(--text);font-size:22px;line-height:1.55;}
.ss-card.amber,.ss-card.accent{border-left:8px solid var(--accent);}
.ss-card.primary{border-left:8px solid var(--primary);}
.ss-card.coral,.ss-card.error{border-left:8px solid var(--error);}
.ss-guide-head{display:flex;align-items:center;gap:20px;flex-wrap:wrap;margin-bottom:8px;}
.ss-guide-head h3{margin:0 0 6px;}
.ss-guide-head p{margin:0;color:var(--text-mid);line-height:1.55;font-size:21px;}

/* Rail / escalation ladder */
.ss-ladder{display:flex;align-items:center;margin:26px 0 4px;}
.ss-stop{display:flex;flex-direction:column;align-items:center;gap:10px;min-width:9rem;text-align:center;}
.ss-dot{width:26px;height:26px;border-radius:50%;border:4px solid var(--border);background:#fff;}
.ss-stop.done .ss-dot{background:var(--primary);border-color:var(--primary);}
.ss-stop.active .ss-dot{background:var(--accent);border-color:var(--accent);box-shadow:0 0 0 8px rgba(181,23,107,.20);}
.ss-stop-label{font-size:20px;font-weight:800;color:var(--text-mid);line-height:1.35;}
.ss-stop.active .ss-stop-label{color:var(--accent);}
.ss-stop.done .ss-stop-label{color:var(--primary);}
.ss-rail{flex:1;height:5px;background:var(--border);border-radius:3px;min-width:2.4rem;margin-bottom:2rem;}
.ss-rail.done{background:var(--primary);}

/* Live pipeline: full width, large rows, one magenta active step. */
.ss-pipe{display:grid;gap:14px;}
.ss-step{display:grid;grid-template-columns:52px 1fr auto;align-items:center;gap:18px;padding:20px 24px;border-radius:16px;border:2px solid var(--border);background:var(--card);}
.ss-mark{font-size:30px;text-align:center;font-weight:900;color:var(--text-mid);width:44px;height:44px;line-height:44px;}
.ss-step-label{font-size:24px;font-weight:800;color:var(--text);line-height:1.35;}
.ss-step.pending{opacity:.78;}
.ss-step.done{border-color:var(--primary);}
.ss-step.done .ss-mark{color:var(--primary);}
.ss-step.active{border-color:var(--accent);background:#FFF7FB;animation:ss-pulse 1.4s ease-in-out infinite;}
.ss-step.active .ss-mark{color:var(--accent);}
.ss-detail{font-size:19px;padding:7px 15px;border-radius:999px;background:#EEF0F7;color:var(--primary);border:2px solid var(--primary);font-weight:800;line-height:1.35;}
@keyframes ss-pulse{0%,100%{box-shadow:0 0 0 0 rgba(181,23,107,0);}50%{box-shadow:0 0 26px 3px rgba(181,23,107,.28);}}
@media(prefers-reduced-motion:reduce){.ss-step.active{animation:none;}}

/* Urdu */
.ss-urdu-text,.urdu-text{font-family:'Plus Jakarta Sans','Noto Nastaliq Urdu',sans-serif!important;direction:rtl;text-align:right;line-height:2.3!important;font-size:26px!important;color:var(--text);padding-block:.18em;overflow:visible;}
.ss-paper *,[data-testid="stMarkdownContainer"] .ss-paper p{color:#1A1A1A!important;}
.ss-paper{background:var(--paper);color:#1A1A1A;border:2px solid var(--border);border-radius:10px 10px 18px 18px;padding:36px 42px;font-family:Georgia,'Times New Roman',serif;font-size:22px;line-height:1.7;box-shadow:0 16px 38px rgba(20,33,61,.16);white-space:pre-wrap;}
.ss-paper.ss-urdu{font-family:'Plus Jakarta Sans','Noto Nastaliq Urdu',sans-serif;direction:rtl;text-align:right;line-height:2.35;font-size:30px;white-space:pre-wrap;padding-top:48px;padding-bottom:48px;overflow:visible;}
@media(max-width:900px){
  .block-container{max-width:98vw!important;padding-inline:14px!important;}
  [data-testid="stSidebar"]{min-width:272px!important;width:86vw!important;}
  .ss-ladder{flex-wrap:wrap;gap:14px;}
  .ss-rail{display:none;}
  .ss-step{grid-template-columns:48px 1fr;}
  .ss-detail{grid-column:2;justify-self:start;}
  .ss-paper{padding:24px;}
}
"""

_URDU_CSS = """
/* v11: Urdu mode uses Noto Nastaliq Urdu throughout, with room for its
   tall ascenders/descenders so labels, buttons and cards do not clip. */
html,body,.stApp,h1,h2,h3,h4,[data-testid="stMarkdownContainer"] p,
[data-testid="stMarkdownContainer"] li,label,[data-testid="stWidgetLabel"] p,
.stButton>button,.stButton>button p,.stDownloadButton>button,
.stDownloadButton>button p,.stLinkButton>a,.stLinkButton>a p,
.stTextArea textarea,.stTextInput input,.stSelectbox div[data-baseweb="select"]>div,
.stTabs [data-baseweb="tab"],[data-testid="stAlert"] p,
[data-testid="stChatMessage"] p,[data-testid="stExpander"] summary p,
.stCheckbox label p,[data-testid="stRadio"] label p,
.ss-hero .ss-sub,.ss-supported,.ss-chip,.ss-card,.ss-card-title,.ss-card-body,
.ss-guide-head p,.ss-stop-label,.ss-step-label,.ss-detail,.ss-sidebar-note,
.card,.badge,.tl-body p,.agent,.agent small,.stepper-title,.step-row strong,
.step-chip,.small,.agentcard p,.guide-empty,.ss-cat-heading,.ss-cat-name,
.ss-cat-example,.ss-cat-path,.ss-privacy,.ss-tone-label,.ss-step-item,.ss-footer{
  font-family:'Plus Jakarta Sans','Noto Nastaliq Urdu',sans-serif!important;
  letter-spacing:0!important;
}
[data-testid="stMain"] h1,[data-testid="stMain"] h2,[data-testid="stMain"] h3,
[data-testid="stMain"] h4,[data-testid="stMarkdownContainer"] p,
[data-testid="stMarkdownContainer"] li,label,[data-testid="stWidgetLabel"] p,
.ss-hero,.ss-card,.card,.guide-empty,.ss-footer,.ss-privacy,.ss-tone-label,
.ss-cat-heading,.ss-cat-name,.ss-cat-example,.ss-cat-path{
  direction:rtl!important;text-align:right!important;
}
[data-testid="stMarkdownContainer"] p,[data-testid="stMarkdownContainer"] li,
.ss-card-body,.card,.tl-body p,.agentcard p,.guide-empty,.ss-guide-head p{
  line-height:2.15!important;padding-block:.12em;
}
h1{line-height:1.85!important;padding-block:.12em;}
h2,h3,h4{line-height:1.95!important;padding-block:.12em;}
label,[data-testid="stWidgetLabel"] p,.ss-tone-label,.ss-cat-heading{
  line-height:2!important;padding-block:.14em;
}
.stCaption,[data-testid="stCaptionContainer"],[data-testid="stCaptionContainer"] p,
.ss-supported,.ss-privacy,.ss-footer,.small,.agent small{
  line-height:2.05!important;padding-block:.12em;
}
.ss-hero .ss-sub{line-height:2.15!important;padding-block:.14em;}
.ss-chip,.badge,.step-chip,.ss-detail{line-height:1.95!important;padding-top:12px!important;padding-bottom:12px!important;}
.stButton>button,.stDownloadButton>button,.stLinkButton>a{
  min-height:74px!important;height:auto!important;line-height:1.95!important;
  padding:16px 22px!important;overflow:visible!important;
}
.stButton>button p,.stDownloadButton>button p,.stLinkButton>a p{
  line-height:1.95!important;padding-block:.1em;overflow:visible!important;
}
[class*="st-key-tone_"] button,[class*="st-key-run_complaint"] button,
[class*="st-key-demo_home"] button,[class*="st-key-category_"] button,
[class*="st-key-guide_"][class*="_quick_"] button,
[class*="st-key-open_guide_home"] button{
  min-height:76px!important;height:auto!important;padding-top:16px!important;padding-bottom:16px!important;
}
[data-testid="stSidebar"] .stButton>button{
  min-height:74px!important;text-align:right!important;justify-content:flex-end!important;
}
[data-testid="stSidebar"] .stButton>button>div{
  justify-content:flex-end!important;text-align:right!important;
}
[data-testid="stSidebar"] .stButton>button p{
  text-align:right!important;line-height:1.95!important;
}
[data-testid="stSidebar"] [data-testid="stRadio"] label{min-height:64px;padding-block:14px;}
.ss-sidebar-note{line-height:2.05!important;text-align:right;}
.stTextArea textarea{
  direction:rtl!important;text-align:right!important;line-height:2.15!important;
  min-height:220px!important;padding:26px 22px!important;
}
.stTextInput input{
  direction:rtl!important;text-align:right!important;line-height:2!important;
  min-height:74px!important;height:auto!important;padding:16px 18px!important;
}
.stTextInput>div,.stTextInput>div>div,.stTextInput .react-aria-TextField,
.stTextInput .react-aria-TextField>div,.stTextInput div[data-baseweb="input"]{
  min-height:74px!important;height:auto!important;
}
.stTextArea textarea::placeholder,.stTextInput input::placeholder{
  font-family:'Plus Jakarta Sans','Noto Nastaliq Urdu',sans-serif!important;line-height:2!important;
}
[data-testid="stChatMessage"]{padding-top:18px;padding-bottom:18px;}
[data-testid="stChatMessage"] p{line-height:2.15!important;text-align:right;direction:rtl;padding-block:.12em;}
.stTabs [data-baseweb="tab"]{min-height:74px;line-height:1.95!important;padding-block:16px;}
[data-testid="stExpander"] summary{min-height:74px;padding-block:14px;}
[data-testid="stExpander"] summary p{line-height:1.95!important;text-align:right;direction:rtl;}
.stCheckbox label,.stRadio label,[data-testid="stRadio"] label{min-height:64px;}
.stCheckbox label p,[data-testid="stRadio"] label p{line-height:2!important;padding-block:.1em;}
.ss-cat-example{min-height:0!important;line-height:2.05!important;padding-block:.12em;}
.ss-cat-name,.ss-cat-path{line-height:2!important;padding-block:.12em;}
[class*="st-key-catcard_"]{padding-top:30px;padding-bottom:30px;}
.ss-steps{direction:rtl;}
.ss-step-item{line-height:2!important;padding-block:.1em;}
.ss-stop-label,.ss-step-label{line-height:2!important;padding-block:.1em;}
.ss-ladder{direction:rtl;}
"""


def _build_css(language: str = "roman") -> str:
    root = ":root{" + "".join(
        f"--{name}:{value};" for name, value in TOKENS.items()) + "}"
    css = FONT_IMPORT + root + _STATIC_CSS
    if language == "ur":
        css += _URDU_CSS
    return css


def inject_theme(language: str = "roman") -> None:
    """Apply the frozen theme; Urdu mode uses Noto Nastaliq Urdu."""
    st.markdown(f"<style>{_build_css(language)}</style>",
                unsafe_allow_html=True)


def show(markup: str) -> None:
    st.markdown(markup, unsafe_allow_html=True)


_TONES = {"neutral", "primary", "amber", "accent", "coral", "error",
          "success", "sky", "violet"}


def chip_html(text: str, tone: str = "neutral") -> str:
    tone = tone if tone in _TONES else "neutral"
    return f'<span class="ss-chip {tone}">{html.escape(text)}</span>'


def mode_badge_html(llm_on: bool) -> str:
    if llm_on:
        return chip_html("✓ LLM mode: live", "success")
    return chip_html("Fallback template mode (LLM available nahi)", "neutral")


def mask_badge_html(masked_count: int) -> str:
    if masked_count <= 0:
        return chip_html("PII masking ON", "neutral")
    return chip_html(f"✓ {masked_count} sensitive details chhupayi gayin", "success")


def rail_icon_html(size: int = 54, on_dark: bool = False) -> str:
    """Rail mark: done navy/cream, active magenta, pending empty."""
    done = "#F4EFE6" if on_dark else "#1B2A5C"
    rail = "rgba(244,239,230,.45)" if on_dark else "#CFC4B0"
    pending_fill = "transparent" if on_dark else "#FFFFFF"
    pending_stroke = "#F4EFE6" if on_dark else "#4A5675"
    return f"""
    <svg width="{size}" height="{max(28, int(size * .52))}" viewBox="0 0 120 62"
         role="img" aria-label="Shikayat Saathi rail mark">
      <line x1="18" y1="31" x2="102" y2="31" stroke="{rail}" stroke-width="6" stroke-linecap="round"/>
      <line x1="18" y1="31" x2="60" y2="31" stroke="{done}" stroke-width="6" stroke-linecap="round"/>
      <circle cx="18" cy="31" r="11" fill="{done}"/>
      <circle cx="60" cy="31" r="13" fill="#B5176B"/>
      <circle cx="60" cy="31" r="20" fill="none" stroke="rgba(181,23,107,.35)" stroke-width="4"/>
      <circle cx="102" cy="31" r="11" fill="{pending_fill}" stroke="{pending_stroke}" stroke-width="4"/>
    </svg>
    """


def guide_mascot_html(size: int = 86, on_dark: bool = False) -> str:
    return rail_icon_html(size, on_dark=on_dark)


def hero_html(
    title: str,
    subtitle: str,
    chips: Iterable[str] = (),
    ladder: Sequence[str] | None = None,
    active: int = 0,
) -> str:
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
    tone_class = tone if tone in {"primary", "amber", "accent", "coral", "error"} else ""
    return (
        f'<div class="ss-card {tone_class}">'
        f'<div class="ss-card-title">{html.escape(title)}</div>'
        f'<div class="ss-card-body">{body_html}</div></div>'
    )


def ladder_html(labels: Sequence[str], active: int) -> str:
    """Escalation rail. Done is navy; current station is magenta."""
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
    cls = "ss-paper ss-urdu" if urdu else "ss-paper"
    return f'<div class="{cls}">{html.escape(text)}</div>'


def category_picker(
    categories: Mapping[str, tuple[str, str]],
) -> str | None:
    """Legacy helper; v9 home renders category cards in app.py instead."""
    clicked: str | None = None
    columns = st.columns(len(categories))
    for column, (key, (label, description)) in zip(columns, categories.items()):
        with column:
            if st.button(label, key=f"cat_{key}", width="stretch"):
                clicked = key
            st.caption(description)
    return clicked
