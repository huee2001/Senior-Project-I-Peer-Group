# Retrieval only (no LLM yet): embed a question, score every chunk, show the top K.

#Usage:
#    python retrieve.py "What documents do I need to apply for FEMA assistance?"
#    python retrieve.py            # prompts for a question

import json
import sys
from pathlib import Path

import numpy as np
from sentence_transformers import SentenceTransformer

ROOT = Path(__file__).parent
CORPUS = ROOT / "data" / "corpus"

QUERY_PREFIX = "Represent this sentence for searching relevant passages: "
K = 3
THRESHOLD = 0.4  # PLACEHOLDER: choose from the Section 9 feasibility experiment


def load_corpus():
    chunks = [json.loads(line) for line in
              (CORPUS / "chunks.jsonl").read_text(encoding="utf-8").splitlines() if line]
    docs = {d["doc_id"]: d for d in
            json.loads((CORPUS / "documents.json").read_text(encoding="utf-8"))}
    emb = np.load(CORPUS / "embeddings.npy")
    meta = json.loads((CORPUS / "meta.json").read_text(encoding="utf-8"))
    assert emb.shape[0] == len(chunks), "embeddings and chunks are out of sync; re-run ingest.py"
    return chunks, docs, emb, meta


def retrieve(question, model, emb, chunks, k=K):
    q = model.encode(QUERY_PREFIX + question, normalize_embeddings=True)
    scores = emb @ q  # vectors are length 1, so dot product = cosine similarity
    top = np.argsort(-scores)[:k]
    return [{"chunk_id": chunks[i]["chunk_id"], "score": float(scores[i])} for i in top]


def main():
    question = " ".join(sys.argv[1:]).strip() or input("Question: ").strip()
    if not question:
        print("Please enter a question.")
        return

    chunks, docs, emb, meta = load_corpus()
    model = SentenceTransformer(meta["model"])  # same model that embedded the chunks
    by_id = {c["chunk_id"]: c for c in chunks}

    results = retrieve(question, model, emb, chunks)
    print(f"\nTop score: {results[0]['score']:.3f}  (threshold {THRESHOLD})")
    if results[0]["score"] < THRESHOLD:
        print("OUT OF SCOPE: below threshold, the LLM would not be called.\n")
    for r in results:
        c = by_id[r["chunk_id"]]
        d = docs[c["doc_id"]]
        print(f"\n[{r['score']:.3f}] {r['chunk_id']}")
        print(f"  {d['title']}\n  {d['url']}\n  Collected: {d['collection_date']}")
        print("  " + c["text"][:300].replace("\n", " ") + ("..." if len(c["text"]) > 300 else ""))


if __name__ == "__main__":
    main()
