"""Saathi Guide: deterministic in-app help chatbot.

The guide explains how to use Shikayat Saathi. It is intentionally
rule-based: it works without an API key, gives the same safe answer every
time, and never invents authority phone numbers, emails, deadlines, or
legal claims. It is separate from the LangGraph complaint workflow.
"""
from __future__ import annotations

import re
from typing import Dict, List

QUICK_REPLIES: List[str] = [
    "Start kaise karun?",
    "Meri category konsi hai?",
    "Kya info chahiye?",
    "3 escalation levels kya hain?",
    "Privacy safe hai?",
    "Letter download/share kaise karun?",
    "Reply na aye to kya karun?",
    "Demo tips do",
]

WELCOME = (
    "Assalam-o-Alaikum! Main Saathi Guide hun. Main aap ko step by step "
    "bata sakta hun ke shikayat kaise likhni hai, category kaise choose "
    "karni hai, aur letter ke baad kya karna hai. Neeche koi sawal "
    "choose karein ya apna sawal likhein."
)

_ANSWERS: Dict[str, str] = {
    "start": (
        "Chalein, bilkul asaan hai:\n"
        "1. Upar apni category choose karein, ya example button dabayein.\n"
        "2. Apni shikayat Roman Urdu ya English mein 2-4 lines mein likhein.\n"
        "3. Tone choose karein: polite ya firm.\n"
        "4. 'Agents chalao' dabayein aur live pipeline dekhein.\n"
        "5. Agar agents sawal poochein to jawab dein. Phir letter, plan aur "
        "evidence checklist mil jayegi."
    ),
    "category": (
        "Category is tarah choose karein:\n"
        "- Bijli: ghalat bill, meter, load shedding, K-Electric/DISCO.\n"
        "- Gas: SSGC/SNGPL bill, low pressure, gas meter.\n"
        "- Telecom/Internet: slow internet, signal, balance deduction.\n"
        "- Banking: account deduction, ATM, card ya account block.\n"
        "- Online Shopping/Courier: khali parcel, refund, late delivery.\n"
        "Agar do maslay mix hon to pehle sab se bara masla likhein; agents "
        "category khud bhi detect karte hain."
    ),
    "info": (
        "Letter mazboot banane ke liye ye info helpful hai: company/operator/"
        "bank ka naam, masla kab se hai, amount agar hai, bill/order/"
        "transaction ki date, reference number agar safe ho, aur pehle "
        "complaint ki thi ya nahi.\n"
        "Sab kuch lazmi nahi. Jo missing hoga, Clarifier agent pooch lega. "
        "CNIC, OTP, PIN, CVV ya full card number kabhi na likhein."
    ),
    "levels": (
        "3 escalation levels ye hain:\n"
        "Level 1: Helpline, app, branch ya seller support se pehla rabta.\n"
        "Level 2: Company ko formal written complaint, evidence ke sath.\n"
        "Level 3: Regulator ya consumer body, jab formal complaint ke baad "
        "bhi masla hal na ho.\n"
        "System aap ki prior complaint history dekh kar sahi level suggest "
        "karta hai. Official channel bhejne se pehle app mein diya gaya "
        "source link check karein."
    ),
    "privacy": (
        "Privacy ke liye system pehle sensitive details mask karta hai. "
        "CNIC, phone, card, IBAN aur email LLM ko bhejne se pehle "
        "placeholders se badal jate hain. OTP, PIN aur CVV permanently "
        "hata diye jate hain. Mapping database ya logs mein save nahi hoti.\n"
        "Phir bhi best practice yahi hai: secrets kabhi type na karein."
    ),
    "llm": (
        "Do modes hain:\n"
        "- LLM mode: live: Groq key available hai, Drafter letter ko LLM se "
        "polish karta hai, PII masking ke baad.\n"
        "- Fallback template mode: key nahi ya API fail ho gayi, phir bhi "
        "deterministic template letter ban jata hai.\n"
        "Badge hamesha wazeh batata hai ke konsa mode chal raha hai. "
        "Fallback kamzori nahi, demo reliability hai."
    ),
    "download": (
        "Result page par 'Complaint Letter' tab kholein. Wahan English aur "
        "Urdu letter, copy-ready text, .txt downloads, complaint pack, "
        "printable HTML report, WhatsApp share aur calendar .ics reminders "
        "milte hain.\n"
        "Letter bhejne se pehle facts aur evidence checklist zaroor check karein."
    ),
    "no_reply": (
        "Agar reply na aye to ghabrayein nahi, agla step ready hai:\n"
        "1. Follow-up date tak wait karein aur evidence sambhal kar rakhein.\n"
        "2. My Cases mein case khol kar 'Reply nahi aya, escalate karein' dabayein.\n"
        "3. New Complaint mein likhein ke pehle formal complaint ki thi aur "
        "jawab nahi mila, taake system agla level select kare.\n"
        "Har level par complaint ki copy aur date save rakhein."
    ),
    "demo": (
        "Class demo ke liye ye order best hai:\n"
        "1. Demo mode ya Bijli example chalao.\n"
        "2. Live Agent Pipeline dikhao.\n"
        "3. Ek missing-info case se Clarifier ka sawal dikhao.\n"
        "4. Letter, Agent Trace aur Critic step dikhao.\n"
        "5. Escalation ladder aur evaluation failures honestly batao.\n"
        "Browser zoom 125-150% rakho aur pehle se ek backup case save rakho."
    ),
    "safety": (
        "Shikayat Saathi drafting aur routing assistant hai. Ye legal advice "
        "nahi deta aur complaint khud submit nahi karta. Crime, harassment, "
        "threat ya court wale maslay scope se bahar hain; un ke liye mutaliqa "
        "authority ya professional madad leni chahiye."
    ),
    "greeting": (
        "Wa Alaikum Assalam! Main Saathi Guide hun. Aap mujh se pooch sakte "
        "hain: start kaise karun, category konsi hai, privacy safe hai, ya "
        "reply na aye to kya karun."
    ),
    "thanks": "Khushi hui madad karke. Ab ek example choose karke agents chala kar dekhein.",
    "fallback": (
        "Ye sawal meri guide list mein exact nahi mila, lekin main in topics "
        "par madad kar sakta hun: start, category, required info, escalation "
        "levels, privacy, LLM/fallback mode, letter download/share, no-reply "
        "step aur demo tips. Neeche quick sawal choose karein."
    ),
}

_PATTERNS = [
    ("greeting", r"\b(assalam|salam|hello|hi|hey)\b"),
    ("thanks", r"\b(shukriya|thanks|thank you|great|nice)\b"),
    ("start", r"(start|shuru|begin|use kaise|kaise use|first step|pehla step)"),
    ("category", r"(category|konsi|which type|bijli|gas|telecom|internet|bank|online shopping|courier|daraz)"),
    ("info", r"(info|information|maloomat|details|kya likhun|what.*need|required|documents|evidence)"),
    ("levels", r"(level|escalation|regulator|helpline|formal complaint|authority)"),
    ("privacy", r"(privacy|safe|cnic|otp|pin|cvv|card number|data)"),
    ("llm", r"(llm|fallback|template mode|api key|groq)"),
    ("no_reply", r"(reply na aye|reply nahi|no reply|jawab na aye|jawab nahi|response nahi|escalate)"),
    ("download", r"\b(download|share|whatsapp|copy|print|calendar|ics)\b|letter kaise"),
    ("demo", r"(demo|presentation|class|sir ko|viva)"),
    ("safety", r"(legal|lawyer|vakeel|court|police|crime|harassment|threat)"),
]


def answer_guide(question: str) -> str:
    """Return a deterministic guide answer for a user question."""
    text = re.sub(r"\s+", " ", (question or "").strip().lower())
    if not text:
        return "Sawal likhein ya neeche se ek quick sawal choose karein."
    for intent, pattern in _PATTERNS:
        if re.search(pattern, text):
            return _ANSWERS[intent]
    return _ANSWERS["fallback"]

WELCOME_EN = (
    "Assalam-o-Alaikum! I am Saathi Guide. I can explain how to start, "
    "which category to choose, what information helps, and what to do "
    "after your letter is ready. Pick a quick question or type your own."
)
WELCOME_UR = (
    "السلام علیکم! میں ساتھی گائیڈ ہوں۔ میں آپ کو بتاؤں گا کہ شکایت "
    "کیسے شروع کریں، کون سی کیٹیگری منتخب کریں، اور خط کے بعد کیا کرنا ہے۔"
)
QUICK_REPLIES_EN: List[str] = [
    "How do I start?", "Which category is mine?", "What info do I need?",
    "What are the 3 escalation levels?", "Is my privacy safe?",
    "How do I download/share the letter?", "What if there is no reply?",
    "Give me demo tips",
]
QUICK_REPLIES_UR: List[str] = [
    "شروع کیسے کروں؟", "میری کیٹیگری کون سی ہے؟", "کیا معلومات چاہئیں؟",
    "تین اسکیلیشن لیول کیا ہیں؟", "پرائیویسی محفوظ ہے؟",
    "خط ڈاؤن لوڈ/شیئر کیسے کروں؟", "جواب نہ آئے تو کیا کروں؟",
    "ڈیمو ٹپس دیں",
]

_ANSWERS_EN: Dict[str, str] = {
    "start": "Easy steps:\n1. Choose a category or tap an example.\n2. Write your complaint in Roman Urdu or English in 2-4 lines.\n3. Choose polite or firm tone.\n4. Press 'Run agents' and watch the live pipeline.\n5. Answer any Clarifier question. Then you get the letter, plan, and evidence checklist.",
    "category": "Choose by problem:\n- Electricity: wrong bill, meter, load shedding.\n- Gas: SSGC/SNGPL bill, low pressure, gas meter.\n- Telecom/Internet: slow internet, signal, balance deduction.\n- Banking: account deduction, ATM, card/account block.\n- Online Shopping/Courier: empty parcel, refund, late delivery.\nIf two problems are mixed, start with the bigger one; agents also detect category.",
    "info": "Helpful details: company/operator/bank name, when it started, amount if any, bill/order/transaction date, a safe reference number, and whether you complained before. Not everything is required; the Clarifier will ask for missing details. Never type CNIC, OTP, PIN, CVV, or full card number.",
    "levels": "The 3 escalation levels are:\nLevel 1: helpline, app, branch, or seller support.\nLevel 2: formal written complaint to the company with evidence.\nLevel 3: regulator or consumer body if the formal complaint does not resolve it.\nCheck the official source link in the app before sending.",
    "privacy": "Sensitive details are masked before any LLM call. CNIC, phone, card, IBAN, and email become placeholders; OTP, PIN, and CVV are permanently removed. The mapping is not saved in the database or logs. Still, never type secrets.",
    "llm": "LLM mode: live means a Groq key is available and the Drafter polishes the letter after PII masking. Fallback template mode means no key or API failure, but the deterministic template letter still works. The badge always shows the mode honestly.",
    "download": "Open the Complaint Letter tab in the result. You will find English and Urdu letters, copy-ready text, .txt downloads, complaint pack, printable HTML, WhatsApp share, and calendar .ics reminders. Check facts and evidence before sending.",
    "no_reply": "If there is no reply:\n1. Wait until the follow-up date and keep evidence safe.\n2. Open My Cases and press the escalate button.\n3. Start a new complaint saying a formal complaint was already sent with no reply, so the system selects the next level.\nKeep copies and dates at every level.",
    "demo": "Best class demo order:\n1. Run Demo mode or the Electricity example.\n2. Show the Live Agent Pipeline.\n3. Show a missing-info case so the Clarifier asks a question.\n4. Show the letter, Agent Trace, and Critic step.\n5. Show the escalation ladder and evaluation failures honestly.\nUse 125-150% browser zoom and keep a backup case ready.",
    "safety": "Shikayat Saathi is a drafting and routing assistant. It is not legal advice and does not submit complaints. Crime, harassment, threats, and court matters are out of scope and need the relevant authority or professional help.",
    "greeting": "Wa Alaikum Assalam! I am Saathi Guide. Ask me how to start, which category fits, whether privacy is safe, or what to do if there is no reply.",
    "thanks": "Happy to help. Now pick an example and run the agents.",
    "fallback": "I do not have an exact guide answer for that, but I can help with starting, categories, required info, escalation levels, privacy, LLM/fallback mode, letter download/share, no-reply steps, and demo tips. Pick a quick question below.",
}

_ANSWERS_UR: Dict[str, str] = {
    "start": "آسان مراحل:\n1. کیٹیگری منتخب کریں یا مثال دبائیں۔\n2. شکایت رومن اردو یا انگریزی میں 2-4 سطروں میں لکھیں۔\n3. لہجہ منتخب کریں۔\n4. ایجنٹس چلائیں اور لائیو پائپ لائن دیکھیں۔\n5. سوال آئے تو جواب دیں، پھر خط اور منصوبہ مل جائے گا۔",
    "category": "بجلی: غلط بل یا میٹر۔ گیس: SSGC/SNGPL بل یا کم پریشر۔ ٹیلی کام: سست انٹرنیٹ یا بیلنس کٹوتی۔ بینکنگ: اکاؤنٹ کٹوتی یا ATM مسئلہ۔ آن لائن شاپنگ: خالی پارسل، ریفنڈ یا دیر سے ڈیلیوری۔",
    "info": "کمپنی کا نام، مسئلہ کب سے ہے، رقم، تاریخ، محفوظ حوالہ نمبر، اور پہلے شکایت کی تھی یا نہیں، یہ معلومات مددگار ہیں۔ CNIC، OTP، PIN، CVV یا مکمل کارڈ نمبر کبھی نہ لکھیں۔",
    "levels": "لیول 1: ہیلپ لائن یا سپورٹ۔ لیول 2: کمپنی کو تحریری شکایت۔ لیول 3: ریگولیٹر یا کنزیومر باڈی، جب تحریری شکایت کے بعد بھی مسئلہ حل نہ ہو۔",
    "privacy": "حساس معلومات LLM کو بھیجنے سے پہلے چھپا دی جاتی ہیں۔ OTP، PIN اور CVV ہمیشہ ہٹا دیے جاتے ہیں۔ پھر بھی راز کبھی نہ لکھیں۔",
    "llm": "LLM موڈ میں خط Groq سے بہتر بنتا ہے۔ Fallback موڈ میں بغیر API key کے بھی ٹیمپلیٹ خط بن جاتا ہے۔ بیج ہمیشہ اصل موڈ بتاتا ہے۔",
    "download": "نتیجے میں Complaint Letter ٹیب کھولیں۔ وہاں انگریزی/اردو خط، ڈاؤن لوڈ، WhatsApp شیئر اور کیلنڈر ریمائنڈر ملتے ہیں۔",
    "no_reply": "جواب نہ آئے تو My Cases میں کیس escalate کریں اور نئی شکایت میں لکھیں کہ تحریری شکایت کے باوجود جواب نہیں ملا، تاکہ اگلا لیول منتخب ہو۔",
    "demo": "ڈیمو میں پہلے مثال چلائیں، لائیو ایجنٹ پائپ لائن دکھائیں، پھر خط، Agent Trace، اسکیلیشن لیڈر اور ایویلیوایشن دکھائیں۔",
    "safety": "یہ قانونی مشورہ نہیں ہے اور شکایت خود جمع نہیں کرتا۔ جرم، ہراسانی یا عدالتی معاملات متعلقہ ادارے کے پاس لے جائیں۔",
    "greeting": "وعلیکم السلام! میں ساتھی گائیڈ ہوں۔ شروع کرنے، کیٹیگری، پرائیویسی یا جواب نہ آنے کے بارے میں پوچھیں۔",
    "thanks": "خوشی ہوئی مدد کر کے۔ اب ایک مثال منتخب کر کے ایجنٹس چلائیں۔",
    "fallback": "اس سوال کا exact جواب گائیڈ میں نہیں، لیکن شروع کرنے، کیٹیگری، معلومات، لیول، پرائیویسی، ڈاؤن لوڈ اور ڈیمو پر مدد کر سکتا ہوں۔",
}

_URDU_INTENTS = [
    ("start", "شروع"), ("category", "کیٹیگری"), ("info", "معلومات"),
    ("levels", "لیول"), ("privacy", "پرائیویسی"), ("download", "ڈاؤن"),
    ("no_reply", "جواب نہ"), ("demo", "ڈیمو"),
]


def welcome_for(language: str) -> str:
    return {"en": WELCOME_EN, "ur": WELCOME_UR}.get(language, WELCOME)


def quick_replies_for(language: str) -> List[str]:
    return {"en": QUICK_REPLIES_EN, "ur": QUICK_REPLIES_UR}.get(
        language, QUICK_REPLIES)


def answer_guide_localized(question: str, language: str = "roman") -> str:
    """Guide answer in Roman Urdu (default), English, or Urdu script."""
    if language == "ur":
        for intent, needle in _URDU_INTENTS:
            if needle in (question or ""):
                return _ANSWERS_UR[intent]
        # English/Roman question in Urdu UI: route intent, answer in Urdu.
        roman = answer_guide(question)
        for intent, text in _ANSWERS.items():
            if roman == text:
                return _ANSWERS_UR[intent]
        return _ANSWERS_UR["fallback"]
    if language == "en":
        roman = answer_guide(question)
        for intent, text in _ANSWERS.items():
            if roman == text:
                return _ANSWERS_EN[intent]
        return _ANSWERS_EN["fallback"]
    return answer_guide(question)
