from typing import Dict, Any, Literal
from langgraph.graph import StateGraph, END
from .schemas import LoanGraphState
from .security import run_input_guardrails, run_output_guardrails
from .engine import check_required_documents, evaluate_eligibility
from .rag import PolicyRAGRetriever
from .llm import generate_advisory_explanation
from .repository import save_review_history


retriever = PolicyRAGRetriever()


def input_guardrails_node(state: LoanGraphState) -> Dict[str, Any]:
    passed, errors = run_input_guardrails(state.application)
    trail = list(state.audit_trail)
    trail.append(f"Input Guardrails: {'PASSED' if passed else 'BLOCKED'}")
    if not passed:
        return {
            "guardrail_passed": False,
            "guardrail_errors": errors,
            "final_status": "BLOCKED_BY_INPUT_GUARDRAILS",
            "audit_trail": trail,
        }
    return {"guardrail_passed": True, "guardrail_errors": [], "audit_trail": trail}


def documents_checker_node(state: LoanGraphState) -> Dict[str, Any]:
    app = state.application
    valid, missing = check_required_documents(app["loan_type"], app.get("submitted_documents", []))
    trail = list(state.audit_trail)
    trail.append(
        "LoanApplicationDocumentsChecker_Node: All documents present"
        if valid
        else f"LoanApplicationDocumentsChecker_Node: Missing {missing}"
    )
    return {"documents_valid": valid, "missing_documents": missing, "audit_trail": trail}


def request_corrected_documents_node(state: LoanGraphState) -> Dict[str, Any]:
    app = state.application
    trail = list(state.audit_trail)
    trail.append("Request corrected documents -> Waiting for resubmission")
    output = {
        "application_id": app["application_id"],
        "applicant_summary": f"{app['applicant_name']} applied for a {app['loan_type']} of INR {app['requested_amount']:,.0f}.",
        "missing_documents": state.missing_documents,
        "risk_indicators": ["Incomplete application package."],
        "policy_references": ["POL-DOC-001", "POL-DOC-002", "POL-DOC-003"],
        "estimated_interest_rate": 0.0,
        "estimated_emi": 0.0,
        "dti_ratio": 0.0,
        "recommendation": "REQUEST_DOCUMENTS",
        "confidence": 0.92,
        "explanation": f"Missing required documents: {', '.join(state.missing_documents)}. Please resubmit.",
        "human_decision_required": True,
    }
    return {
        "final_status": "DOCUMENTS_REQUIRED",
        "structured_output": run_output_guardrails(output),
        "audit_trail": trail,
    }


def check_loan_eligibility_node(state: LoanGraphState) -> Dict[str, Any]:
    app = state.application
    query = f"{app['loan_type']} eligibility criteria interest rate EMI credit score"
    policies = retriever.retrieve(query, top_k=3)
    eligible, risks, metrics = evaluate_eligibility(app)
    trail = list(state.audit_trail)
    trail.append(f"CheckLoanEligibility_Node: eligible={eligible}, risks={len(risks)}")
    return {
        "retrieved_policies": policies,
        "eligible": eligible,
        "risk_indicators": risks,
        "metrics": metrics,
        "audit_trail": trail,
    }


def loan_rejection_node(state: LoanGraphState) -> Dict[str, Any]:
    app = state.application
    trail = list(state.audit_trail)
    trail.append("Loan rejection (policy criteria not met)")
    explanation = generate_advisory_explanation(app, state.metrics, state.retrieved_policies, "REJECT_RECOMMENDED")
    output = {
        "application_id": app["application_id"],
        "applicant_summary": f"{app['applicant_name']} ({app['employment_type']}, Credit Score {app['credit_score']})",
        "missing_documents": [],
        "risk_indicators": state.risk_indicators,
        "policy_references": [p["id"] for p in state.retrieved_policies],
        "estimated_interest_rate": state.metrics.get("interest_rate", 0.0),
        "estimated_emi": state.metrics.get("estimated_emi", 0.0),
        "dti_ratio": state.metrics.get("dti_ratio", 0.0),
        "recommendation": "REJECT_RECOMMENDED",
        "confidence": 0.88,
        "explanation": explanation,
        "human_decision_required": True,
    }
    return {
        "final_status": "REJECTED_BY_POLICY",
        "structured_output": output,
        "audit_trail": trail,
    }


def human_approval_node(state: LoanGraphState) -> Dict[str, Any]:
    trail = list(state.audit_trail)
    trail.append(f"Human Approval Node: decision={state.human_decision or 'AWAITING_HUMAN'}")
    return {"audit_trail": trail}


def loan_approved_node(state: LoanGraphState) -> Dict[str, Any]:
    app = state.application
    trail = list(state.audit_trail)
    trail.append("Loan approved by human officer")
    explanation = generate_advisory_explanation(app, state.metrics, state.retrieved_policies, "APPROVE_RECOMMENDED")
    output = {
        "application_id": app["application_id"],
        "applicant_summary": f"{app['applicant_name']} ({app['employment_type']}, Credit Score {app['credit_score']})",
        "missing_documents": [],
        "risk_indicators": state.risk_indicators,
        "policy_references": [p["id"] for p in state.retrieved_policies],
        "estimated_interest_rate": state.metrics.get("interest_rate", 0.0),
        "estimated_emi": state.metrics.get("estimated_emi", 0.0),
        "dti_ratio": state.metrics.get("dti_ratio", 0.0),
        "recommendation": "APPROVE_RECOMMENDED",
        "confidence": 0.90,
        "explanation": explanation,
        "human_decision_required": True,
    }
    return {
        "final_status": "APPROVED_BY_HUMAN",
        "structured_output": output,
        "audit_trail": trail,
    }


def loan_rejected_by_human_node(state: LoanGraphState) -> Dict[str, Any]:
    app = state.application
    trail = list(state.audit_trail)
    trail.append("Loan rejected by human officer")
    explanation = (
        f"Application met automated criteria but was rejected by human loan officer. "
        f"Officer remarks: {state.human_comments or 'No remarks provided.'}"
    )
    output = {
        "application_id": app["application_id"],
        "applicant_summary": f"{app['applicant_name']} ({app['employment_type']}, Credit Score {app['credit_score']})",
        "missing_documents": [],
        "risk_indicators": state.risk_indicators,
        "policy_references": [p["id"] for p in state.retrieved_policies],
        "estimated_interest_rate": state.metrics.get("interest_rate", 0.0),
        "estimated_emi": state.metrics.get("estimated_emi", 0.0),
        "dti_ratio": state.metrics.get("dti_ratio", 0.0),
        "recommendation": "REJECT_RECOMMENDED",
        "confidence": 0.85,
        "explanation": explanation,
        "human_decision_required": True,
    }
    return {
        "final_status": "REJECTED_BY_HUMAN",
        "structured_output": output,
        "audit_trail": trail,
    }


def output_guardrails_node(state: LoanGraphState) -> Dict[str, Any]:
    trail = list(state.audit_trail)
    trail.append("Output Guardrails: APPLIED")
    sanitized = run_output_guardrails(state.structured_output or {})
    save_review_history(
        {
            "application_id": state.application.get("application_id"),
            "applicant_name": state.application.get("applicant_name"),
            "final_status": state.final_status,
            "human_decision": state.human_decision,
            "recommendation": sanitized.get("recommendation"),
        }
    )
    return {"structured_output": sanitized, "audit_trail": trail}


def route_after_guardrails(state: LoanGraphState) -> Literal["documents_checker", "end"]:
    return "documents_checker" if state.guardrail_passed else "end"


def route_after_docs(state: LoanGraphState) -> Literal["check_loan_eligibility", "request_corrected_documents"]:
    return "check_loan_eligibility" if state.documents_valid else "request_corrected_documents"


def route_after_eligibility(state: LoanGraphState) -> Literal["human_approval", "loan_rejection"]:
    return "human_approval" if state.eligible else "loan_rejection"


def route_after_human(state: LoanGraphState) -> Literal["loan_approved", "loan_rejected_by_human", "await"]:
    if state.human_decision == "APPROVE":
        return "loan_approved"
    if state.human_decision == "REJECT":
        return "loan_rejected_by_human"
    return "await"


def build_loan_graph():
    workflow = StateGraph(LoanGraphState)
    workflow.add_node("input_guardrails", input_guardrails_node)
    workflow.add_node("documents_checker", documents_checker_node)
    workflow.add_node("request_corrected_documents", request_corrected_documents_node)
    workflow.add_node("check_loan_eligibility", check_loan_eligibility_node)
    workflow.add_node("loan_rejection", loan_rejection_node)
    workflow.add_node("human_approval", human_approval_node)
    workflow.add_node("loan_approved", loan_approved_node)
    workflow.add_node("loan_rejected_by_human", loan_rejected_by_human_node)
    workflow.add_node("output_guardrails", output_guardrails_node)

    workflow.set_entry_point("input_guardrails")
    workflow.add_conditional_edges(
        "input_guardrails",
        route_after_guardrails,
        {"documents_checker": "documents_checker", "end": END},
    )
    workflow.add_conditional_edges(
        "documents_checker",
        route_after_docs,
        {
            "check_loan_eligibility": "check_loan_eligibility",
            "request_corrected_documents": "request_corrected_documents",
        },
    )
    workflow.add_edge("request_corrected_documents", END)
    workflow.add_conditional_edges(
        "check_loan_eligibility",
        route_after_eligibility,
        {"human_approval": "human_approval", "loan_rejection": "loan_rejection"},
    )
    workflow.add_conditional_edges(
        "human_approval",
        route_after_human,
        {
            "loan_approved": "loan_approved",
            "loan_rejected_by_human": "loan_rejected_by_human",
            "await": END,
        },
    )
    workflow.add_edge("loan_rejection", "output_guardrails")
    workflow.add_edge("loan_approved", "output_guardrails")
    workflow.add_edge("loan_rejected_by_human", "output_guardrails")
    workflow.add_edge("output_guardrails", END)

    return workflow.compile()


loan_graph = build_loan_graph()
