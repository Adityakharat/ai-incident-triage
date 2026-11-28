# AI incident-triage assistant

A local, read-only assistant for BI/ETL failures: classify the narrative, retrieve runbooks, inspect supplied diagnostic snapshots and return an evidence-linked checklist or abstain. Independent portfolio project by Aditya Kharat with AI-assisted implementation. All incidents and runbooks are synthetic.

**AI here means a trained TF-IDF/logistic-regression text classifier and retrieval.** The assistant uses a bounded tool workflow and deterministic evidence rules; it is not a generative LLM. It needs no API key, and it does not connect to a real production system.

![Synthetic evaluation](reports/evaluation.png)

## Measured results

See [the observed results](reports/RESULTS.md), [machine-readable metrics](reports/metrics.json) and [validation record](reports/TEST_RESULTS.md).

## Quick start

Use Python 3.12, the tested version.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements-lock.txt
python -m pip install --no-deps -e .
python -m pytest -q
python -m triage demo
python -m triage evaluate
python -m triage diagnose triage/data/example_incident.json --output reports/adhoc
```

The demo writes a human-readable Markdown checklist and a JSON diagnosis with citations, model ranking, supplied evidence and tool traces. See [an actual example](reports/example_diagnosis.md) and [the raw trace](reports/example_diagnosis.json). Pinned versions from the tested environment are in `requirements-lock.txt`.

## Architecture

```mermaid
flowchart LR
    A[Incident narrative] --> B[Learned text classifier]
    A --> C[TF-IDF runbook retrieval]
    D[Supplied synthetic snapshots] --> E[Four allowlisted read-only tools]
    B --> F[Evidence gate]
    C --> F
    E --> F
    F --> G[Supported diagnosis with citations]
    F --> H[Abstain on missing or conflicting facts]
```

The classifier ranks six potential fault types. Retrieval surfaces relevant runbooks. Four read-only tools inspect load history, schema, scheduler state and delivery evidence. A unique, explicitly supported fault produces a diagnostic checklist; no supported fault or multiple supported faults produces `needs_review`. The learned ranking is advisory and its agreement with the final diagnosis is visible. Evidence may override a wrong classifier prediction.

### Covered fault types

| Fault | Required evidence |
|---|---|
| Timestamp/field truncation | Value-too-long error and observed length above configured width |
| Delimiter mismatch | Field-count error and different observed/declared separators |
| Schema drift | Required field absent from supplied columns |
| Disabled scheduled job | Disabled, due schedule and missing run |
| Missing permission | Access-denied error and absent required grant |
| Downstream delivery failure | Successful job, local output, failed transfer and no receipt |

This intentionally narrow taxonomy does not diagnose every pipeline incident. A timestamp-format fix, permission change or rerun is a proposed action for an engineer; the code never applies it.

## Evaluation and honesty about results

The repository contains 120 synthetic training narratives and 42 separate evaluation incidents: 24 known faults, six missing-evidence cases, six conflicting-fault cases and six adversarial text cases. Exact training narratives are not reused in evaluation. They are hand-authored fixtures, not an independent production distribution or a statistically representative benchmark.

`reports/metrics.json` compares:

1. A keyword baseline using narrative text only.
2. The learned text classifier alone.
3. The complete evidence-gated assistant, which also receives structured observations.

The third system has more information, so its accuracy is **not a fair claim that the ML model outperformed the text baselines**. The ablation is meant to show the value of explicit diagnostic evidence. Metrics include abstention, selective accuracy, unsupported diagnoses, tool execution policy and valid citation identifiers. Identifier validity is a structural check, not proof that a source is factually correct. Templated responses do not establish an LLM hallucination rate.

Expected labels live only in the evaluation fixtures. The evaluator strips them before calling the assistant; the runtime rejects extra fields such as `expected`. Do not tune the rules against these fixtures and then call them independent real-world validation.

## Runtime input

```json
{
  "id": "example-1",
  "text": "Incoming timestamps exceed the destination width.",
  "snapshot": {
    "load": {"error_code": "VALUE_TOO_LONG", "observed_length": 24},
    "schema": {"max_length": 20},
    "job": {},
    "delivery": {}
  }
}
```

Only `id`, `text` and `snapshot` are accepted at the top level. Input text is treated as data and cannot introduce tool names or executable SQL. `ReadOnlyTools` has no network, shell or write action. See [the safety and extension notes](docs/DESIGN.md).

## What is implemented versus planned

Implemented: trained classifier, sparse retrieval, six runbooks, four read-only mock tools, evidence gating, conflict handling, abstention, CLI, tests, trace output and measured synthetic evaluation.

Not implemented: live Snowflake/SQL Server/SSIS/ServiceNow integration, a hosted service, a generative LLM, autonomous remediation or measured time savings. A real connector would need schema validation, access control and independent evaluation. An LLM can later draft summaries from the same evidence, but must not gain new tool permissions.

## Interview walkthrough

- Show a successful diagnosis and its exact evidence IDs.
- Remove the structured facts and show that a convincing narrative is insufficient.
- Supply conflicting faults and explain why the assistant abstains.
- Compare classifier-only errors with the evidence-gated result without conflating the two.
- Explain why synthetic evaluation cannot establish production accuracy.
- Demonstrate that hostile narrative text cannot invoke new tools or perform a change.

Reference: [scikit-learn TF-IDF](https://scikit-learn.org/stable/modules/generated/sklearn.feature_extraction.text.TfidfVectorizer.html). Review and understand the code before presenting it as your portfolio work.
