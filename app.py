"""Shikayat Saathi: consumer complaint escalation assistant.

Premium Streamlit UI over a LangGraph multi-agent workflow. Works without
any API key (deterministic template letter); with GROQ_API_KEY in .env the
English letter can be polished by the LLM. It never submits complaints and
is not legal advice.
"""
from __future__ import annotations

import difflib
import html
import json
import uuid
from datetime import date
from pathlib import Path
from typing import Any, Dict, List

import streamlit as st
from dotenv import load_dotenv
from langgraph.types import Command

from core import db
from core.evaluation import run_evaluation
from core.graph import build_graph
from core.diagram import show_diagram
from core.llm import llm_available
from core.guide import (answer_guide_localized, quick_replies_for,
                        welcome_for)
from core.theme import (category_picker, chip_html, guide_mascot_html, hero_html,
                        inject_theme, mask_badge_html, mode_badge_html,
                        paper_html, pipeline_html, show)
from core.presentation import (
    build_ics,
    build_printable_html,
    completeness_for,
    fact_rows,
    followup_schedule,
    mermaid_diagram,
    regenerate_case,
    whatsapp_share_url,
)
from core.report import DISCLAIMER, build_report
from core.state import initial_state

load_dotenv()

st.set_page_config(page_title="Shikayat Saathi", page_icon="🧭", layout="wide")

CSS = """
<style>
:root{--green:#0F6B4F;--amber:#F2A33A;--bg:#F7F8F5;--surface:#FFFFFF;--text:#1B2B27;}
html,body,[class*="css"]{font-family:'Inter',system-ui,sans-serif;color:var(--text);}
.stApp{background:var(--bg);}
#MainMenu,footer,header[data-testid="stHeader"]{visibility:hidden;height:0;}
.block-container{padding-top:1rem;padding-bottom:2.6rem;}
:focus-visible{outline:3px solid var(--amber)!important;outline-offset:2px;}
.hero{position:relative;overflow:hidden;border-radius:26px;color:#fff;padding:2.5rem 2.7rem 2.2rem;margin-bottom:1.25rem;background:radial-gradient(560px 300px at 88% -10%,rgba(242,163,58,.42),transparent 60%),radial-gradient(720px 380px at -10% 115%,rgba(46,158,107,.5),transparent 60%),linear-gradient(122deg,#073b2b 0%,#0F6B4F 52%,#12805c 100%);box-shadow:0 22px 48px rgba(15,107,79,.26);}
.hero::after{content:"";position:absolute;right:-70px;bottom:-125px;width:320px;height:320px;border-radius:50%;border:44px solid rgba(255,255,255,.08);}
.eyebrow{letter-spacing:.22em;font-size:.72rem;font-weight:800;text-transform:uppercase;color:#ffd97a;}
.hero h1{font-family:'Poppins',sans-serif;font-size:3.15rem;line-height:1.02;margin:.45rem 0 .6rem;}
.hero p{max-width:680px;font-size:1.06rem;line-height:1.58;opacity:.95;margin:0;}
.chips{margin-top:1.2rem;display:flex;gap:.55rem;flex-wrap:wrap;position:relative;z-index:1;}
.chip{background:rgba(255,255,255,.14);border:1px solid rgba(255,255,255,.3);padding:.38rem .8rem;border-radius:999px;font-size:.83rem;font-weight:700;}
.journey{display:flex;align-items:center;gap:.45rem;flex-wrap:wrap;margin:0 0 1.25rem;}
.jstep{display:flex;align-items:center;gap:.5rem;background:#fff;border:1px solid #dce8df;border-radius:999px;padding:.42rem .85rem .42rem .45rem;font-size:.86rem;font-weight:700;color:#123c2b;box-shadow:0 3px 10px rgba(15,107,79,.06);}
.jnum{width:24px;height:24px;border-radius:50%;display:grid;place-items:center;background:linear-gradient(135deg,var(--green),#2E9E6B);color:#fff;font-size:.78rem;}
.jarrow,.aarrow{color:#2E9E6B;font-weight:800;}
.catgrid{display:grid;grid-template-columns:repeat(3,1fr);gap:1rem;margin:.35rem 0 1.15rem;}
@media(max-width:760px){.catgrid{grid-template-columns:1fr}.hero{padding:1.7rem}.hero h1{font-size:2.25rem}.letter{padding:1.25rem!important}}
.catcard{border-radius:18px;padding:1.15rem 1.2rem;color:#fff;min-height:132px;box-shadow:0 14px 30px rgba(0,0,0,.14);}
.catcard h3{margin:.55rem 0 .25rem;font-size:1.12rem}.catcard p{margin:0;font-size:.9rem;line-height:1.45;opacity:.94;}
.cat-elec{background:linear-gradient(135deg,#7c4a03,#d97706 58%,#F2A33A);}
.cat-tele{background:linear-gradient(135deg,#123a7a,#2563eb 58%,#38bdf8);}
.cat-bank{background:linear-gradient(135deg,#3b1470,#7c3aed 58%,#c026d3);}
.card{border:1px solid #dce8df;border-radius:16px;padding:1.05rem 1.2rem;background:#fff;margin-bottom:.9rem;box-shadow:0 6px 18px rgba(15,107,79,.05);}
.card-soft{background:#eef7f2}.card-warn{background:#fff7e8;border-color:#f0d3a8;}
.letter{background:#fffdf7;border:1px solid #eadfc8;border-radius:8px;padding:2rem 2.2rem;box-shadow:0 16px 36px rgba(90,70,20,.12);font-family:Georgia,'Times New Roman',serif;font-size:1.02rem;line-height:1.72;color:#2b2620;white-space:pre-wrap;}
.urdu{font-family:'Noto Nastaliq Urdu',serif;direction:rtl;text-align:right;line-height:2.2;font-size:1.12rem;}
.letter-head{display:flex;justify-content:space-between;align-items:center;gap:.6rem;flex-wrap:wrap;margin-bottom:.7rem;}
.badge{display:inline-block;padding:.28rem .7rem;border-radius:999px;font-size:.78rem;font-weight:800;background:#E7F3EE;color:var(--green);border:1px solid #bfe0cd;}
.badge-warn{background:#fdf1e3;color:#92580a;border-color:#f0d3a8}.badge-amber{background:#fff3df;color:#8a5200;border-color:#f2cf9a;}
.timeline{margin:.6rem 0 1rem}.tl-item{display:flex;gap:1rem;position:relative;padding-bottom:1.3rem;}
.tl-item::before{content:"";position:absolute;left:15px;top:36px;bottom:0;width:2px;background:linear-gradient(#2E9E6B,#dce8df);}
.tl-item:last-child::before{display:none}.tl-dot{flex:0 0 32px;width:32px;height:32px;border-radius:50%;display:grid;place-items:center;font-weight:800;background:#E7F3EE;color:var(--green);border:2px solid #bfe0cd;z-index:1;}
.tl-active .tl-dot{background:linear-gradient(135deg,var(--green),#2E9E6B);color:#fff;border-color:var(--green);box-shadow:0 6px 16px rgba(15,107,79,.32);}
.tl-body h4{margin:.25rem 0}.tl-body p{margin:0;color:#40564a;line-height:1.5;}
.agentflow{display:flex;align-items:center;gap:.4rem;flex-wrap:wrap;margin:.4rem 0 1rem;}
.agent{background:linear-gradient(135deg,var(--green),#12805c);color:#fff;border-radius:12px;padding:.52rem .8rem;font-size:.84rem;font-weight:800;box-shadow:0 8px 18px rgba(15,107,79,.2);}
.agent small{display:block;font-weight:600;opacity:.86;font-size:.72rem;}
.stepper{background:#fff;border:1px solid #dce8df;border-radius:18px;padding:1rem 1.15rem;margin:.8rem 0;box-shadow:0 8px 22px rgba(15,107,79,.07);}
.step-row{display:flex;gap:.7rem;align-items:flex-start;padding:.48rem 0;border-bottom:1px solid #eef3ef}.step-row:last-child{border-bottom:none;}
.step-icon{flex:0 0 28px;width:28px;height:28px;border-radius:50%;display:grid;place-items:center;background:#E7F3EE;color:var(--green);font-weight:900;}
.step-pending{opacity:.58}.step-chip{display:inline-block;background:#E7F3EE;color:var(--green);border-radius:999px;padding:.12rem .55rem;font-size:.78rem;font-weight:700;margin-left:.35rem;}
div[data-testid="stMetric"]{background:#fff;border:1px solid #dce8df;border-radius:16px;padding:.9rem 1rem;box-shadow:0 6px 18px rgba(15,107,79,.06);}
.stButton>button,.stDownloadButton>button,.stLinkButton>a{border-radius:12px!important;font-weight:800!important;padding:.6rem 1.1rem!important;}
.stButton>button[kind="primary"],.stFormSubmitButton>button[kind="primary"]{background:linear-gradient(135deg,var(--green),#2E9E6B)!important;border:none!important;color:#fff!important;box-shadow:0 10px 22px rgba(15,107,79,.26);}
section[data-testid="stSidebar"]{background:linear-gradient(180deg,#073b2b,#0F6B4F);}
section[data-testid="stSidebar"] *{color:#eafff3!important;}
textarea,input{border-radius:12px!important}.small{font-size:.88rem;color:#52665b;line-height:1.5;}
</style>
"""
inject_theme()
st.markdown(CSS, unsafe_allow_html=True)
st.markdown("""
<style>
:root{--green:#2EE6A8;--amber:#FFB84D;--bg:#06110D;--surface:#12291F;--text:#F2F8F5;}
.stApp{background:radial-gradient(900px 480px at 8% -8%,rgba(46,230,168,.13),transparent 62%),#06110D;}
.jstep{background:#12291F;border-color:#24503F;color:#F2F8F5;}
.jnum{background:#0F6B4F;}
.catcard{background:#12291F!important;border:1px solid #24503F;box-shadow:none;}
.card{background:#12291F;border-color:#24503F;color:#F2F8F5;}
.card-soft{background:#0C1D17}.card-warn{background:#241C0C;border-color:#FFB84D;}
.small{color:#C3D6CC;}
.badge{background:rgba(46,230,168,.12);color:#2EE6A8;border-color:rgba(46,230,168,.55);}
.badge-warn,.badge-amber{background:rgba(255,184,77,.12);color:#FFB84D;border-color:rgba(255,184,77,.55);}
.timeline .tl-dot{background:#0C1D17;color:#2EE6A8;border-color:#24503F;}
.tl-active .tl-dot{background:#FFB84D;color:#06110D;border-color:#FFB84D;}
.tl-body p{color:#C3D6CC;}
.agent{background:#12291F;border:1px solid #24503F;color:#F2F8F5;box-shadow:none;}
.stepper{background:#0C1D17;border-color:#24503F;}
.step-row{border-bottom-color:#24503F;}
.step-icon{background:rgba(46,230,168,.12);color:#2EE6A8;}
.step-chip{background:rgba(46,230,168,.12);color:#2EE6A8;}
div[data-testid="stMetric"]{background:#12291F;border-color:#24503F;}
section[data-testid="stSidebar"]{background:#0C1D17;}
section[data-testid="stSidebar"] *{color:#F2F8F5!important;}
.agentgrid{display:grid;grid-template-columns:repeat(3,1fr);gap:.9rem;margin:.6rem 0 1.1rem;}
@media(max-width:900px){.agentgrid{grid-template-columns:1fr}}
.agentcard{background:#12291F;border:1px solid #24503F;border-radius:16px;padding:1rem 1.1rem;min-height:150px;}
.agentcard h4{margin:.1rem 0 .45rem;color:#F2F8F5;}
.agentcard p{margin:0;color:#C3D6CC;line-height:1.55;font-size:.95rem;}
.jstep{transition:transform .16s ease,border-color .16s ease;}
.jstep:hover{transform:translateY(-2px) rotate(-.4deg);border-color:#FFB84D;}
.agent{transition:transform .16s ease,border-color .16s ease;}
.agent:hover{transform:translateY(-2px);border-color:#2EE6A8;}
.guide-empty{border:1.5px dashed rgba(98,204,255,.55);border-radius:18px;padding:1rem 1.1rem;background:rgba(98,204,255,.07);color:#C3D6CC;line-height:1.6;}
</style>""", unsafe_allow_html=True)

SAMPLES = {
    "Bijli bill (K-Electric)": (
        "K-Electric ne mujhe 2 mahine se ghalat bill bheja hai. Meter reading "
        "340 units hai magar bill 900 units ka aya hai, amount Rs 28500 hai. "
        "Helpline par call ki thi lekin jawab nahi mila."),
    "Internet (PTCL)": (
        "PTCL internet pichle mahine se bar bar disconnect ho raha hai. "
        "Package 20 Mbps ka hai lekin speed 2 Mbps ati hai. "
        "Abhi tak complaint nahi ki, ye pehli dafa hai."),
    "Bank deduction (HBL)": (
        "HBL account se kal Rs 15000 kat gaye hain, koi transaction maine "
        "nahi ki. ATM bhi use nahi kiya. Pehli baar complaint kar raha hun."),
    "Gas bill (SSGC)": (
        "SSGC ne gas ka bill Rs 6000 bheja hai jabke hum sirf geyser use "
        "karte hain. Helpline par call ki thi lekin jawab nahi mila."),
    "Online order (Daraz)": (
        "Daraz se phone order kiya tha, dabba khali aya hai, amount "
        "Rs 45000 tha. Seller jawab nahi de raha, pehli baar complaint hai."),
}
CANONICAL_AGENTS = ["Safety Router", "Intake", "Triage", "Completeness Checker",
                    "Clarifier", "Authority Router", "Drafter", "Critic",
                    "Action Planner"]
ICONS = {
    "bolt": '<svg width="34" height="34" viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M13 2 4.5 13.5H11L9.5 22 19 10h-6.5L13 2z" fill="rgba(255,255,255,.95)"/></svg>',
    "wifi": '<svg width="34" height="34" viewBox="0 0 24 24" fill="none" stroke="rgba(255,255,255,.95)" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><path d="M2.5 9a15 15 0 0 1 19 0"/><path d="M5.5 12.5a10.5 10.5 0 0 1 13 0"/><path d="M8.6 16a6 6 0 0 1 6.8 0"/><circle cx="12" cy="19.4" r="1.4" fill="rgba(255,255,255,.95)" stroke="none"/></svg>',
    "bank": '<svg width="34" height="34" viewBox="0 0 24 24" fill="none" stroke="rgba(255,255,255,.95)" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 9.5 12 4l9 5.5"/><path d="M5 10v8M9.5 10v8M14.5 10v8M19 10v8"/><path d="M3 20h18"/></svg>',
}


TEXT = {
    "roman": {
        "hero_sub": "Aap ki shikayat, sahi jagah, sahi tareeqay se. Bijli, gas, internet, banking ya online shopping ki shikayat Roman Urdu mein likhein. LangGraph agents formal letter, evidence checklist aur escalation plan bana denge.",
        "guide_title": "Saathi Guide se poochein",
        "guide_sub": "Confused hain ke kya likhna hai? Category, privacy, escalation ya letter download, main Roman Urdu mein simple guide kar dunga.",
        "guide_ask": "Saathi Guide se sawal poochein",
        "guide_button": "Guide se poochein",
        "guide_clear": "Guide chat clear karein",
        "examples": "Misaal try karein",
        "complaint": "Aap ki shikayat kya hai?",
        "tone": "Letter ka tone",
        "run": "Agents chalao",
        "nav": ["✍️ New Complaint", "🗂️ My Cases", "📊 Evaluation", "🧭 How It Works"],
        "cases": "My Cases", "evaluation": "Evaluation Dashboard",
        "how": "Ye kaise kaam karta hai?",
        "language": "Language / Zuban",
    },
    "en": {
        "hero_sub": "Your complaint, sent to the right place in the right way. Describe an electricity, gas, internet, banking, or online-shopping problem and LangGraph agents will build a formal letter, evidence checklist, and escalation plan.",
        "guide_title": "Ask Saathi Guide",
        "guide_sub": "Not sure what to write? I can guide you on categories, privacy, escalation, and letter downloads in simple English.",
        "guide_ask": "Ask Saathi Guide a question",
        "guide_button": "Ask the guide",
        "guide_clear": "Clear guide chat",
        "examples": "Try an example",
        "complaint": "What is your complaint?",
        "tone": "Letter tone",
        "run": "Run agents",
        "nav": ["✍️ New Complaint", "🗂️ My Cases", "📊 Evaluation", "🧭 How It Works"],
        "cases": "My Cases", "evaluation": "Evaluation Dashboard",
        "how": "How does it work?",
        "language": "Language",
    },
    "ur": {
        "hero_sub": "آپ کی شکایت، صحیح جگہ اور صحیح طریقے سے۔ بجلی، گیس، انٹرنیٹ، بینکنگ یا آن لائن شاپنگ کی شکایت لکھیں، ایجنٹس رسمی خط، ثبوت کی فہرست اور اسکیلیشن منصوبہ بنائیں گے۔",
        "guide_title": "ساتھی گائیڈ سے پوچھیں",
        "guide_sub": "سمجھ نہیں آ رہا کیا لکھنا ہے؟ کیٹیگری، پرائیویسی، اسکیلیشن یا خط ڈاؤن لوڈ پر میں آسان اردو میں رہنمائی کروں گا۔",
        "guide_ask": "ساتھی گائیڈ سے سوال پوچھیں",
        "guide_button": "گائیڈ سے پوچھیں",
        "guide_clear": "گائیڈ چیٹ صاف کریں",
        "examples": "مثال آزمائیں",
        "complaint": "آپ کی شکایت کیا ہے؟",
        "tone": "خط کا لہجہ",
        "run": "ایجنٹس چلائیں",
        "nav": ["✍️ نئی شکایت", "🗂️ میرے کیسز", "📊 ایویلیوایشن", "🧭 یہ کیسے کام کرتا ہے؟"],
        "cases": "میرے کیسز", "evaluation": "ایویلیوایشن ڈیش بورڈ",
        "how": "یہ کیسے کام کرتا ہے؟",
        "language": "زبان / Language",
    },
}


def lang() -> str:
    return st.session_state.get("ui_language", "roman")


def t(key: str) -> str:
    return TEXT[lang()][key]


@st.cache_resource
def get_graph():
    return build_graph()


def _result_chip(node: str, payload: Dict[str, Any]) -> str:
    facts = payload.get("facts") or {}
    if node == "intake" and facts:
        bits = [facts.get("company"), facts.get("amount_pkr") and f"Rs {facts['amount_pkr']}"]
        return ", ".join(str(x) for x in bits if x)
    if node == "triage":
        return ", ".join(str(x) for x in [payload.get("category"), facts.get("company"),
                                           payload.get("severity")] if x)
    if node == "completeness_check":
        missing = payload.get("missing_fields") or []
        return "Missing: " + ", ".join(missing) if missing else "Info complete"
    if node == "authority_router":
        authority = payload.get("authority") or {}
        return f"Level {payload.get('escalation_level')}: {authority.get('name', '')}"
    if node == "drafter":
        return payload.get("draft_method", "Letter ready")
    if node == "critic":
        return "Pass" if payload.get("critic_passed") else "Revision needed"
    return ""


def render_stepper(events: List[Dict[str, Any]], paused: bool = False) -> str:
    seen = {event["node"] for event in events}
    rows = []
    for event in events:
        chip = f'<span class="step-chip">{html.escape(event["chip"])}</span>' if event.get("chip") else ""
        rows.append(
            f'<div class="step-row"><div class="step-icon">✓</div><div>'
            f'<strong>{html.escape(event["node"])}</strong>{chip}<br>'
            f'<span class="small">{html.escape(event.get("decision", ""))} '
            f'({event.get("latency_ms", 0)} ms)</span></div></div>')
    if paused:
        rows.append('<div class="step-row"><div class="step-icon">?</div><div>'
                    '<strong>Clarifier</strong><span class="step-chip">Aap ke jawab ka intezar</span><br>'
                    '<span class="small">Graph pause hai. Jawab milte hi agents resume honge.</span></div></div>')
    else:
        for agent in CANONICAL_AGENTS:
            if agent not in seen and agent != "Clarifier":
                rows.append(f'<div class="step-row step-pending"><div class="step-icon">…</div>'
                            f'<div><strong>{agent}</strong></div></div>')
    return ('<div class="stepper"><strong>Live Agent Pipeline</strong>'
            '<div class="small">Aap ki shikayat samajh rahi hun...</div>'
            + "".join(rows) + "</div>")


def stream_graph(graph_input: Any, config: Dict[str, Any]) -> Dict[str, Any]:
    placeholder = st.empty()
    events: List[Dict[str, Any]] = list(st.session_state.get("stream_events", []))
    interrupts = None
    for update in get_graph().stream(graph_input, config, stream_mode="updates"):
        for node, payload in update.items():
            if node == "__interrupt__":
                interrupts = payload
                placeholder.markdown(render_stepper(events, paused=True),
                                     unsafe_allow_html=True)
                continue
            payload = payload or {}
            for entry in payload.get("trace", []):
                events.append({**entry, "chip": _result_chip(node, payload)})
            placeholder.markdown(render_stepper(events), unsafe_allow_html=True)
    result = dict(get_graph().get_state(config).values)
    if interrupts:
        result["__interrupt__"] = interrupts
    st.session_state.stream_events = events
    placeholder.markdown(render_stepper(events, paused=bool(interrupts)),
                         unsafe_allow_html=True)
    return result


def run_new_case(text: str, tone: str) -> None:
    thread_id = uuid.uuid4().hex
    config = {"configurable": {"thread_id": thread_id}}
    st.session_state.thread_id = thread_id
    st.session_state.stream_events = []
    st.session_state.result = stream_graph(initial_state(text, tone=tone), config)
    st.session_state.saved_case_id = None
    st.session_state.evidence_checked = {}


def resume_case(answer: str) -> None:
    config = {"configurable": {"thread_id": st.session_state.thread_id}}
    st.session_state.result = stream_graph(Command(resume=answer), config)
    st.session_state.saved_case_id = None



def _guide_messages() -> List[Dict[str, str]]:
    if "guide_messages" not in st.session_state:
        st.session_state.guide_messages = [{"role": "assistant", "content": welcome_for(lang())}]
    return st.session_state.guide_messages


def _ask_guide(question: str) -> None:
    question = question.strip()
    if not question:
        return
    messages = _guide_messages()
    messages.append({"role": "user", "content": question})
    messages.append({"role": "assistant", "content": answer_guide_localized(question, lang())})


def render_guide(location: str, compact: bool = False) -> None:
    """Friendly deterministic guide; separate from LangGraph workflow."""
    messages = _guide_messages()
    if compact:
        st.markdown(f"### 💬 {t('guide_title')}")
        st.caption(t("guide_sub"))
    else:
        show(
            '<div class="ss-guide-card"><div class="ss-guide-head">'
            + guide_mascot_html(78)
            + '<div><div class="ss-sparkles">✦ ✦ ✦</div>'
              f'<h3>{html.escape(t("guide_title"))}</h3>'
              f'<p>{html.escape(t("guide_sub"))}</p></div></div></div>'
        )
    visible = messages[-6:] if compact else messages[-8:]
    for message in visible:
        avatar = "🧭" if message["role"] == "assistant" else "🙂"
        with st.chat_message(message["role"], avatar=avatar):
            st.write(message["content"])
    quick_all = quick_replies_for(lang())
    quick = quick_all[:4] if compact else quick_all
    cols = st.columns(2 if compact else 4)
    for index, question in enumerate(quick):
        with cols[index % len(cols)]:
            if st.button(question, key=f"guide_{location}_quick_{index}"):
                _ask_guide(question)
                st.rerun()
    with st.form(f"guide_{location}_form", clear_on_submit=True):
        question = st.text_input(
            t("guide_ask"),
            placeholder="Masalan: reply na aye to kya karun?",
            key=f"guide_{location}_question",
            label_visibility="collapsed" if compact else "visible",
        )
        asked = st.form_submit_button(t("guide_button"), type="primary")
    if asked:
        if question.strip():
            _ask_guide(question)
            st.rerun()
        else:
            st.warning("Pehle sawal likhein ya quick sawal choose karein.")
    if st.button(t("guide_clear"), key=f"guide_{location}_clear"):
        st.session_state.guide_messages = [{"role": "assistant", "content": welcome_for(lang())}]
        st.rerun()

def hero() -> None:
    show(hero_html(
        "Shikayat Saathi",
t("hero_sub"),
        chips=["9 LangGraph agents", "Live agent pipeline",
               "Human-in-the-loop", "Critic-checked letter",
               "Authority source links"],
        ladder=["Helpline / Support", "Formal written complaint", "Regulator / Consumer body"],
        active=0,
    ))
    show(mode_badge_html(llm_available()) +
         chip_html("Scope: Bijli, Gas, Telecom, Banking, Online Shopping", "sky"))
    steps = ["Shikayat likhein", "Agents samjhein", "Sawal ka jawab",
             "Letter tayyar", "Plan"]
    parts = []
    for i, step in enumerate(steps, 1):
        parts.append(f'<span class="jstep"><span class="jnum">{i}</span>{step}</span>')
        if i < len(steps):
            parts.append('<span class="jarrow">→</span>')
    st.markdown(f'<div class="journey">{"".join(parts)}</div>', unsafe_allow_html=True)


CATEGORY_SAMPLES = {
    "electricity": "Bijli bill (K-Electric)",
    "gas": "Gas bill (SSGC)",
    "telecom": "Internet (PTCL)",
    "banking": "Bank deduction (HBL)",
    "ecommerce": "Online order (Daraz)",
}


def category_cards() -> None:
    clicked = category_picker({
        "electricity": ("⚡ Bijli", "Ghalat bill, meter, load shedding. Helpline, formal complaint, phir NEPRA."),
        "gas": ("🔥 Gas", "Ghalat bill, low pressure, meter. Helpline, formal complaint, phir OGRA."),
        "telecom": ("📶 Telecom / Internet", "Slow internet, balance deduction, signal. Support, formal complaint, phir PTA."),
        "banking": ("🏦 Banking", "Deduction, ATM, account block. Bank support, formal complaint, phir Banking Mohtasib."),
        "ecommerce": ("📦 Online Shopping", "Khali parcel, refund, courier delay. Seller support, formal complaint, phir provincial consumer body."),
    })
    if clicked:
        st.session_state.complaint_text = SAMPLES[CATEGORY_SAMPLES[clicked]]
        st.session_state.selected_category = clicked
        st.rerun()


def agent_journey(result: Dict[str, Any]) -> None:
    seen, flow = set(), []
    for entry in result.get("trace", []):
        if entry.get("node") not in seen:
            seen.add(entry.get("node"))
            flow.append(entry)
    parts = []
    for i, entry in enumerate(flow):
        parts.append(f'<span class="agent">{html.escape(str(entry.get("node", "")))}'
                     f'<small>{entry.get("latency_ms", 0)} ms</small></span>')
        if i < len(flow) - 1:
            parts.append('<span class="aarrow">→</span>')
    if parts:
        st.markdown(f'<div class="agentflow">{"".join(parts)}</div>', unsafe_allow_html=True)


def escalation_timeline(result: Dict[str, Any]) -> None:
    level = result.get("escalation_level", 1)
    items = []
    for entry in result.get("escalation_ladder", []):
        active = " tl-active" if entry["level"] == level else ""
        state = "Aap yahan hain" if entry["level"] == level else (
            "Ho chuka" if entry["level"] < level else "Agla step")
        items.append(
            f'<div class="tl-item{active}"><div class="tl-dot">{entry["level"]}</div>'
            f'<div class="tl-body"><h4>{html.escape(entry["name"])} '
            f'<span class="badge">{state}</span></h4>'
            f'<p>{html.escape(entry.get("channel", ""))}</p>'
            f'<p><a href="{html.escape(entry.get("source_url", ""))}" target="_blank">'
            f'Official source</a> (checked {html.escape(entry.get("verified_on", ""))})</p>'
            '</div></div>')
    if items:
        st.markdown(f'<div class="timeline">{"".join(items)}</div>', unsafe_allow_html=True)


def show_trace(result: Dict[str, Any]) -> None:
    agent_journey(result)
    for entry in result.get("trace", []):
        edge = entry.get("edge", "")
        if "conditional" in edge or "revision" in edge or "human-in-the-loop" in edge:
            st.markdown(
                f'<div class="card card-warn"><strong>{html.escape(str(entry.get("node")))}</strong> '
                f'<span class="badge badge-amber">Conditional edge / loop</span><br>'
                f'<span class="small">{html.escape(str(entry.get("decision", "")))}<br>'
                f'Edge: {html.escape(str(edge))}</span></div>', unsafe_allow_html=True)
    rows = [{"Agent": e.get("node"), "Input": e.get("input_summary", ""),
             "Decision": e.get("decision"), "Output": e.get("output_summary", ""),
             "Edge": e.get("edge", ""), "Time (ms)": e.get("latency_ms")}
            for e in result.get("trace", [])]
    if rows:
        st.dataframe(rows, width="stretch", hide_index=True)


def editable_facts(result: Dict[str, Any]) -> None:
    facts = result.get("facts", {})
    st.markdown("### Facts check / edit karein")
    st.caption("Galat fact ho to yahan theek karein. Letter aur plan dobara ban jayenge, "
               "poora graph dobara nahi chalega.")
    rows = fact_rows(result)
    if rows:
        st.dataframe([{"Fact": r["label"], "Value": r["value"], "Source": r["source"]}
                      for r in rows], width="stretch", hide_index=True)
    with st.form("edit_facts_form"):
        company = st.text_input("Company / operator / bank", value=str(facts.get("company", "")))
        amount = st.text_input("Amount (Rs, optional)", value=str(facts.get("amount_pkr", "")))
        when = st.text_input("Kab se / date", value=str(facts.get("when_started", "")))
        reference = st.text_input("Reference number (optional)",
                                  value=str(facts.get("reference_number", "")))
        issue = st.text_area("Issue summary", value=str(facts.get("issue_summary", "")), height=90)
        prior_options = ["Maloom nahi", "Haan, pehle complaint ki thi", "Nahi, pehli complaint hai"]
        prior_index = 1 if facts.get("prior_attempt") else (
            2 if facts.get("prior_attempt_known") else 0)
        prior = st.selectbox("Pehli complaint?", prior_options, index=prior_index)
        submitted = st.form_submit_button("Facts save karke letter regenerate karein",
                                         type="primary")
    if submitted:
        edited: Dict[str, Any] = {
            "company": company.strip(), "amount_pkr": amount.strip(),
            "when_started": when.strip(), "reference_number": reference.strip(),
            "issue_summary": issue.strip(),
        }
        if prior.startswith("Haan"):
            edited["prior_attempt"] = True
        elif prior.startswith("Nahi"):
            edited["prior_attempt"] = False
        st.session_state.result = regenerate_case(result, edited)
        st.session_state.saved_case_id = None
        st.success("Facts update ho gaye aur letter regenerate ho gaya.")
        st.rerun()


def show_result(result: Dict[str, Any]) -> None:
    if not result.get("in_scope", True):
        st.warning(result.get("refer_out_reason") or "Ye case scope se bahar hai.")
        show_trace(result)
        return

    facts = result.get("facts", {})
    authority = result.get("authority") or {}
    meter = result.get("completeness") or completeness_for(facts)
    cols = st.columns(4)
    cols[0].metric("Category", (result.get("category") or "-").title())
    cols[1].metric("Company", facts.get("company") or "Not provided")
    cols[2].metric("Severity", (result.get("severity") or "-").title())
    cols[3].metric("Level", result.get("escalation_level", 1))
    st.info(result.get("summary_roman_urdu") or "")
    with st.expander("Copy-ready Roman Urdu summary"):
        st.code(result.get("summary_roman_urdu") or "", language=None)

    left, right = st.columns(2)
    with left:
        st.markdown(f"""
            <div class="card card-soft"><strong>Ye authority kyun?</strong><br>
            <span class="small">{html.escape(result.get('authority_reason') or '')}</span><br>
            <strong>{html.escape(authority.get('name', ''))}</strong><br>
            <span class="badge">Source ↗ verified {html.escape(authority.get('verified_on', ''))}</span><br>
            <a href="{html.escape(authority.get('source_url', ''))}" target="_blank">{html.escape(authority.get('source_url', ''))}</a></div>
            """, unsafe_allow_html=True)
    with right:
        st.markdown("**Completeness meter**")
        st.progress(meter.get("ratio", 0),
                    text=f"{meter.get('present_count', 0)}/{meter.get('total_count', 0)} tracked fields present")
        st.caption("Ye deterministic field-count hai, AI confidence nahi.")
        if meter.get("missing"):
            st.warning("Missing maloomat: " + ", ".join(meter["missing"]))
        st.caption(result.get("severity_reason") or "")

    if result.get("needs_review"):
        st.warning("Critic ne kuch issues flag kiye hain. Letter bhejne se pehle khud "
                   "review karein: " + "; ".join(result.get("critic_issues", [])))

    tab_letter, tab_plan, tab_facts, tab_trace = st.tabs(
        ["Complaint Letter", "Escalation Plan", "Facts", "Agent Trace"])
    with tab_letter:
        tone = st.radio("Tone selector", ["polite", "firm"],
                        index=1 if result.get("tone") == "firm" else 0,
                        horizontal=True, key="result_tone")
        if tone != result.get("tone") and st.button("Tone change karke letter regenerate karein"):
            st.session_state.result = regenerate_case(result, {}, tone=tone)
            st.session_state.saved_case_id = None
            st.rerun()
        language = st.radio("Letter language", ["English", "Urdu"], horizontal=True)
        critic_badge = ('<span class="badge">Critic: Pass</span>'
                        if result.get("critic_passed")
                        else '<span class="badge badge-warn">Critic: Review</span>')
        show(mode_badge_html(result.get("llm_mode") == "llm") +
             mask_badge_html(int(result.get("pii_masked_count", 0))) +
             critic_badge)
        if result.get("llm_mode") != "llm":
            st.caption("Fallback ki wajah: " +
                       str(result.get("llm_fallback_reason") or "template mode") +
                       ". Template letter phir bhi critic-checked hai.")
        if result.get("pii_missing_tokens"):
            st.warning("LLM ne kuch masked placeholders drop kar diye: " +
                       ", ".join(result["pii_missing_tokens"]) +
                       ". Letter bhejne se pehle apni details khud likh dein.")
        letter = result.get("draft") or ""
        urdu_letter = result.get("draft_urdu") or ""
        if language == "Urdu":
            show(paper_html(urdu_letter, urdu=True))
            with st.expander("Copy-ready Urdu letter"):
                st.code(urdu_letter, language=None)
        else:
            show(paper_html(letter))
            with st.expander("Copy-ready English letter"):
                st.code(letter, language=None)
        st.write("")
        d1, d2, d3 = st.columns(3)
        d1.download_button("English letter (.txt)", data=letter,
                           file_name="shikayat_letter_en.txt", mime="text/plain")
        d2.download_button("Urdu letter (.txt)", data=urdu_letter,
                           file_name="shikayat_letter_ur.txt", mime="text/plain")
        d3.download_button("Complaint pack (.md)", data=build_report(result),
                           file_name="shikayat_pack.md", mime="text/markdown")
        d4, d5, d6 = st.columns(3)
        d4.download_button("Printable report (.html)", data=build_printable_html(result),
                           file_name="shikayat_report.html", mime="text/html")
        d5.link_button("WhatsApp par share karein", whatsapp_share_url(letter))
        start = st.date_input("Follow-up start date", value=date.today())
        schedule = followup_schedule(start)
        d6.download_button("Calendar reminders (.ics)", data=build_ics(result, start),
                           file_name="shikayat_followups.ics", mime="text/calendar")
        st.caption("Follow-up dates: " + " | ".join(
            f"{item['label']}: {item['date']}" for item in schedule) +
            ". Ye personal reminders hain, official deadline nahi.")

    with tab_plan:
        st.markdown(f"**Bhejna kahan hai:** {authority.get('name', '')}")
        escalation_timeline(result)
        st.markdown("### Action plan")
        for step in result.get("action_plan", []):
            st.markdown(f"**Step {step['step']}.** {step['action']}")
            if step.get("source_url"):
                st.markdown(f"   Official link: {step['source_url']}")
        st.markdown("### Evidence checklist")
        checklist = result.get("evidence_checklist", [])
        checked = st.session_state.setdefault("evidence_checked", {})
        for item in checklist:
            checked[item] = st.checkbox(item, value=bool(checked.get(item)),
                                        key=f"evidence_{item}")
        done = sum(1 for item in checklist if checked.get(item))
        st.progress(done / len(checklist) if checklist else 0,
                    text=f"{done}/{len(checklist)} documents ready")
        if done < len(checklist):
            st.warning(f"{len(checklist) - done} evidence item(s) abhi ready nahi hain. "
                       "Bhejne se pehle checklist complete karne ki koshish karein.")
        else:
            st.success("Evidence checklist complete hai.")

    with tab_facts:
        editable_facts(result)

    with tab_trace:
        st.caption("Har agent ka input, decision, output, edge aur time. "
                   "Ye LangGraph workflow ka saboot hai.")
        versions = result.get("draft_versions", [])
        if len(versions) > 1:
            st.markdown("### Critic revision: Draft v1 → v2")
            for entry in result.get("critic_history", []):
                st.write(f"Round {entry.get('round')}: " +
                         ("pass" if entry.get("passed") else
                          "issues: " + "; ".join(entry.get("issues", []))))
            diff = "\n".join(difflib.unified_diff(
                versions[0]["text"].splitlines(), versions[-1]["text"].splitlines(),
                fromfile="Draft v1", tofile=f"Draft v{versions[-1]['version']}",
                lineterm=""))
            st.code(diff or "Koi text farq nahi.", language="diff")
        show_trace(result)

    st.warning(DISCLAIMER)
    st.caption("Privacy: LLM polish se pehle CNIC, phone, card, IBAN aur email "
               "mask ho jate hain; OTP/PIN/CVV hata diye jate hain. Mapping kahin "
               "save nahi hoti. Phir bhi secrets kabhi na likhein.")
    if st.session_state.get("saved_case_id"):
        st.success(f"Case save ho gaya. Case ID: {st.session_state.saved_case_id}")
    elif st.button("Case save karein", type="primary"):
        st.session_state.saved_case_id = db.save_case(result)
        st.rerun()


def page_new() -> None:
    hero()
    render_guide("home")
    category_cards()
    if llm_available():
        st.caption("LLM mode: Groq key mili hai. Letter polish LLM se hoga, "
                   "sensitive details pehle mask hongi.")
    else:
        st.caption("Fallback template mode: API key nahi mili, letter deterministic "
                   "template se banega. API fail ho to bhi system crash nahi karta.")
    st.markdown(f"### ✨ {t('examples')}")
    labels = list(SAMPLES) + ["Demo mode"]
    cols = [c for _ in range(2) for c in st.columns(3)][:len(labels)]
    for col, label in zip(cols, labels):
        with col:
            if st.button(label, key=f"example_{label}"):
                if label == "Demo mode":
                    st.session_state.complaint_text = SAMPLES["Bijli bill (K-Electric)"]
                    run_new_case(st.session_state.complaint_text, "polite")
                else:
                    st.session_state.complaint_text = SAMPLES[label]
                st.rerun()

    with st.form("complaint_form"):
        text = st.text_area(
            t("complaint"), height=145, key="complaint_text",
            placeholder="Masalan: K-Electric ne 2 mahine se ghalat bill bheja hai...")
        tone = st.radio(t("tone"), ["polite", "firm"], horizontal=True)
        submitted = st.form_submit_button(t("run"), type="primary")
    st.caption("Keyboard: text area mein likh kar Ctrl+Enter se bhi submit kar sakte hain. "
               "CNIC, OTP, PIN ya full account number na likhein.")
    if submitted:
        if len(text.strip()) < 15:
            st.error("Thodi tafseel likhein taake agents sahi kaam kar saken.")
        else:
            run_new_case(text, tone)

    result = st.session_state.get("result")
    if result:
        interrupts = result.get("__interrupt__")
        if interrupts:
            question = interrupts[0].value.get("question", "")
            st.markdown('<div class="card"><strong>Letter mazboot banane ke liye '
                        'mujhe kuch maloomat chahiye</strong> '
                        '<span class="badge">Human-in-the-Loop</span><br>'
                        '<span class="small">Graph yahan ruk gaya hai. Aap ke jawab par '
                        'agents aage barhenge.</span></div>', unsafe_allow_html=True)
            with st.chat_message("assistant"):
                st.write(question)
            quick = st.columns(3)
            quick_answers = ["Maloom nahi", "Pehli complaint hai",
                             "Pehle complaint ki thi, jawab nahi mila"]
            for col, quick_answer in zip(quick, quick_answers):
                with col:
                    if st.button(quick_answer, key=f"quick_{quick_answer}"):
                        resume_case(quick_answer)
                        st.rerun()
            with st.form("clarify_form"):
                answer = st.text_input("Aap ka jawab", key="clarify_answer")
                answered = st.form_submit_button("Jawab bhejein", type="primary")
            if answered:
                if answer.strip():
                    resume_case(answer)
                    st.rerun()
                else:
                    st.error("Jawab likhein ya 'maloom nahi' likh dein.")
        else:
            show_result(result)
    else:
        st.markdown('<div class="guide-empty">🌱 <strong>Abhi koi case nahi.</strong> '
                    'Ek example choose karein, agents ko kaam par lagayein, aur '
                    'live pipeline ka maza dekhein. Confusion ho to upar Saathi '
                    'Guide hazir hai.</div>', unsafe_allow_html=True)


def page_cases() -> None:
    st.header(t("cases"))
    cases = db.list_cases()
    if not cases:
        st.info("Abhi koi case save nahi hai. Pehle New Complaint se case banayein.")
        return
    cols = st.columns(4)
    cols[0].metric("Total Cases", len(cases))
    cols[1].metric("Escalated", sum(1 for c in cases if c["escalation_level"] >= 2))
    cols[2].metric("Resolved", sum(1 for c in cases if c["status"] == "Resolved"))
    cols[3].metric("Categories", len({c["category"] for c in cases if c["category"]}))
    st.dataframe(
        [{"ID": c["id"], "Date": c["created_at"][:10], "Category": c["category"],
          "Company": c["company"], "Severity": c["severity"],
          "Level": c["escalation_level"], "Status": c["status"],
          "Authority": c["authority_name"]} for c in cases],
        width="stretch", hide_index=True)
    case_id = st.selectbox("Case select karein", [c["id"] for c in cases])
    case = db.get_case(int(case_id))
    if not case:
        return
    st.markdown(f"**Summary:** {case.get('summary') or ''}")
    st.markdown(f"**Original shikayat:** {case['raw_text']}")
    statuses = ["Draft ready", "Submitted", "Waiting for reply", "Escalated", "Resolved"]
    current = statuses.index(case["status"]) if case["status"] in statuses else 0
    timeline = []
    for i, status in enumerate(statuses):
        active = " tl-active" if i == current else ""
        label = "Abhi" if i == current else ("Ho chuka" if i < current else "Baad mein")
        timeline.append(f'<div class="tl-item{active}"><div class="tl-dot">{i + 1}</div>'
                        f'<div class="tl-body"><h4>{status} <span class="badge">{label}</span></h4></div></div>')
    st.markdown("### Case status timeline")
    st.markdown(f'<div class="timeline">{"".join(timeline)}</div>', unsafe_allow_html=True)
    if case.get("draft"):
        show(paper_html(case["draft"]["body"]))
        st.download_button("Letter download karein (.txt)", data=case["draft"]["body"],
                           file_name=f"shikayat_letter_case_{case_id}.txt",
                           mime="text/plain")
    col1, col2 = st.columns(2)
    with col1:
        if case["escalation_level"] < 3 and st.button("Reply nahi aya, escalate karein"):
            db.escalate_case(int(case_id))
            st.success("Case escalate ho gaya. Naya letter banane ke liye New Complaint "
                       "mein likhein ke company ne jawab nahi diya.")
            st.rerun()
    with col2:
        status = st.selectbox("Status update karein", statuses, index=current)
        if st.button("Status save karein"):
            db.update_status(int(case_id), status)
            st.rerun()
    if case.get("escalations"):
        st.markdown("### Escalation history")
        for event in case["escalations"]:
            st.markdown(f"- Level {event['from_level']} se {event['to_level']}: "
                        f"{event['reason']} ({event['created_at'][:10]})")


def _confusion_rows(confusion):
    labels = sorted({k for k in confusion} |
                    {p for row in confusion.values() for p in row})
    return [{"expected \\ predicted": exp,
             **{lab: confusion.get(exp, {}).get(lab, 0) for lab in labels}}
            for exp in sorted(confusion)]


def page_evaluation() -> None:
    st.header(t("evaluation"))
    st.write("Do sets hain: 30 asaan self-labeled cases (sanity check) aur "
             "40 hard cases (Roman Urdu variants, Urdu script, mixed category, "
             "keyword traps, vague text). Hard cases bhi self-authored hain, "
             "independent benchmark nahi. Failures chhupaye nahi gaye.")
    last_path = Path("eval/results/last_hard_eval.json")
    if st.button("Hard evaluation chalao (template + keyword baseline)", type="primary"):
        from eval.adapter import predict as graph_predict
        from eval.run_hard_eval import baseline_predict, evaluate, load_cases
        cases = load_cases(Path("eval/hard_cases.jsonl"))
        with st.spinner("40 hard cases par graph aur baseline chal raha hai..."):
            st.session_state.hard_eval = evaluate(cases, graph_predict)
            st.session_state.hard_baseline = evaluate(cases, baseline_predict)
            st.session_state.hard_eval_label = "live run (template mode)"
    hard = st.session_state.get("hard_eval")
    baseline = st.session_state.get("hard_baseline")
    if not hard and last_path.exists():
        try:
            hard = json.loads(last_path.read_text(encoding="utf-8"))
            st.caption(f"Last saved run: {hard.get('timestamp', '')} | "
                       f"label: {hard.get('label', '')} | "
                       f"commit: {hard.get('git_commit', 'unknown')}")
        except Exception:
            hard = None
    if hard:
        cols = st.columns(4)
        cols[0].metric("Scope accuracy", f"{hard['scope']['accuracy']:.1%}",
                       f"P {hard['scope']['precision']:.2f} / R {hard['scope']['recall']:.2f}")
        cols[1].metric("Category", f"{hard['category_accuracy']:.1%}")
        cols[2].metric("Escalation level", f"{hard['level_accuracy']:.1%}")
        cols[3].metric("Avg latency", f"{hard['latency_mean_s']:.2f}s")
        if baseline:
            st.markdown("### Template graph vs keyword baseline")
            st.dataframe([
                {"System": "Shikayat Saathi graph (template)",
                 "Scope": f"{hard['scope']['accuracy']:.1%}",
                 "Category": f"{hard['category_accuracy']:.1%}",
                 "Level": f"{hard['level_accuracy']:.1%}",
                 "Failures": len(hard["failures"])},
                {"System": "Keyword baseline",
                 "Scope": f"{baseline['scope']['accuracy']:.1%}",
                 "Category": f"{baseline['category_accuracy']:.1%}",
                 "Level": f"{baseline['level_accuracy']:.1%}",
                 "Failures": len(baseline["failures"])},
            ], width="stretch", hide_index=True)
        st.markdown("### Per-category accuracy")
        st.dataframe([{"Category": k, "Correct": v["correct"], "Total": v["total"]}
                      for k, v in hard["per_category"].items()],
                     width="stretch", hide_index=True)
        st.markdown("### Confusion matrix (expected vs predicted)")
        st.dataframe(_confusion_rows(hard["confusion"]),
                     width="stretch", hide_index=True)
        st.markdown("### Failures aur error analysis")
        if hard["failures"]:
            st.dataframe([{k: f.get(k, "") for k in
                           ("id", "problems", "expected", "predicted", "why_failed")}
                          for f in hard["failures"]],
                         width="stretch", hide_index=True)
        else:
            st.success("Is run mein koi failure nahi. Phir bhi ye self-authored "
                       "set hai, real-world guarantee nahi.")
        if hard.get("threat_recall") is not None:
            st.caption(f"Threat-language recall: {hard['threat_recall']:.0%} "
                       "(threat par safety router refer-out karta hai; ye design "
                       "decision hai, label se farq failure table mein dikhta hai).")
    st.divider()
    st.markdown("### Asaan set (30 self-labeled cases)")
    if st.button("Asaan evaluation chalao"):
        with st.spinner("30 cases par graph chal raha hai..."):
            st.session_state.evaluation = run_evaluation()
    result = st.session_state.get("evaluation")
    if result:
        cols = st.columns(4)
        cols[0].metric("Category", f"{result['category_correct']}/{result['category_total']}",
                       f"{result['category_accuracy']:.1%}")
        cols[1].metric("In-scope", f"{result['scope_correct']}/{result['scope_total']}",
                       f"{result['scope_accuracy']:.1%}")
        cols[2].metric("Escalation level", f"{result['level_correct']}/{result['level_total']}",
                       f"{result['level_accuracy']:.1%}")
        cols[3].metric("Avg latency", f"{result['average_latency_seconds']:.2f}s")
        st.warning(result["limitation"] +
                   " Template mode ki latency kam hai kyunkay LLM call nahi hoti; "
                   "LLM mode mein latency zyada hogi.")
        st.markdown("#### Category expected vs predicted")
        st.dataframe(result["category_pairs"], width="stretch", hide_index=True)
        if result["failures"]:
            st.dataframe(result["failures"], width="stretch", hide_index=True)


def page_how() -> None:
    st.header(t("how"))
    st.write("Shikayat Saathi ek LangGraph multi-agent workflow hai. Har agent ka ek "
             "clear kaam hai aur sab shared typed state par kaam karte hain.")
    agents = [
        ("Safety Router", "Scope check: bijli, gas, telecom/internet, banking, online shopping/courier. Bahar ho to refer out."),
        ("Intake", "Text se amount, date, reference aur prior complaint facts nikalta hai."),
        ("Triage", "Category, company aur severity decide karta hai."),
        ("Completeness Checker", "Missing info check karta hai. Ye conditional edge hai."),
        ("Clarifier", "Graph pause karke user se sawal poochta hai. Human-in-the-loop loop, max 2 rounds."),
        ("Authority Router", "Level 1 support, Level 2 formal written, ya Level 3 regulator/consumer body select karta hai, wajah ke sath."),
        ("Drafter", "Template letter likhta hai; Groq key ho to PII mask karke LLM polish karta hai."),
        ("Critic", "Rule-based check: invented amount, missing company, threat language, clear request. Issue ho to revision loop."),
        ("Action Planner", "Evidence checklist, action plan aur follow-up reminders banata hai."),
    ]
    cards = "".join(
        f'<div class="agentcard"><h4>{html.escape(name)}</h4>'
        f'<p>{html.escape(desc)}</p></div>' for name, desc in agents)
    st.markdown(f'<div class="agentgrid">{cards}</div>', unsafe_allow_html=True)
    st.markdown("### LangGraph diagram")
    st.caption("Rang node ki qisam batata hai: sirf Drafter LLM call karta hai "
               "(Groq polish, optional). Baqi nodes rules, tools ya human-in-the-loop "
               "hain. Dashed amber lines conditional edges hain.")
    show_diagram()
    with st.expander("Mermaid code (installed graph se generate hota hai)"):
        st.code(mermaid_diagram(get_graph()), language="mermaid")
    st.markdown("### Design decisions & FAQ")
    qa = {
        "LangGraph kyun, simple chain kyun nahi?":
            "Kyunkay clarification loop, critic revision loop aur conditional routing chahiye thi. Chain linear hoti hai, graph state ke sath branches aur loops natural hain.",
        "Completeness meter kya hai?":
            "Ye deterministic field-count hai: kitni tracked fields present hain. Ye AI confidence nahi hai.",
        "Hallucination kaise roka?":
            "Drafter facts use karta hai, Critic invented amount aur missing company check karta hai, authority details verified KB se ati hain.",
        "Authority data kahan se aya?":
            "data/authorities.json mein official source_url aur verified_on date hai. Details badal sakti hain, is liye bhejne se pehle official site check karna hai.",
        "Sab se bari limitation kya hai?":
            "Rules unusual Roman Urdu spellings miss kar sakte hain, hard evaluation self-authored hai, ecommerce authority provincial hai, aur Urdu letter template-based hai.",
    }
    for question, answer in qa.items():
        with st.expander(question):
            st.write(answer)
    st.warning(DISCLAIMER)
    st.caption("Privacy: LLM polish se pehle sensitive details mask hoti hain; "
               "mapping database, logs ya checkpointer mein save nahi hoti.")


with st.sidebar:
    show(
        '<div class="ss-sidebar-brand">'
        + guide_mascot_html(76)
        + '<h2>Shikayat Saathi</h2>'
          '<p>Consumer Complaint<br>Escalation Assistant</p>'
          '<div class="ss-sparkles">✦ ✦ ✦</div></div>'
    )
    language_choice = st.radio(
        TEXT[st.session_state.get("ui_language", "roman")]["language"],
        ["Roman Urdu", "English", "اردو"],
        index={"roman": 0, "en": 1, "ur": 2}[
            st.session_state.get("ui_language", "roman")],
        horizontal=True,
        key="language_toggle",
    )
    selected_language = {"Roman Urdu": "roman", "English": "en",
                         "اردو": "ur"}[language_choice]
    if selected_language != st.session_state.get("ui_language", "roman"):
        st.session_state.ui_language = selected_language
        st.session_state.guide_messages = [
            {"role": "assistant", "content": welcome_for(selected_language)}]
        st.rerun()
    st.session_state.ui_language = selected_language
    page = st.radio("Menu", TEXT[selected_language]["nav"],
                    label_visibility="collapsed")
    show(mode_badge_html(llm_available()) +
         chip_html("PII masking ON", "sky"))
    st.markdown(
        '<div class="ss-sidebar-note"><strong>5 categories · 3 levels</strong><br>'
        'Bijli · Gas · Telecom · Banking · Online Shopping<br>'
        'Helpline → Formal complaint → Regulator</div>',
        unsafe_allow_html=True)
    st.divider()
    render_guide("sidebar", compact=True)
    st.divider()
    st.markdown(
        f'<div class="ss-sidebar-note">⚖️ {html.escape(DISCLAIMER)}</div>',
        unsafe_allow_html=True)

if page == TEXT[lang()]["nav"][0]:
    page_new()
elif page == TEXT[lang()]["nav"][1]:
    page_cases()
elif page == TEXT[lang()]["nav"][2]:
    page_evaluation()
else:
    page_how()
