# Design, boundaries and extensions

The assistant is an auditable workflow, not a language model with arbitrary tools. Its plan is fixed: rank the narrative, retrieve relevant runbooks, obtain four read-only snapshots, evaluate known evidence rules, then emit a supported diagnosis or request review. This makes its behaviour reproducible and testable without credentials.

## Trust boundaries

- Narrative text and snapshot values are untrusted inputs. They are not interpolated into SQL, shell commands, tool names or network addresses.
- The classifier and retrieval corpus are built solely from `train.json` and the synthetic runbook catalogue. Test labels are stripped by the evaluator.
- Tool outputs are copied to prevent mutation of the input snapshot.
- Only six reviewed fault rules can produce a supported diagnosis. No evidence means no asserted cause. Multiple supported causes produce review, not arbitrary prioritisation.
- Citations refer to included evidence sections and versioned runbook IDs. The complete JSON trace is the audit artifact.
- No write tool is available. A proposed remedy is not executed. A live adapter would need a separate permission boundary and an independently approved workflow.

## Limits

The synthetic benchmark was authored with the diagnostic taxonomy in mind and has high overlap in concepts, even where exact wording differs. It measures whether the programmed workflow behaves on those scenarios. It does not measure general incident understanding. Correct structured evidence is assumed; stale or fabricated snapshots can lead to wrong diagnoses. Rules are not probabilistic causal inference.

The classifier's scores are not calibrated probabilities of operational root cause. All four tools run for every case, which is simple but not an optimised tool-selection policy. The system does not use an LLM, so prompt injection is tested only as hostile input text against this fixed program; no claim is made about general LLM security.

## Useful next extensions

1. Add a read-only connector with typed schemas and scrubbed samples, then integration tests against a sandbox.
2. Add a separately labelled, independently reviewed incident set with unseen fault types and noisy/stale evidence.
3. Measure reviewer effort and time to a correct decision through a controlled study; do not invent time savings.
4. Add an optional generative summary behind citation validation, keeping the existing tool allowlist and abstention policy.
5. Version runbooks and record the version in each output.
