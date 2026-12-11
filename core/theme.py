"""
theme.py - Shikayat Saathi ka dark-room / projector theme (Streamlit).

Design idea (ek line mein):
    "Shikayat ek raasta hai": user ki baat -> sahi authority tak. Isi liye poori app
    mein ek hi visual motif hai: ek rail (line) jis par stations hain. Hero mein bhi,
    escalation ladder mein bhi, aur live pipeline mein bhi.

Kaise use karein (har page ke top par):
    from core.theme import inject_theme, show, hero_html
    inject_theme()
    show(hero_html("Shikayat Saathi", "Aap ki shikayat, sahi jagah tak."))

Note: sab dynamic text html.escape se guzarta hai, taake user ka likha hua text
HTML/JS ki tarah na chal jaye (XSS se bachao).
"""
from __future__ import annotations

import html
from typing import Iterable, Mapping, Sequence

import streamlit as st

# ---------------------------------------------------------------------------
# 1) PALETTE (dark room / projector ke liye)
# ---------------------------------------------------------------------------
# Rules: pure black nahi (projector par washed-out lagta hai), pure white text nahi
# (glare), body text high contrast, accent sirf do: emerald = "ho gaya / sahi",
# amber = "abhi yahan / dhyan do".
PALETTE: dict[str, str] = {
    # v6: warm beige + deep navy + vivid blue + magenta. Green is NOT dominant.
    "bg": "#F7EFE3", "surface": "#FFFDF8", "card": "#FFFFFF",
    "border": "#E3D5C2", "text": "#17203A", "text-mid": "#43506B",
    "text-low": "#68758F", "primary": "#245BFF", "primary-deep": "#172A6B",
    "amber": "#E8871E", "coral": "#D6455B", "sky": "#1488D8",
    "violet": "#8B3DFF", "magenta": "#D61C8C", "paper": "#FFFDF5",
}

# English: Inter (same family as Pakistan AQI v11) with Bricolage display.
# Urdu: Noto Nastaliq Urdu 400/600/700, exactly as Pakistan AQI app v11.
FONT_IMPORT = (
    "@import url('https://fonts.googleapis.com/css2?"
    "family=Fraunces:opsz,wght@9..144,700;9..144,900"
    "&family=Inter:wght@400;500;600;700;800;900"
    "&family=Noto+Nastaliq+Urdu:wght@400;600;700&display=swap');"
)

_STATIC_CSS = """
html, body, .stApp { font-family:'Inter', system-ui, 'Segoe UI', sans-serif; }
.stApp {
  background:
    radial-gradient(900px 480px at 8% -8%, rgba(46,230,168,.13), transparent 62%),
    var(--bg);
  color: var(--text);
}
h1, h2, h3, .ss-display {
  font-family:'Fraunces','Inter',system-ui,serif;
  letter-spacing:-.01em; color: var(--text);
}
[data-testid="stMarkdownContainer"] p { font-size:1.12rem; line-height:1.65; color: var(--text-mid); }
.stCaption, [data-testid="stCaptionContainer"] { color: var(--text-low) !important; font-size:.98rem !important; }

/* chrome: footer aur toolbar chhupao, header ko transparent rakho (sidebar toggle bachane ke liye) */
footer, #MainMenu, [data-testid="stToolbar"] { visibility:hidden; height:0; }
header[data-testid="stHeader"] { background:transparent; }

[data-testid="stSidebar"] { background: var(--surface); border-right:1px solid var(--border); }
[data-testid="stSidebar"] * { color: var(--text-mid); }

/* buttons */
.stButton > button, .stDownloadButton > button {
  border-radius:12px; border:1.5px solid var(--border); background: var(--card);
  color: var(--text); font-weight:700; font-size:1.05rem; padding:.7rem 1.2rem;
}
.stButton > button:hover, .stDownloadButton > button:hover { border-color: var(--primary); color: var(--text); }
.stButton > button[kind="primary"], .stButton > button[data-testid="stBaseButton-primary"] {
  background: var(--primary); color:#04120C; border-color: var(--primary);
}
:focus-visible { outline:3px solid var(--amber) !important; outline-offset:2px; }

/* inputs */
.stTextArea textarea, .stTextInput input {
  background: var(--card) !important; color: var(--text) !important;
  border:1.5px solid var(--border) !important; border-radius:14px !important; font-size:1.12rem !important;
}
.stTextArea textarea:focus, .stTextInput input:focus { border-color: var(--primary) !important; }

/* hero: asymmetric radius, ek hi memorable cheez = rail */
.ss-hero {
  padding:2.6rem 2.4rem 2.2rem; border-radius:30px 30px 30px 6px;
  background: linear-gradient(135deg,#0E3326 0%,#0A2019 72%);
  border:1px solid var(--border); margin-bottom:1.2rem;
}
.ss-hero h1 { font-size:3.3rem; line-height:1.04; margin:0 0 .7rem; font-weight:800; }
.ss-hero .ss-sub { font-size:1.28rem; color: var(--text-mid); max-width:46rem; line-height:1.55; }

/* chips */
.ss-chip {
  display:inline-block; padding:.28rem .85rem; border-radius:999px; font-weight:600; font-size:.97rem;
  border:1px solid var(--border); color: var(--text); background: rgba(255,255,255,.04); margin:.25rem .4rem .25rem 0;
}
.ss-chip.primary { color: var(--primary); border-color: rgba(46,230,168,.55); }
.ss-chip.amber { color: var(--amber); border-color: rgba(255,184,77,.55); }
.ss-chip.coral { color: var(--coral); border-color: rgba(255,122,122,.55); }
.ss-chip.sky { color: var(--sky); border-color: rgba(98,204,255,.55); }
.ss-chip.violet { color: var(--violet); border-color: rgba(180,155,255,.55); }

/* cards */
.ss-card { background: var(--card); border:1px solid var(--border); border-radius:18px; padding:1.1rem 1.3rem; color: var(--text); margin-bottom:.8rem; }
.ss-card-title { font-weight:700; font-size:1.18rem; margin-bottom:.4rem; color: var(--text); }
.ss-card-body { color: var(--text-mid); font-size:1.05rem; line-height:1.55; }
.ss-card.amber { border-left:6px solid var(--amber); }
.ss-card.primary { border-left:6px solid var(--primary); }
.ss-card.coral { border-left:6px solid var(--coral); }

/* rail / ladder: hero + escalation ladder dono yahi use karte hain */
.ss-ladder { display:flex; align-items:center; margin:1.3rem 0 .4rem; }
.ss-stop { display:flex; flex-direction:column; align-items:center; gap:.55rem; min-width:7.5rem; text-align:center; }
.ss-dot { width:22px; height:22px; border-radius:50%; border:3px solid var(--border); background: var(--bg); }
.ss-stop.done .ss-dot { background: var(--primary); border-color: var(--primary); }
.ss-stop.active .ss-dot { background: var(--amber); border-color: var(--amber); box-shadow:0 0 0 7px rgba(255,184,77,.22); }
.ss-stop-label { font-size:1.02rem; font-weight:700; color: var(--text-mid); }
.ss-stop.active .ss-stop-label { color: var(--amber); }
.ss-stop.done .ss-stop-label { color: var(--primary); }
.ss-rail { flex:1; height:4px; background: var(--border); border-radius:2px; min-width:2.5rem; margin-bottom:1.7rem; }
.ss-rail.done { background: var(--primary); }

/* live pipeline: yahi wo ek jagah hai jahan motion hai */
.ss-pipe { display:grid; gap:.55rem; }
.ss-step { display:grid; grid-template-columns:2.2rem 1fr auto; align-items:center; gap:.8rem;
  padding:.75rem 1.05rem; border-radius:14px; border:1px solid var(--border); background: var(--surface); }
.ss-mark { font-size:1.25rem; text-align:center; font-weight:800; color: var(--text-low); }
.ss-step-label { font-size:1.08rem; font-weight:600; color: var(--text); }
.ss-step.pending { opacity:.62; }
.ss-step.done { border-color: rgba(46,230,168,.45); }
.ss-step.done .ss-mark { color: var(--primary); }
.ss-step.active { border-color: var(--amber); background:#241C0C; animation: ss-pulse 1.4s ease-in-out infinite; }
.ss-step.active .ss-mark { color: var(--amber); }
.ss-detail { font-size:.97rem; padding:.18rem .65rem; border-radius:8px; background: rgba(46,230,168,.12); color: var(--primary); font-weight:600; }
@keyframes ss-pulse { 0%,100% { box-shadow:0 0 0 0 rgba(255,184,77,0); } 50% { box-shadow:0 0 22px 2px rgba(255,184,77,.35); } }
@media (prefers-reduced-motion: reduce) { .ss-step.active { animation:none; } }

/* v5 playful layer: lively, but still projector-readable */
.ss-hero { position:relative; overflow:hidden; }
.ss-hero::before {
  content:""; position:absolute; inset:-45% -15% auto auto; width:430px; height:430px;
  border-radius:50%; pointer-events:none;
  background:radial-gradient(circle, rgba(255,184,77,.34), rgba(98,204,255,.14) 48%, transparent 70%);
  animation:ss-float 7s ease-in-out infinite;
}
.ss-hero h1 {
  background:linear-gradient(92deg,#F2F8F5 0%,#2EE6A8 48%,#FFB84D 100%);
  -webkit-background-clip:text; background-clip:text; color:transparent;
  position:relative; z-index:1;
}
.ss-hero .ss-sub, .ss-hero .ss-ladder, .ss-hero div { position:relative; z-index:1; }
@keyframes ss-float { 0%,100% { transform:translateY(0) scale(1); } 50% { transform:translateY(18px) scale(1.05); } }
.ss-mascot { filter:drop-shadow(0 14px 24px rgba(0,0,0,.38)); animation:ss-bob 3.6s ease-in-out infinite; }
@keyframes ss-bob { 0%,100% { transform:translateY(0) rotate(-1deg); } 50% { transform:translateY(-7px) rotate(1.5deg); } }
.ss-guide-card {
  border:1px solid rgba(98,204,255,.48); border-radius:24px; padding:1.15rem 1.25rem;
  background:linear-gradient(135deg,rgba(46,230,168,.14),rgba(98,204,255,.10) 52%,rgba(180,155,255,.14));
  box-shadow:0 18px 42px rgba(0,0,0,.28); margin:.4rem 0 1rem;
}
.ss-guide-head { display:flex; align-items:center; gap:1rem; }
.ss-guide-head h3 { margin:.1rem 0 .25rem; font-size:1.55rem; }
.ss-guide-head p { margin:0; color:var(--text-mid); line-height:1.55; }
.ss-sparkles { color:var(--amber); letter-spacing:.35em; font-weight:900; }
.stButton > button { transition:transform .16s ease, border-color .16s ease, box-shadow .16s ease; }
.stButton > button:hover { transform:translateY(-2px); box-shadow:0 12px 26px rgba(0,0,0,.28); }
[data-testid="stChatMessage"] {
  border:1px solid var(--border); border-radius:18px; background:rgba(18,41,31,.72);
  padding:.35rem .65rem; margin-bottom:.55rem;
}
@media (prefers-reduced-motion: reduce) {
  .ss-hero::before, .ss-mascot { animation:none; }
  .stButton > button:hover { transform:none; }
}


/* v5 wide layout + strong typography + designed sidebar */
.block-container{
  max-width:min(1720px,97vw)!important;
  padding:1rem clamp(.7rem,1.6vw,2rem) 2.6rem!important;
}
[data-testid="stAppViewContainer"]{overflow-x:hidden;}
[data-testid="stSidebar"]{
  min-width:330px!important;max-width:380px!important;width:clamp(330px,22vw,380px)!important;
}
[data-testid="stSidebar"] > div:first-child{padding:1.1rem 1rem 1.4rem;}
[data-testid="stSidebar"] [data-testid="stRadio"] label{
  display:flex;align-items:center;gap:.55rem;width:100%;box-sizing:border-box;
  padding:.72rem .85rem;margin:.28rem 0;border:1px solid transparent;border-radius:14px;
  font-weight:800;font-size:1.02rem;line-height:1.25;cursor:pointer;
  transition:transform .15s ease,background .15s ease,border-color .15s ease;
}
[data-testid="stSidebar"] [data-testid="stRadio"] label:hover{
  transform:translateX(3px);background:rgba(46,230,168,.09);border-color:rgba(46,230,168,.35);
}
[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked){
  background:linear-gradient(92deg,rgba(46,230,168,.24),rgba(98,204,255,.16));
  border-color:rgba(46,230,168,.65);color:#fff;
  box-shadow:0 10px 24px rgba(0,0,0,.24);
}
.ss-sidebar-brand{
  border:1px solid rgba(98,204,255,.45);border-radius:22px;padding:1rem;
  background:linear-gradient(145deg,rgba(46,230,168,.16),rgba(98,204,255,.10),rgba(180,155,255,.14));
  margin-bottom:1rem;
}
.ss-sidebar-brand h2{font-size:1.75rem;line-height:1.05;margin:.35rem 0 .3rem;}
.ss-sidebar-brand p{margin:0;color:var(--text-mid);line-height:1.5;font-weight:600;}
.ss-sidebar-note{
  border:1px solid var(--border);border-radius:16px;padding:.85rem .95rem;
  background:rgba(255,255,255,.035);color:var(--text-mid);line-height:1.55;font-size:.98rem;
}
h1{font-size:clamp(2.35rem,4.6vw,4.4rem)!important;line-height:1.02!important;font-weight:800!important;}
h2{font-size:clamp(1.65rem,2.5vw,2.35rem)!important;line-height:1.12!important;font-weight:800!important;}
h3{font-size:clamp(1.28rem,1.8vw,1.65rem)!important;line-height:1.2!important;font-weight:800!important;}
[data-testid="stMarkdownContainer"] p{font-size:clamp(1rem,1.05vw,1.13rem);line-height:1.62;}
.stButton > button,.stDownloadButton > button,.stLinkButton > a{
  min-height:3rem;white-space:normal!important;line-height:1.25!important;
  font-family:'Inter',system-ui,sans-serif!important;font-weight:800!important;
}
[data-testid="stMetricValue"]{font-size:clamp(1.55rem,2.4vw,2.3rem)!important;font-weight:900!important;}
[data-testid="stMetricLabel"]{font-size:1rem!important;font-weight:800!important;}
.ss-hero{padding:clamp(1.45rem,3vw,2.7rem)!important;margin-bottom:1rem!important;}
.ss-hero h1{font-size:clamp(2.7rem,5.2vw,4.8rem)!important;}
.ss-hero .ss-sub{font-size:clamp(1.08rem,1.45vw,1.34rem)!important;max-width:58rem!important;}
.ss-guide-card{padding:clamp(.95rem,1.8vw,1.35rem)!important;}
.ss-guide-head{flex-wrap:wrap;}
.ss-guide-head > div{min-width:min(100%,280px);flex:1;}
.ss-urdu-text,.urdu-text{
  font-family:'Noto Nastaliq Urdu',serif!important;direction:rtl;text-align:right;
  line-height:2.25!important;font-size:1.18rem;
}
@media(max-width:1100px){
  [data-testid="stSidebar"]{min-width:300px!important;width:320px!important;}
  .block-container{max-width:98vw!important;padding-inline:.65rem!important;}
}
@media(max-width:760px){
  [data-testid="stSidebar"]{min-width:270px!important;width:86vw!important;}
  .ss-hero{border-radius:22px!important;}
  .ss-ladder{flex-wrap:wrap;gap:.6rem;}
  .ss-rail{display:none;}
}

/* letter preview: warm paper, pure white nahi (dark room mein glare) */
.ss-paper {
  background: var(--paper); color:#1A1A17; border-radius:6px 6px 16px 16px; padding:2rem 2.4rem;
  font-family: Georgia,'Times New Roman',serif; font-size:1.14rem; line-height:1.7;
  box-shadow:0 18px 50px rgba(0,0,0,.55); white-space:pre-wrap;
}
.ss-paper.ss-urdu { font-family:'Noto Nastaliq Urdu',serif; direction:rtl; text-align:right; line-height:2.4; font-size:1.25rem; white-space:pre-wrap; }

/* ================= v6 spacious premium redesign ================= */
.stApp{background:radial-gradient(900px 520px at 92% -10%,rgba(214,28,140,.13),transparent 62%),radial-gradient(820px 520px at -8% 0%,rgba(36,91,255,.14),transparent 60%),var(--bg);color:var(--text);}
.block-container{max-width:min(1380px,96vw)!important;padding:1.4rem clamp(1rem,2.4vw,2.6rem) 3.2rem!important;}
[data-testid="stMarkdownContainer"] p{color:var(--text-mid);font-size:1.08rem;line-height:1.65;}
.stCaption,[data-testid="stCaptionContainer"]{color:#43506B!important;font-size:.98rem!important;}
[data-testid="stSidebar"]{background:linear-gradient(180deg,#141B38,#1D2A5C 58%,#2A1B4D);border-right:none;min-width:300px!important;max-width:340px!important;width:320px!important;}
[data-testid="stSidebar"] *{color:#EEF1FF;}
[data-testid="stSidebar"] [data-testid="stRadio"] label{padding:.78rem .95rem;border-radius:14px;font-size:1.05rem;font-weight:750;}
[data-testid="stSidebar"] [data-testid="stRadio"] label:hover{background:rgba(255,255,255,.10);border-color:rgba(255,255,255,.28);}
[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked){background:linear-gradient(92deg,#245BFF,#D61C8C);border-color:transparent;color:#fff;box-shadow:0 12px 28px rgba(214,28,140,.35);}
.ss-sidebar-brand{background:rgba(255,255,255,.08);border:1px solid rgba(255,255,255,.18);}
.ss-sidebar-brand h2{color:#fff;font-family:'Fraunces',serif;font-size:2rem;}
.ss-sidebar-brand p{color:#D9DEFF;}
.ss-sidebar-note{background:rgba(255,255,255,.07);border-color:rgba(255,255,255,.16);color:#D9DEFF;}
.ss-hero{background:linear-gradient(118deg,#172A6B 0%,#245BFF 52%,#8B3DFF 82%,#D61C8C 118%);border:none;border-radius:34px;padding:clamp(2rem,4vw,3.4rem);box-shadow:0 28px 60px rgba(23,42,107,.28);margin-bottom:1.4rem;}
.ss-hero::before{background:radial-gradient(circle,rgba(255,255,255,.34),transparent 68%);}
.ss-hero h1{font-family:'Fraunces',serif;font-size:clamp(3.4rem,6.4vw,5.9rem)!important;line-height:.98;background:linear-gradient(92deg,#FFF7E8,#FFD166 46%,#FF7AC3);-webkit-background-clip:text;background-clip:text;color:transparent;text-shadow:none;}
.ss-hero .ss-sub{color:#EEF1FF;font-size:clamp(1.14rem,1.6vw,1.38rem);max-width:52rem;line-height:1.62;font-weight:560;}
.ss-hero .ss-chip{background:rgba(255,255,255,.16);border-color:rgba(255,255,255,.42);color:#fff;font-size:1rem;padding:.42rem .95rem;}
.ss-hero .ss-stop-label{color:#D9DEFF;font-size:1.02rem;}
.ss-hero .ss-stop.active .ss-stop-label{color:#FFD166;}
.ss-hero .ss-dot{border-color:rgba(255,255,255,.55);background:transparent;}
.ss-hero .ss-stop.active .ss-dot{background:#FFD166;border-color:#FFD166;box-shadow:0 0 0 8px rgba(255,209,102,.25);}
.ss-hero .ss-rail{background:rgba(255,255,255,.32);}
.ss-chip{background:#fff;border-color:var(--border);color:var(--text);font-size:1rem;padding:.42rem .95rem;box-shadow:0 4px 14px rgba(23,32,58,.06);}
.ss-chip.primary{color:#245BFF;border-color:#B9C9FF;background:#EEF3FF;}
.ss-chip.amber{color:#9A5600;border-color:#F2CF9A;background:#FFF4E0;}
.ss-chip.sky{color:#0B6FA8;border-color:#B9E2F7;background:#EDF7FE;}
.ss-chip.violet{color:#6D28D9;border-color:#DDC7FF;background:#F5EEFF;}
.ss-card{background:#fff;border-color:var(--border);box-shadow:0 10px 28px rgba(23,32,58,.07);border-radius:20px;padding:1.25rem 1.4rem;}
.ss-card-body{color:var(--text-mid);font-size:1.06rem;}
.stButton>button,.stDownloadButton>button,.stLinkButton>a{background:#fff;border:1.5px solid #D9DEEF;color:var(--text);border-radius:16px;min-height:3.35rem;font-size:1.06rem;padding:.78rem 1.15rem;box-shadow:0 6px 18px rgba(23,32,58,.07);}
.stButton>button:hover{border-color:#D61C8C;color:#172A6B;box-shadow:0 14px 30px rgba(214,28,140,.18);}
.stButton>button[kind="primary"],.stButton>button[data-testid="stBaseButton-primary"],.stFormSubmitButton>button[kind="primary"]{background:linear-gradient(92deg,#245BFF,#D61C8C)!important;color:#fff!important;border:none!important;font-size:1.14rem;box-shadow:0 16px 34px rgba(36,91,255,.32);}
.stTextArea textarea,.stTextInput input{background:#fff!important;color:var(--text)!important;border:2px solid #D9DEEF!important;border-radius:18px!important;font-size:1.14rem!important;line-height:1.55!important;padding:1rem!important;}
.stTextArea textarea:focus,.stTextInput input:focus{border-color:#D61C8C!important;box-shadow:0 0 0 4px rgba(214,28,140,.14);}
.ss-guide-card{background:linear-gradient(135deg,#EEF3FF,#FFF0F8);border:1px solid #E4C7E8;box-shadow:0 16px 38px rgba(23,32,58,.10);}
.ss-guide-head p{color:var(--text-mid);}
[data-testid="stChatMessage"]{background:#fff;border-color:var(--border);box-shadow:0 6px 18px rgba(23,32,58,.06);font-size:1.06rem;}
.ss-step{background:#fff;border-color:var(--border);}
.ss-step.done{border-color:#B9C9FF}.ss-step.done .ss-mark{color:#245BFF}
.ss-step.active{background:#FFF4E0;border-color:#E8871E}.ss-step.active .ss-mark{color:#E8871E}
.ss-detail{background:#EEF3FF;color:#245BFF;}
.ss-paper{box-shadow:0 18px 44px rgba(23,32,58,.16);}
@media(max-width:900px){.block-container{max-width:98vw!important;padding-inline:.8rem!important;}[data-testid="stSidebar"]{min-width:270px!important;width:84vw!important;}}

/* v6 contrast fixes from screenshot QA */
.stButton>button p,.stDownloadButton>button p,.stLinkButton>a p{color:inherit!important;font-weight:800!important;}
.stButton>button{color:#17203A!important;}
.stButton>button[kind="primary"],.stButton>button[data-testid="stBaseButton-primary"]{color:#fff!important;}
[data-testid="stSidebar"] [data-testid="stRadio"] label p{color:#EEF1FF!important;font-size:1.05rem!important;font-weight:750!important;}
[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) p{color:#fff!important;}
[data-testid="stSidebar"] .stButton>button{color:#17203A!important;}
[data-testid="stSidebar"] .stButton>button[kind="primary"]{color:#fff!important;}
[data-testid="stSidebar"] .ss-chip{box-shadow:none;}


"""


def _build_css() -> str:
    """PALETTE se :root{--bg:...} variables banata hai aur static CSS ke saath jodta hai."""
    root = ":root{" + "".join(f"--{name}:{value};" for name, value in PALETTE.items()) + "}"
    return FONT_IMPORT + root + _STATIC_CSS


def inject_theme() -> None:
    """Poori app par CSS lagata hai. Har page ke top par ek baar call karo."""
    st.markdown(f"<style>{_build_css()}</style>", unsafe_allow_html=True)


def show(markup: str) -> None:
    """HTML string ko page par dikhata hai (unsafe_allow_html=True ka chhota wrapper)."""
    st.markdown(markup, unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# 2) Chhote HTML builders (strings return karte hain, khud render nahi karte)
# ---------------------------------------------------------------------------
_TONES = {"neutral", "primary", "amber", "coral", "sky", "violet"}


def chip_html(text: str, tone: str = "neutral") -> str:
    """Ek chhota rounded badge.
    text: dikhane wala text (escape hota hai). tone: rang ka naam (primary/amber/coral/sky/violet/neutral).
    """
    tone = tone if tone in _TONES else "neutral"
    return f'<span class="ss-chip {tone}">{html.escape(text)}</span>'


def mode_badge_html(llm_on: bool) -> str:
    """Demo ke waqt zaroori: batata hai LLM chal raha hai ya fallback template.
    llm_on: True agar asli LLM response aa raha hai, warna False.
    """
    if llm_on:
        return chip_html("LLM mode: live", "primary")
    return chip_html("Fallback template mode (LLM available nahi)", "amber")


def mask_badge_html(masked_count: int) -> str:
    """Privacy badge. masked_count: kitni sensitive cheezein LLM ko bhejne se pehle chhupayi gayi."""
    if masked_count <= 0:
        return chip_html("Koi sensitive detail nahi mili", "neutral")
    return chip_html(f"{masked_count} sensitive details chhupayi gayin", "sky")


def hero_html(title: str, subtitle: str, chips: Iterable[str] = (), ladder: Sequence[str] | None = None, active: int = 0) -> str:
    """Home ka bara hero block.
    title: bara heading. subtitle: ek-do line ki wazahat.
    chips: choti badges ka list (sirf wahi likho jo sach mein true ho).
    ladder: agar di jaye (jaise ["Helpline","Company","Regulator"]) to hero ke andar rail dikhta hai.
    active: ladder mein konsa station abhi highlight ho (0 se shuru).
    """
    chip_markup = "".join(chip_html(c, "primary") for c in chips)
    ladder_markup = ladder_html(ladder, active) if ladder else ""
    return (
        '<div class="ss-hero">'
        f'<h1>{html.escape(title)}</h1>'
        f'<div class="ss-sub">{html.escape(subtitle)}</div>'
        f'{ladder_markup}<div>{chip_markup}</div>'
        '</div>'
    )


def card_html(title: str, body_html: str, tone: str | None = None) -> str:
    """Ek card.
    title: escape hota hai. body_html: TRUSTED html hona chahiye (user text yahan seedha mat daalo,
    pehle html.escape karo). tone: left border ka rang (primary/amber/coral) ya None.
    """
    tone_class = tone if tone in {"primary", "amber", "coral"} else ""
    return (
        f'<div class="ss-card {tone_class}"><div class="ss-card-title">{html.escape(title)}</div>'
        f'<div class="ss-card-body">{body_html}</div></div>'
    )


def ladder_html(labels: Sequence[str], active: int) -> str:
    """Escalation ladder / rail.
    labels: stations ke naam (jaise ["Helpline","Formal complaint","Regulator"]).
    active: current station ka index. Isse pehle wale 'done' (green), active amber, baad wale grey.
    """
    parts: list[str] = []
    for i, label in enumerate(labels):
        state = "done" if i < active else "active" if i == active else ""
        parts.append(f'<div class="ss-stop {state}"><div class="ss-dot"></div><div class="ss-stop-label">{html.escape(label)}</div></div>')
        if i < len(labels) - 1:
            parts.append(f'<div class="ss-rail {"done" if i < active else ""}"></div>')
    return f'<div class="ss-ladder">{"".join(parts)}</div>'


# Tumhare graph ke node names (screenshot wale). Apne node names se match karo.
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
    """Live agent pipeline.
    steps: (node_key, label) ki list. active: abhi chal raha node ka key (ya None).
    done: un nodes ke keys jo ho chuke. details: node_key -> chhota result text
    (jaise {"intake": "K-Electric, Rs 900"}), step ke right par chip ban kar aata hai.
    """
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
        detail_markup = f'<span class="ss-detail">{html.escape(detail)}</span>' if detail else "<span></span>"
        rows.append(
            f'<div class="ss-step {state}"><div class="ss-mark">{mark}</div>'
            f'<div class="ss-step-label">{html.escape(label)}</div>{detail_markup}</div>'
        )
    return f'<div class="ss-pipe">{"".join(rows)}</div>'


def paper_html(text: str, urdu: bool = False) -> str:
    """Letter preview 'kaghaz' jaisa.
    text: letter ka text (escape hota hai). urdu: True ho to RTL + Nastaliq font lagta hai.
    """
    cls = "ss-paper ss-urdu" if urdu else "ss-paper"
    return f'<div class="{cls}">{html.escape(text)}</div>'


# ---------------------------------------------------------------------------
# 3) Interactive: clickable category cards
# ---------------------------------------------------------------------------
def category_picker(categories: Mapping[str, tuple[str, str]]) -> str | None:
    """Clickable category buttons dikhata hai; jo dabaya jaye uska key return karta hai (warna None).
    categories: {key: (button_label, chhoti_wazahat)}. Misal:
        {"electricity": ("Bijli", "Ghalat bill, meter, load shedding")}
    """
    clicked: str | None = None
    columns = st.columns(len(categories))
    for column, (key, (label, description)) in zip(columns, categories.items()):
        with column:
            if st.button(label, key=f"cat_{key}", width="stretch"):
                clicked = key
            st.caption(description)
    return clicked


# ---------------------------------------------------------------------------
# 4) Live stream ka namuna (graph.stream ke saath)
# ---------------------------------------------------------------------------
STREAM_EXAMPLE = '''
placeholder = st.empty()
done, details = set(), {}
placeholder.markdown(pipeline_html(active="safety_router"), unsafe_allow_html=True)

for update in graph.stream(initial_state, config, stream_mode="updates"):
    for node, output in update.items():
        if node.startswith("__"):      # "__interrupt__" jaisi internal keys skip karo
            continue
        done.add(node)
        details[node] = summarize(node, output)   # tumhara chhota function: 1 line ka result
    placeholder.markdown(pipeline_html(active=next_node_guess(done), done=done, details=details),
                         unsafe_allow_html=True)
'''


def guide_mascot_html(size: int = 86) -> str:
    """Friendly Saathi Guide mascot as inline SVG (no external image)."""
    return f"""
    <svg width="{size}" height="{size}" viewBox="0 0 120 120" role="img"
         aria-label="Saathi Guide mascot" class="ss-mascot">
      <defs>
        <linearGradient id="ssGuideBody" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stop-color="#2EE6A8"/>
          <stop offset=".55" stop-color="#62CCFF"/>
          <stop offset="1" stop-color="#B49BFF"/>
        </linearGradient>
        <linearGradient id="ssGuideHat" x1="0" y1="0" x2="1" y2="0">
          <stop offset="0" stop-color="#FFB84D"/>
          <stop offset="1" stop-color="#FF7A7A"/>
        </linearGradient>
      </defs>
      <circle cx="60" cy="63" r="43" fill="url(#ssGuideBody)"/>
      <path d="M24 47 Q60 8 96 47 Q60 34 24 47Z" fill="url(#ssGuideHat)"/>
      <circle cx="60" cy="25" r="8" fill="#FFB84D"/>
      <circle cx="45" cy="62" r="6" fill="#06110D"/>
      <circle cx="75" cy="62" r="6" fill="#06110D"/>
      <circle cx="47" cy="60" r="2" fill="#fff"/>
      <circle cx="77" cy="60" r="2" fill="#fff"/>
      <path d="M43 78 Q60 94 77 78" fill="none" stroke="#06110D"
            stroke-width="5" stroke-linecap="round"/>
      <circle cx="34" cy="74" r="6" fill="rgba(255,122,122,.55)"/>
      <circle cx="86" cy="74" r="6" fill="rgba(255,122,122,.55)"/>
      <path d="M91 72 Q108 62 104 45" fill="none" stroke="#2EE6A8"
            stroke-width="8" stroke-linecap="round"/>
      <circle cx="104" cy="43" r="7" fill="#FFB84D"/>
    </svg>
    """
