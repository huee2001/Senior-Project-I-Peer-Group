#1. Read file using build_chunks function. Loads the document text
#2. Split texts into pieces using  chunker_faq. Cuts at each question and returns a list of strings. Specifically for  FAQ related documents
#3. Label each peach using build_chunks, which adds a chunk_id and doc_id to each string 
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).parent
CORPUS = ROOT / "data" / "corpus"
MODEL_NAME = "BAAI/bge-base-en-v1.5"




def chunk_faq(raw):
    """FAQ pages: one chunk per Q&A pair, plus the intro and the 'how to apply' blocks."""
    start = raw.index("Questions may arise")# fordroping title/nav above the content
    end = raw.index("Download as PDF")             # drop tags/footer below the content
    body = raw[start:end]
    parts = re.split(r"\n(?=Q[.:] |Ways to apply|With the approaching deadline)", body)
    return [p.strip() for p in parts if p.strip()]


CHUNKERS = {"faq": chunk_faq}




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
