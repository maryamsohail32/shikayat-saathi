# Testing Plan: Shikayat Saathi

Author: Maryam Sohail Ahmed | Version: v9 FINAL UI FREEZE (11 Dec 2026)

Honesty rule for this document: every number below is from a real run.
Self-authored evaluation sets are labelled as such and are never called
an independent benchmark. Planned tests with no run yet say "planned",
with no invented results.

## 1. Test types

| Type | Where | What it proves |
|---|---|---|
| Unit tests | `tests/` (`python -m unittest discover -s tests`) | Rules, routing, privacy, guide, DB, presentation and graph paths in isolation |
| Graph path tests | `tests/test_graph.py` | Happy path, clarification interrupt/resume, loop limits, refer-out, critic revision, escalation levels end to end through the real LangGraph graph |
| Rules tests | `tests/test_rules.py` | `decide_level`, conditional-edge routing, completeness, critic issue checks, threat detection |
| PII tests | `tests/test_privacy.py`, `tests/test_llm_privacy.py` | Masking/unmasking, Luhn card check, OTP/PIN/CVV removal, mocked Groq call receives only masked text |
| Guide tests | `tests/test_guide.py` | Natural free-text questions (run/install/API key/port/errors/categories/privacy/escalation), language variants, no invented authority contacts |
| Easy evaluation | `eval/test_cases.jsonl` via `core/evaluation.py` | 30 self-labeled sanity cases through the real graph |
| Hard evaluation | `eval/hard_cases.jsonl`, `eval/adapter.py`, `eval/run_hard_eval.py` | 40 self-authored hard cases (Roman Urdu variants, Urdu script, mixed category, keyword traps, vague text) for the graph vs a keyword baseline |
| UI smoke tests | Streamlit `AppTest` runs during development | Home, category-card click fills textbox, Demo mode, Help/Guide open and back, language toggle RU/EN/Urdu, clarification quick replies, Evaluation, How It Works, My Cases render without exceptions |
| Visual QA | Real Streamlit + Chromium screenshots at 1536x864 and a 125% zoom equivalent | Projector font sizes actually render (computed styles checked), category cards equal height, sidebar alignment, tone pills, privacy line contrast, CTA size, pipeline and letter paper readability |
| Secret scan | Manual grep before every upload | No `.env`, database, cache, or real API key in the repo; only `.env.example` |
| CI | `.github/workflows/tests.yml` | Unit tests and hard evaluation on GitHub |

## 2. Conditional edge tests

Graph shape: 9 working nodes + 1 terminal `refer_out` node. Every
conditional edge has a direct test:

| Edge | Function | Cases tested |
|---|---|---|
| `safety_router -> intake / refer_out` | `core/rules.py: route_after_safety` | In-scope complaint proceeds; property/court case, threat language, and no-category-signal text refer out |
| `completeness_check -> clarifier / authority_router` | `route_after_completeness` | Missing company/when/prior-attempt pauses at Clarifier; complete info goes straight to Authority Router |
| `clarifier -> intake` (loop edge) | Plain edge in `core/graph.py` | Resume answer is appended, Intake/Triage re-extract, company filled from the answer |
| `critic -> drafter / action_planner` | `route_after_critic` | Invented amount is caught and sent back for revision; passing draft proceeds; revision limit proceeds with `needs_review` |

## 3. Loop limits

- Clarification: `MAX_CLARIFICATION_ROUNDS = 2`. Test: answers that
  never supply the missing fields still terminate and produce a draft.
- Critic revision: `MAX_REVISIONS = 2`. Test: a draft that keeps
  failing stops looping, sets `needs_review=True`, and the UI warns.
- Escalation: `decide_level` caps at Level 3, including My Cases
  escalate. Level means the next step to take: 1 helpline/support,
  2 formal written company complaint, 3 regulator/consumer body.

## 4. PII tests

- CNIC, Pakistani phone, Luhn-valid card, IBAN and email are replaced
  with `[[TYPE_n]]` placeholders; a non-Luhn number is not treated as
  a card.
- OTP/PIN/CVV/password values are removed permanently, not masked.
- `unmask` restores placeholders and reports dropped placeholder names.
- Mocked Groq test: the prompt sent to the API contains placeholders,
  never the raw CNIC/phone; the mapping is not returned or persisted.
- Saved case `raw_text` in SQLite is PII-masked.

## 5. Evaluation method

Two sets, both self-authored, run in template mode (no API key) unless
stated otherwise:

1. Easy set: 30 self-labeled cases. Sanity/regression check only;
   labels and vocabulary match the rules, so high scores are expected
   and prove little.
2. Hard set: 40 self-authored cases with Roman Urdu spelling variants,
   Urdu script, mixed categories, keyword traps and vague text. The
   real graph runs through `eval/adapter.py` with the Clarifier
   auto-skipped; a keyword baseline runs the same cases for comparison.
   Reported: scope accuracy with precision/recall, category accuracy,
   escalation-level accuracy, threat-language recall, per-category
   accuracy, confusion matrix, mean latency, and a failure table with
   `why_failed` analysis. Failures are shown, not hidden.

Template-mode latency is low because no LLM call happens; LLM mode
latency will be higher and is not claimed here. Blind cases written by
someone else after code freeze are planned but not yet run, so no
blind-set numbers exist.

## 6. Critic seeded test

Seeded faults are injected into a draft and the deterministic critic
must catch them: invented amount not present in facts, missing subject
line, missing company name, changed amount, threat language, and a
letter with no clear request. A clean template letter must pass with
zero issues. Covered in `tests/test_rules.py` and
`tests/test_graph.py` (invented-amount graph path).

## 7. Usability test plan (planned, not yet run)

- 5 participants who have not seen the app; projector or shared screen.
- 4 tasks: write a complaint from a scenario card; use Demo mode and
  explain the pipeline; find where the letter goes next (escalation
  ladder); download/share the letter.
- Record task success, time, and where each person hesitates; finish
  with the 10-question SUS questionnaire.
- No results exist yet. This section stays "planned" until the test
  actually runs; no SUS score will be written here before then.

## 8. Actual results (real runs, 11 Dec 2026, template mode)

| Check | Result | Notes |
|---|---|---|
| Unit tests | 49/49 pass | `python -m unittest discover -s tests` |
| Hard evaluation, graph (40 self-authored cases) | Scope 95.0% (precision 1.00, recall 0.93), category 90.0%, level 93.3%, threat recall 100%, mean latency about 0.02s/case | 3 failures: H15 mixed category, H20 threat-language design decision, H31 no-obvious-keyword |
| Hard evaluation, keyword baseline (same 40 cases) | Scope 85.0%, category 83.3%, level 80.0% | 9 failures |
| Easy evaluation (30 self-labeled cases) | Category 25/25, scope 30/30, level 25/25 | Sanity check only, not a benchmark |
| AppTest UI smoke | Home, category click, Demo, Guide, RU/EN/Urdu, clarification, Evaluation, How It Works, My Cases pass | No exceptions |
| Visual QA | Home, cards, pipeline, result screenshots inspected at 1536x864 + 125% equivalent | Computed sizes: body 22px, label 27px, hero 64px, CTA 22px/64px, textbox 22px/190px, category name 28px |
| LLM live mode | Not tested on the development machine (no key used there) | Mocked-Groq tests verify masking; live badge confirmation happens on Maryam's PC |
| Blind evaluation set | Planned, not run | No numbers claimed |
| Usability test | Planned, not run | No numbers claimed |

## 9. How to run

```bash
python -m unittest discover -s tests -v
python eval/run_eval.py
python eval/run_hard_eval.py
python -m streamlit run app.py --server.port 8502
```

## v13 changes (11 Dec 2026): voice complaint input tests

Added `tests/test_voice.py` with mocked Groq transcription: success uses `whisper-large-v3` and Urdu hint for Roman Urdu, English hint for English UI, no-key returns `no_key` with no fake transcript, API failure returns `api_error`, and empty/unsupported audio is rejected. AppTest coverage includes home rendering with the voice panel, demo/result, guide, and language states. Live microphone/Whisper quality still needs Maryam's PC check with her own key and a real Urdu/Roman Urdu recording; automated tests do not claim transcription accuracy.

## v14 changes (11 Dec 2026): official source finder tests

Added `tests/test_source_finder.py`: verified electricity panel uses the KB K-Electric source/date; unverified ecommerce guidance is labelled with no source URL; banking search links contain official domains and no invented email/phone; missing company is flagged; email draft has no recipient; Saathi Guide answers where/how-to-send questions in Roman Urdu, English, and Urdu with the no-submission note. AppTest and screenshot QA cover the result panel. Search-link destinations still require user confirmation on the official site; automated tests do not claim live web accuracy.

## v15 changes (11 Dec 2026): typing/voice toggle tests

AppTest coverage: default home shows Likh kar selected with textbox/tone/CTA and no mic; Bol kar toggle shows mic/upload/transcribe; slider fill switches to typing with filled textbox; demo/result, guide and language states still pass. Live mic/Whisper still needs Maryam's PC check.

## Final Capstone tests (14 Dec 2026)

`tests/test_capstone_supervisor_api.py` covers supervisor routing to
all four sub-agents, distinct tool bindings, FastAPI health/agents/
chat endpoints, Pydantic validation failures, unknown-thread 404, and
checkpointer memory (clarification answer resumes the same thread).
Full suite: 72 tests passing. Hard evaluation unchanged: scope 95.0%,
category 90.0%, level 93.3%, 3 honest failures on 40 self-authored
cases (sanity check, not a benchmark).
