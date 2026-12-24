import unittest

from rag import build_rag_prompt


class TestBuildRagPrompt(unittest.TestCase):
    def test_prompt_contains_question_context_and_citation_markers(self):
        prompt = build_rag_prompt(
            question="What is the policy?",
            retrieved_docs=["Policy text A", "Policy text B"],
            sources=["doc1.txt", "doc2.txt"],
        )

        self.assertIn("What is the policy?", prompt)
        self.assertIn("Context:", prompt)
        self.assertIn("[1] source=doc1.txt", prompt)
        self.assertIn("[2] source=doc2.txt", prompt)
        self.assertIn("Cite supporting context", prompt)


if __name__ == "__main__":
    unittest.main()
