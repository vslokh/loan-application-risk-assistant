from fastapi import FastAPI
from pydantic import BaseModel
from typing import Optional, Literal
from .schemas import LoanApplication
from .graph import loan_graph

app = FastAPI(title="Loan Application Risk Assistant API", version="0.1.0")


class ReviewRequest(BaseModel):
    application: LoanApplication
    human_decision: Optional[Literal["APPROVE", "REJECT"]] = None
    human_comments: str = ""


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/review")
def review_application(req: ReviewRequest):
    state = loan_graph.invoke(
        {
            "application": req.application.model_dump(),
            "human_decision": req.human_decision,
            "human_comments": req.human_comments,
        }
    )
    return state
