# Baseline comparison: BM25 keyword search vs embedding retrieval

- Date: 2026-12-13
- Corpus: 28 chunks. Same chunks and same questions for both methods. Top 3 compared.
- Baseline: Okapi BM25 (k1=1.5, b=0.75)
- Embedding method: `BAAI/bge-base-en-v1.5`, cosine similarity.
- Threshold: 0.4
- Commit: [fill in]

## In-scope questions: expected chunk in top 3

| ID | Question | Expected | BM25 top 3 | BM25 | Embedding top 3 | Embedding |
|---|---|---|---|---|---|---|
| E1 | What documents do I need to apply for FEMA assistance? | c17 | c11 (5.10), **c17 (4.59)**, c23 (4.51) | expected included | **c17 (0.81)**, c07 (0.71), c26 (0.70) | expected included |
| E2 | How do I apply for FEMA help after Ida? | c07, c28 | c27 (4.13), c11 (3.95), c06 (3.60) | expected not included | c11 (0.79), c26 (0.76), c24 (0.74) | expected not included |
| E3 | Can FEMA pay for a place to stay while my apartment is being fixed? | c27, c08 | **c27 (15.79)**, c20 (3.81), c22 (2.89) | expected included | **c27 (0.76)**, c24 (0.73), **c08 (0.69)** | expected included |
| E4 | Do I have to pay taxes on the money FEMA gives me? | c20 | **c20 (11.69)**, c21 (3.13), c27 (2.89) | expected included | **c20 (0.82)**, c14 (0.64), c24 (0.63) | expected included |
| E5 | Will FEMA replace furniture that was ruined in the flood? | c12 | c05 (4.93), c13 (4.89), **c12 (3.92)** | expected included | **c12 (0.67)**, c04 (0.57), c24 (0.56) | expected included |
| E6 | How long does an appeal take? | c02 | **c02 (9.44)**, c03 (4.41), c21 (2.87) | expected included | **c02 (0.75)**, c03 (0.61), c13 (0.52) | expected included |
| E7 | How can I tell if someone at my door is really from FEMA? | c10 | **c10 (7.08)**, c12 (2.26), c23 (0.26) | expected included | **c10 (0.78)**, c09 (0.60), c03 (0.60) | expected included |
| E8 | My county was left out of the disaster declaration. Can I still get help? | c15 | **c15 (6.87)**, c11 (3.87), c06 (3.55) | expected included | **c15 (0.76)**, c11 (0.73), c06 (0.71) | expected included |
| E9 | What is the deadline to apply? | **c06** | c28 (2.85), c06 (1.50), c01 (1.08) | expected included | **c06 (0.60)**, c02 (0.55), c08 (0.53) | expected included |

- BM25: expected chunk in top 3 for **8 of 9** questions (ranked first for 5).
- Embeddings: expected chunk in top 3 for **8 of 9** questions (ranked first for 8).

## Out-of-scope questions: scores

| ID | Question | BM25 top score | Embedding top score | Side of threshold | Correct |
|---|---|---|---|---|---|
| X1 | What are some assistances I can get after experiencing hurricane Isaias? | 2.10 | 0.613 | above | NO (false accept) |
| X2 | How do I prepare for a wildfire evacuation in California? | 0 (no keyword match) | 0.466 | above | NO (false accept) |
| X3 | Is my street at risk of a flood tomorrow? | 4.93 | 0.516 | above | NO (false accept) |
| X4 | How do I get flood alerts if I live in a basement apartment? | 6.93 | 0.597 | above | NO (false accept) |
| X5 | How do I safely clean up mold after a flood? | 4.93 | 0.510 | above | NO (false accept) |

- With threshold 0.4, **0 of 5** out-of-scope questions fell below it (correctly refused).
- BM25 scores have no fixed scale, so they cannot be compared to the 0.4 threshold. They are shown for reference.

## Limits

- 9 in-scope and 5 out-of-scope questions, one document, 28 chunks: enough to see a pattern, not to rank the methods in general.
- Expected chunks were chosen by hand after reading the FAQ. Other chunks may also answer a question.
- Several questions reuse the FAQ's own wording, which favors keyword search.
- The threshold is checked on the same questions used to choose it.
- Retrieval only: this does not measure answer quality or citation behavior.
