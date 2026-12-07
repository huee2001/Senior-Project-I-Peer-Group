# Disaster Hub: ingestion and retrieval (first step)

## Version 1 of prototype

Retrieval over a static corpus of public flood-related documents. The LLM, threshold
decision, and citation verification are added in as design develops.

## Prerequisites
- Python 3.10 or newer
- Internet access on the first run (downloads the embedding model, a few hundred MB)

## Setup
```
pip install -r requirements.txt
```

## Run
1. Check the chunking first (no model needed):
   ```
   python ingest.py --chunks-only
   ```
   Expected: a list of chunk IDs 
2. Build the full corpus (embeds every chunk):
   ```
   python ingest.py
   ```

Expected: "embeddings saved: (N, 768)` where N is the number of chunks.
3. Ask a question:
   ```
   python retrieve.py "What documents do I need to apply for FEMA assistance?"
   ```
   Expected: the "What documents will I need to apply" chunk ranks first, shown
   with its title, URL, and collection date.
