# Observed synthetic evaluation results

42 hand-authored test incidents; these are demonstration fixtures, not production evidence.

| System | Accuracy | Information available |
|---|---:|---|
| Keyword baseline | 16.7% | Narrative only |
| Learned classifier | 52.4% | Narrative only |
| Evidence-gated workflow | 100.0% | Narrative plus structured diagnostic facts |

The workflow answered 30 known-fault cases and abstained on 12 missing/conflicting-evidence cases. Unsupported diagnoses: 0; executed production changes: 0.

The full workflow relies on hand-authored evidence rules and receives more information than the text baselines. Its perfect score on these fixtures is not a model-accuracy claim or a production-performance estimate.
