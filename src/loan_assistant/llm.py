from typing import Dict, Any, List
from .config import settings


def generate_advisory_explanation(
    applicant: Dict[str, Any],
    metrics: Dict[str, Any],
    policies: List[Dict[str, Any]],
    recommendation: str,
) -> str:
    """Calls local Ollama LLM via LangChain when enabled; falls back cleanly if unavailable."""
    prompt_path = settings.prompts_dir / "review_prompt.txt"
    template = prompt_path.read_text(encoding="utf-8") if prompt_path.exists() else ""
    policy_text = "\n".join(f"- [{p['id']}] {p['title']}: {p['content']}" for p in policies)
    prompt = template.format(policies=policy_text, applicant=applicant, metrics=metrics)

    if settings.use_ollama:
        try:
            from langchain_ollama import ChatOllama

            llm = ChatOllama(
                model=settings.ollama_model,
                base_url=settings.ollama_base_url,
                temperature=0.1,
            )
            response = llm.invoke(prompt)
            content = getattr(response, "content", str(response)).strip()
            if content:
                return content
        except Exception:
            pass

    return (
        f"Based on retrieved policy clauses ({', '.join(p['id'] for p in policies)}), "
        f"the applicant's estimated EMI is INR {metrics['estimated_emi']:,.2f} at "
        f"{metrics['interest_rate']:.2f}% p.a., resulting in a DTI ratio of {metrics['dti_ratio']*100:.1f}%. "
        f"System recommendation: {recommendation}. Human loan officer review is required for final decision."
    )
