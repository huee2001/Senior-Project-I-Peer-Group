CI evidence 

Run URL: https://github.com/huee2001/Senior-Project-I-Peer-Group/actions/runs/49203699267/job/151366896411
commit: f24002d
LLM: stub (simulated).

* Command: python ingest.py --chunks-only
* Result: 28 chunks from 1 document, no errors
## Step 1: Check corpus chunking no models needed
2026-12-14T03:12:45.8338323Z 28 chunks from 1 document(s)
2026-12-14T03:12:45.8338908Z   fema-ida-faq-ny-c01    260 chars  Questions may arise as residents of the Bronx, Brooklyn (Kings County)
2026-12-14T03:12:45.8339611Z   fema-ida-faq-ny-c02    829 chars  Q. How long does it take for FEMA to process my appeal request?
2026-12-14T03:12:45.8340135Z   fema-ida-faq-ny-c03    217 chars  Q. Do I have to visit a Disaster Recovery Center to check on the statu
2026-12-14T03:12:45.8340633Z   fema-ida-faq-ny-c04    509 chars  Q. What essential appliances will FEMA help to replace or repair?
2026-12-14T03:12:45.8341120Z   fema-ida-faq-ny-c05    311 chars  Q. How do individuals and businesses obtain flood insurance?
2026-12-14T03:12:45.8341622Z   fema-ida-faq-ny-c06    388 chars  Q. I live in Orange County and had damage from Hurricane Ida. Is it to
2026-12-14T03:12:45.8342259Z   fema-ida-faq-ny-c07    623 chars  Ways to apply for FEMA disaster assistance:
2026-12-14T03:12:45.8342720Z   fema-ida-faq-ny-c08   1023 chars  Q: I am receiving temporary rental assistance from FEMA, but it is onl
2026-12-14T03:12:45.8343226Z   fema-ida-faq-ny-c09   1189 chars  Q: What should I do if I missed my appointment with the FEMA inspector
2026-12-14T03:12:45.8343724Z   fema-ida-faq-ny-c10    501 chars  Q: Someone knocked on my door, claiming to be from FEMA. He was asking
2026-12-14T03:12:45.8344294Z   fema-ida-faq-ny-c11    492 chars  Q: My county was just approved for FEMA disaster assistance, but I alr
2026-12-14T03:12:45.8345072Z   fema-ida-faq-ny-c12    832 chars  Q: My rental apartment was flooded by Hurricane Ida. Can FEMA help wit
2026-12-14T03:12:45.8345575Z   fema-ida-faq-ny-c13    590 chars  Q: My FEMA determination letter says I have to purchase and maintain f
2026-12-14T03:12:45.8346843Z   fema-ida-faq-ny-c14    578 chars  Q: I haven’t submitted a claim to my insurance company. Can I get help
2026-12-14T03:12:45.8347380Z   fema-ida-faq-ny-c15    476 chars  Q: My county was not included in the federal disaster declaration. Doe
2026-12-14T03:12:45.8347879Z   fema-ida-faq-ny-c16    580 chars  Q: FEMA referred me to the U.S. Small Business Administration to apply
2026-12-14T03:12:45.8348380Z   fema-ida-faq-ny-c17    550 chars  Q: What documents will I need to apply for FEMA disaster assistance?
2026-12-14T03:12:45.8348923Z   fema-ida-faq-ny-c18    390 chars  Q: What does FEMA consider a household? Do we all have to be blood rel
2026-12-14T03:12:45.8349412Z   fema-ida-faq-ny-c19    353 chars  Q. What if I have a tenant who is renting a room and not part of the f
2026-12-14T03:12:45.8349890Z   fema-ida-faq-ny-c20    204 chars  Q. Will I have to pay taxes on the money I receive from FEMA?
2026-12-14T03:12:45.8350319Z   fema-ida-faq-ny-c21    349 chars  Q. Can I take a vacation with my FEMA money?
2026-12-14T03:12:45.8350777Z   fema-ida-faq-ny-c22    353 chars  Q. What information do I need to save to document my disaster-related 
2026-12-14T03:12:45.8351297Z   fema-ida-faq-ny-c23    625 chars  Q: Do I need to wait for FEMA to inspect my home before I begin repair
2026-12-14T03:12:45.8351784Z   fema-ida-faq-ny-c24    364 chars  Q: I already applied for FEMA assistance. Will FEMA reimburse me for t
2026-12-14T03:12:45.8352415Z   fema-ida-faq-ny-c25    684 chars  Q. FEMA referred me to the U.S. Small Business Administration, but I c
2026-12-14T03:12:45.8352911Z   fema-ida-faq-ny-c26    639 chars  Q. I own and live in a condo. Am I eligible for FEMA assistance?
2026-12-14T03:12:45.8353380Z   fema-ida-faq-ny-c27    462 chars  Q. The apartment I rent is undergoing repairs from Hurricane Ida damag
2026-12-14T03:12:45.8353904Z   fema-ida-faq-ny-c28   1022 chars  With the approaching deadline to apply for FEMA disaster assistance, h
2026-12-14T03:12:45.8354296Z chunks-only: skipped embeddings

## Step 2: Run stub-based checks
* Command: python -m unittest discover -s tests -v  
* Result: Ran 14 tests, all ok (V1: 3, V2: 7, V3: 2, citation parser: 2)


2026-12-14T03:12:45.8393482Z ##[group]Run python -m unittest discover -s tests -v
2026-12-14T03:12:45.8393869Z [36;1mpython -m unittest discover -s tests -v[0m
2026-12-14T03:12:45.8410075Z shell: /usr/bin/bash -e {0}
2026-12-14T03:12:45.8410461Z env:
2026-12-14T03:12:45.8410783Z   pythonLocation: /opt/hostedtoolcache/Python/3.10.22/x64
2026-12-14T03:12:45.8411362Z   PKG_CONFIG_PATH: /opt/hostedtoolcache/Python/3.10.22/x64/lib/pkgconfig
2026-12-14T03:12:45.8411717Z   Python_ROOT_DIR: /opt/hostedtoolcache/Python/3.10.22/x64
2026-12-14T03:12:45.8412076Z   Python2_ROOT_DIR: /opt/hostedtoolcache/Python/3.10.22/x64
2026-12-14T03:12:45.8412411Z   Python3_ROOT_DIR: /opt/hostedtoolcache/Python/3.10.22/x64
2026-12-14T03:12:45.8412744Z   LD_LIBRARY_PATH: /opt/hostedtoolcache/Python/3.10.22/x64/lib
2026-12-14T03:12:45.8413178Z ##[endgroup]
2026-12-14T03:12:45.8952135Z test_dedupes_and_keeps_order (test_answer.ExtractCitedIds) ... ok
2026-12-14T03:12:45.8952897Z test_ignores_non_id_brackets (test_answer.ExtractCitedIds) ... ok
2026-12-14T03:12:45.8954912Z test_multiple_ids_in_one_bracket (test_answer.V1NormalOperation) ... ok
2026-12-14T03:12:45.8957434Z test_prompt_contains_labeled_chunks (test_answer.V1NormalOperation) ... ok
2026-12-14T03:12:45.8959017Z test_valid_cited_answer (test_answer.V1NormalOperation) ... ok
2026-12-14T03:12:45.8960494Z test_empty_input_no_retrieval_no_llm (test_answer.V2CorrectnessRule) ... ok
2026-12-14T03:12:45.8961479Z test_fabricated_id (test_answer.V2CorrectnessRule) ... ok
2026-12-14T03:12:45.8963249Z test_no_citation (test_answer.V2CorrectnessRule) ... ok
2026-12-14T03:12:45.8964965Z test_one_good_one_bad_id_rejected (test_answer.V2CorrectnessRule) ... ok
2026-12-14T03:12:45.8965451Z test_out_of_scope_never_calls_llm (test_answer.V2CorrectnessRule) ... ok
2026-12-14T03:12:45.8967107Z test_real_id_not_in_retrieved_set (test_answer.V2CorrectnessRule) ... ok
2026-12-14T03:12:45.8967526Z test_too_long_input_rejected (test_answer.V2CorrectnessRule) ... ok
2026-12-14T03:12:45.8968528Z test_llm_raises (test_answer.V3AdverseScenario) ... [debug] LLM call failed: RuntimeError: quota exceeded
2026-12-14T03:12:45.8969077Z ok
2026-12-14T03:12:46.0974788Z test_llm_timeout_then_recovery (test_answer.V3AdverseScenario) ... [debug] LLM call failed: TimeoutError: 
2026-12-14T03:12:46.0975929Z ok
2026-12-14T03:12:46.0976333Z 
2026-12-14T03:12:46.0976573Z ----------------------------------------------------------------------
2026-12-14T03:12:46.0977351Z Ran 14 tests in 0.203s
2026-12-14T03:12:46.0977560Z 
2026-12-14T03:12:46.9061844Z OK
