# Shikayat Saathi documentation

Shikayat Saathi is a consumer complaint escalation assistant for Pakistan:
a LangGraph multi-agent workflow that drafts the complaint, routes it to the
right authority, and produces an action plan. Start with the document that
matches your question.

| Document | What it covers |
| --- | --- |
| [PRD](PRD.md) | The problem, users, and product requirements. |
| [HLD](HLD.md) | High-level design: agents, supervisor flow, and system boundaries. |
| [LLD](LLD.md) | Low-level design: module and agent internals. |
| [TRD](TRD.md) | Technical requirements and implementation choices. |
| [Backend schema](Backend_Schema.md) | Stored data and its shape. |
| [UI/UX brief](UIUX_Brief.md) | Interface goals and design direction. |
| [Testing plan](Testing_Plan.md) | What is tested and how; the suites live in `../tests/`. |
| [Troubleshooting](TROUBLESHOOTING.md) | Common local setup and runtime problems. |

Diagrams are in [`diagrams/`](diagrams/) and interface captures in
[`screenshots/`](screenshots/).

## Privacy note for readers

Sensitive details (CNIC, phone, email, card, IBAN) are masked before text
reaches the LLM and restored only in the final letter; secrets such as OTPs
are removed permanently. See `../core/privacy.py` and the privacy tests in
`../tests/` for the exact rules and their limits.
