"""Shikayat Saathi: consumer complaint escalation assistant.

Premium Streamlit UI over a LangGraph multi-agent workflow. Works without
any API key (deterministic template letter); with GROQ_API_KEY in .env the
letter is polished by the LLM. It never submits complaints and is not
legal advice.
"""
from __future__ import annotations

import html
import uuid

import streamlit as st
from dotenv import load_dotenv
from langgraph.types import Command

from core import db
from core.graph import build_graph
from core.llm import llm_available
from core.report import DISCLAIMER, build_report
from core.state import initial_state

load_dotenv()

st.set_page_config(page_title="Shikayat Saathi", page_icon="🧭", layout="wide")

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=Fraunces:opsz,wght@9..144,600;9..144,700&display=swap');
html, body, [class*="css"] {font-family:'Inter',system-ui,sans-serif;}
#MainMenu, footer, header[data-testid="stHeader"] {visibility:hidden; height:0;}
.block-container {padding-top:1.2rem; padding-bottom:3rem; max-width:1180px;}
.hero {position:relative; overflow:hidden; border-radius:24px; color:#fff;
  padding:2.4rem 2.6rem 2.1rem; margin-bottom:1.4rem;
  background:
    radial-gradient(560px 300px at 88% -10%, rgba(255,196,64,.38), transparent 60%),
    radial-gradient(700px 380px at -10% 115%, rgba(20,184,166,.45), transparent 60%),
    linear-gradient(122deg,#062e22 0%,#0b5d3b 46%,#0e7a5f 100%);
  box-shadow:0 22px 48px rgba(6,46,34,.28);}
.hero::after {content:""; position:absolute; right:-70px; bottom:-120px;
  width:320px; height:320px; border-radius:50%;
  border:44px solid rgba(255,255,255,.08);}
.hero .eyebrow {letter-spacing:.22em; font-size:.72rem; font-weight:700;
  text-transform:uppercase; color:#ffd97a;}
.hero h1 {font-family:'Fraunces',serif; font-size:3.1rem; line-height:1.02;
  margin:.45rem 0 .6rem; font-weight:700;}
.hero p {max-width:640px; font-size:1.06rem; line-height:1.55; opacity:.94; margin:0;}
.chips {margin-top:1.25rem; display:flex; gap:.55rem; flex-wrap:wrap;}
.chip {background:rgba(255,255,255,.14); border:1px solid rgba(255,255,255,.28);
  padding:.38rem .8rem; border-radius:999px; font-size:.83rem; font-weight:600;
  backdrop-filter:blur(4px);}
.journey {display:flex; align-items:center; gap:.45rem; flex-wrap:wrap;
  margin:0 0 1.3rem;}
.jstep {display:flex; align-items:center; gap:.5rem; background:#fff;
  border:1px solid #dce8df; border-radius:999px; padding:.42rem .85rem .42rem .45rem;
  font-size:.86rem; font-weight:600; color:#123c2b;
  box-shadow:0 3px 10px rgba(11,93,59,.06);}
.jnum {width:24px; height:24px; border-radius:50%; display:grid; place-items:center;
  background:linear-gradient(135deg,#0b5d3b,#14a37a); color:#fff; font-size:.78rem;}
.jarrow {color:#8fb8a2; font-weight:700;}
.catgrid {display:grid; grid-template-columns:repeat(3,1fr); gap:1rem; margin:.4rem 0 1.2rem;}
@media (max-width:760px){.catgrid{grid-template-columns:1fr;} .hero h1{font-size:2.2rem;}}
.catcard {border-radius:18px; padding:1.15rem 1.2rem; color:#fff; min-height:132px;
  box-shadow:0 14px 30px rgba(0,0,0,.14);}
.catcard h3 {margin:.55rem 0 .25rem; font-size:1.12rem;}
.catcard p {margin:0; font-size:.9rem; line-height:1.45; opacity:.93;}
.cat-elec {background:linear-gradient(135deg,#7c4a03,#d97706 58%,#f5b301);}
.cat-tele {background:linear-gradient(135deg,#123a7a,#2563eb 58%,#38bdf8);}
.cat-bank {background:linear-gradient(135deg,#3b1470,#7c3aed 58%,#c026d3);}
.card {border:1px solid #dce8df; border-radius:16px; padding:1.05rem 1.2rem;
  background:#f7fbf8; margin-bottom:.9rem;}
.letter {background:#fffdf7; border:1px solid #eadfc8; border-radius:6px;
  padding:2rem 2.2rem; box-shadow:0 16px 36px rgba(90,70,20,.13);
  font-family:Georgia,'Times New Roman',serif; font-size:1.02rem;
  line-height:1.72; color:#2b2620; white-space:pre-wrap;}
.letter-head {display:flex; justify-content:space-between; align-items:center;
  margin-bottom:.7rem;}
.badge {display:inline-block; padding:.28rem .7rem; border-radius:999px;
  font-size:.78rem; font-weight:700; background:#e7f4ec; color:#0b5d3b;
  border:1px solid #bfe0cd;}
.badge-warn {background:#fdf1e3; color:#92580a; border-color:#f0d3a8;}
.timeline {margin:.6rem 0 1rem;}
.tl-item {display:flex; gap:1rem; position:relative; padding-bottom:1.35rem;}
.tl-item::before {content:""; position:absolute; left:15px; top:36px; bottom:0;
  width:2px; background:linear-gradient(#14a37a,#dce8df);}
.tl-item:last-child::before {display:none;}
.tl-dot {flex:0 0 32px; width:32px; height:32px; border-radius:50%;
  display:grid; place-items:center; font-weight:800; font-size:.85rem;
  background:#e7f4ec; color:#0b5d3b; border:2px solid #bfe0cd; z-index:1;}
.tl-active .tl-dot {background:linear-gradient(135deg,#0b5d3b,#14a37a);
  color:#fff; border-color:#0b5d3b; box-shadow:0 6px 16px rgba(11,93,59,.35);}
.tl-body h4 {margin:.25rem 0 .25rem; font-size:1rem; color:#123c2b;}
.tl-body p {margin:0; font-size:.92rem; line-height:1.5; color:#40564a;}
.agentflow {display:flex; align-items:center; gap:.4rem; flex-wrap:wrap; margin:.4rem 0 1rem;}
.agent {background:linear-gradient(135deg,#0b5d3b,#12805c); color:#fff;
  border-radius:12px; padding:.5rem .8rem; font-size:.84rem; font-weight:700;
  box-shadow:0 8px 18px rgba(11,93,59,.22);}
.agent small {display:block; font-weight:500; opacity:.85; font-size:.72rem;}
.aarrow {color:#14a37a; font-weight:800;}
div[data-testid="stMetric"] {background:#fff; border:1px solid #dce8df;
  border-radius:16px; padding:.9rem 1rem; box-shadow:0 6px 18px rgba(11,93,59,.06);}
.stButton > button {border-radius:12px; font-weight:700; padding:.6rem 1.2rem;}
.stButton > button[kind="primary"] {background:linear-gradient(135deg,#0b5d3b,#14a37a);
  border:none; box-shadow:0 10px 22px rgba(11,93,59,.28);}
section[data-testid="stSidebar"] {background:linear-gradient(180deg,#062e22,#0b5d3b);}
section[data-testid="stSidebar"] * {color:#eafff3 !important;}
section[data-testid="stSidebar"] .stRadio label {font-weight:600;}
textarea {border-radius:14px !important;}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)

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
}

ICONS = {
    "bolt": '<svg width="34" height="34" viewBox="0 0 24 24" fill="none"><path d="M13 2 4.5 13.5H11L9.5 22 19 10h-6.5L13 2z" fill="rgba(255,255,255,.95)"/></svg>',
    "wifi": '<svg width="34" height="34" viewBox="0 0 24 24" fill="none" stroke="rgba(255,255,255,.95)" stroke-width="2.2" stroke-linecap="round"><path d="M2.5 9a15 15 0 0 1 19 0"/><path d="M5.5 12.5a10.5 10.5 0 0 1 13 0"/><path d="M8.6 16a6 6 0 0 1 6.8 0"/><circle cx="12" cy="19.4" r="1.4" fill="rgba(255,255,255,.95)" stroke="none"/></svg>',
    "bank": '<svg width="34" height="34" viewBox="0 0 24 24" fill="none" stroke="rgba(255,255,255,.95)" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 9.5 12 4l9 5.5"/><path d="M5 10v8M9.5 10v8M14.5 10v8M19 10v8"/><path d="M3 20h18"/></svg>',
}


@st.cache_resource
def get_graph():
    return build_graph()


def run_new_case(text: str, tone: str) -> None:
    thread_id = uuid.uuid4().hex
    config = {"configurable": {"thread_id": thread_id}}
    result = get_graph().invoke(initial_state(text, tone=tone), config)
    st.session_state.thread_id = thread_id
    st.session_state.result = result
    st.session_state.saved_case_id = None


def resume_case(answer: str) -> None:
    config = {"configurable": {"thread_id": st.session_state.thread_id}}
    st.session_state.result = get_graph().invoke(Command(resume=answer), config)


def hero() -> None:
    st.markdown(
        """
        <div class="hero">
          <div class="eyebrow">LangGraph Multi-Agent Assistant</div>
          <h1>Shikayat Saathi</h1>
          <p>Bijli, internet ya banking ki shikayat Roman Urdu mein likhein.
          Nau AI agents mil kar formal letter, evidence checklist aur
          escalation plan bana denge: pehle company, phir regulator.</p>
          <div class="chips">
            <span class="chip">9 LangGraph Agents</span>
            <span class="chip">Human-in-the-Loop</span>
            <span class="chip">Critic-Verified Letter</span>
            <span class="chip">Official Sources</span>
          </div>
        </div>
        """, unsafe_allow_html=True)
    steps = ["Shikayat likhein", "Agents samjhein", "Sawal ka jawab",
             "Letter tayyar", "Escalation plan"]
    parts = []
    for i, step in enumerate(steps, 1):
        parts.append(f'<span class="jstep"><span class="jnum">{i}</span>{step}</span>')
        if i < len(steps):
            parts.append('<span class="jarrow">→</span>')
    st.markdown(f'<div class="journey">{"".join(parts)}</div>',
                unsafe_allow_html=True)


def category_cards() -> None:
    st.markdown(
        f"""
        <div class="catgrid">
          <div class="catcard cat-elec">{ICONS['bolt']}
            <h3>Bijli</h3><p>Ghalat bill, meter reading, load shedding.
            Company pehle, phir NEPRA.</p></div>
          <div class="catcard cat-tele">{ICONS['wifi']}
            <h3>Telecom / Internet</h3><p>Slow internet, balance deduction,
            signal masla. Operator pehle, phir PTA.</p></div>
          <div class="catcard cat-bank">{ICONS['bank']}
            <h3>Banking</h3><p>Amount deduction, ATM, account block.
            Bank pehle, phir Banking Mohtasib.</p></div>
        </div>
        """, unsafe_allow_html=True)


def agent_journey(result: dict) -> None:
    seen, flow = [], []
    for entry in result.get("trace", []):
        if entry.get("node") not in seen:
            seen.append(entry.get("node"))
            flow.append(entry)
    parts = []
    for i, entry in enumerate(flow):
        parts.append(
            f'<span class="agent">{html.escape(entry.get("node", ""))}'
            f'<small>{entry.get("latency_ms", 0)} ms</small></span>')
        if i < len(flow) - 1:
            parts.append('<span class="aarrow">→</span>')
    if parts:
        st.markdown(f'<div class="agentflow">{"".join(parts)}</div>',
                    unsafe_allow_html=True)


def escalation_timeline(result: dict) -> None:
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
            f'<p><a href="{html.escape(entry.get("source_url", ""))}" '
            f'target="_blank">Official source</a> '
            f'(checked {html.escape(entry.get("verified_on", ""))})</p>'
            f'</div></div>')
    if items:
        st.markdown(f'<div class="timeline">{"".join(items)}</div>',
                    unsafe_allow_html=True)


def show_trace(result: dict) -> None:
    agent_journey(result)
    rows = [{"Agent": e.get("node"), "Decision": e.get("decision"),
             "Time (ms)": e.get("latency_ms")} for e in result.get("trace", [])]
    if rows:
        st.dataframe(rows, width="stretch", hide_index=True)


def show_result(result: dict) -> None:
    if not result.get("in_scope", True):
        st.warning(result.get("refer_out_reason") or "Ye case scope se bahar hai.")
        show_trace(result)
        return

    facts = result.get("facts", {})
    authority = result.get("authority") or {}
    cols = st.columns(4)
    cols[0].metric("Category", (result.get("category") or "-").title())
    cols[1].metric("Company", facts.get("company") or "Not provided")
    cols[2].metric("Severity", (result.get("severity") or "-").title())
    cols[3].metric("Level", result.get("escalation_level", 1))
    st.info(result.get("summary_roman_urdu") or "")
    if result.get("needs_review"):
        st.warning("Critic ne kuch issues flag kiye hain. Letter bhejne se pehle "
                   "khud review karein: " + "; ".join(result.get("critic_issues", [])))

    tab_letter, tab_plan, tab_trace = st.tabs(
        ["Complaint Letter", "Escalation Plan", "Agent Journey"])
    with tab_letter:
        critic_badge = ('<span class="badge">Critic: Pass</span>'
                        if result.get("critic_passed")
                        else '<span class="badge badge-warn">Critic: Review</span>')
        st.markdown(
            f'<div class="letter-head"><span class="badge">'
            f'{html.escape(result.get("draft_method", "template"))}</span>'
            f'{critic_badge}</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="letter">{html.escape(result.get("draft") or "")}</div>',
                    unsafe_allow_html=True)
        st.write("")
        d1, d2 = st.columns(2)
        d1.download_button("Letter download karein (.txt)",
                           data=result.get("draft") or "",
                           file_name="shikayat_letter.txt", mime="text/plain")
        d2.download_button("Poora complaint pack (.md)",
                           data=build_report(result),
                           file_name="shikayat_pack.md", mime="text/markdown")
    with tab_plan:
        st.markdown(f"**Bhejna kahan hai:** {authority.get('name', '')}")
        escalation_timeline(result)
        st.markdown("### Action plan")
        for step in result.get("action_plan", []):
            st.markdown(f"**Step {step['step']}.** {step['action']}")
            if step.get("source_url"):
                st.markdown(f"   Official link: {step['source_url']}")
        st.markdown("### Evidence checklist")
        for item in result.get("evidence_checklist", []):
            st.checkbox(item, key=f"ev_{item}")
    with tab_trace:
        st.caption("Har agent ne kya decide kiya. Yehi LangGraph workflow ka saboot hai.")
        show_trace(result)

    if st.session_state.get("saved_case_id"):
        st.success(f"Case save ho gaya. Case ID: {st.session_state.saved_case_id}")
    elif st.button("Case save karein", type="primary"):
        st.session_state.saved_case_id = db.save_case(result)
        st.rerun()


def page_new() -> None:
    hero()
    category_cards()
    st.caption("Letter mode: " + ("Groq LLM polish ON (.env key mili)"
                                  if llm_available() else
                                  "Template mode (bina API key ke bhi chalta hai)"))
    sample = st.selectbox("Sample try karein (optional)", [""] + list(SAMPLES))
    if sample and st.session_state.get("loaded_sample") != sample:
        st.session_state.complaint_text = SAMPLES[sample]
        st.session_state.loaded_sample = sample
    text = st.text_area("Aap ki shikayat kya hai?", height=140,
                        key="complaint_text",
                        placeholder="Masalan: K-Electric ne 2 mahine se ghalat bill bheja hai...")
    tone = st.radio("Letter ka tone", ["polite", "firm"], horizontal=True)
    if st.button("Agents chalao", type="primary"):
        if len(text.strip()) < 15:
            st.error("Thodi tafseel likhein taake agents sahi kaam kar saken.")
        else:
            run_new_case(text, tone)

    result = st.session_state.get("result")
    if result:
        interrupts = result.get("__interrupt__")
        if interrupts:
            question = interrupts[0].value.get("question", "")
            st.markdown(
                '<div class="card"><b>Ek sawal hai</b> '
                '<span class="badge">Human-in-the-Loop</span><br>'
                "Graph yahan ruk gaya hai. Aap ke jawab par agents aage barhenge.</div>",
                unsafe_allow_html=True)
            st.write(question)
            answer = st.text_input("Aap ka jawab", key="clarify_answer")
            if st.button("Jawab bhejein", type="primary"):
                if answer.strip():
                    resume_case(answer)
                    st.rerun()
                else:
                    st.error("Jawab likhein ya 'maloom nahi' likh dein.")
        else:
            show_result(result)


def page_cases() -> None:
    st.header("My Cases")
    cases = db.list_cases()
    if not cases:
        st.info("Abhi koi case save nahi hai. Pehle New Complaint se case banayein.")
        return
    cols = st.columns(4)
    cols[0].metric("Total Cases", len(cases))
    cols[1].metric("Escalated", sum(1 for c in cases if c["escalation_level"] >= 2))
    cols[2].metric("Resolved", sum(1 for c in cases if c["status"] == "Resolved"))
    cols[3].metric("Categories", len({c["category"] for c in cases if c["category"]}))
    st.write("")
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
    if case.get("draft"):
        st.markdown(f'<div class="letter">{html.escape(case["draft"]["body"])}</div>',
                    unsafe_allow_html=True)
        st.write("")
        st.download_button("Letter download karein (.txt)",
                           data=case["draft"]["body"],
                           file_name=f"shikayat_letter_case_{case_id}.txt",
                           mime="text/plain")
    col1, col2 = st.columns(2)
    with col1:
        if case["escalation_level"] < 2 and st.button("Escalate karein (agle level par)"):
            db.escalate_case(int(case_id))
            st.success("Case escalate ho gaya. Naya letter banane ke liye New Complaint "
                       "mein likhein ke company ne jawab nahi diya.")
            st.rerun()
    with col2:
        statuses = ["Draft ready", "Submitted", "Waiting for reply",
                    "Escalated", "Resolved"]
        status = st.selectbox("Status update karein", statuses,
                              index=statuses.index(case["status"])
                              if case["status"] in statuses else 0)
        if st.button("Status save karein"):
            db.update_status(int(case_id), status)
            st.rerun()
    if case.get("escalations"):
        st.markdown("### Escalation history")
        for event in case["escalations"]:
            st.markdown(f"- Level {event['from_level']} se {event['to_level']}: "
                        f"{event['reason']} ({event['created_at'][:10]})")


def page_how() -> None:
    st.header("Ye kaise kaam karta hai?")
    st.markdown(
        """
        Shikayat Saathi ek **LangGraph multi-agent workflow** hai. Har agent ka
        ek clear kaam hai aur sab ek shared state par kaam karte hain:

        1. **Safety Router** pehle check karta hai ke case scope mein hai ya nahi
           (bijli, telecom/internet, banking). Scope se bahar ho to refer out.
        2. **Intake** text se facts nikalta hai (amount, date, reference number).
        3. **Triage** category, company aur severity decide karta hai.
        4. **Completeness Checker** dekhta hai ke zaroori info missing to nahi.
        5. **Clarifier** missing info par graph ko rok kar aap se sawal poochta hai
           (human-in-the-loop, conditional edge + loop, max 2 rounds).
        6. **Authority Router** decide karta hai: pehle company, ya seedha regulator.
        7. **Drafter** formal complaint letter likhta hai.
        8. **Critic** letter check karta hai ke koi fact invent to nahi hua.
           Issue ho to letter dobara banta hai (revision loop, max 2).
        9. **Action Planner** evidence checklist aur escalation plan banata hai.

        Authority ki maloomat `data/authorities.json` mein hain, har entry ke
        sath official source link aur verified date hai.
        """)
    st.warning(DISCLAIMER)


st.sidebar.markdown("## 🧭 Shikayat Saathi")
st.sidebar.caption("Consumer Complaint Escalation Assistant")
page = st.sidebar.radio("Menu", ["New Complaint", "My Cases", "How It Works"])
st.sidebar.caption(DISCLAIMER)
if page == "New Complaint":
    page_new()
elif page == "My Cases":
    page_cases()
else:
    page_how()
