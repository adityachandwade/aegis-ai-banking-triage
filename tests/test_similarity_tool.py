import unittest

from app.tools.similarity_tool import similar_complaint_search


class SimilaritySearchTests(unittest.TestCase):
    def test_returns_tfidf_scores_for_relevant_historical_cases(self):
        results = similar_complaint_search("Debit card was declined at an ATM.", top_k=3)

        self.assertEqual(results[0]["id"], 2)
        self.assertIn("similarity_score", results[0])
        self.assertGreater(results[0]["similarity_score"], results[1]["similarity_score"])


if __name__ == "__main__":
    unittest.main()
