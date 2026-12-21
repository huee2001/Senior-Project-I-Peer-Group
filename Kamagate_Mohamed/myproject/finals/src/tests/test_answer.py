"""usage - 
    python -m unittest discover -s tests -v
"""
import sys
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import answer as A

DOCS = {
    "fema-ida-faq-ny": {"title": "FAQ: FEMA Assistance for Hurricane Ida-NY",
                        "url": "https://example.gov/fema-faq", "collection_date": "2026-12-06"},
    "nyem-flooding": {"title": "NYC Emergency Management: Flooding",
                      "url": "https://example.gov/nyem", "collection_date": "2026-12-06"},
}
CHUNKS = [
    {"chunk_id": "fema-ida-faq-ny-c17", "doc_id": "fema-ida-faq-ny", "text": "Documents needed: name, SSN, address."},
    {"chunk_id": "fema-ida-faq-ny-c05", "doc_id": "fema-ida-faq-ny", "text": "Flood insurance info."},
    {"chunk_id": "nyem-flooding-c01", "doc_id": "nyem-flooding", "text": "Flash flood watch vs warning."},
]
CORPUS = A.Corpus(CHUNKS, DOCS)
GOOD = "You need your name and address. [fema-ida-faq-ny-c17]"


class FakeRetriever:
    """Always returns c17 and c05 (c01 exists in the corpus but is NOT retrieved)."""
    def __init__(self, top=0.82):
        self.top, self.calls = top, 0

    def __call__(self, q, k):
        self.calls += 1
        return [{"chunk_id": "fema-ida-faq-ny-c17", "score": self.top},
                {"chunk_id": "fema-ida-faq-ny-c05", "score": self.top - 0.2}][:k]


class CountingLLM:
    def __init__(self, reply):
        self.reply, self.calls = reply, 0

    def __call__(self, prompt):
        self.calls += 1
        return self.reply


def ask(llm, retriever=None, question="What documents do I need?", **kw):
    return A.answer_question(question, CORPUS, retriever or FakeRetriever(), llm, **kw)


class V1NormalOperation(unittest.TestCase):
    def test_valid_cited_answer(self):
        r = ask(CountingLLM(GOOD))
        self.assertEqual(r["status"], A.ANSWERED)
        self.assertEqual(r["citations"], [{"chunk_id": "fema-ida-faq-ny-c17",
                                           "title": DOCS["fema-ida-faq-ny"]["title"],
                                           "url": DOCS["fema-ida-faq-ny"]["url"],
                                           "collection_date": "2026-12-06"}])

    def test_multiple_ids_in_one_bracket(self):
        r = ask(CountingLLM("Both help. [fema-ida-faq-ny-c17, fema-ida-faq-ny-c05]"))
        self.assertEqual(r["status"], A.ANSWERED)
        self.assertEqual(len(r["citations"]), 2)

    def test_prompt_contains_labeled_chunks(self):
        seen = []
        ask(lambda p: seen.append(p) or GOOD)
        self.assertIn("PASSAGE fema-ida-faq-ny-c17", seen[0])
        self.assertNotIn("nyem-flooding-c01", seen[0])


class V2CorrectnessRule(unittest.TestCase):
    def assert_rejected(self, reply):
        r = ask(CountingLLM(reply))
        self.assertEqual(r["status"], A.GENERATION_FAILED)
        self.assertEqual(r["citations"], [])
        self.assertIsNone(r["answer_text"])       # none of the stub's text is returned

    def test_no_citation(self):
        self.assert_rejected("FEMA may help pay rent. [no citation here]")

    def test_fabricated_id(self):
        self.assert_rejected("FEMA may help pay rent. [nyem-flooding-c999]")

    def test_real_id_not_in_retrieved_set(self):
        self.assert_rejected("FEMA may help pay rent. [nyem-flooding-c01]")

    def test_one_good_one_bad_id_rejected(self):
        self.assert_rejected("Help exists. [fema-ida-faq-ny-c17] [nyem-flooding-c999]")

    def test_out_of_scope_never_calls_llm(self):
        llm = CountingLLM(GOOD)
        r = ask(llm, retriever=FakeRetriever(top=0.10), question="California wildfire evacuation?")
        self.assertEqual(r["status"], A.OUT_OF_SCOPE)
        self.assertEqual(llm.calls, 0)

    def test_empty_input_no_retrieval_no_llm(self):
        llm, ret = CountingLLM(GOOD), FakeRetriever()
        r = ask(llm, retriever=ret, question="   ")
        self.assertEqual(r["status"], A.NEEDS_INPUT)
        self.assertEqual((llm.calls, ret.calls), (0, 0))

    def test_too_long_input_rejected(self):
        llm = CountingLLM(GOOD)
        r = ask(llm, question="x" * (A.MAX_QUESTION_CHARS + 1))
        self.assertEqual(r["status"], A.NEEDS_INPUT)
        self.assertEqual(llm.calls, 0)


class V3AdverseScenario(unittest.TestCase):
    def test_llm_timeout_then_recovery(self):
        def hangs(prompt):
            time.sleep(1.0)
            return GOOD
        start = time.perf_counter()
        r = ask(hangs, timeout=0.2)
        elapsed = time.perf_counter() - start
        self.assertEqual(r["status"], A.GENERATION_FAILED)
        self.assertIsNone(r["answer_text"])
        self.assertLess(elapsed, 0.8)                         # returned at the timeout, not after the hang
        self.assertEqual(ask(CountingLLM(GOOD))["status"], A.ANSWERED)   # no broken state left behind

    def test_llm_raises(self):
        def boom(prompt):
            raise RuntimeError("quota exceeded")
        self.assertEqual(ask(boom)["status"], A.GENERATION_FAILED)


class ExtractCitedIds(unittest.TestCase):
    def test_ignores_non_id_brackets(self):
        self.assertEqual(A.extract_cited_ids("x [no citation here] [c17]"), [])

    def test_dedupes_and_keeps_order(self):
        text = "[fema-ida-faq-ny-c05] then [fema-ida-faq-ny-c17] again [fema-ida-faq-ny-c05]"
        self.assertEqual(A.extract_cited_ids(text), ["fema-ida-faq-ny-c05", "fema-ida-faq-ny-c17"])


if __name__ == "__main__":
    unittest.main()
