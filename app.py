"""Shikayat Saathi: consumer complaint escalation assistant.

Premium Streamlit UI over a LangGraph multi-agent workflow. Works without
any API key (deterministic template letter); with GROQ_API_KEY in .env the
English letter can be polished by the LLM. It never submits complaints and
is not legal advice.
"""
from __future__ import annotations

import difflib
import html
import os
import urllib.error
import urllib.request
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
from core.voice import SUPPORTED_AUDIO_EXTENSIONS, transcribe_audio
from core.guide import (answer_guide_smart, quick_replies_for,
                        welcome_for)
from core.theme import (chip_html, guide_mascot_html, hero_html,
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
from core.source_finder import build_source_panel, email_draft_url
from core.state import initial_state
from core.supervisor import SUB_AGENTS, annotate_trace

load_dotenv()

st.set_page_config(page_title="Shikayat Saathi", page_icon="🚉", layout="wide",
                   initial_sidebar_state="expanded")

CSS = """
<style>
.card{border:2px solid #CFC4B0;border-radius:16px;padding:24px 28px;background:#FFFFFF;margin-bottom:24px;color:#14213D;box-shadow:0 5px 16px rgba(20,33,61,.07);font-size:21px;line-height:1.55;}
.card-soft{background:#FFFFFF}.card-warn{background:#FFF7FB;border-color:#CFC4B0;border-left:8px solid #B5176B;}
.badge{display:inline-block;padding:7px 15px;border-radius:999px;font-size:18px;font-weight:800;background:#EEF0F7;color:#1B2A5C;border:2px solid #1B2A5C;}
.badge-warn,.badge-amber{background:#B5176B;color:#FFFFFF;border-color:#B5176B;}
.timeline{margin:12px 0 24px}.tl-item{display:flex;gap:20px;position:relative;padding-bottom:28px;}
.tl-item::before{content:"";position:absolute;left:21px;top:48px;bottom:0;width:4px;background:#CFC4B0;}
.tl-item:last-child::before{display:none}
.tl-dot{flex:0 0 44px;width:44px;height:44px;border-radius:50%;display:grid;place-items:center;font-weight:900;font-size:20px;background:#FFFFFF;color:#4A5675;border:3px solid #CFC4B0;z-index:1;}
.tl-active .tl-dot{background:#B5176B;color:#FFFFFF;border-color:#B5176B;box-shadow:0 0 0 8px rgba(181,23,107,.20);}
.tl-body h4{margin:6px 0;color:#14213D}.tl-body p{margin:0;color:#4A5675;line-height:1.55;font-size:20px;}
.tl-body a{color:#1B2A5C;font-weight:800;}
.agentflow{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin:10px 0 24px;}
.agent{background:#FFFFFF;color:#14213D;border:2px solid #1B2A5C;border-radius:12px;padding:12px 16px;font-size:19px;font-weight:800;}
.agent small{display:block;font-weight:700;color:#4A5675;font-size:17px;}
.aarrow{color:#1B2A5C;font-weight:900;font-size:24px;}
.stepper{background:#FFFFFF;border:2px solid #CFC4B0;border-radius:18px;padding:28px;margin:20px 0;box-shadow:0 5px 16px rgba(20,33,61,.07);}
.stepper-title{font-size:32px;font-weight:800;color:#14213D;margin-bottom:8px;}
.step-row{display:flex;gap:18px;align-items:flex-start;padding:16px 0;border-bottom:2px solid #E7DFCF}
.step-row:last-child{border-bottom:none}
.step-row strong{font-size:23px;color:#14213D;}
.step-icon{flex:0 0 44px;width:44px;height:44px;border-radius:50%;display:grid;place-items:center;background:#FFFFFF;color:#1B2A5C;border:3px solid #1B2A5C;font-weight:900;font-size:22px;}
.step-active .step-icon{background:#B5176B;color:#fff;border-color:#B5176B;box-shadow:0 0 0 7px rgba(181,23,107,.20);}
.step-pending{opacity:.78}.step-chip{display:inline-block;background:#EEF0F7;color:#1B2A5C;border:2px solid #1B2A5C;border-radius:999px;padding:4px 13px;font-size:18px;font-weight:800;margin-left:10px;}
.small{font-size:20px;color:#4A5675;line-height:1.55;}
.agentgrid{display:grid;grid-template-columns:repeat(3,1fr);gap:24px;margin:20px 0 32px;}
@media(max-width:900px){.agentgrid{grid-template-columns:1fr}}
.agentcard{background:#FFFFFF;border:2px solid #CFC4B0;border-radius:16px;padding:24px;min-height:170px;box-shadow:0 5px 16px rgba(20,33,61,.07);}
.agentcard h4{margin:0 0 10px;color:#14213D;}
.agentcard p{margin:0;color:#4A5675;line-height:1.55;font-size:20px;}
.guide-empty{border:2px dashed #CFC4B0;border-radius:16px;padding:26px 30px;background:#FFFFFF;color:#4A5675;line-height:1.6;font-size:21px;margin-top:32px;}
.guide-empty strong{color:#14213D;}
.ss-cat-heading{font-size:36px;font-weight:800;color:#14213D;margin:40px 0 20px;line-height:1.25;}
/* v10: card is a keyed Streamlit container so the action button sits
   inside the same border, below the text, with no overlap/clipping. */
[class*="st-key-catcard_"]{background:#FFFFFF;border:2px solid #1B2A5C;border-radius:18px;padding:24px 22px;box-shadow:0 5px 16px rgba(20,33,61,.08);margin-bottom:24px;height:auto;min-height:0;}
[class*="st-key-catcard_"]:hover{border-color:#B5176B;}
[class*="st-key-catcard_"][class*="_selected"]{border-color:#B5176B;background:#FFF7FB;box-shadow:0 0 0 4px rgba(181,23,107,.16);}
[class*="st-key-catcard_"]>div{gap:14px;}
.ss-cat-icon{color:#1B2A5C;line-height:0;}
[class*="_selected"] .ss-cat-icon{color:#B5176B;}
.ss-cat-name{font-size:28px;font-weight:800;color:#14213D;line-height:1.25;overflow-wrap:normal;word-break:normal;}
.ss-cat-example{font-size:20px;color:#3F4A6B;line-height:1.5;min-height:60px;}
.ss-cat-path{font-size:20px;font-weight:800;color:#1B2A5C;line-height:1.45;overflow-wrap:normal;word-break:normal;}
.ss-privacy{font-size:19px;color:#3F4A6B;line-height:1.55;margin:16px 0 4px;font-weight:600;}
.ss-tone-label{font-size:27px;font-weight:800;color:#14213D;margin:24px 0 12px;line-height:1.3;}
.ss-steps{display:flex;align-items:center;gap:10px;flex-wrap:wrap;background:#FFFFFF;border:2px solid #CFC4B0;border-radius:18px;padding:22px 24px;margin:36px 0 20px;box-shadow:0 5px 16px rgba(20,33,61,.07);}
.ss-step-item{display:flex;align-items:center;gap:10px;font-size:20px;font-weight:800;color:#14213D;line-height:1.35;}
.ss-step-num{flex:0 0 38px;width:38px;height:38px;border-radius:50%;background:#1B2A5C;color:#F4EFE6;display:grid;place-items:center;font-size:19px;font-weight:900;}
.ss-step-arrow{color:#1B2A5C;font-weight:900;font-size:24px;}
.ss-footer{font-size:18px;color:#3F4A6B;line-height:1.55;border-top:2px solid #CFC4B0;padding-top:18px;margin-top:36px;}
[class*="st-key-category_"] button{min-height:60px!important;font-size:20px!important;padding:12px 14px!important;}
[class*="st-key-tone_"] button{min-height:56px!important;height:56px;font-size:21px!important;border-radius:999px!important;}
[class*="st-key-tone_"][class*="_selected"] button{background:#1B2A5C!important;color:#F4EFE6!important;border-color:#1B2A5C!important;}
[class*="st-key-tone_"][class*="_selected"] button p{color:#F4EFE6!important;}
[class*="st-key-run_complaint"] button{min-height:64px!important;height:64px;font-size:22px!important;}
[class*="st-key-run_complaint"] button p{font-size:22px!important;color:#fff!important;}
[class*="st-key-demo_home"] button{min-height:64px!important;height:64px;font-size:21px!important;}
/* Equal-height guide quick-reply chips */
[class*="st-key-guide_"][class*="_quick_"] button{min-height:76px!important;height:100%;font-size:20px!important;padding:16px 18px!important;}
[class*="st-key-guide_"][class*="_quick_"] button p{font-size:20px!important;}
[class*="st-key-open_guide_home"] button{min-height:56px!important;}
/* v12 approved slider: main complaint column + right examples slider. */
[class*="st-key-examples_panel"]{position:sticky;top:16px;background:#FFFCF6;border:2px solid #CFC4B0;border-radius:20px;padding:18px;box-shadow:0 8px 24px rgba(20,33,61,.08);}
[class*="st-key-examples_panel"] .ss-cat-heading{font-size:29px;margin:0 0 16px;line-height:1.35;}
[class*="st-key-examples_panel"] [class*="st-key-catcard_"]{padding:16px 18px;margin-bottom:14px;border-radius:16px;}
[class*="st-key-examples_panel"] [class*="st-key-catcard_"]>div{gap:7px;}
[class*="st-key-examples_panel"] .ss-cat-icon svg{width:28px;height:28px;}
[class*="st-key-examples_panel"] .ss-cat-name{font-size:25px;}
[class*="st-key-examples_panel"] .ss-cat-example{font-size:19px;min-height:0;}
[class*="st-key-examples_panel"] .ss-cat-path{font-size:20px;}
.ss-slider-heading{font-size:27px;white-space:nowrap;font-weight:900;color:#14213D;line-height:1.35;margin:0 0 6px;}
.ss-slider-instruction{font-size:18px;color:#4A5675;line-height:1.55;margin:0 0 16px;font-weight:600;}
.ss-slider-dots{display:flex;justify-content:center;align-items:center;gap:8px;margin:16px 0 8px;}
.ss-slider-dot{width:11px;height:11px;border-radius:50%;background:#CFC4B0;display:inline-block;}
.ss-slider-dot.active{width:28px;border-radius:999px;background:#B5176B;}
.ss-slider-counter{text-align:center;font-size:18px;color:#4A5675;font-weight:800;line-height:1.5;}
[class*="st-key-examples_panel"] [class*="st-key-catcard_"]{border-color:#B5176B;background:#FFF7FB;box-shadow:0 0 0 4px rgba(181,23,107,.14);margin-bottom:0;min-height:245px;}
[class*="st-key-slider_prev"] button,[class*="st-key-slider_next"] button{width:52px!important;min-width:52px!important;flex:0 0 52px!important;aspect-ratio:1/1;height:52px!important;min-height:52px!important;border-radius:50%!important;padding:0!important;font-size:34px!important;font-weight:900!important;line-height:1!important;}
[class*="st-key-slider_prev"] button{background:#FFFFFF!important;color:#1B2A5C!important;border:2px solid #1B2A5C!important;}
[class*="st-key-slider_next"] button{background:#1B2A5C!important;color:#FFFFFF!important;border:2px solid #1B2A5C!important;}
[class*="st-key-slider_prev"] button p,[class*="st-key-slider_next"] button p{font-size:34px!important;line-height:1!important;}
[class*="st-key-slider_arrow_"]{display:flex;align-items:center;justify-content:center;min-height:245px;}
/* v15 typing/voice toggle: typing visible first, voice one tap away. */
.ss-input-heading{font-size:30px;font-weight:900;color:#14213D;line-height:1.35;margin:0 0 14px;}
[class*="st-key-input_mode_"] button{min-height:62px!important;height:62px;font-size:21px!important;border-radius:999px!important;font-weight:900!important;}
[class*="st-key-input_mode_"][class*="_selected"] button{background:#1B2A5C!important;color:#F4EFE6!important;border-color:#1B2A5C!important;}
[class*="st-key-input_mode_"][class*="_selected"] button p{color:#F4EFE6!important;}
/* v13 voice complaint input: compact card directly above textbox. */
[class*="st-key-voice_panel"]{background:#FFFCF6;border:2px solid #1B2A5C;border-radius:18px;padding:20px 22px;margin:0 0 22px;box-shadow:0 5px 16px rgba(20,33,61,.07);}
.ss-voice-heading{font-size:29px;font-weight:900;color:#14213D;line-height:1.35;margin:0 0 6px;}
.ss-voice-instruction{font-size:19px;color:#3F4A6B;line-height:1.55;margin:0 0 16px;font-weight:600;}
.ss-voice-privacy{font-size:18px;color:#3F4A6B;line-height:1.55;margin:14px 0 0;font-weight:600;}
[class*="st-key-voice_mode_"] button{min-height:58px!important;height:58px;font-size:20px!important;border-radius:999px!important;}
[class*="st-key-voice_mode_"][class*="_selected"] button{background:#1B2A5C!important;color:#F4EFE6!important;border-color:#1B2A5C!important;}
[class*="st-key-voice_mode_"][class*="_selected"] button p{color:#F4EFE6!important;}
[class*="st-key-transcribe_voice"] button{min-height:62px!important;height:62px;font-size:21px!important;background:#1B2A5C!important;color:#F4EFE6!important;border-color:#1B2A5C!important;}
[class*="st-key-transcribe_voice"] button p{color:#F4EFE6!important;}
[class*="st-key-voice_panel"] [data-testid="stAudioInput"] label,
[class*="st-key-voice_panel"] [data-testid="stFileUploader"] label{font-size:20px!important;font-weight:800!important;color:#14213D!important;}
/* v14 official source finder */
[class*="st-key-source_finder_panel"]{background:#FFFCF6;border:3px solid #1B2A5C;border-radius:20px;padding:24px 26px;margin:24px 0 28px;box-shadow:0 8px 24px rgba(20,33,61,.09);}
.ss-source-heading{font-size:34px;font-weight:900;color:#14213D;line-height:1.3;margin:0 0 8px;}
.ss-source-sub{font-size:20px;color:#3F4A6B;line-height:1.55;font-weight:700;margin:0 0 18px;}
.ss-source-authority{font-size:27px;font-weight:900;color:#1B2A5C;line-height:1.35;margin:10px 0;}
.ss-source-text{font-size:21px;color:#14213D;line-height:1.6;margin:10px 0;}
.ss-source-note{font-size:19px;color:#3F4A6B;line-height:1.55;font-weight:700;margin:14px 0;}
.ss-source-steps{font-size:21px;color:#14213D;line-height:1.65;margin:12px 0 18px;padding-inline-start:28px;}
.ss-source-steps li{margin:8px 0;}
[class*="st-key-source_finder_panel"] .stLinkButton>a,[class*="st-key-source_finder_panel"] .stButton>button,[class*="st-key-source_finder_panel"] .stDownloadButton>button{width:100%;min-height:62px;}
@media(max-width:1000px){
 [class*="st-key-home_layout"] [data-testid="stHorizontalBlock"]{flex-wrap:wrap!important;}
 [class*="st-key-home_layout"] [data-testid="stColumn"]{flex:1 1 100%!important;width:100%!important;min-width:100%!important;}
 [class*="st-key-examples_panel"]{position:static;}
}
</style>
"""
inject_theme(st.session_state.get("ui_language", "roman"))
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


TEXT = {
    "roman": {
        "hero_sub": "Aap ki shikayat, sahi jagah tak. Letter aur plan taiyar.",
        "guide_title": "Saathi Guide se poochein",
        "guide_sub": "Confused hain ke kya likhna hai? Category, privacy, escalation ya letter download, main Roman Urdu mein simple guide kar dunga.",
        "guide_ask": "Saathi Guide se sawal poochein",
        "guide_button": "Guide se poochein",
        "guide_clear": "Guide chat clear karein",
        "examples": "Misaal try karein",
        "complaint": "Aap ki shikayat kya hai?",
        "tone": "Letter ka tone",
        "run": "Shikayat tayyar karo",
        "demo": "Demo chalao",
        "help": "Help",
        "back": "Wapas New Complaint",
        "guide_placeholder": "Masalan: reply na aye to kya karun?",
        "guide_empty": "Pehle sawal likhein ya quick sawal choose karein.",
        "nav": ["New Complaint", "My Cases", "Evaluation", "How It Works"],
        "cases": "My Cases", "evaluation": "Evaluation Dashboard",
        "how": "Ye kaise kaam karta hai?",
        "language": "Language / Zuban",
        "categories_heading": "Aap in masalon par shikayat likh sakte hain",
        "slider_heading": "Misaal choose karein",
        "slider_instruction": "Arrow se category badlein, phir misaal bhar dein.",
        "slider_previous": "Pichli category",
        "slider_next": "Agli category",
        "fill_example": "Ye misaal bharein",
        "tone_polite": "Polite (naram lehja)",
        "tone_firm": "Firm (sakht lehja)",
        "privacy": "CNIC, OTP, PIN ya full account number na likhein. Sensitive details LLM se pehle mask ho jati hain.",
        "input_heading": "Complaint kaisay likhni hai?",
        "input_write": "✍ Likh kar",
        "input_voice": "🎙 Bol kar",
        "voice_heading": "Bol kar shikayat likhein",
        "voice_instruction": "Likhna mushkil hai? Mic se bol dein ya audio upload karein. Text box mein transcript aa jayega, pehle check karke phir agents chalao.",
        "voice_record": "Mic se bolen",
        "voice_upload": "Audio upload karein",
        "voice_record_label": "Apni shikayat bol kar record karein",
        "voice_upload_label": "Audio file choose karein (wav, mp3, m4a, ogg, webm)",
        "voice_transcribe": "Bolay hue ko text mein badlein",
        "voice_privacy": "Audio sirf tab transcription ke liye jata hai jab aap record/upload karke button dabayein. CNIC, OTP, PIN ya full account number na bolen.",
        "voice_success": "Transcript text box mein aa gaya hai. Pehle parh kar theek karein, phir Shikayat tayyar karo dabayein.",
        "voice_no_audio": "Pehle mic se record karein ya audio file upload karein.",
        "voice_no_key": "Voice ke liye GROQ_API_KEY aur internet chahiye. Abhi typed shikayat phir bhi chalegi.",
        "voice_failed": "Audio text mein nahi badla. Internet check karke dobara try karein, ya shikayat type kar dein.",
        "voice_unsupported": "Ye audio format supported nahi. wav, mp3, m4a, ogg ya webm use karein.",
        "voice_too_large": "Audio file bohat bari hai. Chhoti recording upload karein.",
        "voice_empty": "Transcript khali aya. Thoda saaf aur qareeb se bol kar dobara try karein.",
        "voice_working": "Aap ki awaz ko text mein badla ja raha hai...",
        "source_heading": "Complaint kahan aur kaisay bhejein?",
        "source_sub": "Verified authority pehle, phir official source se confirm karke khud bhejein.",
        "source_level": "Level",
        "source_why": "Ye authority kyun?",
        "source_channel": "Bhejne ka tareeqa",
        "source_verified": "Verified official source",
        "source_unverified": "Unverified guidance",
        "source_checked": "Source checked",
        "source_open": "Official source kholein",
        "source_copy": "Letter copy karein",
        "source_copy_help": "Neeche copy-ready letter hai. Box ke copy icon se copy karein.",
        "source_whatsapp": "WhatsApp par share karein",
        "source_email": "Email draft kholein",
        "source_reminder": "Follow-up reminder (.ics)",
        "source_search": "Official source search links",
        "source_company_missing": "Company ka naam missing hai, is liye company-specific channel confirm nahi ho sakta. Official regulator/source links se shuru karein aur facts edit karke company add karein.",
        "steps": ["Shikayat likhein", "Agents samjhein", "Sawal ka jawab", "Letter tayyar", "Escalation plan"],
    },
    "en": {
        "hero_sub": "Your complaint, routed to the right place. Letter and plan ready.",
        "guide_title": "Ask Saathi Guide",
        "guide_sub": "Not sure what to write? I can guide you on categories, privacy, escalation, and letter downloads in simple English.",
        "guide_ask": "Ask Saathi Guide a question",
        "guide_button": "Ask the guide",
        "guide_clear": "Clear guide chat",
        "examples": "Try an example",
        "complaint": "What is your complaint?",
        "tone": "Letter tone",
        "run": "Prepare my complaint",
        "demo": "Run demo",
        "help": "Help",
        "back": "Back to New Complaint",
        "guide_placeholder": "Example: what if they do not reply?",
        "guide_empty": "Write a question first, or choose a quick question.",
        "nav": ["New Complaint", "My Cases", "Evaluation", "How It Works"],
        "cases": "My Cases", "evaluation": "Evaluation Dashboard",
        "how": "How does it work?",
        "language": "Language",
        "categories_heading": "Complaints you can write about",
        "slider_heading": "Choose an example",
        "slider_instruction": "Use the arrows to change category, then fill the example.",
        "slider_previous": "Previous category",
        "slider_next": "Next category",
        "fill_example": "Fill this example",
        "tone_polite": "Polite",
        "tone_firm": "Firm",
        "privacy": "Do not write your CNIC, OTP, PIN, or full account number. Sensitive details are masked before any LLM call.",
        "input_heading": "How would you like to give your complaint?",
        "input_write": "✍ Type it",
        "input_voice": "🎙 Speak it",
        "voice_heading": "Speak your complaint",
        "voice_instruction": "Hard to type? Record with the mic or upload audio. The transcript will appear in the text box for you to check before running the agents.",
        "voice_record": "Record with mic",
        "voice_upload": "Upload audio",
        "voice_record_label": "Record your complaint",
        "voice_upload_label": "Choose an audio file (wav, mp3, m4a, ogg, webm)",
        "voice_transcribe": "Turn speech into text",
        "voice_privacy": "Audio is sent for transcription only when you record/upload it and press the button. Do not speak your CNIC, OTP, PIN, or full account number.",
        "voice_success": "The transcript is in the text box. Read and correct it first, then press Prepare my complaint.",
        "voice_no_audio": "Record with the mic or upload an audio file first.",
        "voice_no_key": "Voice needs a GROQ_API_KEY and internet. Typed complaints still work.",
        "voice_failed": "The audio could not be transcribed. Check your internet and try again, or type the complaint.",
        "voice_unsupported": "This audio format is not supported. Use wav, mp3, m4a, ogg, or webm.",
        "voice_too_large": "The audio file is too large. Upload a shorter recording.",
        "voice_empty": "The transcript came back empty. Speak clearly, closer to the mic, and try again.",
        "voice_working": "Turning your voice into text...",
        "source_heading": "Where and how should I send this complaint?",
        "source_sub": "Verified authority first, then confirm on the official source and send it yourself.",
        "source_level": "Level",
        "source_why": "Why this authority?",
        "source_channel": "How to send",
        "source_verified": "Verified official source",
        "source_unverified": "Unverified guidance",
        "source_checked": "Source checked",
        "source_open": "Open official source",
        "source_copy": "Copy the letter",
        "source_copy_help": "The copy-ready letter is below. Use the copy icon on the box.",
        "source_whatsapp": "Share on WhatsApp",
        "source_email": "Open email draft",
        "source_reminder": "Follow-up reminder (.ics)",
        "source_search": "Official source search links",
        "source_company_missing": "The company name is missing, so a company-specific channel cannot be confirmed. Start with the official regulator/source links and edit the facts to add the company.",
        "steps": ["Write complaint", "Agents understand", "Answer questions", "Letter ready", "Escalation plan"],
    },
    "ur": {
        "hero_sub": "آپ کی شکایت، صحیح جگہ تک۔ خط اور منصوبہ تیار۔",
        "guide_title": "ساتھی گائیڈ سے پوچھیں",
        "guide_sub": "سمجھ نہیں آ رہا کیا لکھنا ہے؟ کیٹیگری، پرائیویسی، اسکیلیشن یا خط ڈاؤن لوڈ پر میں آسان اردو میں رہنمائی کروں گا۔",
        "guide_ask": "ساتھی گائیڈ سے سوال پوچھیں",
        "guide_button": "گائیڈ سے پوچھیں",
        "guide_clear": "گائیڈ چیٹ صاف کریں",
        "examples": "مثال آزمائیں",
        "complaint": "آپ کی شکایت کیا ہے؟",
        "tone": "خط کا لہجہ",
        "run": "شکایت تیار کریں",
        "demo": "ڈیمو چلائیں",
        "help": "مدد",
        "back": "نئی شکایت پر واپس",
        "guide_placeholder": "مثلاً: جواب نہ آئے تو کیا کروں؟",
        "guide_empty": "پہلے سوال لکھیں یا فوری سوال منتخب کریں۔",
        "nav": ["نئی شکایت", "میرے کیسز", "ایویلیوایشن", "یہ کیسے کام کرتا ہے؟"],
        "cases": "میرے کیسز", "evaluation": "ایویلیوایشن ڈیش بورڈ",
        "how": "یہ کیسے کام کرتا ہے؟",
        "language": "زبان / Language",
        "categories_heading": "آپ ان مسائل پر شکایت لکھ سکتے ہیں",
        "slider_heading": "مثال منتخب کریں",
        "slider_instruction": "تیر سے کیٹیگری بدلیں، پھر مثال بھر دیں۔",
        "slider_previous": "پچھلی کیٹیگری",
        "slider_next": "اگلی کیٹیگری",
        "fill_example": "یہ مثال بھریں",
        "tone_polite": "نرم لہجہ",
        "tone_firm": "سخت لہجہ",
        "privacy": "شناختی کارڈ، او ٹی پی، پن یا مکمل اکاؤنٹ نمبر نہ لکھیں۔ حساس تفصیلات ایل ایل ایم سے پہلے چھپا دی جاتی ہیں۔",
        "input_heading": "شکایت کیسے دینی ہے؟",
        "input_write": "✍ لکھ کر",
        "input_voice": "🎙 بول کر",
        "voice_heading": "بول کر شکایت لکھیں",
        "voice_instruction": "لکھنا مشکل ہے؟ مائیک سے بول دیں یا آڈیو اپ لوڈ کریں۔ متن خانے میں آ جائے گا، پہلے دیکھ کر پھر ایجنٹس چلائیں۔",
        "voice_record": "مائیک سے بولیں",
        "voice_upload": "آڈیو اپ لوڈ کریں",
        "voice_record_label": "اپنی شکایت بول کر ریکارڈ کریں",
        "voice_upload_label": "آڈیو فائل منتخب کریں (wav, mp3, m4a, ogg, webm)",
        "voice_transcribe": "بولے ہوئے کو متن میں بدلیں",
        "voice_privacy": "آڈیو صرف اسی وقت ٹرانسکرپشن کے لیے جاتا ہے جب آپ ریکارڈ یا اپ لوڈ کر کے بٹن دبائیں۔ شناختی کارڈ، او ٹی پی، پن یا مکمل اکاؤنٹ نمبر نہ بولیں۔",
        "voice_success": "متن خانے میں آ گیا ہے۔ پہلے پڑھ کر درست کریں، پھر شکایت تیار کریں دبائیں۔",
        "voice_no_audio": "پہلے مائیک سے ریکارڈ کریں یا آڈیو فائل اپ لوڈ کریں۔",
        "voice_no_key": "آواز کے لیے GROQ_API_KEY اور انٹرنیٹ چاہیے۔ لکھی ہوئی شکایت پھر بھی چلے گی۔",
        "voice_failed": "آڈیو متن میں نہیں بدلا۔ انٹرنیٹ دیکھ کر دوبارہ کوشش کریں، یا شکایت لکھ دیں۔",
        "voice_unsupported": "یہ آڈیو فارمیٹ سپورٹ نہیں ہوتا۔ wav، mp3، m4a، ogg یا webm استعمال کریں۔",
        "voice_too_large": "آڈیو فائل بہت بڑی ہے۔ چھوٹی ریکارڈنگ اپ لوڈ کریں۔",
        "voice_empty": "متن خالی آیا۔ صاف اور قریب سے بول کر دوبارہ کوشش کریں۔",
        "voice_working": "آپ کی آواز کو متن میں بدلا جا رہا ہے...",
        "source_heading": "شکایت کہاں اور کیسے بھیجیں؟",
        "source_sub": "پہلے تصدیق شدہ اتھارٹی، پھر سرکاری ماخذ سے تصدیق کر کے خود بھیجیں۔",
        "source_level": "لیول",
        "source_why": "یہ اتھارٹی کیوں؟",
        "source_channel": "بھیجنے کا طریقہ",
        "source_verified": "تصدیق شدہ سرکاری ماخذ",
        "source_unverified": "غیر تصدیق شدہ رہنمائی",
        "source_checked": "ماخذ چیک کیا گیا",
        "source_open": "سرکاری ماخذ کھولیں",
        "source_copy": "خط کاپی کریں",
        "source_copy_help": "نیچے کاپی کے لیے تیار خط ہے۔ خانے کے کاپی آئیکن سے کاپی کریں۔",
        "source_whatsapp": "WhatsApp پر شیئر کریں",
        "source_email": "ای میل مسودہ کھولیں",
        "source_reminder": "فالو اپ یاد دہانی (.ics)",
        "source_search": "سرکاری ماخذ تلاش کے لنک",
        "source_company_missing": "کمپنی کا نام موجود نہیں، اس لیے کمپنی کا خاص چینل تصدیق نہیں ہو سکتا۔ سرکاری ریگولیٹر/ماخذ لنک سے شروع کریں اور حقائق میں کمپنی شامل کریں۔",
        "steps": ["شکایت لکھیں", "ایجنٹس سمجھیں", "سوال کا جواب", "خط تیار", "اسکیلیشن منصوبہ"],
    },
}


def lang() -> str:
    return st.session_state.get("ui_language", "roman")


def t(key: str) -> str:
    return TEXT[lang()][key]


@st.cache_resource
def get_graph():
    return build_graph()


# --- Final Capstone: FastAPI backend connection -------------------------
# Set API_URL (for example http://localhost:8000) to run the frontend
# against the FastAPI backend. Without it the app runs the LangGraph
# workflow directly in-process, clearly labelled as direct mode.
API_URL = os.getenv("API_URL", "").rstrip("/")


def backend_mode_label() -> str:
    if API_URL:
        return f"Backend: FastAPI connected ({API_URL})"
    return "Backend: direct mode (API_URL set nahi, LangGraph isi app mein chal raha hai)"


def _api_chat(message: str, tone: str, thread_id=None):
    """POST one chat turn to the FastAPI backend; None on failure."""
    payload = json.dumps({"message": message, "tone": tone,
                          "thread_id": thread_id}).encode("utf-8")
    request = urllib.request.Request(
        API_URL + "/chat", data=payload,
        headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, ValueError):
        return None


def _result_from_api(data: Dict[str, Any], text: str, tone: str) -> Dict[str, Any]:
    """Convert an API ChatResponse into the result dict the UI renders."""
    result = dict(data)
    result["raw_text"] = text
    result["tone"] = tone
    result["in_scope"] = data.get("status") != "referred_out"
    result["completeness"] = completeness_for(data.get("facts") or {})
    result.setdefault("pii_masked_count", 0)
    result.setdefault("draft_versions", [])
    result.setdefault("critic_history", [])
    result["backend_mode"] = "fastapi"
    return result


def supervisor_panel(result: Dict[str, Any]) -> None:
    """Show the Supervisor route and which sub-agent/tool handled what."""
    decisions = result.get("supervisor_decisions") or []
    visited = result.get("sub_agents_visited") or [
        e["sub_agent"] for e in annotate_trace(result.get("trace", []))
        if e.get("sub_agent") and e["sub_agent"] != "supervisor"]
    if not decisions and not result.get("trace"):
        return
    names = {a["id"]: a["name"] for a in SUB_AGENTS}
    route = result.get("supervisor_route") or [a["id"] for a in SUB_AGENTS]
    chips = []
    for agent_id in route:
        mark = "✓ " if agent_id in visited else ""
        style = ("background:#B5176B;color:#FFFFFF;border-color:#B5176B;"
                 if agent_id == result.get("active_sub_agent") else "")
        chips.append(f'<span class="badge" style="{style}">{mark}'
                     f'{html.escape(names.get(agent_id, agent_id))}</span>')
    reason = decisions[0].get("reason", "") if decisions else ""
    show('<div class="card"><strong>Supervisor Agent routing</strong> '
         f'<span class="badge">{html.escape(backend_mode_label())}</span><br>'
         f'<span class="small">{html.escape(reason)}</span><br><br>'
         + " → ".join(chips) + "</div>")
    with st.expander("Kaun se sub-agent / tool ne kya kiya?"):
        for entry in annotate_trace(result.get("trace", [])):
            st.markdown(
                f"**{entry.get('node', '')}** · "
                f"{names.get(entry.get('sub_agent', ''), entry.get('sub_agent', ''))} · "
                f"tool: `{entry.get('tool', '')}`  \n"
                f"{entry.get('decision', '')}")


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
        rows.append('<div class="step-row step-active"><div class="step-icon">?</div><div>'
                    '<strong>Clarifier</strong><span class="step-chip">Aap ke jawab ka intezar</span><br>'
                    '<span class="small">Graph pause hai. Jawab milte hi agents resume honge.</span></div></div>')
    else:
        for agent in CANONICAL_AGENTS:
            if agent not in seen and agent != "Clarifier":
                rows.append(f'<div class="step-row step-pending"><div class="step-icon">…</div>'
                            f'<div><strong>{agent}</strong></div></div>')
    return ('<div class="stepper"><div class="stepper-title">Live Agent Pipeline</div>'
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
    st.session_state.stream_events = []
    if API_URL:
        data = _api_chat(text, tone)
        if data is not None:
            st.session_state.thread_id = data.get("thread_id")
            st.session_state.result = _result_from_api(data, text, tone)
            st.session_state.saved_case_id = None
            st.session_state.evidence_checked = {}
            return
        st.warning("FastAPI backend se jawab nahi aya, direct mode mein "
                   "chala rahi hun. Backend check karein: " + API_URL)
    thread_id = uuid.uuid4().hex
    config = {"configurable": {"thread_id": thread_id}}
    st.session_state.thread_id = thread_id
    result = stream_graph(initial_state(text, tone=tone), config)
    result["backend_mode"] = "direct"
    st.session_state.result = result
    st.session_state.saved_case_id = None
    st.session_state.evidence_checked = {}


def resume_case(answer: str) -> None:
    previous = st.session_state.get("result") or {}
    if API_URL and previous.get("backend_mode") == "fastapi":
        data = _api_chat(answer, previous.get("tone", "polite"),
                         thread_id=st.session_state.get("thread_id"))
        if data is not None:
            st.session_state.result = _result_from_api(
                data, previous.get("raw_text", ""), previous.get("tone", "polite"))
            st.session_state.saved_case_id = None
            return
        st.warning("FastAPI backend se jawab nahi aya. Backend check karein.")
        return
    config = {"configurable": {"thread_id": st.session_state.thread_id}}
    result = stream_graph(Command(resume=answer), config)
    result["backend_mode"] = "direct"
    st.session_state.result = result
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
    messages.append({"role": "assistant", "content": answer_guide_smart(question, lang())})


def render_guide(location: str, compact: bool = False) -> None:
    """Natural-question guide; separate from LangGraph workflow.

    Greeting is a chat bubble, not a card. Quick replies are equal-height
    chips. Input and the large Ask button share one row.
    """
    messages = _guide_messages()
    if compact:
        st.markdown(f"### {t('guide_title')}")
        st.caption(t("guide_sub"))
    else:
        show(
            '<div class="ss-guide-head">'
            + guide_mascot_html(72)
            + '<div>'
              f'<h3>{html.escape(t("guide_title"))}</h3>'
              f'<p>{html.escape(t("guide_sub"))}</p></div></div>'
        )
    visible = messages[-6:] if compact else messages[-8:]
    for message in visible:
        with st.chat_message(message["role"]):
            st.write(message["content"])
    quick_all = quick_replies_for(lang())
    quick = quick_all[:4] if compact else quick_all
    cols = st.columns(2 if compact else 4)
    for index, question in enumerate(quick):
        with cols[index % len(cols)]:
            if st.button(question, key=f"guide_{location}_quick_{index}",
                         width="stretch"):
                _ask_guide(question)
                st.rerun()
    with st.form(f"guide_{location}_form", clear_on_submit=True):
        input_col, ask_col = st.columns([3.2, 1.2])
        with input_col:
            question = st.text_input(
                t("guide_ask"),
                placeholder=t("guide_placeholder"),
                key=f"guide_{location}_question",
                label_visibility="collapsed",
            )
        with ask_col:
            asked = st.form_submit_button(t("guide_button"), type="primary",
                                          width="stretch")
    if asked:
        if question.strip():
            _ask_guide(question)
            st.rerun()
        else:
            st.warning(t("guide_empty"))
    st.caption(DISCLAIMER)
    if st.button(t("guide_clear"), key=f"guide_{location}_clear"):
        st.session_state.guide_messages = [{"role": "assistant", "content": welcome_for(lang())}]
        st.rerun()

def hero() -> None:
    show(hero_html(
        "Shikayat Saathi",
        t("hero_sub"),
        chips=[],
        ladder=["Helpline / Support", "Formal written complaint", "Regulator / Consumer body"],
        active=0,
    ))


CATEGORY_SAMPLES = {
    "electricity": "Bijli bill (K-Electric)",
    "gas": "Gas bill (SSGC)",
    "telecom": "Internet (PTCL)",
    "banking": "Bank deduction (HBL)",
    "ecommerce": "Online order (Daraz)",
}

# v10 card bugfix: 3+2 white category cards below the complaint box.
# The button inside each card fills the textbox with that category example.
CATEGORY_CARDS = {
    "roman": [
        ("electricity", "Bijli", "Ghalat bill, meter reading, load shedding", "Company \u2192 NEPRA"),
        ("gas", "Gas", "Zyada gas bill, meter ya supply ka masla", "Company \u2192 OGRA"),
        ("telecom", "Telecom", "Internet slow, balance deduction, signal masla", "Operator \u2192 PTA"),
        ("banking", "Banking", "Amount deduction, ATM ya account block", "Bank \u2192 Banking Mohtasib"),
        ("ecommerce", "Online order", "Khali dabba, ghalat parcel, refund na milna", "Seller \u2192 Consumer body"),
    ],
    "en": [
        ("electricity", "Electricity", "Wrong bill, meter reading, load shedding", "Company \u2192 NEPRA"),
        ("gas", "Gas", "High gas bill, meter or supply problem", "Company \u2192 OGRA"),
        ("telecom", "Telecom", "Internet slow, balance deduction, signal problem", "Operator \u2192 PTA"),
        ("banking", "Banking", "Amount deduction, ATM or account block", "Bank \u2192 Banking Mohtasib"),
        ("ecommerce", "Online order", "Empty box, wrong parcel, refund not received", "Seller \u2192 Consumer body"),
    ],
    "ur": [
        ("electricity", "بجلی", "غلط بل، میٹر ریڈنگ، لوڈ شیڈنگ", "کمپنی \u2190 نیپرا"),
        ("gas", "گیس", "زیادہ گیس بل، میٹر یا سپلائی کا مسئلہ", "کمپنی \u2190 اوگرا"),
        ("telecom", "ٹیلی کام", "سست انٹرنیٹ، بیلنس کٹوتی، سگنل کا مسئلہ", "آپریٹر \u2190 پی ٹی اے"),
        ("banking", "بینکنگ", "رقم کٹوتی، اے ٹی ایم یا اکاؤنٹ بلاک", "بینک \u2190 بینکنگ محتسب"),
        ("ecommerce", "آن لائن آرڈر", "خالی ڈبہ، غلط پارسل، رقم واپس نہ ملنا", "بیچنے والا \u2190 کنزیومر ادارہ"),
    ],
}

_ICON_PATHS = {
    "electricity": '<path d="M13 2 4 14h6l-1 8 9-12h-6l1-8z"/>',
    "gas": '<path d="M12 3c1 4-4 6-4 10a4.5 4.5 0 0 0 9 0c0-2-1-3.5-2-5-.3 1.2-1 2-2 2.5C13.5 7.5 13 5 12 3z"/><path d="M12 21a2.6 2.6 0 0 1-2.6-2.6c0-1.8 1.6-2.6 2.6-4.4 1 1.8 2.6 2.6 2.6 4.4A2.6 2.6 0 0 1 12 21z"/>',
    "telecom": '<path d="M4 10a12 12 0 0 1 16 0"/><path d="M7 13.5a7.5 7.5 0 0 1 10 0"/><path d="M10 17a3.6 3.6 0 0 1 4 0"/><circle cx="12" cy="20" r="1.4" fill="currentColor" stroke="none"/>',
    "banking": '<path d="M3 9.5 12 4l9 5.5"/><path d="M5 10v8M9.5 10v8M14.5 10v8M19 10v8"/><path d="M3 20h18"/>',
    "ecommerce": '<path d="M4 8.5 12 4l8 4.5v7L12 20l-8-4.5v-7z"/><path d="M4 8.5 12 13l8-4.5"/><path d="M12 13v7"/>',
}


def category_icon_html(key: str) -> str:
    return (
        '<svg width="34" height="34" viewBox="0 0 24 24" fill="none" '
        'stroke="currentColor" stroke-width="1.9" stroke-linecap="round" '
        f'stroke-linejoin="round" aria-hidden="true">{_ICON_PATHS[key]}</svg>')


def _fill_category(key: str) -> None:
    st.session_state.selected_category = key
    st.session_state.input_mode = "write"
    st.session_state.complaint_text = SAMPLES[CATEGORY_SAMPLES[key]]


def _move_category_slider(delta: int) -> None:
    total = len(CATEGORY_CARDS[lang()])
    current = int(st.session_state.get("category_slider_index", 0))
    st.session_state.category_slider_index = (current + delta) % total


def render_category_cards() -> None:
    """Approved right-panel slider: one category card at a time."""
    cards = CATEGORY_CARDS[lang()]
    index = int(st.session_state.get("category_slider_index", 0)) % len(cards)
    st.session_state.category_slider_index = index
    key, name, example, path = cards[index]
    show(f'<div class="ss-slider-heading">{html.escape(t("slider_heading"))}</div>'
         f'<div class="ss-slider-instruction">'
         f'{html.escape(t("slider_instruction"))}</div>')
    prev_col, card_col, next_col = st.columns([0.72, 3.4, 0.72], gap="small")
    with prev_col:
        with st.container(key="slider_arrow_prev"):
            st.button("\u2039", key="slider_prev", help=t("slider_previous"),
                      on_click=_move_category_slider, args=(-1,))
    with card_col:
        with st.container(key=f"catcard_{key}_selected"):
            show(
                f'<div class="ss-cat-icon">{category_icon_html(key)}</div>'
                f'<div class="ss-cat-name">{html.escape(name)}</div>'
                f'<div class="ss-cat-example">{html.escape(example)}</div>'
                f'<div class="ss-cat-path">{html.escape(path)}</div>')
            st.button(t("fill_example"), key=f"category_{key}",
                      width="stretch", on_click=_fill_category,
                      args=(key,))
    with next_col:
        with st.container(key="slider_arrow_next"):
            st.button("\u203a", key="slider_next", help=t("slider_next"),
                      on_click=_move_category_slider, args=(1,))
    dots = "".join(
        f'<span class="ss-slider-dot{" active" if i == index else ""}"></span>'
        for i in range(len(cards)))
    show(f'<div class="ss-slider-dots" aria-hidden="true">{dots}</div>'
         f'<div class="ss-slider-counter">{index + 1} / {len(cards)}'
         f' \u00b7 {html.escape(name)}</div>')


def render_step_strip() -> None:
    parts = []
    for i, label in enumerate(t("steps"), start=1):
        parts.append(f'<span class="ss-step-item"><span class="ss-step-num">{i}</span>'
                     f'{html.escape(label)}</span>')
        if i < len(t("steps")):
            parts.append('<span class="ss-step-arrow">\u2192</span>')
    show(f'<div class="ss-steps">{"".join(parts)}</div>')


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
            + (f'<p><a href="{html.escape(entry.get("source_url", ""))}" target="_blank">'
               f'Official source</a> (checked {html.escape(entry.get("verified_on", ""))})</p>'
               if entry.get("source_url") and entry.get("verified_on")
               else '<p><span class="badge badge-warn">Unverified guidance</span></p>')
            + '</div></div>')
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


def render_source_finder(result: Dict[str, Any]) -> None:
    """Prominent, honest where/how-to-send panel on the result page."""
    panel = build_source_panel(result, lang())
    direction = "rtl" if lang() == "ur" else "ltr"
    letter = result.get("draft") or ""
    with st.container(key="source_finder_panel"):
        badge = (f'<span class="badge">{html.escape(t("source_verified"))}</span>'
                 if panel["verified"] else
                 f'<span class="badge badge-warn">{html.escape(t("source_unverified"))}</span>')
        checked = ""
        if panel["verified"] and panel["verified_on"]:
            checked = (f'<span class="badge">{html.escape(t("source_checked"))} '
                       f'{html.escape(panel["verified_on"])}</span>')
        steps = "".join(f"<li>{html.escape(step)}</li>" for step in panel["steps"])
        show(
            f'<div dir="{direction}">'
            f'<div class="ss-source-heading">{html.escape(t("source_heading"))}</div>'
            f'<div class="ss-source-sub">{html.escape(t("source_sub"))}</div>'
            f'{badge} {checked} '
            f'<span class="badge">{html.escape(t("source_level"))} '
            f'{html.escape(str(panel["level"]))}</span>'
            f'<div class="ss-source-authority">{html.escape(panel["authority_name"])}</div>'
            + (f'<div class="ss-source-text"><strong>{html.escape(t("source_why"))}</strong> '
               f'{html.escape(panel["why"])}</div>' if panel["why"] else "")
            + f'<div class="ss-source-text"><strong>{html.escape(t("source_channel"))}:</strong> '
              f'{html.escape(panel["channel"])}</div>'
            + (f'<div class="ss-source-note">{html.escape(t("source_company_missing"))}</div>'
               if panel["company_missing"] else "")
            + f'<ol class="ss-source-steps">{steps}</ol>'
              f'<div class="ss-source-note">{html.escape(panel["note"])} '
              f'{html.escape(panel["no_submission_note"])}</div>'
              f'</div>')

        b1, b2, b3 = st.columns(3)
        if panel["source_url"]:
            b1.link_button(t("source_open"), panel["source_url"], width="stretch")
        else:
            b1.button(t("source_open"), disabled=True, key="source_open_disabled")
        if b2.button(t("source_copy"), key="source_copy_letter", width="stretch"):
            st.session_state.show_source_copy = True
        b3.link_button(t("source_whatsapp"), whatsapp_share_url(letter), width="stretch")
        b4, b5 = st.columns(2)
        b4.link_button(t("source_email"), email_draft_url(letter), width="stretch")
        b5.download_button(
            t("source_reminder"), data=build_ics(result, date.today()),
            file_name="shikayat_followups.ics", mime="text/calendar",
            key="source_followup_ics", width="stretch")
        if st.session_state.get("show_source_copy"):
            st.caption(t("source_copy_help"))
            st.code(letter, language=None)

        if panel["search_links"]:
            st.markdown(f"**{t('source_search')}**")
            cols = st.columns(2)
            for index, link in enumerate(panel["search_links"]):
                cols[index % 2].link_button(link["label"], link["url"], width="stretch")



def show_result(result: Dict[str, Any]) -> None:
    supervisor_panel(result)
    if not result.get("in_scope", True):
        st.warning(result.get("refer_out_reason") or "Ye case scope se bahar hai.")
        show_trace(result)
        return

    facts = result.get("facts", {})
    authority = result.get("authority") or {}
    meter = result.get("completeness") or completeness_for(facts)
    cols = st.columns(2)
    cols[0].metric("Category", (result.get("category") or "-").title())
    cols[1].metric("Company", facts.get("company") or "Not provided")
    cols = st.columns(2)
    cols[0].metric("Severity", (result.get("severity") or "-").title())
    cols[1].metric("Level", result.get("escalation_level", 1))
    st.info(result.get("summary_roman_urdu") or "")
    with st.expander("Copy-ready Roman Urdu summary"):
        st.code(result.get("summary_roman_urdu") or "", language=None)

    if result.get("needs_review"):
        st.warning("Critic ne kuch issues flag kiye hain. Letter bhejne se pehle khud "
                   "review karein: " + "; ".join(result.get("critic_issues", [])))

    render_source_finder(result)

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

    left, right = st.columns(2)
    with left:
        st.markdown(f"""
            <div class="card card-soft"><strong>Ye authority kyun?</strong><br>
            <span class="small">{html.escape(result.get('authority_reason') or '')}</span><br>
            <strong>{html.escape(authority.get('name', ''))}</strong><br>
            {('<span class="badge">Source checked ' + html.escape(authority.get('verified_on', '')) + '</span><br>'
              '<a href="' + html.escape(authority.get('source_url', '')) + '" target="_blank">'
              + html.escape(authority.get('source_url', '')) + '</a>')
             if authority.get('verified_on') and authority.get('source_url')
             else '<span class="badge">Unverified guidance: apne province / seller channel confirm karein</span>'}</div>
            """, unsafe_allow_html=True)
    with right:
        st.markdown("**Completeness meter**")
        st.progress(meter.get("ratio", 0),
                    text=f"{meter.get('present_count', 0)}/{meter.get('total_count', 0)} tracked fields present")
        st.caption("Ye deterministic field-count hai, AI confidence nahi.")
        if meter.get("missing"):
            st.warning("Missing maloomat: " + ", ".join(meter["missing"]))
        st.caption(result.get("severity_reason") or "")

    st.warning(DISCLAIMER)
    st.caption("Privacy: LLM polish se pehle CNIC, phone, card, IBAN aur email "
               "mask ho jate hain; OTP/PIN/CVV hata diye jate hain. Mapping kahin "
               "save nahi hoti. Phir bhi secrets kabhi na likhein.")
    if st.session_state.get("saved_case_id"):
        st.success(f"Case save ho gaya. Case ID: {st.session_state.saved_case_id}")
    elif st.button("Case save karein", type="primary"):
        st.session_state.saved_case_id = db.save_case(result)
        st.rerun()


def _load_sample(label: str, demo: bool) -> None:
    """Callback: runs before widgets instantiate, so state edit is safe."""
    st.session_state.input_mode = "write"
    st.session_state.complaint_text = SAMPLES[label]
    if demo:
        st.session_state.demo_requested = True



def _voice_error_text(error: str) -> str:
    return {
        "no_key": t("voice_no_key"),
        "unsupported_format": t("voice_unsupported"),
        "too_large": t("voice_too_large"),
        "empty_audio": t("voice_no_audio"),
        "empty_transcript": t("voice_empty"),
    }.get(error, t("voice_failed"))


def render_voice_input() -> None:
    """Record/upload complaint audio and fill the textbox for review."""
    with st.container(key="voice_panel"):
        direction = "rtl" if lang() == "ur" else "ltr"
        show(f'<div class="ss-voice-heading" dir="{direction}">'
             f'{html.escape(t("voice_heading"))}</div>'
             f'<div class="ss-voice-instruction" dir="{direction}">'
             f'{html.escape(t("voice_instruction"))}</div>')
        mode = st.session_state.get("voice_mode", "record")
        mode_cols = st.columns(2)
        for col, value, label_key in zip(
                mode_cols, ["record", "upload"],
                ["voice_record", "voice_upload"]):
            with col:
                state = "selected" if mode == value else "idle"
                if st.button(t(label_key), key=f"voice_mode_{value}_{state}",
                             width="stretch"):
                    st.session_state.voice_mode = value
                    st.session_state.voice_notice = None
                    st.rerun()
        mode = st.session_state.get("voice_mode", "record")
        audio_file = None
        if mode == "record":
            if hasattr(st, "audio_input"):
                audio_file = st.audio_input(
                    t("voice_record_label"), key="voice_recording",
                    sample_rate=16000)
            else:
                st.warning(t("voice_failed"))
        else:
            audio_file = st.file_uploader(
                t("voice_upload_label"),
                type=sorted(SUPPORTED_AUDIO_EXTENSIONS),
                key="voice_upload_file")
        if audio_file is not None:
            try:
                st.audio(audio_file.getvalue())
            except Exception:
                pass
        if st.button(t("voice_transcribe"), key="transcribe_voice",
                     width="stretch"):
            if audio_file is None:
                st.session_state.voice_notice = ("error", t("voice_no_audio"))
            else:
                with st.spinner(t("voice_working")):
                    result = transcribe_audio(
                        audio_file.getvalue(),
                        getattr(audio_file, "name", "complaint.wav"),
                        lang())
                if result.get("text"):
                    # Voice panel renders before the textbox widget, so
                    # this safely fills it for review. No auto-submit.
                    st.session_state.complaint_text = result["text"]
                    st.session_state.input_mode = "write"
                    st.session_state.voice_notice = (
                        "success", t("voice_success"))
                    st.rerun()
                else:
                    st.session_state.voice_notice = (
                        "error", _voice_error_text(result.get("error", "")))
        notice = st.session_state.get("voice_notice")
        if notice:
            kind, message = notice
            if kind == "success":
                st.success(message)
            else:
                st.error(message)
        show(f'<div class="ss-voice-privacy" dir="{direction}">'
             f'{html.escape(t("voice_privacy"))}</div>')


def render_input_toggle() -> str:
    """Approved Likh kar / Bol kar toggle; typing is the default."""
    direction = "rtl" if lang() == "ur" else "ltr"
    show(f'<div class="ss-input-heading" dir="{direction}">'
         f'{html.escape(t("input_heading"))}</div>')
    mode = st.session_state.get("input_mode", "write")
    if mode not in ("write", "voice"):
        mode = "write"
        st.session_state.input_mode = mode
    cols = st.columns(2)
    for col, value, label_key in zip(
            cols, ["write", "voice"], ["input_write", "input_voice"]):
        with col:
            state = "selected" if mode == value else "idle"
            if st.button(t(label_key), key=f"input_mode_{value}_{state}",
                         width="stretch"):
                st.session_state.input_mode = value
                if value == "write":
                    st.session_state.voice_notice = None
                st.rerun()
    return st.session_state.get("input_mode", "write")


def render_voice_notice() -> None:
    notice = st.session_state.get("voice_notice")
    if notice:
        kind, message = notice
        if kind == "success":
            st.success(message)
        else:
            st.error(message)


def page_new() -> None:
    top_left, top_guide = st.columns([4.2, 1.0])
    with top_left:
        show(mode_badge_html(llm_available()) +
             chip_html("PII masking ON", "neutral"))
    with top_guide:
        if st.button(t("help"), key="open_guide_home", width="stretch"):
            st.session_state.show_guide = True
            st.rerun()
    hero()
    with st.container(key="home_layout"):
        main_col, side_col = st.columns([2.05, 1.15], gap="large")
        with side_col:
            with st.container(key="examples_panel"):
                render_category_cards()
        with main_col:
            input_mode = render_input_toggle()
            submitted = False
            text = st.session_state.get("complaint_text", "")
            tone = st.session_state.get("tone_choice", "polite")
            if input_mode == "voice":
                render_voice_input()
            else:
                render_voice_notice()
                text = st.text_area(
                    t("complaint"), height=190, key="complaint_text",
                    placeholder="Masalan: K-Electric ne 2 mahine se ghalat bill bheja hai...")
                show(f'<div class="ss-privacy">{html.escape(t("privacy"))}</div>')
                show(f'<div class="ss-tone-label">{html.escape(t("tone"))}</div>')
                tone_cols = st.columns(2)
                for col, value, label_key in zip(
                        tone_cols, ["polite", "firm"], ["tone_polite", "tone_firm"]):
                    with col:
                        state = "selected" if tone == value else "idle"
                        if st.button(t(label_key), key=f"tone_{value}_{state}",
                                     width="stretch"):
                            st.session_state.tone_choice = value
                            st.rerun()
                tone = st.session_state.get("tone_choice", "polite")
                cta_col, demo_col = st.columns([2.2, 1.2])
                with cta_col:
                    submitted = st.button(t("run"), key="run_complaint",
                                          type="primary", width="stretch")
                with demo_col:
                    st.button(t("demo"), key="demo_home", width="stretch",
                              on_click=_load_sample,
                              args=("Bijli bill (K-Electric)", True))
            if st.session_state.pop("demo_requested", False):
                run_new_case(SAMPLES["Bijli bill (K-Electric)"], "polite")
            elif submitted:
                if len(text.strip()) < 15:
                    st.error("Thodi tafseel likhein taake agents sahi kaam kar saken.")
                else:
                    run_new_case(text, tone)

            result = st.session_state.get("result")
            if result:
                interrupts = result.get("__interrupt__")
                pending_question = result.get("pending_question")
                if interrupts or pending_question:
                    question = (interrupts[0].value.get("question", "")
                                if interrupts else pending_question)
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
    render_step_strip()


def page_guide() -> None:
    if st.button(t("back"), key="close_guide"):
        st.session_state.show_guide = False
        st.rerun()
    render_guide("page")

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
               "hain. Dashed magenta lines conditional edges hain.")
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
        + guide_mascot_html(72, on_dark=True)
        + '<h2>Shikayat Saathi</h2></div>'
    )
    language_choice = st.radio(
        TEXT[st.session_state.get("ui_language", "roman")]["language"],
        ["RU", "EN", "اردو"],
        index={"roman": 0, "en": 1, "ur": 2}[
            st.session_state.get("ui_language", "roman")],
        horizontal=True,
        key="language_toggle",
        label_visibility="collapsed",
    )
    selected_language = {"RU": "roman", "EN": "en",
                         "اردو": "ur"}[language_choice]
    if selected_language != st.session_state.get("ui_language", "roman"):
        st.session_state.ui_language = selected_language
        st.session_state.guide_messages = [
            {"role": "assistant", "content": welcome_for(selected_language)}]
        st.rerun()
    st.session_state.ui_language = selected_language
    page_index = int(st.session_state.get("page_index", 0))
    for index, label in enumerate(TEXT[selected_language]["nav"]):
        active = (index == page_index
                  and not st.session_state.get("show_guide"))
        if st.button(label, key=f"nav_{index}_{'active' if active else 'idle'}",
                     width="stretch"):
            st.session_state.page_index = index
            st.session_state.show_guide = False
            st.rerun()
    st.markdown(
        f'<div class="ss-sidebar-note">{html.escape(backend_mode_label())}</div>',
        unsafe_allow_html=True)
    st.markdown(
        f'<div class="ss-sidebar-note">{html.escape(DISCLAIMER)}</div>',
        unsafe_allow_html=True)

if st.session_state.get("show_guide"):
    page_guide()
elif int(st.session_state.get("page_index", 0)) == 0:
    page_new()
elif int(st.session_state.get("page_index", 0)) == 1:
    page_cases()
elif int(st.session_state.get("page_index", 0)) == 2:
    page_evaluation()
else:
    page_how()

show(f'<div class="ss-footer">{html.escape(DISCLAIMER)}</div>')
