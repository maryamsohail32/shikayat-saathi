# Shikayat Saathi

**Consumer Complaint Escalation Assistant** for Pakistan, built by
**Maryam Sohail Ahmed** as an individual final project for the
**Python for AI** course at Ashri Tech, NASTP (Sir Owais Rehmani).

User apni shikayat Roman Urdu ya English mein likhta hai. Ek LangGraph
multi-agent workflow usay samajhta hai, missing info poochta hai, formal
complaint letter likhta hai, letter ko critic agent se check karwata hai,
aur evidence checklist ke sath escalation plan deta hai: pehle company,
phir regulator.

## Scope (MVP)

- Categories: **electricity, telecom/internet, banking**
- Input: Roman Urdu / English text
- Output: complaint letter, Roman Urdu summary, evidence checklist,
  action plan, escalation ladder, agent trace
- Cases SQLite mein save hote hain (My Cases page, escalate + status)

## LangGraph workflow

```text
START -> Safety Router --(out of scope)--> Refer Out -> END
              | in scope
              v
Intake -> Triage -> Completeness Checker
              ^              | missing info (max 2 rounds)
              |              v
              +--- Clarifier (interrupt: human-in-the-loop)
                             | complete
                             v
Authority Router -> Drafter -> Critic --(issues, max 2 revisions)--> Drafter
                                  | passed / limit reached
                                  v
                            Action Planner -> END
```

Agents: Safety Router, Intake, Triage, Completeness Checker, Clarifier,
Authority Router, Drafter, Critic, Action Planner. Sab ek shared typed
state (`core/state.py`) par kaam karte hain. Conditional edges aur loop
limits code mein wazeh hain (`core/graph.py`).

## Run karna (Windows)

1. Repo ZIP download karke extract karein, ya GitHub Desktop se clone karein.
2. Folder mein Command Prompt kholein.
3. `py -m pip install -r requirements.txt`
4. (Optional, LLM polish ke liye) `.env.example` ko copy karke `.env`
   banayein aur apni Groq key likhein: `GROQ_API_KEY=...`
   Bina key ke bhi app chalta hai (template letter mode).
5. `py -m streamlit run app.py`

API key sirf `.env` mein rakhein. Kabhi GitHub par commit na karein
(`.gitignore` mein `.env` shamil hai).

## Tests aur evaluation

```bash
python -m unittest discover -s tests -v
python eval/run_eval.py
```

Evaluation set 30 self-labeled cases ka hai (author ne khud labels likhe),
is liye numbers sirf sanity check hain, benchmark nahi. Details
`docs/TRD.md` mein hain.

## Documents

- `docs/PRD.md`: Product Requirement Document
- `docs/TRD.md`: Technical Requirement Document
- `docs/UIUX_Brief.md`: UI/UX Brief
- `docs/Backend_Schema.md`: Backend Schema
- `docs/HLD.md`: High-Level Design
- `docs/LLD.md`: Low-Level Design

## Authority data

`data/authorities.json` mein har category ke liye company-first aur
regulator-second entries hain. Har entry ke sath official `source_url`,
`verified_on` date aur verification status hai. Koi phone number, email,
deadline ya legal claim baghair official source ke nahi likha gaya.

## Disclaimer

Shikayat Saathi is a drafting and routing assistant. It is **not legal
advice** and it does **not submit complaints** for you. Bhejne se pehle
official website par channel aur details confirm karein.

## Outstanding UI/UX upgrade

- Live Agent Pipeline: LangGraph `stream_mode="updates"` se har agent ka step, result chip aur latency screen par dikhta hai.
- One-click Demo mode aur bijli/telecom/banking example buttons.
- Agent Trace panel: input, decision, output, conditional edge/loop highlight aur latency.
- Why-this-authority card: reason, official source aur verified date.
- Deterministic completeness meter: tracked fields ka count, AI confidence nahi.
- Editable facts card with source tags; facts edit karke letter/plan regenerate hota hai.
- English + Urdu letter, copy-ready text, WhatsApp share, printable HTML report, complaint pack aur calendar `.ics` reminders.
- Interactive evidence checklist with progress aur missing-evidence warning.
- Polite/firm tone selector, severity explanation, follow-up date calculator.
- Evaluation dashboard: 30 self-labeled cases par actual run, failures aur limitations ke sath.
- How It Works page: agent journey, generated Mermaid diagram aur viva-ready sawal.
- Design system: deep green `#0F6B4F`, amber `#F2A33A`, off-white background, white cards, Inter/Poppins aur Noto Nastaliq Urdu RTL blocks.
