# Contributing to Shikayat Saathi

Thanks for helping improve this consumer-complaint assistant for Pakistan. Small, well-tested changes are the easiest to review.

## Set up

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

No API key is required: without one the app uses template drafting. To test Groq-backed drafting, copy `.env.example` to `.env` and set `GROQ_API_KEY` there. Never commit a real key or a filled-in `.env`.

## Run the tests

```bash
python -m unittest discover -s tests -v
```

Run the full suite before opening a pull request, and add a test for every behaviour change — especially for routing rules in `core/rules.py`, grounding in `core/grounding.py`, and masking in `core/privacy.py`.

## Privacy rules for examples

- Use synthetic data only. Never commit a real CNIC, phone number, email address, account number, or a real person's complaint.
- Masking must happen before any optional LLM call. If you add a new identifier type, add its pattern and tests together.
- Do not add analytics, tracking, or third-party calls that send complaint text anywhere new without discussing it first.

## Grounding rules for authority data

- Authority contacts, helplines, and timelines in `data/authorities.json` must come from a source you can link in the pull request.
- If a fact cannot be verified, leave it out rather than guessing. The app is designed to say when it does not know.

## Pull request checklist

- [ ] Tests pass locally (`python -m unittest discover -s tests -v`).
- [ ] New or changed behaviour has a test.
- [ ] No real personal data or secrets are included.
- [ ] README or `docs/` are updated if setup or behaviour changed.
