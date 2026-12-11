"""Saathi Guide: natural-question help chatbot for Shikayat Saathi.

v6 behaviour:
- Broad deterministic intent matching (English / Roman Urdu / Urdu script)
  for app usage, running/installing, API key, port errors, GitHub pull,
  categories, levels, privacy, downloads, escalation, demo and errors.
  This works with no API key and never invents authority contacts.
- If no deterministic intent matches and a Groq key is present, the
  question is PII-masked and answered by the LLM under a constrained
  system prompt (see core.llm.guide_answer_llm).
- It NEVER says "question not in list". The fallback gives helpful
  suggestions instead.
The guide is separate from the LangGraph complaint workflow and never
changes complaint state.
"""
from __future__ import annotations

import re
from typing import Dict, List, Optional

QUICK_REPLIES: List[str] = [
    "Start kaise karun?",
    "App kaise run karun?",
    "Meri category konsi hai?",
    "3 escalation levels kya hain?",
    "Privacy safe hai?",
    "Reply na aye to kya karun?",
]
QUICK_REPLIES_EN: List[str] = [
    "How do I start?", "How do I run this app?", "Which category is mine?",
    "What are the 3 escalation levels?", "Is my privacy safe?",
    "What if there is no reply?",
]
QUICK_REPLIES_UR: List[str] = [
    "شروع کیسے کروں؟", "ایپ کیسے چلاؤں؟", "میری کیٹیگری کون سی ہے؟",
    "تین اسکیلیشن لیول کیا ہیں؟", "پرائیویسی محفوظ ہے؟",
    "جواب نہ آئے تو کیا کروں؟",
]

WELCOME = ("Assalam-o-Alaikum! Main Saathi Guide hun. Aap mujh se apne "
           "words mein kuch bhi pooch sakte hain, masalan 'app kaise run "
           "karun', 'meri category konsi hai' ya 'reply na aye to kya karun'.")
WELCOME_EN = ("Assalam-o-Alaikum! I am Saathi Guide. Ask me anything in "
              "your own words, for example 'how do I run this app', "
              "'which category is mine', or 'what if there is no reply'.")
WELCOME_UR = ("السلام علیکم! میں ساتھی گائیڈ ہوں۔ آپ اپنے الفاظ میں کچھ بھی "
              "پوچھ سکتے ہیں، مثلاً ایپ کیسے چلاؤں یا جواب نہ آئے تو کیا کروں۔")

_ANSWERS: Dict[str, str] = {
    "run": ("App run karna asaan hai:\n"
            "1. Project folder mein terminal / PowerShell kholein.\n"
            "2. Pehli dafa: `python -m pip install -r requirements.txt`\n"
            "3. Phir: `python -m streamlit run app.py --server.port 8502`\n"
            "4. Browser mein `http://localhost:8502` kholein.\n"
            "Agar `py` wala Python alag hai to wahi command use karein jis "
            "mein Streamlit installed hai. Band karne ke liye terminal mein "
            "Ctrl+C dabayein."),
    "install": ("Install ke liye project folder mein ye chalao:\n"
                "`python -m pip install --timeout 180 --retries 20 -r requirements.txt`\n"
                "Internet slow ho to download ko beech mein band na karein. "
                "Agar sirf LangGraph missing hai to: "
                "`python -m pip install langgraph groq python-dotenv`"),
    "api": ("API key lazmi nahi hai. Bina key ke app Fallback template mode "
            "mein chalti hai aur letter phir bhi banta hai.\n"
            "LLM mode ke liye project folder mein `.env` file banayein aur "
            "us mein likhein: `GROQ_API_KEY=tumhari_key`\n"
            "Phir app restart karein, badge 'LLM mode: live' ho jayega. "
            "Key kabhi chat ya GitHub par mat bhejein."),
    "port": ("Port wala masla aam hai. Agar 8501 par purani app khul rahi "
             "hai ya port busy hai to doosra port use karein:\n"
             "`python -m streamlit run app.py --server.port 8502`\n"
             "Phir browser mein `http://localhost:8502` kholein. Purani app "
             "band karni ho to us ke terminal mein Ctrl+C dabayein."),
    "github": ("GitHub se latest version lene ke liye GitHub Desktop mein "
               "repo kholein, pehle 'Fetch origin', phir 'Pull origin' "
               "dabayein. Apni `.env` file pull se delete nahi hoti kyunkay "
               "wo GitHub par hai hi nahi. Pull ke baad app restart karein."),
    "error": ("Error aye to ye check karein:\n"
              "1. Terminal mein sahi project folder hai?\n"
              "2. `python -m pip install -r requirements.txt` complete hua?\n"
              "3. 'No module named streamlit/langgraph' aye to usi Python "
              "mein install karein jis se app run kar rahe hain.\n"
              "4. Port busy ho to `--server.port 8502` use karein.\n"
              "Error ki last line parh kar mujhe bata dein, main exact step dunga."),
    "what_is": ("Shikayat Saathi ek LangGraph multi-agent assistant hai. "
                "User apni shikayat Roman Urdu ya English mein likhta hai, "
                "9 agents usay samajhte hain, missing info poochte hain, "
                "formal letter banate hain, critic usay check karta hai, aur "
                "3-level escalation plan milta hai. Ye legal advice nahi hai "
                "aur complaint khud submit nahi karta."),
    "agents": ("9 agents hain, har ek ka ek clear kaam hai:\n"
               "Safety Router scope check karta hai, Intake facts nikalta "
               "hai, Triage category decide karta hai, Completeness Checker "
               "missing info dekhta hai, Clarifier user se sawal poochta hai, "
               "Authority Router sahi level select karta hai, Drafter letter "
               "likhta hai, Critic letter check karta hai, aur Action Planner "
               "checklist aur plan deta hai."),
    "documents": ("Project ke documents docs folder mein hain: PRD, TRD, "
                  "UI/UX Brief, Backend Schema, HLD aur LLD. README mein "
                  "project ka overview, run steps aur evaluation results hain."),
    "start": ("Chalein, bilkul asaan hai:\n"
              "1. Category choose karein, ya example button dabayein.\n"
              "2. Shikayat Roman Urdu ya English mein 2-4 lines mein likhein.\n"
              "3. Tone choose karein: polite ya firm.\n"
              "4. Bara 'Shikayat tayyar karo' button dabayein.\n"
              "5. Agents sawal poochein to jawab dein. Phir letter, plan aur "
              "evidence checklist mil jayegi."),
    "category": ("Category is tarah choose karein:\n"
                 "- Bijli: ghalat bill, meter, load shedding.\n"
                 "- Gas: SSGC/SNGPL bill, low pressure, gas meter.\n"
                 "- Telecom/Internet: slow internet, signal, balance deduction.\n"
                 "- Banking: account deduction, ATM, card/account block.\n"
                 "- Online Shopping/Courier: khali parcel, refund, late delivery.\n"
                 "Do maslay mix hon to pehle sab se bara likhein; agents "
                 "category khud bhi detect karte hain."),
    "info": ("Letter mazboot banane ke liye ye info helpful hai: company ka "
             "naam, masla kab se hai, amount, bill/order/transaction ki date, "
             "safe reference number, aur pehle complaint ki thi ya nahi.\n"
             "Sab lazmi nahi, missing ho to Clarifier pooch lega. CNIC, OTP, "
             "PIN, CVV ya full card number kabhi na likhein."),
    "levels": ("3 escalation levels ye hain:\n"
               "Level 1: Helpline, app, branch ya seller support.\n"
               "Level 2: Company ko formal written complaint, evidence ke sath.\n"
               "Level 3: Regulator ya consumer body, jab formal complaint ke "
               "baad bhi masla hal na ho.\n"
               "System prior complaint history dekh kar sahi level suggest "
               "karta hai."),
    "privacy": ("Privacy ke liye sensitive details pehle mask hoti hain. CNIC, "
                "phone, card, IBAN aur email LLM ko bhejne se pehle "
                "placeholders se badal jate hain. OTP, PIN aur CVV permanently "
                "hata diye jate hain. Mapping database ya logs mein save nahi "
                "hoti. Phir bhi secrets kabhi type na karein."),
    "llm": ("Do modes hain:\n"
            "- LLM mode: live: Groq key available hai, Drafter letter ko LLM "
            "se polish karta hai, PII masking ke baad.\n"
            "- Fallback template mode: key nahi ya API fail, phir bhi "
            "deterministic template letter ban jata hai.\n"
            "Badge hamesha wazeh batata hai konsa mode chal raha hai."),
    "download": ("Result mein 'Complaint Letter' tab kholein. Wahan English aur "
                 "Urdu letter, copy-ready text, .txt downloads, complaint pack, "
                 "printable HTML, WhatsApp share aur calendar reminders milte "
                 "hain. Bhejne se pehle facts aur checklist check karein."),
    "no_reply": ("Agar reply na aye to:\n"
                 "1. Follow-up date tak wait karein, evidence sambhal kar rakhein.\n"
                 "2. My Cases mein case khol kar escalate dabayein.\n"
                 "3. New Complaint mein likhein ke formal complaint ke baad bhi "
                 "jawab nahi mila, taake system agla level select kare."),
    "demo": ("Class demo ka best order:\n"
             "1. Demo mode ya Bijli example chalao.\n"
             "2. Live Agent Pipeline dikhao.\n"
             "3. Missing-info case se Clarifier ka sawal dikhao.\n"
             "4. Letter, Agent Trace aur Critic step dikhao.\n"
             "5. Escalation ladder aur evaluation failures honestly batao."),
    "safety": ("Shikayat Saathi drafting aur routing assistant hai. Ye legal "
               "advice nahi deta aur complaint khud submit nahi karta. Crime, "
               "harassment, threat ya court wale maslay scope se bahar hain."),
    "greeting": ("Wa Alaikum Assalam! Main Saathi Guide hun. Aap apne words "
                 "mein pooch sakte hain, masalan app kaise run karun, category "
                 "konsi hai, ya reply na aye to kya karun."),
    "thanks": "Khushi hui madad karke. Ab ek example choose karke agents chala kar dekhein.",
    "send_where": ("Complaint kahan aur kaisay bhejni hai, ye result page par 'Complaint kahan aur kaisay bhejein?' panel mein milega. System pehle verified authority knowledge base se authority, level, wajah, channel, official source link aur verified date dikhata hai. Agar guidance unverified ho, khaas taur par online shopping mein, to panel wazeh unverified likhta hai aur official-domain search links deta hai taake aap seller/platform/courier ya province ka channel khud confirm karein. Letter copy/download, WhatsApp share, email draft aur follow-up reminder bhi wahi milte hain. Yaad rakhein: Shikayat Saathi complaint submit nahi karta; official channel par aap khud bhejte hain aur complaint number save karte hain."),
    "voice": ("Home page par 'Complaint kaisay likhni hai?' ke neeche do bare buttons hain: 'Likh kar' aur 'Bol kar'. Default 'Likh kar' hai taake typing box pehle dikhe. Bolne ke liye 'Bol kar' dabayein, phir mic se record karein ya audio upload karein. Mic se record karein ya wav/mp3/m4a/ogg/webm audio upload karein, phir 'Bolay hue ko text mein badlein' dabayein. Transcript text box mein aa jayega; pehle check karke phir agents chalao. Voice ke liye GROQ_API_KEY aur internet chahiye, typed shikayat bina key ke bhi chalti hai. CNIC, OTP, PIN ya full account number na bolen."),
    "fallback": ("Main is par madad kar sakta hun: app run/install karna, API "
                 "key, category choose karna, required info, escalation levels, "
                 "privacy, letter download/share, complaint kahan/kaisay bhejni hai, reply na aye to next step, "
                 "aur demo tips. Aap apna sawal thoda aur detail mein likhein, "
                 "main step by step guide kar dunga."),
}

_ANSWERS_EN: Dict[str, str] = {
    "run": "Run it like this:\n1. Open a terminal in the project folder.\n2. First time: `python -m pip install -r requirements.txt`\n3. Then: `python -m streamlit run app.py --server.port 8502`\n4. Open `http://localhost:8502` in your browser.\nPress Ctrl+C in the terminal to stop.",
    "install": "In the project folder run:\n`python -m pip install --timeout 180 --retries 20 -r requirements.txt`\nIf only LangGraph is missing: `python -m pip install langgraph groq python-dotenv`",
    "api": "An API key is optional. Without it the app runs in Fallback template mode and still creates the letter. For LLM mode, create a `.env` file in the project folder with `GROQ_API_KEY=your_key`, restart the app, and the badge becomes 'LLM mode: live'. Never share the key in chat or commit it to GitHub.",
    "port": "If port 8501 shows an old app or is busy, use another port:\n`python -m streamlit run app.py --server.port 8502`\nThen open `http://localhost:8502`.",
    "github": "In GitHub Desktop, open the repo, click 'Fetch origin', then 'Pull origin'. Your local `.env` file stays safe because it is not on GitHub. Restart the app after pulling.",
    "error": "Check: correct project folder, requirements installed, same Python used for install and run, and a free port (try 8502). Tell me the last line of the error and I will give the exact step.",
    "what_is": "Shikayat Saathi is a LangGraph multi-agent assistant. You describe a complaint in Roman Urdu or English, 9 agents understand it, ask for missing info, draft a formal letter, a critic checks it, and you get a 3-level escalation plan. It is not legal advice and does not submit complaints.",
    "agents": "There are 9 agents: Safety Router, Intake, Triage, Completeness Checker, Clarifier, Authority Router, Drafter, Critic, and Action Planner. Each has one clear job and they share one typed state.",
    "documents": "Documents are in the docs folder: PRD, TRD, UI/UX Brief, Backend Schema, HLD, and LLD. The README has the overview, run steps, and evaluation results.",
    "start": "Easy steps:\n1. Tap an example or write directly.\n2. Write your complaint in 2-4 lines.\n3. Choose polite or firm tone.\n4. Press the big 'Prepare my complaint' button.\n5. Answer any Clarifier question, then you get the letter, plan, and checklist.",
    "category": "Electricity: wrong bill/meter. Gas: SSGC/SNGPL bill or low pressure. Telecom: slow internet or balance deduction. Banking: account deduction or ATM issue. Online Shopping: empty parcel, refund, late delivery.",
    "info": "Helpful details: company name, when it started, amount, date, a safe reference number, and whether you complained before. Never type CNIC, OTP, PIN, CVV, or full card number.",
    "levels": "Level 1: helpline/support. Level 2: formal written complaint to the company. Level 3: regulator or consumer body if the formal complaint does not resolve it.",
    "privacy": "Sensitive details are masked before any LLM call. OTP, PIN, and CVV are permanently removed. The mapping is never saved. Still, never type secrets.",
    "llm": "LLM mode: live means a Groq key is available and the letter is polished after PII masking. Fallback template mode means no key or API failure, but the template letter still works.",
    "download": "Open the Complaint Letter tab in the result for English/Urdu letters, downloads, WhatsApp share, and calendar reminders.",
    "no_reply": "Wait until the follow-up date, escalate the case in My Cases, or start a new complaint saying the formal complaint got no reply so the system selects the next level.",
    "demo": "Run Demo mode, show the Live Agent Pipeline, a Clarifier question, the letter and Agent Trace, then the escalation ladder and honest evaluation failures.",
    "safety": "This is a drafting and routing assistant, not legal advice. It does not submit complaints. Crime, harassment, threats, and court matters are out of scope.",
    "greeting": "Wa Alaikum Assalam! I am Saathi Guide. Ask me in your own words how to run the app, which category fits, or what to do if there is no reply.",
    "thanks": "Happy to help. Now pick an example and run the agents.",
    "send_where": "Open the 'Where and how should I send this complaint?' panel on the result page. It uses the verified authority knowledge base first and shows the authority, level, reason, channel, official source link, and verified date. If guidance is unverified, especially for online shopping, it is clearly labelled and official-domain search links are provided so you can confirm the seller/platform/courier or provincial channel yourself. Copy/download, WhatsApp share, an email draft, and follow-up reminders are also there. Shikayat Saathi does not submit the complaint; you send it through the official channel and save the complaint number.",
    "voice": "On the home page, use the two large buttons under 'How would you like to give your complaint?': 'Type it' and 'Speak it'. Typing is the default so the text box shows first. Press 'Speak it' to record or upload audio. Record with the mic or upload wav/mp3/m4a/ogg/webm audio, then press 'Turn speech into text'. The transcript fills the text box for review before you run the agents. Voice needs a GROQ_API_KEY and internet; typed complaints still work without a key. Do not speak your CNIC, OTP, PIN, or full account number.",
    "fallback": "I can help with running/installing the app, API keys, categories, required info, escalation levels, privacy, downloads, where/how to send the complaint, no-reply steps, and demo tips. Tell me a little more and I will guide you step by step.",
}

_ANSWERS_UR: Dict[str, str] = {
    "run": "پروجیکٹ فولڈر میں ٹرمینل کھولیں، پہلی بار `python -m pip install -r requirements.txt` چلائیں، پھر `python -m streamlit run app.py --server.port 8502` اور براؤزر میں `http://localhost:8502` کھولیں۔",
    "install": "پروجیکٹ فولڈر میں `python -m pip install --timeout 180 --retries 20 -r requirements.txt` چلائیں۔",
    "api": "API key لازمی نہیں۔ بغیر key کے بھی خط بنتا ہے۔ LLM موڈ کے لیے `.env` فائل میں `GROQ_API_KEY=your_key` لکھ کر ایپ دوبارہ چلائیں۔ key کبھی GitHub پر نہ بھیجیں۔",
    "port": "اگر 8501 پر پرانی ایپ کھل رہی ہے تو `--server.port 8502` استعمال کریں اور `http://localhost:8502` کھولیں۔",
    "github": "GitHub Desktop میں Fetch origin پھر Pull origin دبائیں۔ آپ کی `.env` فائل محفوظ رہے گی۔",
    "error": "درست فولڈر، انسٹال شدہ requirements، وہی Python، اور خالی پورٹ چیک کریں۔ ایرر کی آخری سطر بتائیں، میں exact مرحلہ بتاؤں گا۔",
    "what_is": "یہ LangGraph ملٹی ایجنٹ اسسٹنٹ ہے جو شکایت سمجھ کر خط اور تین درجے کا اسکیلیشن منصوبہ دیتا ہے۔ یہ قانونی مشورہ نہیں ہے۔",
    "agents": "نو ایجنٹس ہیں: Safety Router، Intake، Triage، Completeness Checker، Clarifier، Authority Router، Drafter، Critic اور Action Planner۔",
    "documents": "دستاویزات docs فولڈر میں ہیں: PRD، TRD، UI/UX Brief، Backend Schema، HLD اور LLD۔",
    "start": "کیٹیگری منتخب کریں، شکایت 2-4 سطروں میں لکھیں، لہجہ منتخب کریں اور ایجنٹس چلائیں۔ سوال آئے تو جواب دیں، پھر خط اور منصوبہ ملے گا۔",
    "category": "بجلی: غلط بل۔ گیس: SSGC/SNGPL بل۔ ٹیلی کام: سست انٹرنیٹ۔ بینکنگ: اکاؤنٹ کٹوتی۔ آن لائن شاپنگ: خالی پارسل یا ریفنڈ۔",
    "info": "کمپنی کا نام، مسئلہ کب سے ہے، رقم، تاریخ اور پہلے شکایت کی تھی یا نہیں۔ CNIC، OTP، PIN یا CVV کبھی نہ لکھیں۔",
    "levels": "لیول 1: ہیلپ لائن۔ لیول 2: تحریری شکایت۔ لیول 3: ریگولیٹر یا کنزیومر باڈی۔",
    "privacy": "حساس معلومات LLM کو بھیجنے سے پہلے چھپا دی جاتی ہیں۔ OTP، PIN اور CVV ہمیشہ ہٹا دیے جاتے ہیں۔",
    "llm": "LLM موڈ میں خط Groq سے بہتر بنتا ہے۔ Fallback موڈ میں بغیر key کے بھی خط بن جاتا ہے۔",
    "download": "نتیجے میں Complaint Letter ٹیب کھولیں، وہاں ڈاؤن لوڈ اور WhatsApp شیئر ملتے ہیں۔",
    "no_reply": "جواب نہ آئے تو My Cases میں کیس escalate کریں تاکہ اگلا لیول منتخب ہو۔",
    "demo": "ڈیمو میں مثال چلائیں، لائیو ایجنٹ پائپ لائن، خط، Agent Trace اور اسکیلیشن لیڈر دکھائیں۔",
    "safety": "یہ قانونی مشورہ نہیں ہے اور شکایت خود جمع نہیں کرتا۔",
    "greeting": "وعلیکم السلام! میں ساتھی گائیڈ ہوں۔ اپنے الفاظ میں سوال پوچھیں۔",
    "thanks": "خوشی ہوئی مدد کر کے۔ اب ایک مثال منتخب کریں۔",
    "send_where": "نتیجے کے صفحے پر 'شکایت کہاں اور کیسے بھیجیں؟' والا پینل کھولیں۔ یہ پہلے تصدیق شدہ اتھارٹی KB استعمال کرتا ہے اور اتھارٹی، لیول، وجہ، چینل، سرکاری ماخذ کا لنک اور تصدیق کی تاریخ دکھاتا ہے۔ اگر رہنمائی غیر تصدیق شدہ ہو، خاص طور پر آن لائن شاپنگ میں، تو واضح لکھا ہوتا ہے اور سرکاری ڈومین تلاش کے لنک ملتے ہیں تاکہ آپ بیچنے والے، پلیٹ فارم، کوریئر یا صوبائی چینل کی خود تصدیق کریں۔ خط کاپی/ڈاؤن لوڈ، WhatsApp شیئر، ای میل مسودہ اور فالو اپ یاد دہانی بھی وہیں ہیں۔ شکایت ساتھی شکایت جمع نہیں کرتا؛ سرکاری چینل پر آپ خود بھیجتے ہیں اور شکایت نمبر محفوظ کرتے ہیں۔",
    "voice": "ہوم پیج پر 'شکایت کیسے دینی ہے؟' کے نیچے دو بڑے بٹن ہیں: 'لکھ کر' اور 'بول کر'۔ پہلے 'لکھ کر' منتخب ہوتا ہے تاکہ لکھنے کا خانہ پہلے دکھے۔ بولنے کے لیے 'بول کر' دبائیں۔ مائیک سے ریکارڈ کریں یا wav/mp3/m4a/ogg/webm آڈیو اپ لوڈ کریں، پھر متن میں بدلنے والا بٹن دبائیں۔ متن خانے میں آ جائے گا، پہلے دیکھ کر پھر ایجنٹس چلائیں۔ آواز کے لیے GROQ_API_KEY اور انٹرنیٹ چاہیے، لکھی شکایت بغیر key کے بھی چلتی ہے۔ شناختی کارڈ، او ٹی پی، پن یا مکمل اکاؤنٹ نمبر نہ بولیں۔",
    "fallback": "میں ایپ چلانے، API key، کیٹیگری، معلومات، لیول، پرائیویسی، ڈاؤن لوڈ اور ڈیمو پر مدد کر سکتا ہوں۔ تھوڑی تفصیل بتائیں۔",
}

# Order matters: specific operational intents before broad category words.
_PATTERNS = [
    ("send_where", r"(kahan bhej|kaisay bhej|kaise bhej|kahan submit|submit kahan|where.*send|how.*send|where.*submit|official source|internet se.*complaint|complaint.*kisko|kisko bhej|کہاں بھیج|کیسے بھیج)"),
    ("voice", r"(voice|bol kar|bol ke|likh kar|typing|type kar|type it|speak it|speak my|type my|toggle|mic|microphone|audio|record|transcri|whisper|likh nahi sak|type nahi|بول کر|لکھ کر|آواز|ریکارڈ)"),
    ("run", r"(how (do i|to) run|run (this|the) app|app kaise (run|chal)|chalao|chalana|start the app|launch|streamlit run|ایپ کیسے چل)"),
    ("install", r"(install|pip|requirements|setup|dependencies|انسٹال)"),
    ("api", r"(api key|groq key|\.env|key kahan|key kaise|key lag)"),
    ("port", r"(port|8501|8502|localhost|purani app|old app)"),
    ("github", r"(github|pull|fetch origin|clone|latest version|update kaise)"),
    ("error", r"(error|module not found|no module|crash|not working|kaam nahi|nahi chal|fail ho)"),
    ("what_is", r"(what is this|ye kya hai|ye app kya|project kya|about this|explain.*project)"),
    ("agents", r"(agent|langgraph|workflow|pipeline kaise|nodes)"),
    ("documents", r"(document|prd|trd|hld|lld|ui/ux|backend schema|docs)"),
    ("greeting", r"^\s*(assalam|salam|hello|hi|hey)\b"),
    ("thanks", r"\b(shukriya|thanks|thank you)\b"),
    ("no_reply", r"(reply na aye|reply nahi|no reply|jawab na aye|jawab nahi|response nahi|escalate|جواب نہ)"),
    ("download", r"(download|share|whatsapp|copy|print|calendar|\.ics|ڈاؤن)"),
    ("demo", r"(demo|presentation|class mein|sir ko|viva|ڈیمو)"),
    ("levels", r"(level|escalation|regulator|helpline|formal complaint|authority|لیول)"),
    ("privacy", r"(privacy|safe hai|cnic|otp|pin|cvv|card number|data safe|پرائیویسی)"),
    ("llm", r"(llm mode|fallback|template mode|groq)"),
    ("info", r"(info|information|maloomat|details|kya likhun|what.*need|required|documents chahiye|evidence|معلومات)"),
    ("category", r"(category|konsi hai|which type|which category|کیٹیگری)"),
    ("start", r"(start kaise|shuru kaise|begin|use kaise|kaise use|first step|pehla step|how do i start|شروع)"),
    ("safety", r"(legal advice|lawyer|vakeel|court|police|crime|harassment|threat)"),
]

_URDU_INTENTS = [
    ("send_where", "کہاں بھیج"), ("send_where", "کیسے بھیج"),
    ("voice", "بول کر"), ("voice", "آواز"), ("run", "چلاؤں"), ("api", "key"), ("category", "کیٹیگری"),
    ("info", "معلومات"), ("levels", "لیول"), ("privacy", "پرائیویسی"),
    ("download", "ڈاؤن"), ("no_reply", "جواب نہ"), ("demo", "ڈیمو"),
    ("start", "شروع"),
]


def detect_intent(question: str) -> Optional[str]:
    text = re.sub(r"\s+", " ", (question or "").strip().lower())
    if not text:
        return None
    for intent, needle in _URDU_INTENTS:
        if needle in text:
            return intent
    for intent, pattern in _PATTERNS:
        if re.search(pattern, text):
            return intent
    return None


def _answers_for(language: str) -> Dict[str, str]:
    return {"en": _ANSWERS_EN, "ur": _ANSWERS_UR}.get(language, _ANSWERS)


def answer_guide(question: str) -> str:
    if not (question or "").strip():
        return "Sawal likhein ya neeche se ek quick sawal choose karein."
    intent = detect_intent(question)
    return _ANSWERS[intent] if intent else _ANSWERS["fallback"]


def answer_guide_localized(question: str, language: str = "roman") -> str:
    if not (question or "").strip():
        return {"en": "Type a question or pick a quick question below.",
                "ur": "سوال لکھیں یا نیچے سے ایک سوال منتخب کریں۔"}.get(
                    language, "Sawal likhein ya neeche se ek quick sawal choose karein.")
    intent = detect_intent(question)
    answers = _answers_for(language)
    return answers[intent] if intent else answers["fallback"]


def answer_guide_smart(question: str, language: str = "roman") -> str:
    """Deterministic first; LLM only for unmatched natural questions."""
    if not (question or "").strip():
        return answer_guide_localized(question, language)
    intent = detect_intent(question)
    if intent:
        return _answers_for(language)[intent]
    try:
        from core.llm import guide_answer_llm
        llm_text = guide_answer_llm(question, language)
    except Exception:
        llm_text = None
    if llm_text:
        return llm_text
    return _answers_for(language)["fallback"]


def welcome_for(language: str) -> str:
    return {"en": WELCOME_EN, "ur": WELCOME_UR}.get(language, WELCOME)


def quick_replies_for(language: str) -> List[str]:
    return {"en": QUICK_REPLIES_EN, "ur": QUICK_REPLIES_UR}.get(
        language, QUICK_REPLIES)
