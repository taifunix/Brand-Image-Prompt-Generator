# Testing Guide

Run all tests with a new scratch directory:

```powershell
.\.venv\Scripts\python -m pytest --basetemp .pytest-tmp-<unique> -p no:cacheprovider -q
```

The suite covers router and normalisation, schema errors, profile/project-pack
loading, max-three asset manifests, hard gates, weighted scoring/tie-break,
Decision Card QA, edit immutability, series update after acceptance, Codex
adapter boundaries, both MySQL queue adapters, and end-to-end file compilation
with the fixture LLM.

For a live manual-route check, submit one control-chat request and verify only
its `manual_visual_prompt_requests` lifecycle: `PENDING → PROCESSING → READY
→ DELIVERED`. It must not create rows in final-post or publication tables.

Calibration cases from the private source package remain local. Add each as a
fixture without copying private source material into Git, then assert its
expected pass/failure classification.
