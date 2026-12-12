# ClauseLens

A local document-change review workspace. Compare two text/Markdown versions, inspect exact changes with line references, then request an optional Ollama explanation grounded in the changed blocks.

**Example.** A policy reviewer receives a revised retention policy. ClauseLens shows the exact edits first. The reviewer can ask what changed about retention and inspect the before-and-after quotations behind the explanation.

## Start (Windows)

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn server:app --host 127.0.0.1 --port 8020
```

Open http://127.0.0.1:8020 and choose **Load sample**, then **Compare versions**. AI explanations require local Ollama with `llama3.2:3b`. Comparison, history and exports work without it. Model generation can take 75 seconds before timeout. Run tests with `.\.venv\Scripts\python.exe -m unittest -v`.

## Architecture

Browser text/file import -> bounded JSON API -> exact line comparison -> immutable SQLite snapshots -> BM25 selection of changed blocks -> schema-constrained Ollama -> independent Pydantic/quotation checks -> append-only brief history -> JSON export.

FastAPI serves a plain JavaScript interface. difflib aligns lines; hashes identify normalized source versions. Each comparison creates a new ID rather than replacing a baseline. BM25 includes two preceding lines as search context, so nearby unchanged headings can retrieve a changed clause; citations must still match the changed text itself. The model has no execution tools or write authority. An AI brief references change IDs and exact before/after quotations. Unknown citations, fabricated quotations, malformed JSON and model failures are rejected while the exact diff is retained. Raw model responses are stored locally for debugging, but excluded from the normal export.

## Deliberate choices and limits

- Text/Markdown only; no PDF extraction, OCR, tables or semantic layout alignment.
- BM25 searches changed blocks only, not the complete unchanged document. At most six blocks are provided; the UI identifies those blocks. Blank question selects the first six, not a complete-document summary.
- Quotation checks establish text presence, not factual entailment, answer quality or completeness. A valid quote can accompany an incorrect explanation. All accepted output is labelled for human review.
- Prompt instructions treat documents as untrusted. This is not proof of prompt-injection resistance. No automated legal, compliance or procurement decision is made.
- Small inputs: 80,000 characters / 1,600 lines per version, 200 changes and an 18,000-character model evidence budget. Split larger documents.
- Single-user loopback prototype without authentication or encryption. Host/origin checks are additional local protections, not a production security architecture. Do not expose it publicly or use private documents in shared demos.
- SQLite retains document contents and raw model outputs in `data/`; keep that directory out of Git. The configurable model endpoint receives selected text. Default is local Ollama.

## Contribution and provenance

Developed with AI assistance as a local portfolio prototype using FastAPI, Pydantic, SQLite, Python difflib and Ollama. The demo and recorded verification runs use sample documents.

## Interview walkthrough

See [verification notes](evidence/VERIFICATION.md) and [live development runs](evidence/live-runs.json). No independent model-accuracy benchmark is claimed.

![Workspace](evidence/workspace.jpg)
![Citation-checked brief](evidence/cited-brief.jpg)

1. Explain why exact diffs precede an LLM call.
2. Show a retained snapshot and its version hashes.
3. Ask about retention and inspect retrieved change IDs.
4. Explain why quote validation cannot prove the explanation is true.
5. Demonstrate malformed output/model failure without losing the comparison.
6. Discuss next steps: evaluation with independently labelled cases, access control, document parsing and deployment.
