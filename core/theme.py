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
    "bg": "#06110D",         # sab se gehra background (ink-green)
    "surface": "#0C1D17",    # sidebar aur panels
    "card": "#12291F",       # cards
    "border": "#24503F",     # outlines
    "text": "#F2F8F5",       # main text (off-white)
    "text-mid": "#C3D6CC",   # secondary text
    "text-low": "#93AFA1",   # captions
    "primary": "#2EE6A8",    # emerald: done, success, primary button
    "primary-deep": "#0F6B4F",
    "amber": "#FFB84D",      # active / escalation / attention
    "coral": "#FF7A7A",      # error, threat flag
    "sky": "#62CCFF",        # info, rule-based nodes
    "violet": "#B49BFF",     # tool nodes
    "paper": "#EFEBDD",      # letter preview (warm, bright nahi)
}

FONT_IMPORT = (
    "@import url('https://fonts.googleapis.com/css2?"
    "family=Bricolage+Grotesque:wght@600;700;800"
    "&family=Figtree:wght@400;500;700"
    "&family=Noto+Nastaliq+Urdu:wght@400;700&display=swap');"
)

_STATIC_CSS = """
html, body, .stApp { font-family:'Figtree', system-ui, 'Segoe UI', sans-serif; }
.stApp {
  background:
    radial-gradient(900px 480px at 8% -8%, rgba(46,230,168,.13), transparent 62%),
    var(--bg);
  color: var(--text);
}
h1, h2, h3, .ss-display {
  font-family:'Bricolage Grotesque','Figtree',system-ui,sans-serif;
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

/* letter preview: warm paper, pure white nahi (dark room mein glare) */
.ss-paper {
  background: var(--paper); color:#1A1A17; border-radius:6px 6px 16px 16px; padding:2rem 2.4rem;
  font-family: Georgia,'Times New Roman',serif; font-size:1.14rem; line-height:1.7;
  box-shadow:0 18px 50px rgba(0,0,0,.55); white-space:pre-wrap;
}
.ss-paper.ss-urdu { font-family:'Noto Nastaliq Urdu',serif; direction:rtl; text-align:right; line-height:2.4; font-size:1.25rem; white-space:pre-wrap; }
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
