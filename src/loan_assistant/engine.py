from typing import Dict, Any, List, Tuple


REQUIRED_DOCUMENTS = {
    "Personal Loan": [
        "government_id",
        "address_proof",
        "salary_slips_3m",
        "bank_statements_6m",
        "credit_report",
    ],
    "Home Loan": [
        "government_id",
        "address_proof",
        "salary_slips_3m",
        "bank_statements_6m",
        "form_16_or_itr_2y",
        "property_documents",
        "credit_report",
    ],
    "Auto Loan": [
        "government_id",
        "address_proof",
        "salary_slips_3m",
        "bank_statements_6m",
        "vehicle_proforma_invoice",
        "credit_report",
    ],
}

MIN_INCOME = {"Personal Loan": 35000, "Home Loan": 60000, "Auto Loan": 40000}
MIN_CREDIT_SCORE = {"Personal Loan": 680, "Home Loan": 700, "Auto Loan": 680}
BASE_INTEREST_RATE = {"Home Loan": 8.50, "Auto Loan": 9.25, "Personal Loan": 11.50}


def check_required_documents(loan_type: str, submitted: List[str]) -> Tuple[bool, List[str]]:
    required = REQUIRED_DOCUMENTS.get(loan_type, [])
    submitted_set = {doc.strip().lower() for doc in submitted}
    missing = [doc for doc in required if doc.lower() not in submitted_set]
    return (len(missing) == 0), missing


def calculate_emi(principal: float, annual_rate_pct: float, tenure_years: int) -> float:
    monthly_rate = (annual_rate_pct / 100.0) / 12.0
    n = tenure_years * 12
    if monthly_rate == 0:
        return round(principal / n, 2)
    factor = (1 + monthly_rate) ** n
    emi = principal * monthly_rate * factor / (factor - 1)
    return round(emi, 2)


def evaluate_eligibility(app: Dict[str, Any]) -> Tuple[bool, List[str], Dict[str, Any]]:
    loan_type = app["loan_type"]
    income = float(app["monthly_income"])
    existing_emi = float(app.get("existing_emi", 0))
    credit_score = int(app["credit_score"])
    age = int(app["age"])
    tenure_years = int(app["tenure_years"])
    amount = float(app["requested_amount"])

    rate = BASE_INTEREST_RATE.get(loan_type, 10.50)
    if credit_score >= 760:
        rate = round(rate - 0.25, 2)

    emi = calculate_emi(amount, rate, tenure_years)
    dti_ratio = (existing_emi + emi) / income if income > 0 else 1.0

    risks: List[str] = []
    if age < 21 or (age + tenure_years) > 65:
        risks.append(f"Age at maturity ({age + tenure_years}) is outside the 21–65 policy band.")
    if income < MIN_INCOME.get(loan_type, 35000):
        risks.append(
            f"Monthly income (INR {income:,.0f}) is below minimum INR {MIN_INCOME[loan_type]:,.0f} for {loan_type}."
        )
    if credit_score < MIN_CREDIT_SCORE.get(loan_type, 680):
        risks.append(
            f"Credit score ({credit_score}) is below minimum threshold ({MIN_CREDIT_SCORE[loan_type]})."
        )
    if dti_ratio > 0.50:
        risks.append(f"Debt-to-Income ratio ({dti_ratio*100:.1f}%) exceeds the 50% policy cap.")

    if app.get("employment_type") == "Salaried":
        if app.get("years_experience", 0) < 2 or app.get("months_current_employer", 0) < 6:
            risks.append("Insufficient salaried employment tenure (min 2 yrs total, 6 mos current).")
    else:
        if app.get("years_experience", 0) < 3:
            risks.append("Insufficient self-employed business continuity (min 3 yrs).")

    eligible = len(risks) == 0
    metrics = {
        "interest_rate": rate,
        "estimated_emi": emi,
        "dti_ratio": round(dti_ratio, 4),
        "existing_emi": existing_emi,
        "monthly_income": income,
    }
    return eligible, risks, metrics
