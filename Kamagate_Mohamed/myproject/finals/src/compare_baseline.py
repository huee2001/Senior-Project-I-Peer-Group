"""Baseline comparison: BM25 keyword search vs embedding retrieval.

Both methods search the same chunks with the same questions (data/eval_questions.json).
No LLM is involved, so this costs nothing and gives the same result every run.

Usage:
    python compare_baseline.py --out evidence/baseline_comparison.md
    python compare_baseline.py --bm25-only       # no embedding model needed
"""
import argparse
import datetime
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).parent
CORPUS = ROOT / "data" / "corpus"
QUESTIONS = ROOT / "data" / "eval_questions.json"
K = 3

STOP = set("""a an the of to in on for and or is are was were be been do does did i my me we you
your it its that this with at by from as if can will how what when where which who why about
after before into than then so not no have has had get got there their them they he she his her
our us up out over also""".split())


def tokenize(text):
    return [w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOP]


class BM25:
    """Okapi BM25: scores a passage higher when it contains rare query words, often."""

    def __init__(self, docs, k1=1.5, b=0.75):
        self.k1, self.b = k1, b
        self.tf = [Counter(d) for d in docs]
        self.len = [len(d) for d in docs]
        self.avg = sum(self.len) / len(docs)
        n = len(docs)
        df = Counter(t for d in docs for t in set(d))
        self.idf = {t: math.log(1 + (n - c + 0.5) / (c + 0.5)) for t, c in df.items()}

    def scores(self, query_tokens):
        out = []
        for tf, length in zip(self.tf, self.len):
            s = 0.0
            for t in set(query_tokens):
                f = tf.get(t, 0)
                if f:
                    s += self.idf[t] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * length / self.avg))
            out.append(s)
        return out


def short(chunk_id):
    return chunk_id.rsplit("-", 1)[-1]         

def fmt(results):
    return ", ".join(f"{short(i)} ({s:.2f})" for i, s in results) or "none"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", help="write the Markdown report to this file")
    ap.add_argument("--bm25-only", action="store_true")
    args = ap.parse_args()

    chunks = [json.loads(l) for l in
              (CORPUS / "chunks.jsonl").read_text(encoding="utf-8").splitlines() if l]
    ids = [c["chunk_id"] for c in chunks]
    bm25 = BM25([tokenize(c["text"]) for c in chunks])
    questions = json.loads(QUESTIONS.read_text(encoding="utf-8"))

    retrieve_fn, threshold = None, None
    if not args.bm25_only:
        import answer as A
        _, retrieve_fn = A.build_pipeline()
        threshold = A.THRESHOLD

    def bm25_top(q):
        sc = bm25.scores(tokenize(q))
        ranked = sorted(range(len(sc)), key=lambda i: -sc[i])[:K]
        return [(ids[i], sc[i]) for i in ranked if sc[i] > 0] # zero score = no keyword match

    def emb_top(q):
        return [(r["chunk_id"], r["score"]) for r in retrieve_fn(q, K)]

    lines = [f"# Baseline comparison: BM25 keyword search vs embedding retrieval", "",
             f"- Date: {datetime.date.today()}",
             f"- Corpus: {len(chunks)} chunks. Same chunks and same questions for both methods. Top {K} compared.",
             "- Baseline: Okapi BM25 (k1=1.5, b=0.75), lowercase words with a small stop-word list.",
             "- Embedding method: `BAAI/bge-base-en-v1.5`, cosine similarity." if retrieve_fn
             else "- Embedding method: not run (`--bm25-only`).",
             f"- Threshold: {threshold}" if threshold is not None else "",
             "- Commit: [fill in]", ""]

    # in-scope questions: checks if expected chunk in top 3
    lines += ["## In-scope questions: expected chunk in top 3", "",
              "| ID | Question | Expected | BM25 top 3 | BM25 | Embedding top 3 | Embedding |",
              "|---|---|---|---|---|---|---|"]
    n_in = b_hit = e_hit = b_top1 = e_top1 = 0
    for q in (x for x in questions if x["scope"] == "in"):
        n_in += 1
        exp = set(q["expected"])
        b = bm25_top(q["question"])
        bh = any(i in exp for i, _ in b)
        b_hit += bh
        b_top1 += bool(b) and b[0][0] in exp
        if retrieve_fn:
            e = emb_top(q["question"])
            eh = any(i in exp for i, _ in e)
            e_hit += eh
            e_top1 += e[0][0] in exp
        exp_s = ", ".join(short(i) for i in q["expected"])
        lines.append(f"| {q['id']} | {q['question']} | {exp_s} | {fmt(b)} | {'hit' if bh else 'miss'} | "
                     + (f"{fmt(e)} | {'hit' if eh else 'miss'} |" if retrieve_fn else "not run | not run |"))
    lines += ["", f"- BM25: expected chunk in top 3 for **{b_hit} of {n_in}** questions (ranked first for {b_top1}).",
              (f"- Embeddings: expected chunk in top 3 for **{e_hit} of {n_in}** questions (ranked first for {e_top1})."
               if retrieve_fn else "- Embeddings: not run."), ""]

    #  out-of-scope questions: does the score threshold separate them? ----
    lines += ["## Out-of-scope questions: scores", "",
              "| ID | Question | BM25 top score | Embedding top score | Side of threshold | Correct |",
              "|---|---|---|---|---|---|"]
    n_out = correct = 0
    for q in (x for x in questions if x["scope"] == "out"):
        n_out += 1
        b = bm25_top(q["question"])
        bs = f"{b[0][1]:.2f}" if b else "0 (no keyword match)"
        if retrieve_fn:
            top = emb_top(q["question"])[0][1]
            side = "above" if top >= threshold else "below"
            ok = side == "below"
            correct += ok
            lines.append(f"| {q['id']} | {q['question']} | {bs} | {top:.3f} | {side} | {'yes' if ok else 'NO (false accept)'} |")
        else:
            lines.append(f"| {q['id']} | {q['question']} | {bs} | not run | not run | not run |")
    if retrieve_fn:
        lines += ["", f"- With threshold {threshold}, **{correct} of {n_out}** out-of-scope questions fell below it (correctly refused)."]
    lines += ["- BM25 scores have no fixed scale, so they cannot be compared to the 0.4 threshold. They are shown for reference.", "",
              "## Limits", "",
              f"- {n_in} in-scope and {n_out} out-of-scope questions, one document, {len(chunks)} chunks: enough to see a pattern, not to rank the methods in general.",
              "- Expected chunks were chosen by hand after reading the FAQ. Other chunks may also answer a question.",
              "- Several questions reuse the FAQ's own wording, which favors keyword search.",
              "- The threshold is checked on the same questions used to choose it.",
              "- Retrieval only: this does not measure answer quality or citation behavior."]
    report = "\n".join(l for l in lines if l is not None) + "\n"

    if args.out:
        path = Path(args.out)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(report, encoding="utf-8")
        print(f"wrote {path}")
    else:
        print(report)


if __name__ == "__main__":
    sys.exit(main())