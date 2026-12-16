# Troubleshooting

Common setup and runtime problems, and how to check each one. Template drafting works without a Groq key, so most issues are environment problems rather than API problems.

## `ModuleNotFoundError` when starting the app

The virtual environment is probably not active, or dependencies were installed into a different Python.

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

Confirm `python --version` and `pip --version` point at the same environment before reinstalling.

## The app runs, but no LLM drafting happens

That is expected without a key. The deterministic pipeline still classifies, routes, checks evidence, and builds the action plan. To enable Groq-backed drafting, copy `.env.example` to `.env`, set `GROQ_API_KEY`, and restart Streamlit so the new environment is picked up. Never commit a real key.

## Tests fail after a change

Run the smallest failing file first, then the whole suite:

```bash
python -m unittest tests.test_privacy -v
python -m unittest discover -s tests -v
```

Privacy and routing tests use synthetic examples only. If a test needs a new example, invent one — never paste a real CNIC, phone number, or complaint into the repository.

## A complaint is routed to an unexpected authority

Check the category the classifier assigned before changing routing rules: routing follows the category, so a misclassification upstream looks like a routing bug downstream. Add a failing test in `tests/test_rules.py` that captures the input wording, then fix the rule.

## Personal data appears in generated text

Stop and treat it as a bug. Masking in `core/privacy.py` is meant to run before any optional LLM call, so a leak means a pattern is missing. Add a synthetic regression test first, then extend the pattern.
