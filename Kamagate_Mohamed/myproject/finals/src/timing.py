# python timing.py
import time

t = time.perf_counter()

def lap(label):
    global t
    now = time.perf_counter()
    print(f"{label:35s} {now - t:6.2f} s")
    t = now

import sentence_transformers
lap("import sentence-transformers")

import answer as A
corpus, retrieve_fn = A.build_pipeline()
lap("load corpus + embedding model")

q = "What documents do I need to apply for FEMA assistance?"
for run in range(3):
    t = time.perf_counter()
    results = retrieve_fn(q, 3)
    lap(f"run {run + 1}: retrieval")
    prompt = A.build_prompt(q, results, corpus)
    raw = A.call_gemini(prompt)
    lap(f"run {run + 1}: Gemini call")
    A.answer_question(q, corpus, retrieve_fn, A.call_gemini)
    lap(f"run {run + 1}: full answer_question")