"""A dependency-free TF-IDF search over resolved historical tickets."""

import math
import re
from collections import Counter

from .utils import load_complaints


def _terms(text: str) -> Counter[str]:
    return Counter(re.findall(r"[a-z0-9]+", text.lower()))


def _tfidf_vector(terms: Counter[str], document_frequency: Counter[str], document_count: int) -> dict[str, float]:
    """Build an unnormalised TF-IDF vector using smoothed inverse frequency."""
    return {
        term: frequency * (math.log((document_count + 1) / (document_frequency[term] + 1)) + 1)
        for term, frequency in terms.items()
    }


def _cosine(left: dict[str, float], right: dict[str, float]) -> float:
    dot = sum(left[word] * right[word] for word in left.keys() & right.keys())
    left_size = math.sqrt(sum(value * value for value in left.values()))
    right_size = math.sqrt(sum(value * value for value in right.values()))
    return dot / (left_size * right_size) if left_size and right_size else 0.0


def similar_complaint_search(query: str, top_k: int = 3):
    """Return the most similar resolved tickets using TF-IDF cosine similarity."""
    query_terms = _terms(query)
    complaints = load_complaints()
    if not complaints:
        return []

    complaint_terms = [_terms(complaint["complaint"]) for complaint in complaints]
    document_frequency: Counter[str] = Counter()
    for terms in complaint_terms:
        document_frequency.update(terms.keys())

    document_count = len(complaints)
    query_vector = _tfidf_vector(query_terms, document_frequency, document_count)
    scored = []
    for complaint, terms in zip(complaints, complaint_terms):
        score = _cosine(
            query_vector,
            _tfidf_vector(terms, document_frequency, document_count),
        )
        scored.append((score, complaint))

    return [
        {
            "id": complaint["id"],
            "category": complaint["category"],
            "priority": complaint["priority"],
            "complaint": complaint["complaint"],
            "resolution": complaint["resolution"],
            "similarity_score": round(score, 3),
        }
        for score, complaint in sorted(scored, key=lambda item: item[0], reverse=True)[:top_k]
    ]
