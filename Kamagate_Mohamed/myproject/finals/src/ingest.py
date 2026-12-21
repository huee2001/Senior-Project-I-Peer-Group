"""Offline corpus ingestion (run before asking questions).

Reads every document listed in data/corpus/documents.json, then:
  1. cleans the raw text and splits it into chunks
  2. assigns each chunk a unique chunk_id
  3. validates the records
  4. embeds each chunk (BAAI/bge-base-en-v1.5, normalized so dot product = cosine)
  5. writes chunks.jsonl, embeddings.npy and meta.json to data/corpus/

Usage:
    python ingest.py                 # full run (needs sentence-transformers)
    python ingest.py --chunks-only   # chunk + validate only, no model needed
"""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).parent
CORPUS = ROOT / "data" / "corpus"
MODEL_NAME = "BAAI/bge-base-en-v1.5"


#chunkers: one per document layout

def chunk_faq(raw):
    """FAQ pages: one chunk per Q&A pair, plus the intro and the 'how to apply' blocks."""
    start = raw.index("Questions may arise")      # drop title/nav above the content
    end = raw.index("Download as PDF")             # drop tags/footer below the content
    body = raw[start:end]
    parts = re.split(r"\n(?=Q[.:] |Ways to apply|With the approaching deadline)", body)
    return [p.strip() for p in parts if p.strip()]


def chunk_paragraphs(raw, max_chars=1200):
    """General layout: join hard-wrapped lines, split long paragraphs at sentence
    boundaries, then pack pieces into chunks of at most max_chars."""
    paras = []
    for block in re.split(r"\n\s*\n", raw):
        text = re.sub(r"\s*\n\s*", " ", block).strip()
        if text:
            paras.append(text)

    pieces = []
    for p in paras:
        if len(p) <= max_chars:
            pieces.append(p)
            continue
        current = ""
        for s in re.split(r"(?<=[.!?])\s+", p):
            if current and len(current) + len(s) + 1 > max_chars:
                pieces.append(current)
                current = s
            else:
                current = f"{current} {s}".strip()
        if current:
            pieces.append(current)

    chunks, current = [], ""
    for p in pieces:
        if current and len(current) + len(p) + 2 > max_chars:
            chunks.append(current)
            current = p
        else:
            current = f"{current}\n\n{p}" if current else p
    if current:
        chunks.append(current)

    # validate() rejects chunks under 40 characters
    if len(chunks) > 1 and len(chunks[-1]) < 40:
        chunks[-2] += "\n\n" + chunks.pop()
    return chunks

CHUNKERS = {"faq": chunk_faq, "paragraphs": chunk_paragraphs}




def build_chunks(docs):
    chunks = []
    for doc in docs:
        raw = (ROOT / doc["raw_file"]).read_text(encoding="utf-8")
        parts = CHUNKERS[doc["chunker"]](raw)
        for i, text in enumerate(parts, start=1):
            chunks.append({
                "chunk_id": f"{doc['doc_id']}-c{i:02d}",
                "doc_id": doc["doc_id"],
                "text": text,
            })
    return chunks


def validate(docs, chunks):
    """Fail loudly instead of quietly accepting bad data (Section 6 invalid combinations)."""
    doc_ids = {d["doc_id"] for d in docs}
    ids = [c["chunk_id"] for c in chunks]
    assert len(ids) == len(set(ids)), "duplicate chunk_id"
    for d in docs:
        for field in ("doc_id", "title", "url", "collection_date"):
            assert d.get(field), f"document {d.get('doc_id')} missing {field}"
    for c in chunks:
        assert c["doc_id"] in doc_ids, f"{c['chunk_id']} has unknown doc_id"
        assert len(c["text"]) > 40, f"{c['chunk_id']} is empty or tiny"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--chunks-only", action="store_true",
                    help="write chunks.jsonl but skip embedding")
    args = ap.parse_args()

    docs = json.loads((CORPUS / "documents.json").read_text(encoding="utf-8"))
    chunks = build_chunks(docs)
    validate(docs, chunks)

    with open(CORPUS / "chunks.jsonl", "w", encoding="utf-8") as f:
        for c in chunks:
            f.write(json.dumps(c, ensure_ascii=False) + "\n")

    print(f"{len(chunks)} chunks from {len(docs)} document(s)")
    for c in chunks:
        first_line = c["text"].splitlines()[0][:70]
        print(f"  {c['chunk_id']}  {len(c['text']):5d} chars  {first_line}")

    if args.chunks_only:
        print("chunks-only: skipped embeddings")
        return

    import numpy as np
    from sentence_transformers import SentenceTransformer

    model = SentenceTransformer(MODEL_NAME)
    
    emb = model.encode([c["text"] for c in chunks], normalize_embeddings=True,
                       show_progress_bar=True)
    assert emb.shape[0] == len(chunks)
    np.save(CORPUS / "embeddings.npy", emb)
    (CORPUS / "meta.json").write_text(
        json.dumps({"model": MODEL_NAME, "dim": int(emb.shape[1]),
                    "num_chunks": len(chunks)}, indent=2), encoding="utf-8")
    print(f"embeddings saved: {emb.shape}")


if __name__ == "__main__":
    sys.exit(main())
