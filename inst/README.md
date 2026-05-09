# Support Triage Agent (Implementation Guide)

This README explains how the implementation inside `code/` works today.

---

## 1) Setup Instructions

Run these commands from the repository root (`hackerrank-orchestrate-may26`).

1. Create and activate a virtual environment.

macOS/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Windows (PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

2. Install dependencies.

```bash
pip install -r requirements.txt
```

3. Create a `.env` file in repo root.

```env
GROQ_API_KEY=your_key_here
```

4. Run the pipeline.

```bash
python code/main.py --input support_tickets.csv --output output.csv
```

5. Check generated predictions.

- Input file read from: `support_tickets/support_tickets.csv`
- Output file written to: `support_tickets/output.csv`

---

## 2) Approach Overview

This implementation uses a **modular triage pipeline**:

- **LangGraph orchestration** for deterministic node-by-node execution
- **RAG retrieval** on local corpus (`data/`) using embeddings + FAISS
- **LLM-based classification + generation** through Groq API
- **Rule-based safety checks** to escalate risky/unsupported cases

High-level execution path:

`preprocess -> classify -> retrieve -> decision -> generate -> finalize`

Design goals:

- Keep outputs structured and submission-compatible
- Prefer safe escalation over unsafe guessing
- Ground responses in retrieved documentation
- Make failures debuggable through explicit stages and logs

---

## 3) What This Agent Does

The agent processes support tickets and produces structured triage output with:

- `status` (`replied` or `escalated`)
- `product_area`
- `response`
- `justification`
- `request_type`

It uses:

- **LangGraph** for orchestration
- **RAG retrieval** over local corpus files
- **LLM classification + response generation** (Groq API)
- **Rule-based safety routing** for escalation

---

## 4) File-by-File Implementation

- `main.py`
  - Entry point.
  - Loads support tickets CSV.
  - Loads and chunks support corpus from `data/`.
  - Builds retriever and graph.
  - Invokes graph for each ticket and writes `support_tickets/output.csv`.

- `graph.py`
  - Defines LangGraph workflow (`StateGraph`) using `AgentState`.
  - Wires node order:
    - `preprocess -> classify -> retrieve -> decision -> generate -> finalize`

- `nodes.py`
  - Core business logic for each node.
  - Includes safe Groq-call helper and JSON extraction helper.
  - Contains fallback rules when model output is malformed.

- `retriever.py`
  - Creates embeddings using `SentenceTransformer`.
  - Indexes chunks in FAISS (`IndexFlatL2`).
  - Returns top-k docs and distances for a query.

- `state.py`
  - Typed state schema (`AgentState`) shared across nodes.

- `config.py`
  - Central config (embedding model, similarity threshold, LLM model, seed, log file).

- `utils.py`
  - Text cleanup and helper utilities (company detection, safety string cleanup, etc.).

- `logger.py`
  - Appends timestamped execution logs to `code/log.txt`.

---

## 5) End-to-End Pipeline Flow

For each ticket:

1. **Input normalization (`main.py`)**
   - CSV columns are normalized to lowercase (`Issue/Subject/Company` compatibility).
   - Ticket text is created using `clean_text(issue, subject)` and company hint.

2. **Preprocess node**
   - Lowercases and strips input text.

3. **Classify node**
   - Prompts LLM to return strict JSON:
     - `request_type`
     - `product_area`
     - `risk_level`
   - If parsing fails, rule-based fallback assigns safe defaults by keyword.

4. **Retrieve node**
   - Retrieves top-k relevant corpus chunks and similarity distances.

5. **Decision node**
   - Escalates for high-risk patterns (fraud/unauthorized/stolen/double-charge/login issues).
   - Escalates invalid requests.
   - Escalates low-confidence retrieval cases.
   - Otherwise marks ticket as `replied`.

6. **Generate node**
   - If escalated: returns fixed human-support response.
   - If replied: generates answer using only retrieved context.
   - Applies basic response safety filter.

7. **Finalize node**
   - Creates `justification` string from request type, risk, and decision.

8. **Output write**
   - Appends row to output list and writes final CSV.

---

## 6) Retrieval Details (RAG)

- Corpus source: `../data/hackerrank`, `../data/claude`, `../data/visa`
- Included file types: `.md`, `.txt`
- Chunking strategy: split on blank lines (`\n\n`) and keep chunks longer than 50 chars
- Embedding model: `all-MiniLM-L6-v2`
- Vector index: FAISS L2 distance
- Current top-k: `3`

---

## 7) Classification + Safety Behavior

- Model configured in `config.py` (`LLM_MODEL`).
- Temperature is set to deterministic mode (`0`).
- JSON extraction tries direct parse first, then regex fallback.
- Rule-based guardrails ensure non-empty structured output when LLM fails.
- Escalation-first behavior is preferred for risky or unsupported scenarios.

---

## 8) How To Run

From project root:

```bash
python code/main.py --input support_tickets.csv --output output.csv
```

Input expected at:

- `support_tickets/support_tickets.csv`

Output generated at:

- `support_tickets/output.csv`

---

## 9) Environment Setup

Install dependencies:

```bash
pip install -r requirements.txt
```

Create `.env` in repo root:

```env
GROQ_API_KEY=your_key_here
```

Without `GROQ_API_KEY`, `nodes.py` will raise an error at startup.

---

## 10) Notes and Current Tradeoffs

- This implementation is practical and hackathon-ready, but heuristic-heavy in some nodes.
- Retrieval confidence currently uses FAISS distances directly (threshold tuning may improve routing).
- Classification fallback relies on keywords, which is robust but not perfect for edge cases.
- Logging in `code/log.txt` is useful for debugging blank-input or parser issues quickly.

---

## 11) Suggested Improvements (Optional)

- Add schema validation for model output before state updates.
- Add stronger multilingual handling and prompt-injection defense.
- Improve reranking of retrieved chunks before generation.
- Add regression test script against `sample_support_tickets.csv`.
- Add strict CSV validator before final submission.
