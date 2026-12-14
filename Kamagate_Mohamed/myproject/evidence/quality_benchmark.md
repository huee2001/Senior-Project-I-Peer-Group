## Timing evidence for Q1 (benchmark)


command: '''mkdir evidence
python timing.py | Out-File -Encoding utf8 evidence\timing_output.txt
Get-Content evidence\timing_output.txt '''



Date: 2026-12-14
Machine: [Model: G167, OS: Microsoft windows 11 Pro, CPU:AMD Ryzen 5.  RAM:16GB], Python [3.10], home network


commit: 92234cf


load corpus + embedding model      0.83s

run 1: retrieval       0.06 s

run 1: Gemini call     2.85 s

run 1: full_answer_question      5.60 s 

run 2: retrieval      0.05 s

run 2: Gemini call     2.13 s 

run 2: full_answer_question      1.41 s

run 3: retrieval      0.05 s

run 3: Gemini call      1.33 s

run 3: full_answer_question      1.80 s



