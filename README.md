# Loan Application Risk Assistant

An AI-assisted loan application review service modeled on the **Telecom Churn Insight Assistant** architecture and built to match the **LangGraph Loan Approval Agentic Application** workflow.

It summarizes applicant profiles, verifies required documents, retrieves relevant bank policy clauses via **RAG**, flags risk indicators, computes **EMI & interest rate** estimates, enforces **Input/Output Guardrails**, and keeps final lending decisions under **Human-in-the-Loop (HITL)** control.

## Architecture & LangGraph Workflow

```text
START
  │
  ▼
Input Guardrails (PII/injection/schema validation)
  │
  ▼
LoanApplicationDocumentsChecker_Node
  │
  ├──[Documents correct? == No]──► Request corrected documents ──(Resubmit)──┐
  │                                                                          │
  └────────────────────────◄─────────────────────────────────────────────────┘
  │
  ▼ [Documents correct? == Yes]
CheckLoanEligibility_Node (RAG Policy Retrieval + Risk & EMI Analysis)
  │
  ├──[Loan eligible? == No]──► Loan rejection ──┐
  │                                             │
  ▼ [Loan eligible? == Yes]                     │
Human Approval Node (HITL)                      │
  │                                             │
  ├──[Human approves? == No]──► Loan rejected by human ──┐
  │                                                      │
  └──[Human approves? == Yes]─► Loan approved ───────────┤
                                                         ▼
                                                 Output Guardrails
                                                         │
                                                         ▼
                                                        END
```

## Project Structure

```text
loan_application_risk_assistant/
├── .env.example
├── .gitignore
├── pyproject.toml
├── README.md
├── data/
│   ├── applicants.json      # Sample loan applications (happy path, missing docs, ineligible, guardrail)
│   └── policies.json        # Knowledge base: eligibility criteria, required docs, interest rates & EMI rules
├── prompts/
│   └── review_prompt.txt    # Structured system/review prompt template
├── src/loan_assistant/
│   ├── __init__.py
│   ├── config.py            # Environment & model configuration
│   ├── schemas.py           # Pydantic schemas for applicant, policy, state & structured output
│   ├── security.py          # Input & Output guardrails
│   ├── repository.py        # Data loaders & persistent review history storage
│   ├── rag.py               # RAG retriever over data/policies.json
│   ├── llm.py               # Ollama / LangChain wrapper with safe deterministic fallback
│   ├── engine.py            # Document check, eligibility rules, EMI math & risk scoring
│   ├── graph.py             # LangGraph state machine implementation
│   ├── api.py               # FastAPI service endpoints
│   └── ui.py                # Streamlit reviewer UI with HITL controls & history
└── tests/
    └── test_golden.py       # Pytest verification suite
```

## Quick Start

1. **Install dependencies** (using `uv` or `pip`):
   ```bash
   python -m venv .venv
   source .venv/bin/activate   # Windows: .venv\Scripts\activate
   pip install -e ".[dev]"
   ```

2. **Configure Ollama (optional but recommended)**:
   ```bash
   ollama pull llama3.2:3b
   cp .env.example .env
   ```
   If Ollama is not running, the assistant automatically falls back to deterministic local reasoning so you can test the full workflow immediately.

3. **Run the Streamlit Reviewer UI**:
   ```bash
   streamlit run src/loan_assistant/ui.py
   ```

4. **Run the FastAPI backend (optional)**:
   ```bash
   uvicorn loan_assistant.api:app --reload
   ```

5. **Run Tests**:
   ```bash
   pytest -v
   ```
