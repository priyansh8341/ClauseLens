# Local verification - 5 November 2026

- 12 isolated API/core tests passed: immutable snapshots and export, line ranges, no-change/no-match model skips, quotation acceptance/rejection, wrong-side/unknown citations, malformed JSON/timeouts, local origin/host boundary and bounded inputs, heading-aware retrieval.
- JavaScript syntax check and Python compilation passed.
- Browser: sample load, exact comparison, saved history after reload, and live Ollama responses inspected at the default narrow viewport. Screenshots: workspace.jpg, cited-brief.jpg.
- Three exploratory llama3.2:3b requests: one rejected wrong-side quotation (54.062s), one empty findings response (0.968s), one citation-checked response (8.843s). Retrieval context changed after the first call. These are development observations, not independent evaluation or an accuracy estimate.
- The accepted response included extra findings beyond the retention question. Citation validity does not establish relevance, completeness or semantic accuracy.
- Deliberately misleading interpretation with an exact quote passes the validator. This limitation is recorded in validator-regression.json.
- No customer data, production deployment, load testing, OCR or public GitHub publication claimed.
