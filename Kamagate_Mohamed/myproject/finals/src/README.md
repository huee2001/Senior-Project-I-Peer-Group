# Disaster Hub: ingestion and retrieval (first increment)

Retrieval over a static corpus of public flood documents. The LLM, threshold
decision, and citation verification are added in later increments.

## Prerequisites
- Python 3.10 or newer
- Internet access on the first run (downloads the embedding model, a few hundred MB)

## Setup
```
pip install -r requirements.txt or py -m pip install -r requirements.txt

`GEMINI_API_KEY`.
-PowerShell: $env:GEMINI_API_KEY="your-key"

```
```

## Layout
```
data/raw/                  saved source text, one file per document
data/corpus/documents.json one record per document (doc_id, title, url, collection_date, raw_file, chunker)
data/corpus/chunks.jsonl   generated: one chunk per line (chunk_id, doc_id, text)
data/corpus/embeddings.npy generated: one row per chunk, same order as chunks.jsonl
data/corpus/meta.json      generated: embedding model name and dimension
ingest.py                  offline step: clean, chunk, validate, embed, save
retrieve.py                question in, top-K scored chunks out
```

## Run
1. Check the chunking first (no model needed):
   ```
   python ingest.py --chunks-only
   ```
   Expected: a list of chunk IDs (`fema-ida-faq-ny-c01`, ...). Read the chunks in
   `data/corpus/chunks.jsonl` and confirm each is a whole Q&A pair.
2. Build the full corpus (embeds every chunk):
   ```
   python ingest.py
   ```
   Expected: `embeddings saved: (N, 768)` where N is the number of chunks.
3. Ask a question:
   ```
   python retrieve.py "What documents do I need to apply for FEMA assistance?"
   ```
   Expected: the "What documents will I need to apply" chunk ranks first, shown
   with its title, URL, and collection date.
4. Ask a question with the critical operation (Calls LLM)

   ```
   python answer.py "What documents do I need to apply for FEMA assistance?"
   ```
Expected: a plain-language answer followed by `Sources:` with title, URL and
collection date. Out-of-scope questions return the fixed limitation message and
the LLM is not called. If the model's answer has no citation, or cites a chunk
that was not retrieved, the result is "could not produce a verified answer".

## Answering with the LLM
`answer.py` runs the full operation: retrieve, threshold, Gemini call, citation
verification, provenance lookup.



## Automated checks (no API key, no network, no embedding model)
```
python -m unittest discover -s tests -v
```
The LLM is replaced by a stub, so the checks test the verification logic, not
Gemini. Expected: all tests pass.

## Notes
- Embeddings are normalized, so the dot product used in `retrieve.py` equals cosine similarity.
- Questions get the BGE instruction prefix; chunks do not.
- `THRESHOLD` in `retrieve.py` is a placeholder until the feasibility experiment sets it.
- Changing the embedding model means re-running `ingest.py` so chunks and questions use the same model.
- Re-running `ingest.py` rebuilds the corpus from scratch. That is a clean reset, not a recovery procedure.

## Adding a document
Save its text under `data/raw/`, add an entry to `documents.json` (use a new
`doc_id`), and add a chunker in `ingest.py` if its layout is not a Q&A FAQ.
