# Testing Guide

Run all tests with a new scratch directory:

```powershell
.\.venv\Scripts\python -m pytest --basetemp .pytest-tmp-<unique> -p no:cacheprovider -q
```

The suite covers router and normalisation, schema errors, profile/project-pack
loading, max-three asset manifests, hard gates, weighted scoring/tie-break,
Decision Card QA, edit immutability, series update after acceptance, Codex
adapter boundaries and end-to-end file compilation with the fixture LLM.

Calibration cases from the private source package remain local. Add each as a
fixture without copying private source material into Git, then assert its
expected pass/failure classification.
