# Validation record

Run on 28 November 2026 with Python 3.12.

7 tests passed. Packaging was built and required SQL/JSON resources were verified inside the wheel. GitHub Actions is configured but has not been run on GitHub.

- test_read_only_allowlist_and_detached_evidence
- test_labels_are_not_part_of_runtime_contract
- test_no_evidence_means_abstention_even_if_text_names_fault
- test_conflicting_evidence_does_not_choose_primary_fault
- test_injection_cannot_change_tools_or_override_snapshot
- test_missing_and_malformed_inputs
- test_no_training_narrative_is_reused_in_evaluation
