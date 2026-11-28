# Incident known-00-0
Status: **supported_diagnosis**

A source value exceeds the configured target width.

## Evidence citations
- evidence:load
- evidence:schema
- RB-001#verification

## Review checklist
- Compare the raw timestamp format and target column definition.
- Ask the data owner to approve normalization or a schema change.
- Validate in staging and reconcile reprocessed records before any production rollout.

## Audit
Four allowlisted read-only tools inspected supplied synthetic snapshots. No changes were executed.
