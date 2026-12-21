
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor
#prototype

K = 3  # chunks passed to the LLM
THRESHOLD = 0.4
LLM_TIMEOUT_S = 15          #T in Section 7
MAX_QUESTION_CHARS = 500    #length cap stated in section 8
LLM_MODEL = "gemini-3.5-flash-lite"   # string taken from your Colab snippet; confirm in Google's docs



#$env:GEMINI_API_KEY="your-key"
#pip install -r requirements.txt or py -m pip install -r requirements.txt
#python ingest.py
# statuses and fixed messages
ANSWERED = "answered"
NEEDS_INPUT = "needs_input"
OUT_OF_SCOPE = "out_of_scope"
GENERATION_FAILED = "generation_failed"

MESSAGES = {
    NEEDS_INPUT: "Please type a question.",
    OUT_OF_SCOPE: ("I can only answer questions about flood-related information in New York "
                   "using the documents in my collection, and I could not find an answer to "
                   "this question there. For other topics, try fema.gov, nyc.gov/em or ready.gov."),
    GENERATION_FAILED: "I could not produce a verified answer. Please try again.",
}


def _result(status, message=None, answer_text=None, citations=None):
    return {"status": status,
            "message": message if message is not None else MESSAGES.get(status),
            "answer_text": answer_text,
            "citations": citations or []}


#corpus access

class Corpus:
    """Read-only view of the chunk and document records."""

    def __init__(self, chunks, docs):
        self._chunks = {c["chunk_id"]: c for c in chunks}
        self._docs = docs

    def chunk_text(self, chunk_id):
        return self._chunks[chunk_id]["text"]

    def lookup(self, chunk_id):
        """CORPUS_LOOKUP: title, URL and date come from the store, never from the LLM."""
        d = self._docs[self._chunks[chunk_id]["doc_id"]]
        return {"chunk_id": chunk_id, "title": d["title"], "url": d["url"],
                "collection_date": d["collection_date"]}




ID_FORMAT = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*-c\d+")


def build_prompt(question, results, corpus):
    passages = "\n\n".join(f"PASSAGE {r['chunk_id']}:\n{corpus.chunk_text(r['chunk_id'])}"
                           for r in results)
    return (
        "You answer questions about flood assistance in New York using ONLY the passages below.\n"
        "Rules:\n"
        "- Write in plain language with short sentences. Explain any acronym.\n"
        "- Use only facts stated in the passages. Do not add outside knowledge.\n"
        "- After each claim, cite the passage ID in square brackets, for example [fema-ida-faq-ny-c17].\n"
        "- If the passages do not answer the question, say so. Do not guess.\n\n"
        f"{passages}\n\n"
        f"QUESTION: {question}\n"
    )


def extract_cited_ids(raw):
    """Chunk IDs the LLM cited, in order, without repeats. Brackets that are not IDs are ignored."""
    found = []
    for group in re.findall(r"\[([^\]]+)\]", raw):
        for token in re.split(r"[,;]", group):
            token = token.strip()
            if ID_FORMAT.fullmatch(token) and token not in found:
                found.append(token)
    return found


def call_with_timeout(fn, arg, timeout):
    ex = ThreadPoolExecutor(max_workers=1)
    future = ex.submit(fn, arg)
    try:
        return future.result(timeout=timeout)# raises TimeoutError if too slow
    finally:
        ex.shutdown(wait=False)




def answer_question(question, corpus, retrieve_fn, llm_fn,
                    timeout=LLM_TIMEOUT_S, k=K, threshold=THRESHOLD):
    q = (question or "").strip()
    if not q:
        return _result(NEEDS_INPUT)                       # no retrieval, no LLM
    if len(q) > MAX_QUESTION_CHARS:
        return _result(NEEDS_INPUT, message=f"Your question is too long. "
                       f"Please keep it under {MAX_QUESTION_CHARS} characters.")

    results = retrieve_fn(q, k)
    if not results or results[0]["score"] < threshold:
        return _result(OUT_OF_SCOPE)                      # LLM never called (F3)

    prompt = build_prompt(q, results, corpus)
    try:
        raw = call_with_timeout(llm_fn, prompt, timeout)
    except Exception as e:                                # timeout, network, bad key, quota...
        print(f"[debug] LLM call failed: {type(e).__name__}: {e}", file=sys.stderr)
        return _result(GENERATION_FAILED)
    if not isinstance(raw, str) or not raw.strip():
        return _result(GENERATION_FAILED)

    cited = extract_cited_ids(raw)
    if not cited:
        return _result(GENERATION_FAILED)#uncited answer rejected (C1)
    retrieved_ids = {r["chunk_id"] for r in results}
    if any(i not in retrieved_ids for i in cited):
        return _result(GENERATION_FAILED) #fabricated or out-of-set ID rejected

    citations = [corpus.lookup(i) for i in cited]
    return _result(ANSWERED, message=None, answer_text=raw.strip(), citations=citations)


def format_response(result):
    if result["status"] != ANSWERED:
        return result["message"]
    lines = [result["answer_text"], "", "Sources:"]
    for n, c in enumerate(result["citations"], start=1):
        lines += [f"{n}. {c['title']}", f"   {c['url']}", f"   Collected: {c['collection_date']}"]
    return "\n".join(lines)




def get_api_key():
    """Colab secret first, then the GEMINI_API_KEY environment variable."""
    try:
        from google.colab import userdata
        return userdata.get("GEMINI_API_KEY")
    except ImportError:
        pass
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        raise RuntimeError("No API key: add the Colab secret GEMINI_API_KEY or set the environment variable.")
    return key


def call_gemini(prompt):
    from google import genai
    client = genai.Client(api_key=get_api_key())
    response = client.models.generate_content(model=LLM_MODEL, contents=prompt)
    return response.text


def build_pipeline():
    """Load the corpus and the embedding model; return (corpus, retrieve_fn)."""
    import retrieve as R
    from sentence_transformers import SentenceTransformer
    chunks, docs, emb, meta = R.load_corpus()
    model = SentenceTransformer(meta["model"])
    corpus = Corpus(chunks, docs)
    return corpus, (lambda q, k: R.retrieve(q, model, emb, chunks, k))


def main():
    question = " ".join(sys.argv[1:]).strip() or input("Question: ")
    corpus, retrieve_fn = build_pipeline()
    print(format_response(answer_question(question, corpus, retrieve_fn, call_gemini)))


if __name__ == "__main__":
    main()
