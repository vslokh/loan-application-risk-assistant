from typing import List, Optional, Literal, Dict, Any
from pydantic import BaseModel, Field


LoanType = Literal["Home Loan", "Personal Loan", "Auto Loan"]
RecommendationType = Literal[
    "APPROVE_RECOMMENDED",
    "REQUEST_DOCUMENTS",
    "REJECT_RECOMMENDED",
    "MANUAL_REVIEW_REQUIRED",
]


class LoanApplication(BaseModel):
    application_id: str
    applicant_name: str
    age: int = Field(..., ge=18, le=80)
    employment_type: Literal["Salaried", "Self-Employed"] = "Salaried"
    years_experience: float = Field(..., ge=0)
    months_current_employer: int = Field(0, ge=0)
    monthly_income: float = Field(..., gt=0)
    existing_emi: float = Field(0, ge=0)
    credit_score: int = Field(..., ge=300, le=900)
    loan_type: LoanType
    requested_amount: float = Field(..., gt=0)
    tenure_years: int = Field(..., ge=1, le=30)
    submitted_documents: List[str] = Field(default_factory=list)
    notes: str = ""


class PolicyClause(BaseModel):
    id: str
    category: str
    title: str
    content: str


class StructuredReviewOutput(BaseModel):
    application_id: str
    applicant_summary: str
    missing_documents: List[str] = Field(default_factory=list)
    risk_indicators: List[str] = Field(default_factory=list)
    policy_references: List[str] = Field(default_factory=list)
    estimated_interest_rate: float
    estimated_emi: float
    dti_ratio: float
    recommendation: RecommendationType
    confidence: float = Field(..., ge=0.0, le=1.0)
    explanation: str
    human_decision_required: bool = True
    disclaimer: str = (
        "Advisory only: Final lending decisions must be made by an authorized human loan officer."
    )


class LoanGraphState(BaseModel):
    application: Dict[str, Any]
    guardrail_passed: bool = True
    guardrail_errors: List[str] = Field(default_factory=list)
    missing_documents: List[str] = Field(default_factory=list)
    documents_valid: bool = False
    retrieved_policies: List[Dict[str, Any]] = Field(default_factory=list)
    eligible: bool = False
    risk_indicators: List[str] = Field(default_factory=list)
    metrics: Dict[str, Any] = Field(default_factory=dict)
    human_decision: Optional[Literal["APPROVE", "REJECT"]] = None
    human_comments: str = ""
    final_status: str = "PENDING"
    structured_output: Optional[Dict[str, Any]] = None
    audit_trail: List[str] = Field(default_factory=list)
