import streamlit as st
from loan_assistant.repository import load_applicants, load_review_history
from loan_assistant.graph import loan_graph
from loan_assistant.engine import REQUIRED_DOCUMENTS

st.set_page_config(page_title="Loan Application Risk Assistant", layout="wide")
st.title("🏦 Loan Application Risk Assistant")
st.caption("LangGraph + RAG + Guardrails + Human-in-the-Loop Loan Officer Workbench")

applicants = load_applicants()
app_map = {f"{a['application_id']} - {a['applicant_name']} ({a['loan_type']})": a for a in applicants}

selected_label = st.sidebar.selectbox("Select Sample Applicant", list(app_map.keys()))
selected_app = dict(app_map[selected_label])

st.sidebar.subheader("Submitted Documents (Resubmit Support)")
all_docs = REQUIRED_DOCUMENTS.get(selected_app["loan_type"], [])
submitted = st.sidebar.multiselect(
    "Toggle Documents",
    options=all_docs,
    default=[d for d in selected_app["submitted_documents"] if d in all_docs],
)
selected_app["submitted_documents"] = submitted

human_choice = st.sidebar.radio("Human-in-the-Loop Decision", ["AWAIT", "APPROVE", "REJECT"])
human_comments = st.sidebar.text_input("Officer Remarks", value="")

if st.sidebar.button("Run LangGraph Review", type="primary"):
    decision = None if human_choice == "AWAIT" else human_choice
    result = loan_graph.invoke(
        {
            "application": selected_app,
            "human_decision": decision,
            "human_comments": human_comments,
        }
    )
    st.session_state["last_result"] = result

res = st.session_state.get("last_result")
if res:
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Workflow Status")
        st.info(f"**Final Status:** {res.get('final_status')}")
        st.write("**Audit Trail:**")
        for step in res.get("audit_trail", []):
            st.write(f"- {step}")
        if res.get("guardrail_errors"):
            st.error(res["guardrail_errors"])

    with col2:
        st.subheader("Eligibility & EMI Metrics")
        metrics = res.get("metrics", {})
        if metrics:
            st.metric("Interest Rate", f"{metrics.get('interest_rate', 0):.2f}% p.a.")
            st.metric("Estimated EMI", f"INR {metrics.get('estimated_emi', 0):,.2f}")
            st.metric("DTI Ratio", f"{metrics.get('dti_ratio', 0)*100:.1f}%")
        if res.get("risk_indicators"):
            st.warning("Risk Indicators:\n" + "\n".join(f"- {r}" for r in res["risk_indicators"]))

    if res.get("structured_output"):
        st.subheader("Structured Advisory Output")
        st.json(res["structured_output"])

st.divider()
st.subheader("Recent Review History")
history = load_review_history()
if history:
    st.dataframe(history, use_container_width=True)
else:
    st.caption("No reviews saved yet. Run a review to populate history.")
