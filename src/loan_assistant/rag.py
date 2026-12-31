from typing import List, Dict, Any
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from .repository import load_policies


class PolicyRAGRetriever:
    """Lightweight RAG retriever over bank policy clauses using TF-IDF cosine similarity."""

    def __init__(self, policies: List[Dict[str, Any]] | None = None):
        self.policies = policies if policies is not None else load_policies()
        self.corpus = [f"{p['title']} {p['category']} {p['content']}" for p in self.policies]
        self.vectorizer = TfidfVectorizer(stop_words="english")
        self.matrix = self.vectorizer.fit_transform(self.corpus)

    def retrieve(self, query: str, top_k: int = 3) -> List[Dict[str, Any]]:
        if not self.policies:
            return []
        q_vec = self.vectorizer.transform([query])
        scores = cosine_similarity(q_vec, self.matrix).flatten()
        ranked = scores.argsort()[::-1][:top_k]
        results = []
        for idx in ranked:
            item = dict(self.policies[idx])
            item["score"] = round(float(scores[idx]), 4)
            results.append(item)
        return results
