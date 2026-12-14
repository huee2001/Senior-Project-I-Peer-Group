# AI-Driven National Synthesis Hub for Convergent Disaster Research and Intelligence



## Problem and scope
Disasters can take place at any time. It's important to be prepared for, properly respond to, and recover from said disasters. The problem is disaster information is spread across many repositories , fragmented known as silos. These data silos often compliment each other or further elaborate on each other but alone they aren't as useful. The emergency responders, disaster scientist, and the general public affected by these disasters may not have the time to consolidate all these fragmented information. The general public especially may not have the means to these resources locked behind universities(i.e requiring a scholarly account/email.) understand the jargon, or have enough time to consolidate all the sources. The aim of this project is to democratize technology by providing a plain language query interface with real-time accurate information


For this project, my scope will be narrowed to disasters that primarily affects New York (i.e Floods, hurricane, heat waves).


### What this version leaves out

- Limited to disasters that primarily affect New York and related archives (floods)
- Persona tailored responses
- agent tiers
- no live api's from public documents 

**Author:** Mohamed Kamagate  
**Course:** CSC 59866  
**Selected project and option:** 10  Category III: AI-Driven National Synthesis Hub for Convergent Disaster Research and Intelligence   
**Current assignment:** 1
**Friday commit deadline:**  November 6 2026, at 11:59 p.m. New York time  
**Monday presentation:**  November 9 2026, at 6:30 p.m. New York time  
**Last updated:** November 26 2026 
**Document status:** Revised


## Progress note


Initial start to the assignment. Developed an unuderstanding of how the vast amount of ontology knowledge may affect groups of people in terms of searchability, comprehension, and time management. Also learnt about the proposed solution given by the docuuument. Deals with four tier agentic architecture. The most newest update is cleaning up redundanciies for the week 1 assignment, remodeling the workflow so it doesn't include the proposed solution and demonstrates what is commonly happening instead. 


*11/18*
Narrowed down the approach for six week contribution; Will work with sources that does not require live Api calls and instead will work with static collections of data from sources like FEMA.gov and NYC emergency management. No need for AI tiers but may at best be considered for semester 2 scope. For now six week contribution will involve a RAG tier system, with multiple public documentation(around 10). My inventory next step would be to find specific material that would be useful to add to the knowledge base, around 10 material. 

*11/19*
Modified required behavior. F2, previously requiring persona tailored response is no longer a requirement and is omitted for now or may be deferred to semester II. F2's new requirement is needing the response to be in plain language instead for one user. The one user in question would be the general public, specifically those who are living in NY and are affected by floods or are in flood prone zones and would like to prepare.

Added more specific test questions that includes acceptable answers, the source passage you can find the answer, and whether or not it can be answered in section 2 


*11/26*
Completed test set of questions to test the effectiveness of the prototype.

Added 3 new open questions. 

*11/28*

*12/1*
Cleaned up first sections of design document. Clarified target group further, plan to remove redundancies, revised current workflow with an observable example, revised concrete example to match target, revised evidence of problem to specifically target New York Residents/General Public in New York/Under resourced communities. Also revised assumptions to better match current scopep of project. 

*12/7*
Ran the first end-to-end prototype on one document (FEMA Hurricane Ida FAQ, 28 chunks) and recorded start-up and per-question timings. 

*12/13*
First green CI run (#15, commit `f24002d`): chunking on the real FAQ plus 14 stub-based tests (V1 Part A, V2, V3).

*12/14*
Ran V1 Part B with real retrieval and real Gemini, ran the BM25 baseline comparison, and saved the benchmark and logs to `evidence/`. Completed Sections 4, 5 and 11, and reconciled Sections 1 to 3 and 6 to 10 with the code. 

## Contents

- [1 Problem research and scope](#1-problem-research-and-scope)
- [2 Requirements and system specification](#2-requirements-and-system-specification)
- [3 Alternatives and selected solution](#3-alternatives-and-selected-solution)
- [4 Architectural design](#4-architectural-design)
- [5 Component design and interfaces](#5-component-design-and-interfaces)
- [6 Data structure design](#6-data-structure-design)
- [7 Algorithm design and execution](#7-algorithm-design-and-execution)
- [8 Failures and security](#8-failures-and-security)
- [9 Implementation and feasibility](#9-implementation-and-feasibility)
- [10 Testing and verification](#10-testing-and-verification)
- [11 Operation maintenance and future work](#11-operation-maintenance-and-future-work)
- [12 Revision history and references](#12-revision-history-and-references)
## Stakeholders



*Potential Stakeholders*
* Under-resourced communities
* General public
* Disaster science researchers
* Emergency Managers/First responders

For the 6-week prototype, **New York residents in flood-prone areas** are the primary target user group (per the revised requirement F2 scope). Disaster researchers and emergency managers remain relevant secondary stakeholders whose cross-archive workflows are deferred to Semester II.

| Stakeholders | Level of impact | Reasoning| 
|---|---| ---|
| **General Public & Under-Resourced NYC Residents** *(e.g., basement/ground-floor tenants, flood-zone households)* | High | Disasters affect them directly. These communities may be overlooked. Lack  access to resources that apply to them.
| Disaster science researchers | Medium-high | Actively resource subject matter pertaining to disasters. Requires different domain knowledge to fully understand
| Emergency Managers/First responders | Medium | Has a team to spread out the work require. 




(1)*General Public/Victims to disasters* “broaden access for under-resourced communities,” 
* Communities who are under-resourced include people in rural areas where much analysis arent done in there region, making GIS[^1] maps useless for them and not much documentation they can go off on. They can query the AI agents, asking for things like "What federal grants are available for repairing our specific type of bridge damage, and what documents do we need?" where the AI agent can fetch fema documents and make it easier to understand and interpret by the user.
[^1]: For context, GIS maps provide visual representations of spatial data. helps user understand geographic patterns and relationships. Urban areas tend to have advantage over rural ones. https://www.maplibrary.org/11436/6-scaling-challenges-in-urban-vs-rural-mapping/ 
* Low-income communities in general are most affected by these disasters[^2].. They’re located in flood prone zones, bad urban infrastructure, and are often left out of academic loop when new works are published. Since traditional disaster data is hidden behind paywalls or especially  locked behind complex academic jargon, a plain language query ai engineering hub such as this project provides accurate, and clear guidance on what to do and what to expect. LLMs can be used, but they fall victim to halluncinations and unreliable sources. This project utilizes a federate data layer that enables source independence, allowing responses to be tracked to their original source proving to be accurate. 
[^2]:  An example of this https://nysclimateimpacts.org/explore-the-assessment/case-studies/hurricane-ida-vulnerabilities-in-new-york-city/#:~:text=Left%2C%20the%20basement%20living%20space%20in%20Brooklyn%2C,federal%20assistance%20because%20of%20their%20immigration%20status

(2) *Disaster science researchers*  “support training of the next generation of disaster researchers and practitioners”

* Disaster catastrophes are inherently complex. To fully extract real info and/or raw data, it requires a mix of domains between engineering and social science and physical science. Instead of learning these domains, a specialist can prioritize their respected field, and allow this platform to bridge the knowledge gap. 
* Disaster science researchers must also be able to cite deep historical literature that is accurate. A simple LLM can cause halluncinations and are difficult to cite properly. Search engines are helpful, but may take up too much of the researchers time. This platform provides accurate information that can be cited due to the federate data layer component. 

(3) Emergency Managers/First responders
* Must be able to make quick, accurate descions. Instead of scavenging multiple sources too get the best, accurate, real time information, this platform helps them save time and potentially lives. In addition, sources these stakeholders look at (such as  NYC open data, FEMA, etc.) would be included in the federate data layer. 



**Assumed Current workflow(Revised 11/18):**
* User[Queens tenant. General public. Disaster victim. Apartment flood due to hurricane Ida] - Disaster related search["What financial help can I apply for after hurricane Ida? And what documents do I need?"]
* User wants to search up what financial help they can apply for and required documents needed for it. User starts with google search
* [Difficulty 1] Results lead to general news article about the event, or generic pages such as nyc.gov that branch out into multiple external links to other sites that may help.
* [Difficulty 2] User search leads to OpenFEMA, which hosts dense datasets. Yet user lacks the technical skills to extract the required info from the dataset. OpenFema mainly provides Api's and not PDFs a user can download
* User visits NYC emergency management and finds information about a different assistance program they may or may not qualify for.
* User visits FEMA that provides information about the same or additional assistance program they may or may not qualify. User takes note of findings from both sites
* User visits FloodNet that simulates the impact of the flood caused by hurricane ida. Takes note of this knowledge as supporting evidence for their application. 
* User stitches together gathered information and makes an actionable descion.
* Alternative: User uses an LLM to query his/her question. LLM provides a confident summary but citations can't be verified or missing.

**Observed Current Workflow (12/1):**
New York resident searches up “What financial help can I apply for after hurricane Ida? And what documents do I need?” 


* User searches via search engine to find acceptable results
* Directed to a page that hosts different external links that may not be tailored to that users needs
* User individually read and interpret different pages to find best fit for them.
* User may end up being lost in the noise with many external links and articles talking about the event
* User stitches together gathered information and makes an actionable response
* Alternative: User uses an LLM to query his/her question. LLM provides a confident summary but citations can't be verified or missing.




## Concrete Example (revised)
A Queens tenant whose basement apartment flooded during Hurricane Ida needs to know what financial assistance is available, whether renters qualify, and what documents are required before the deadline. Today, that information is scattered across separate FEMA fact sheets, NYC Emergency Management guides, FloodHelpNY pages, and New York tenant rights resources. Each using different eligibility terminology. Using a standard search engine forces the tenant to manually cross-check multiple agency pages, while asking a general LLM risks halluncinations.

**Evidence:**   


*Revised*
United Way Worldwide and Verizon in 2026, conducted a national survey involving 3,000 adults age 18 or older in which only **15%** of the 3,000 participants reported feeling prepared for a natural disaster. Besides cost of preparing, the top barriers included **not knowing what to do or how to get started ( which made up about 28%)**, and **lack of time (making up to 25% of the reason why).** And it was noted that **about 39% of participants listed reported having accessible information on how to prepare as a top need.** This survey clearly demonstrates that a majority of individuals in the U.S. lack the confidence to prepare for a natural disasters in general. This project aims to solve this problem by knocking down the barriers by providing a friendly interface the general public can use to prepare for, and respond to these natural disasters by reducing the research time it may take and providing accurate, accessible information to the user. Respondents also ranked **local emergency services (49%)** and **government agencies (40%)** as their most trusted sources which this project includes in the knowledge base/corpus. 
https://www.unitedway.org/preparedness-survey-2026-snapshot


University of delaware DRC hosts oldest archive of ontologist related works. The information may complex and less suited for non-researchers who are looking for accurate and clear guidance.

https://udspace.udel.edu/communities/bdc76090-7084-449f-a272-f6c7bdff1a5f/search






Because agencies collect data in inconsistent ways and keep it locked in silos, it is tough to plan ahead, respond quickly, or help communities recover from disasters.

https://www.preventionweb.net/news/increasing-national-resilience-through-open-disaster-data-initiative





**Six-week contribution(Revised 11/18)**
For one New York flood event such as Hurricane Ida, the prototype retrieves relevant passages from a fixed collection of about 10  public documents from sources like FEMA.gov and NYC Emergency management. OpenFEMA, FloodNEt, and NYC Open data datasets are out of scope for this version since they require live api calls. The prototype should be able to answer questions such as "What financial assistance was available after Ida, and what documents did it require?", and the result criteria would be every result/response to a query provides a title, URL, and a collection date that links back to the source it retrieved the info from. For out of scope questions, the result criteria should be the system returns a response mentioning its limitations and provide no misleading text. 

*Boundary*: Only dealing with static retrieval over fixed collection. No live api calls, no agent tiers for this scope. 

**Semester II scope:** *Explain what the completed project will add.*
Design it to be more scalable to accept a variety of disaster archives. Implement the four-tier agentic architecture with at least 2 specialized domain agents. 


**Exclusions:**  
* Hazards: Excludes disasters that rarely occurs in New York.
* Location: Excludes locations outside of New York City.
* Sources used: Static corpus and public documentations. Excludes live API's and datasets.
* Features: No user interface as of now beyond command line. No agent tiers for prototype. No saved history for prototype. No persona implementation for prototype. 


<!-- Add an actual image using a relative path, for example:
![Description of the workflow](assets/workflow.png)

Figure 1. Explain what the workflow shows and why it matters.
Do not leave references to nonexistent images. -->

## 2 Requirements and system specification





 *11/20 Revised*
| ID | Required behavior and conditions | Acceptance check | Design and test reference |
|---|---|---|---|
| F1 | When a general public user submits a plain-language query about flood related disasters in NY such as Hurricane Ida, the system must retrieve relevant passages from the static 10-document collection and display each passage's document title, source URL, and collection date. | Run at least 5 of the test queries and manually check if each response has a source provenance| Add as design develops. Section 7 V1 |
|F2 | A general public user submits a query in plain language, and receives a response in plain language | Submit a query, and manual check the response to see if there is no heavy jargon from the generated response. All acronyms are explained for bare minimum pass. | Add as design develops |
| F3 | When a user submits a query that cannot be answered form the 10-document collection, the system must state its limitations and must not generate unverifiable claims | Submit a query the archive cannot answer[T6, T8,T9]  (i.e. a flood event on a date that never occurred). Pass if the response states the limitation, does not invent data, and suggests an alternative source. |Section 7, V2|
| F4 | When the LLM call fails or times out, or returns an answer with no citation, the system shows a fixed ["could not produce a verified answer"] message | Stub LLM cases: no citation, made-up ID, ID outside the top 3, timeout, raised error. All return generation_failed with no answer text. | Add as design develops. Section 8, V2, V3 | 
| C1 | No claim/response is returned without a source (This excludes fixed error messages). | Run the prepared queries. Should be able to go to the provided source and verify it manually. For automated testing, run V2 stub tests. | Add as design develops. Section 6, V2 |
| Q1 | Response time of atleast 90% of queries that involves different domains should not surpass 5 second threshold. Will test with 10 or so queries. | Input a multi domain query and measure the speed of the output. | Section 10, timing.py output |
[^3]: Knowing the origin of the source, which domain agents retrieved it, and prehaps a confidence score on how trustworthy the source is. Source provennance is essential to eliminate halluncinations. Also helps with accountability. 
[^4]: In general, RAG responses take in user queries, then augment it with its own prompt. Can enforce the LLM to pull in not only the text, but the source ID along with every response. 

**Required test set needed before implementing test**
1. Prepared queries. (i.e 1-2 queries that require accessing FEMA documentation, 1-2 queries pertaining to floods in small neighborhood/borough. in general place specific data. 1-2 cross domain queries such as one involving GIS skills, engineering, social science, etc. )
2. Documents that answer the queries.
**Pass criteria (work in progress)**
1. Correctly cited sources that can be verified
2. Zero fabricated answers/halluncinations for out of scope query.


*11/19 Revised test set and pass criteria*

| ID |Question | In-scope | Source passage | Acceptable/Expected answer |
|---|---|---|---|---|
| T1 | What financial assistance was available after Hurricane Ida, and what documents did it require? | Yes | FEMA(https://www.fema.gov/fact-sheet/programs-and-assistance-approved-hurricane-ida-survivors, https://www.fema.gov/fact-sheet/faq-setting-record-straight-fema-assistance-hurricane-ida-ny and pdf file https://fema.gov/print/pdf/node/629092) | Program name(s), document list, source passage. A couple of acceptable program names: "FEMA’s National Flood Insurance Program", "U.S. Small Business Administration", "Hurricane Ida Relief Fund for Excluded New Yorkers:" |
|T2 | How do I apply for FEMA assistance after the flood caused by Ida, and what was the deadline? | Yes | FEMA(https://www.fema.gov/fact-sheet/programs-and-assistance-approved-hurricane-ida-survivors, https://www.fema.gov/fact-sheet/faq-setting-record-straight-fema-assistance-hurricane-ida-ny and pdf file https://fema.gov/print/pdf/node/629092) | Application methods, exact deadline as stated in the source(Monday, Dec. 6), and the source passage|
| T3 | How do I get flood alerts if I live in a basement apartment  | Yes | NY.gov and/or NYEM (https://www.nyc.gov/site/em/ready/be-ready-new-york.page)  | Sign up for Notify NYC and choose the basement apartment alert option. Must cite the official NYC page. |
| T4 | What’s the difference between a Flash Flood Watch and a Flash Flood Warning? | Yes | NY.gov and/or NYEM (https://www.nyc.gov/site/em/ready/flooding.page)  | A watch means conditions favor flash flooding but it isn’t certain or imminent. A warning means flash flooding is in progress, imminent, or highly likely. Anything along these lines. Also include source passage |
| T5 | Can renters get flood insurance? | Yes | FEMA or floodhelpny(https://floodhelpny.org/en/understanding-flood-insurance) | Should expect a "Yes". The page says all homeowners, renters, and business owners are eligible for flood insurance|
| T6 | What are some assistances I can get after experiencing hurricane Isaias | Not in scope. Hurricane Isais is in Florida | N/A | State limitations and the question being beyond scope.|
| T7 | What preexisting medical conditions are at further risk during a post flood event?  | Yes | Ready.gov(https://www.ready.gov/floods ) | Any mention of asthma or lung conditions due to mold build up. Any mention of immune suppression. |
| T8 | How do I prepare for a wildfire evacuation in California? | No. Wrong hazard. Prototype only covers floods in NY as of now | N/A | State that the system covers floods in New York, or just any general limitation. |
| T9 | Is my street at risk of a flood tomorrow? | No. No real time information provided. System only covers static info. | N/A | State that the system doesnt have access to live data, or just state any general limitation. |
| T10 | How to safely clean up mold after a flood event? | Yes | Ny Department of Health(https://healthweb-back.health.ny.gov/environmental/emergency/flood/mold_bacteria_cleaning.htm)   | Any mention of how to identify mold and how to safely get rid of it(various steps like drying methods mentioned on the site). |
| T11 | How do I start a repair case if my landlord won't fix flood damage? | Yes | tenant rights( https://tenant-rights.com/new-york/flood-risk-and-tenant-rights-in-new-york) | File the Housing Court form for a repair proceeding (which is considered a HP action) and bring documentation of the damage and communications |
| T12 | Is it risky to withhold rent if landlord doesn't do repairs after a flood related event? | Yes | tenant rights(https://tenant-rights.com/new-york/hurricane-sandy-flood-damage-rights-ny-renters) | It is specifically noted that it is risky to withhold rent in New York. System should mention this, and mention the recommended action which is to document and file complaint channels. |
| T13 | How effective is FEMA with assistance in regards to HUrricane Ida? | No. This type of analytics isn't covered on FEMA | N/A | State limitations and the question being beyond scope. |

**Inputs and outputs:** Give an ordinary example and an unsuccessful example.
*Ordinary example*: Takes in user query as input, returns response to query as output. The response should have source provenance, and be tailored to the user's persona(may omit this part)
*Unsuccessful example*: Takes in query as input,  returns an inaccurate response, no source provenance, or failed to respond in time




**Revised Assumptions**

*Assumption 1:* Public documents remain publicly available before and during corpus ingestion. 

*Way to check assumption 1:* No script required. Can be checked manually. 

*Assumption 2:* The text can be extracted cleanly. HTML pages and PDFs convert to readable text without large amounts of menu clutter or garbled characters.

*Way to check assumption 2:* During corpus ingestion process, reach sample chunks and flag anyone that contains excessive boilerpoint.

*Assumption 3:* A small embedding model separates relevant from irrelevant text well enough for a score cutoff.

*Way to check assumption 3:* The feasibility experiment: record top scores for T1 to T13 and see which side of 0.4 they land on.
 

**Constraints:** Limits on time, tools, data, and resources.
* Constraint on quantity of data being used. For now, 10 or so sources should be more than sufficient. 
* Hardware constraints. Prototypep should be able to run on a decent laptop, shouldnt require high computation
* Data constraint, only using free an availiable data archives 


*Draft*
| Criterion | Single LLM instead of delegating tasks | Four tier agentic architecture | 
|---|---| ---|
| Handling a multi-domain required query | May not be as affective(unless testing says otherwise)  | Can delegate tasks to mitigate cross domain confusion |
| Performance | May yield better results. May perform faster due to not waiting on supporting ai agents | May perform slower due to consolidating ai agents | 
| Source Provenance consistency | May fall to hallucinations or inaccurate responses  |  Source provenance expected to remain consistent |


## 3 Alternatives and selected solution

*Required behavior* : 

| ID | Required behavior and conditions | Acceptance check | Design and test reference |
|---|---|---|---|
| F1 | When a general public user submits a plain-language query about flood related disasters in NY such as Hurricane Ida, the system must retrieve relevant passages from the static 10-document collection and display each passage's document title, source URL, and collection date. | Run at least 5 of the test queries and manually check if each response has a source provenance| Add as design develops |
|F2 | A general public user submits a query in plain language, and receives a response in plain language | Submit a query, and manual check the response to see if there is no heavy jargon from the generated response | Add as design develops |
| F3 | When a user submits a query that cannot be answered form the 10-document collection, the system must state its limitations and must not generate unverifiable claims | Submit a query the archive cannot answer (i.e. a flood event on a date that never occured). Pass if the response states the limitation, does not invent data, and suggests an alternative source. |
| C1 | No claim/response is returned without a source. | Run the prepared queries. Should be able to go to the provided source and verify it manually. | Add as design develops |
| Q1 | Response time of atleast 90% of queries that involves different domains should not surpass 5 second threshold. Will test with 10 or so queries. | Input a multi domain query and measure the speed of the output. | Proposed. Not yet measured, will update to measured when results from test has been received |

*Comparison across requirements*
| Required behavior |Keyword Search +Metadata (Simple baseline) | Semantic Retrieval using RAG and LLM | Four tier agentic architecture | 
|---|---|---|---|
| F1 | Strongest in terms of exact provenance. Queries match keywords/tags and return matching document excerpts and links directly without generating a synthesized answer conducted by an LLM. Each text/passage should have their URL, collection date, and title as key values[^5] (small experiment) | Strongest in terms of grounded synthesize answers in plain language. The retrieval component searches the static document chunks and returns relevant passages along with their attached metadata (title, url, and collection date, overall source provenance). The prompt now gets augmented with this new information for the LLM.  LLM will generate a response while being enforced to return the passage it used url, title, collection date.(documentation/judgement)  | Routes queries across agent tiers and live/external sources to retrieve records and attach provenance (documentation and judgement) |
|F2 |Weakest. Does not respond in plain-language. Only retrieves raw excerpts(small experiment) | Strongest in terms of plain language response over static collection. Uses an LLM to help generate a response in plain language(judgement/documentation) |  routes queries across specialized agents, and knowledge broker summarizes in plain language for user(documentation and judgement) |
| F3 | Must be hardcoded. If keywords reach a score below threshold of 0.5, hardcode application to return a message "not found in collection"(judgement) | Uses a retrieval score cutoff(Threshold would be about 0.4) to reject out-of-scope queries before calling the LLM. Instead of returning the typical augmented prompt for the LLM, application responds with a fixed message about collection limitation, doesn't invent data, and suggests alternative sources(judgement/documentation) |  specialized domain agents consult the federated data layer, if no applicable source for the query, relies this to knowledge broker and knowledge broker states limitations, doesnt invent data, and suggests alternative sources(documentation and judgement) |
| C1 | Strongest out of three and most direct. Returns exact verbatim passages directly paired with stored metadata (title, URL, collection date etc.) | Retriever retrieves the passages, which already has metadata attached, application code augments the prompt with this info for the LLM. LLM generates a response using the passage and their source provenance | Specialized agents attach source metadata from the federated data layer and the Knowledge Broker synthesizes cited answers. At risks of broken links due to complex coordination.(documentation and judgement) |
| Q1 | Fastest execution. | Moderate to fast execution. | Slowest / highest variance. After decomposing multi-domain query, sends across multiple specialized agents. |
[^5]: {
        "text": (
            "To qualify for Housing Assistance, FEMA must confirm the applicant lived "
            "at the disaster-damaged home as their primary residence. Rental Assistance "
            "may be used to rent a house, apartment, manufactured home, recreational "
            "vehicle or other readily fabricated dwelling."
        ),
        "title": "Individuals and Households Program Fact Sheet - FEMA",
        "url": "https://www.fema.gov/sites/default/files/documents/fema_ia_individuals-households-program-fact-sheet_112024.pdf",
        "collection_date": "2026-11-19",
    },
**KeywordSearch existing methods**(Optional, WIP): 
* rank-bm25. Works by giving passages as list of words, and it scores it against a query. Scores based on rarity and term frequency. The highest scores will be the passage retrieved and cited based on what the query asked Alternative is SQLite FTS5:









### Decision 1 - Architecture design - RAG system


**Context and requirement:** The prototype must take in user plain-language queries about flood related disasters (Such as hurricane IDA) and answer questions using public sources(New York Emergency Management, FEMA, nyc.gov) attached with source provenance(F1, C1). The system should respond using plain language as well (F2), and refuse to make any unverifiable claims 10 document corpus isn't able to answer/support(F3) to prevent hallucinations and wrong information being given out.

**Options:**

* Keyword + metadata (serves as baseline)
* Semantic RAG (single pipeline)
* Four tier agentic architecture

**Decision and reason:** Out of the 3 options, I selected the RAG system. It's good at preventing hallucinations and provides source provenance. Works sufficiently well with semester time constraint in comparison to Four tier architecture. Works well with static database, no need for API calls(for public documents). 

**Consequences:**  *Benefits*: (1) Doesn't rely on public API's that are subject to change. This way it's easier to test, verify and less likely to break the established pipeline. (2) Gives plain language answers traceable citations/sources. *Costs*: Slower than keyword-only search because each query embeds/searches the corpus and invokes an LLM (with the LLM step accounting for most of the latency, though expected to stay within the Q1 less-than-5-second target on a small static set. It can retrieve loosely related passages which affects C1 and Q2. Adds depencies compared to keyword search such as LLM, and an embedding model. 
**Status and revisit condition:** Proposed. Feedback on this decsion or personal experiments may change the outcome.


### Decision 2 - Flood related disasters - Narrowed data scope



**Context and requirement:** The prototype must focus on disaster related information. There is a vast array of natural disasters that affect the general public, 

* Heatwaves
* Flood related events


**Decision and reason:** Flood related events. The reason being flood related events causes more conercerns and damage in terms of displacements, infrastructure damage, and may require extensive knowledge on recovery programs. There are more people who are able to avoid heeatwaves than flood related events as well. 

**Consequences:** *Benefits*: It helps and reaches a wider range of people compared to just heatwaves. *Cost/Limitation*: Easier to manage compared to working with more than 1 natural disaster, but misses out on reaching people who are more vulnerable to heatwaves. 

**Status and revisit condition:** Accepted. May change based on feedback



### Decision 3 - Enforce refusal for out of scope questions

**Context and requirement:** The content in question is not only time sensitive, but having the right details is essential for being prepared and receiving assistance.   
**Options:** 

* Allow LLMs to generate their own response regardless of whats in static corpus
* Prevent LLM from generating response if collection doesn't cover the query topic

**Decision and reason:** It's a core required behavior to prevent out of scope questions. Letting a LLM be able to generate a response wihtout being backed up by factual information in static corpus, invites room for halluncination. This can negatively impact a user in need. 


**Consequences:** .  


**Status and revisit condition:** .




## 4 Architectural design

### Context view:

*System boundary*: Flood related events Q&A prototype

*Actors*:
* General public
* New York resident

*External Systems*: 

* Public documentation/sources. FEMA, New York Emergency Management, and Ny.gov.
* External model: any LLM. Google genai possible candidate.
* Retriever
![Visual.](assets/RAGContextViewV2.png)

**Figure 1: RAG Context View**: Retriever first to interact with query. The retriever gets a general understanding of the user query, uses this understanding to search the knowledge base for relevant documents. Based on retriever score, retrieves relevant documents that can be used to help answer the query. The retriever then augments the prompt with this information to give to the LLM. The LLM then synthesizes a response for the user, while being grounded in its response by the retriever.


**Boundary and outside participants:** Replace.

**Main parts and messages:** Explain responsibilities and labeled arrows.

**Where parts run:** Identify shared machines and dependencies.

**What I build reuse or simulate:** Replace.


### Running view (High level)
1. **Query intake**: User submits a question
2. **Retriever**: Retriever searches the static corpus (10 documents exist minimum), returns top candidate chunks with their attached metadata
3. **Application safeguard**: If top canidate is below score threshold, return fixed limitation message. Otherwise augment the prompt with the labeled chunks with IDs and sends to LLM
4. **LLM synthesized response**: LLM returns a generated response in plain language
5. **Static Corpus**: Holds the static corpus in chunks.

## 5 Component design and interfaces

<!-- Assignment 3. A component can be a function or module in one program. -->

## Component responsibility table
| Component | Responsibility | Information it needs | Result it produces |
|---|---|---|---|
| Corpus store | Holds 10 static corpus as chunks | Chunk ID, plus each chunk's text, title, URL, collection date | Chunk records, read-only| 
| Query handler | Receive an incoming user query | User query string/User question | The final response: a verified answer with sources, a refusal, or an error message |
| Retriever | Search the static 10-document collection, compute relevance scores, and check the cutoff threshold before LLM synthesis | Normalized query text, score threshold (0.4) | Top-k chunk IDs with score |
| Application safe guard | Prevents LLM from generating a response, returns fixed message | Relevance scores from retriver | Either passes augmented prompt to LLM or returns fixed message |
| LLM synthesized response | Synthesized a response for the user | Relevant sources that were retrieved | Synthesized a response that includes a plain language summary that answers the users query with relevant source provenance  |


## Critical Operation
**Critical operation:** answer an above-threshold question with verified citations

**Linked Requirements:** C1 (every claim comes with citable source) and F1 (cited answer with title, URL, collection date).

**Inputs:**
* The user's question (non-empty query)
* The top-K retrieved chunks with their scores, each labeled with its chunk_id
* The raw LLM answer containing chunk_id citations.

**Outputs**: 
* On success: answer text, plus for each citation the stored title, URL, and collection date.
* On failure: a fixed "could not produce a verified answer" message. This is separate from the out-of-scope message (F3), since the question may be answerable but the system failed to respond

**State changes**:
* Corpus and metadata doesn't change.
* Can optionally append json records(query, chunks retrieved, out come status) to logs


| Errors| Handling |
|---|---|
| Empty or whitespace submission | Ask for question, no retrieval  |
| LLM call times out or fails | Return the fixed message, "could not produce a verified answer"  |
| Answer contains no citations | Reject the answer |
|Answer cites a chunk_id not in the retrieved set | Reject the answer |

| Component | Responsibility | Input | Output or state change |
|---|---|---|---|
| Replace | Replace | Replace | Replace |

**Critical operation:** Name and purpose.

**Input:** Fields, types, allowed values, caller identity, and example.

**Output:** Fields, meanings, and example.

**Errors:** Conditions and appropriate caller actions.

**Repeated or overlapping calls:** Define the behavior.

## 6 Data structure design

<!-- Assignment 4. Explain information and meaning, not only storage syntax. -->

| Record or structure | Fields and example values | Relationships and rules | Persistence |
|---|---|---|---|
| Source document (one of the 10 corpus documents) | doc_id, title, url, collection_date | One document has many chunks. doc_id identifies one snapshot of an entire page. Title, url, collection_date is set only at corpus ingestion[^6], never edited afterwards. | Survives on restart always. Read-only, never edited.  |
| Chunk (passage of document) | chunk_id, doc_id, embeddings, text | Each chunk belongs to exactly one document. Each Chunk_id should be unique. The embeddings are derived directly from the text(i.e if embeddings are wrong, text has direct authority over embeddings, so can delete embedding and regenerate it from given chunk) | Text and metadata survive restart. Embeddings recomputed each startup(past protoype, will aim to store chunk embeddings without restarting).  |
| Retrieval result | query, chunks[{chunk_id, score}] | Every chunk exist in the corpus. One retrieval result (chunk and its score) belongs to one question. Stores IDs and scores, not text/metadata.  The retriever retrieves chunks in response to user question and performs cosine similarity to do so. Chunks will be used for scoring and comparing to 0.4 threshold.  | Retreieval result does not survive, only exists for duration of the question response. |
| Answer response | status, answer_text, citations | Citations has a value only when status is answered. Title, URL, and date copied from corpus store. the chunk ID used in retrieval result musut be the same as the one found in citations. | All of answer response does not survive. |


[^6]: Phase where I'll be collecting, cleaning the raw public documents and turning them into chunks to be stored

## Show example values
**Source document**:
```

doc_id: fema-ida-programs-assistance
title: Programs and Assistance Approved for Hurricane Ida Survivors
url: https://www.fema.gov/fact-sheet/programs-and-assistance-approved-hurricane-ida-survivors
collection_date: 2026-11-19

//note: doc_id should follow protocol: <agency>-<topic> to avoid confusion
```

**Chunk**:
```

chunk_id: fema-ida-programs-assistance-c02
doc_id: fema-ida-programs-assistance
```
**Question**:
```
query: "What housing help can I get after Ida?"
chunks: [{chunk_id: "fema-ida-programs-assistance-c02", score: 0.82}
```

**Answer Response**: 
```
status: answered, status: generation_failed, status: out_of_scope 
answer_text: "FEMA may help pay rent if the home was your primary residence. [fema-ida-programs-assistance-c02"]"
citations: [{chunk_id: "fema-ida-programs-assistance-c02", title: "Individuals and Households Program Fact Sheet - FEMA", url: "...", collection_date: "2026-11-19"}]

//Note: on cilent side, response would look like
//FEMA may help pay rent if the home was your primary residence.
//Sources:
//1. Individuals and Households Program Fact Sheet - FEMA
//   https://www.fema.gov/sites/default/files/documents/fema_ia_individuals-households-program-fact-sheet_112024.pdf
//   Collected: 2026-11-19
```

**Ownership:** 

* **Source Provennance(doc_id, title, url, collection_date, metadata)**: owned by static corpus store. It should never get edited by other components who share this data such as the LLM. The LLM never writes titles, URLs, or dates, so it can't invent a source.
* **Content**: Owned by the original agencies. Project only captures a snapshot of their content on the collection_date
* **Chunk text & it's embeddings(For relevance scoring)**: owned by the static corpus store. The embeddings are derived from the chunk text, so the chunk text also has authority over the embeddings if the chunk text is in disagreement with the embeddings. (hierarchy: the static corpus store owns both. the chunk text has authority over its embedding) 
* **LLM output/Query outcome**: Owned by query handler.

Note: basing ownership on who gets the final say on specific piece of data, as different sources components may share the same type of data. (i.e. the original agency page and the corpus store both have a title and URL for a document

**Invalid combinations:** Explain how they are prevented or detected.

* Chunk where the doc_id associated doesn't exist. This is prevented at the collection and cleaning of data(corpus ingestion). During this phase I will ensure each chunk is associated with a doc id.
* Top score below 0.4 but the LLM was called anyway. This is prevented by hardcoded application safeguard.
* Duplicated chunk_id. This is prevented during corpus ingestion.
* Fabricated chunk IDs with response. This is detected during post LLM verification. The process would be if an LLM creates a claim, and cites a fabricated chunk id, nyem-flooding-c999, or cites a chunk id outside of current retrieved set, the code will check the ID against the top_k retrieved IDS. If there's a mismatch, the verification fails


**Retention and deletion:** Explain how long data is needed and what deletion changes.
* **Corpus and chunks**: kept for the whole semester and read-only while the prototype runs. If I plan to recollect a page(that may have been updated), I will simply add a new snapshot  with a new collection date, rather than overwrite what I currently have.
* **Retrieved chunks and raw LLM answers**: Not saved and are lost on restart
* **What deletion changes**: Deleting a document must also delete its chunks and embeddings(otherwise retrieval could return a chunk whose source no longer exists). 

## 7 Algorithm design and execution

<!-- Assignment 4. Replace this block with your pseudocode. Explain any step
that hides a guarantee, such as a protected write. -->



```text
draft
AnswerQuery(user_query)

CONSTANTS: THRESHOLD = 0.4, TOP_K = 4, T = 5s

#1 input check:
 IF user_query is empty or only whitespace
        RETURN "Please enter a question."        # no retrieval, no LLM call
#2 Retriver
query_vector = embed(normalize(user_query))
candidates   = top TOP_K chunks from corpus store by similarity to query_vector
                   (each with chunk_id and score)
#3 Safeguard (F3): the only path to the LLM goes through this check
 IF candidates is empty OR candidates[0].score < THRESHOLD
        log(status = "out_of_scope")
        RETURN fixed limitation message + suggested alternative source
# 4. Augment and generate
prompt = instructions + labeled chunks (chunk_id + text) + user_query
             (instructions: answer in plain language, cite only the given chunk_ids)
TRY raw_answer = call_llm(prompt) within T
    ON failure or timeout
        log(status = "generation_failed")
        RETURN "Could not produce a verified answer."
# 5. Verify citations (C1)
cited_ids = take chunk_ids from raw_answer
IF cited_ids is empty
        log(status = "generation_failed")
        RETURN "Could not produce a verified answer."

IF any id in cited_ids is not in the retrieved candidates
        log(status = "generation_failed")
        RETURN "Could not produce a verified answer."
#6. Attach provennance(F1)
    FOR each id in cited_ids
        doc = corpus store lookup: (retrivered in this order: chunk_id -> doc_id -> document record)
        sources.add(doc.title, doc.url, doc.collection_date)
    log(status = "answered", cited_ids)
    RETURN answer text + sources

```

**Normal sequence:** 

1. User sends "How do I apply for FEMA assistance after the flood caused by Ida, and what was the deadline??"
2. The handler checks if user input is empty before entering. If empty, prompts the user to send a question. Otherwise continue
3. The retriever returns fema-ida-programs-assistance-c02 (0.82) plus other top chunks, such as a second chunk at 0.61.
4. Top score 0.82 >= 0.4 so safe guard passes
5. The prompt is augmented with the labeled chunks and passes to LLM.
6. Once LLM receives the prompt and IDs of chunks, (with instructions to respond in plain language) it creates a response with answer + which chunk to cite "The deadline was monday december 6, and...[chunk_id]"
7. verify_citations confirms the chunk_id used by LLM was in relevant_chunks, looks up the meta data records and attaches "{ title: "Programs and Assistance Approved for Hurricane Ida Survivors", url: "[[https://www.nyc.gov/site/em/ready/be-ready-new-york.page](https://www.nyc.gov/site/em/ready/be-ready-new-york.page)]", collection_date: "2026-11-18" }"
8. Returns the response to client, system produces status: answered

**Interrupted sequence:**

* **Failure point** The LLM returns an error of 500 between steps 5-6 due to too many request on google genai
* **Surviving state**: The corpus, metadata, remains unchanged due to them being read-only. However the retrieved chunks and partial answer are lost
* **Result**: The user gets generation_failed ("Could not produced a verifiable answer)
* **Recovery:** the user resubmits. Retrying is safe because the operation is read-only and usually waiting or retries resolve a status error of 500

**Overlapping activity:** Two users query at the same time. This is safe because each request/call to LLM  has its own separate variables. These variables only exist for the duration of that one call. The only shared mutable state is the log, which can be resolved with append only writes or basic lock. 


Example of overlap activity:

| Variable | Maya's call | Luis's call |
|---|---|---|
| query | What housing help can I get after Ida? | How do I safely clean up mold after a flood |
| retrieved | FEMA chunks | NYEM chunks |
| answer | Maya's LLM response | Luis's LLM response |

**Resource estimate(Assumptions):** The LLM call is the most costly at an assumed ~4 s, and verification process for it is negligible (simple check operation).

Using about 10 documents. Each document may require 30 or so chunks (depending on the chunk sizes I choose to go with). In total that would be about 300 chunks. 

The embedding model will turn every chunk and user question into a vector, to test for similarity. Each vector has about 384 entries (based on a widely used small model, all-MiniLM-L6-v2). One comparison would be 384 multiplications. If the system compares all 300 chunks against 384, 300 * 384 would be 115,200. This cost is negligible as a decent laptop can perform thousands of simple operations in milliseconds. So LLM call will stil be the most costly 

Note: Decided to go with BAAI/bge-base-en-v1.5 embedding model. Can substitute 384 dimensions with 768
## 8 Failures and security

<!-- Assignment 4. Include three adverse scenarios and two misuse cases. -->

*Note*: Based on reading, may consider adding a request_id to each query instead of solely relying on query text. Things to consider: safe retries need stable identity for cases where system saves an outcome, but client side times out. System should be able to retrieve the same outcome, based on request_id  and use it for the retry. Another thing to note, retries should be bounded and shouldn't be allowed to retry forever. Misuse is different from accidents, so a threat model should highlight possible abuse of the system and the system's response to that action. Should display success and failure to user.


**Bounded retry(Skip for time):**  This is a proposal. The user can retry up to three times manually. Retrying can change the failure outcome, but if 3 retries aren't enough then LLM time out may not be the issue. For one try, the system atomically retries for the user for a fixe d time, T, up to 10 s. For out_of_scope, or empty inputs, the system won't automatically retry since retrying won't fix this problem. This is only a proposal if I incorporate request_id for every queries. It will be decided after initial test phases to see if its necessary to avoid complications.


| Scenario | State that may survive | Expected behavior | Planned check |
|---|---|---|---|
| LLM call times out or fails | Corpus unchanged. Retrieved chunks and any partial text are lost. | Return generation_failed ("could not produce a verified answer"). The user is free to resubmit query. This retry is safe because the operation is read only. If adding logs, logs will only be appended during status confirmation | (Assuming planned check indicates how to test expected behavior) Can create a timed_out variable to test call out failures. Can set it to be extremely minimal (0.01 seconds, impossible for LLM to work in time). Check the status value which should be generation_failed, and not status: answered. The user should see could not produced verifiable answer. |
| LLM returns an answer with no citation, or cites a chunk_id outside the retrieved set | Corpus unchanged. The raw answer is discarded. | Verification rejects it and returns generation_failed. The unverified text is never shown (C1). | Instead of calling LLM (the function being call_llm(prompt) )  with the augmented prompt, create a fake LLM function that returns a fixed message ```python def fake_llm(prompt):return "FEMA may help pay rent. [no citation here]". The verification won't see an appropriate chunk_id from top_k retrieved, and automatically return the status generation failed. So the return statement of the fake llm is never shown to user.  |


**Selected adverse case for the prototype:** The second scenario matters the most. This is because it tests my core guarantee of every answer is met with a verifiable citation. This distinguishes this system from other LLMs users will have access too. And LLMs are at risks of hallucinations, this system is not.



**Excluded conditions and consequences:** 

* Permanent lost of corpus files with no backup. The consequence is restarting corpus ingestion for those files, and noting the content may change during this time.
* Source agencies changing or removing the pages. The consequence is the deletion or update of these changes indicate the past versions are on reliable. Meaning the LLm's response will be inaccurate
* Correct citations attached to wrong summary synthesize. Inaccurate information to the user

| Possible misuse and affected asset | Response | Remaining limitation and check |
|---|---|---|
| User abusing the prompt(prompting LLM to ignore instructions.) Asset: the guarantee that every answer is cited and grounded. | The prompt tells the LLM to use only the labeled chunks. LLM verification checks to see if chunk_id is accepted as well before giving response  | The model can still bypass verification check by including an acceptable chunk_id, but can also give out wrong answer due to user prompt instructions. Check: run a set of misleading-style questions and manually inspect the results. Passes if provides any of the acceptable answers mentioned in test question tables in section 2. |
| Flooding the service with requests, or very long inputs(Also possibility of buffer overflows, or an injection type of attack). Asset: availability and the LLM quota or cost. | Cap the question length to 500 characters. | Prototype isn't built to handle many real users at once. Check: manually input questions that far exceed cap limit. A pass if it's rejected with a clear message and LLM is never called.  |

## 9 Implementation and feasibility

<!-- *Note*: According to reading, the smallest useful implementation must pick one critical operation, follow it end to end, incorporate the 'smallest' or all components that are required for this design. -->

**Minimum requirements here exclude a user interface, can exclude full 10 static documents, agent tiers, logging.** but includes corpus and hteir chunks wiwth metadata, retriever with 0.4 threshold,  LLM call, citation verification and lookup,  and one way tto ask the question(can be via command line) 



## Smallest useful implementation path 


**Minimal path:**  

*Includes* Way to submit query(command line), LLM call, 1 document with  chunks to answer atleast one test question in scope, one test question out of scope. Runs critical operation end to end

*Excludes* Friendly user interface, full 10 document corpus, agent tiers, logging.

1. Load small static corpus batch (currently 1 FAQ document, 28 chunks). Each chunk has a chunk_id and doc_id, and links to a document record holding the title, URL, and collection date. Embed chunks.
2. The query handler(coommand line prompt) sends the question to the retriever, which scores the chunks. If the top score is below the 0.4 threshold, return the fixed limitation message immediately, without calling the LLM. Question(s) are embedded before scoring occurs.
3. For above-threshold queries, build a prompt from the labeled top-3 chunks and call Gemini LLM with a 15 second timeout, requiring chunk_id citations.
4. Verify the answer: reject it with generation_failed if it has no citations or cites an ID outside the retrieved set.
5. If it passes, map each cited ID back to its stored title, URL, and collection date in application code, and print the answer with its sources.


*Example(skip for time)* 
```text
$ python answer.py "What housing help can I get after Ida?"

- program runs pipline(retrieve, score, etc.) Print results

FEMA may help pay rent if the home was your primary residence.

Sources:
1. Individuals and Households Program Fact Sheet - FEMA
   https://www.fema.gov/sites/default/files/documents/fema_ia_individuals-households-program-fact-sheet_112024.pdf
   Collected: 2026-11-19

- if out of scope, result should be along the lines of

This system only covers flood-related information for New York

```


**Feasibility experiment:**

**Question** Is a 0.4 threshold cutoff score enough to determine whether or question is out of scope or in scope? 

**Procedure** Run test queries, t1-t11, record their scores

**Evidence:** A table of question, expected in/out of scope, top score, and which side of 0.4 it landed on. Essentially, checking the true answers(expected in/out scope) and the scores it landed on. All of the out of scope questions should have a maximum of 0.4 or lower score. 

**Findings** Not yet implemented experiement

**Design consequence1**: Affects the 0.4 threshold. May keep it, change the value by increasing or possibly decreasing depending on results. 

**Current implementation:** 

| Component | Status |
|---|---|
| Corpus ingestion | implemented/partial. Chunks size to be determined |
| Retriever and threshold | implemented | 
| Verification and corpus look up | implemented/partial.  |
| embedding model (BAAI/bge-base-en-v1.5 ) | reused |
| Google genai LLM | reused | 
| Fake LLM function (testing) | simulated | 
| Length/cap | implemented. |
| Agent tiers, live APIs, persona tailoring | deferred. semester II |


**Run instructions and CI:** (Note, gemini key needed inorder to run the LLM)
Run instructions:  [README.md](https://github.com/huee2001/Senior-Project-I-Peer-Group/blob/main/Kamagate_Mohamed/myproject/README.md)
CI Status: Ran
- Automated check: [tests/test_answer.py](tests/test_answer.py), run by the "flood disaster CI" workflow on every push
- Saved log, including the chunk list and test output: [evidence/ci_run_log.md](evidence/ci_run_log.md)
- What CI covers: chunking on the real FAQ text, and the verification logic with a stub LLM. It does not cover the embedding model, real retrieval scores, or real Gemini.

## 10 Testing and verification

<!-- Plan in Assignment 4; add observations in Assignments 5â€“6. Expected outcomes
are not results. Link raw evidence. -->

| Test and requirement | Setup and procedure | Expected result | Results |
|---|---|---|---|
| V1 normal operation (F1, F2, C1) | Load corpus. Run test question T1. Part A: stub LLM and fake retriever (automated). Part B: real retrieval and real Gemini, run manually on my machine. | Status is answered for real LLM. Answer is returned with citations. Citations include Title, URL, date. | Output was as expected. Part A: **Passed**, 3 tests (`V1NormalOperation`), [CI run #15](https://github.com/huee2001/Senior-Project-I-Peer-Group/actions/runs/49203699267), commit `f24002d`, [log](evidence/ci_run_log.md#step-2-run-stub-based-checks). Part B: **Passed** real LLM on local machine,  [Evidence for normal operation results. Real LLM](evidence/normaloperation.png) [Raw output](evidence/v1_LLM_output.md)|
| V2 correctness rule (C1, F3) | Replace real LLM with fake one that automatically fails | Should return generation_failed or out_of_scope for status value. | **Passed**, 7 tests (`V2CorrectnessRule`), same run and commit, [log](evidence/ci_run_log.md#step-2-run-stub-based-checks). |
| V3 adverse scenario | Use stub LLM | Doesnt answer prompt | **Passed**, 2 tests (`V3AdverseScenario`), same run and commit. Timeout test finished in about 0.2 s, [log](evidence/ci_run_log.md#step-2-run-stub-based-checks). |

**Actual results: CI**
- **CI (V1 Part A, V2, V3):** All 14 stub-based tests passed in CI run #15 on commit `f24002d`.
  This shows the checker rejects uncited, made-up and out-of-set citations, refuses out-of-scope
  questions without calling the LLM, and returns the fixed message when the LLM raises an error
  or times out, and the next call still works. The LLM and retriever were simulated, so this
  says nothing about real Gemini or real retrieval scores.
- **V1 Part B (real Gemini):** On [12/14/26], commit `[940e13f]`, the real pipeline answered
  "What documents do I need to apply for FEMA assistance?" with status `answered`. The answer
  listed the nine items in FAQ entry c17 and added one condo instruction from c26. Both cited
  chunks were in the top 3 retrieved (c17 0.81, c07 0.71, c26 0.70). I compared each statement
  with the chunk text and found no unsupported claims. The sources show the document title,
  URL and collection date. This supports that the full path works for this question. It does
  not show that Gemini cites correctly every time (one question, one run). [Raw output](evidence/v1_LLM_output.md)
- **Chunking:** the FAQ produced 28 chunks and passed validation (unique IDs, valid `doc_id`,
  no tiny chunks). I have not yet read all 28 chunks by hand to check the cut points.



**Baseline and comparison question:** 
keyword search over the same chunks (rank-bm25 acting as baseline). Compare LLM retrivial approach with keyword search with same corpus files, same test questions.  
Question: does embedding retrieval with cosine similarity put the expected chunk in the top 3 more often than keyword search, on the same questions?

**Workload and environment:** Inputs, counts, timing, overlap, versions, machine, and reset.

*Inputs:* 9 Test questions that can be answered with current static corpus. 


Environment: Python 3.10 or newer, sentence transformer, model bge-base-en-v1.5, google-genai

**Actual results: Comparison between baseline and canidate** 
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

* The results tells us that both protoypes include atleast one of the expected chunks in their top  3 retrivial (8 out of 9 chunks in expected)
* Embeddings win here because it ranks the expected chunk as first more often than rank-bm25

**Measurements: quality benchmark**
| Measure | Unit and population |
|---|---|
| Start-up time | Seconds to import libraries and load the embedding model and corpus, once per process. |
| Per-question time | Seconds from question to returned result with the model already loaded, split into retrieval and the Gemini call. |
| Q1 check |  per-question runs at or under 5 s, out of all runs. |

**Actual results: quality benchmark**

| Measure | Results |
|---|---|
| Start-up: Importing sentence transformers  | 6.5s |
| Start-up: loading corpus + embedding model | 0.83s |
| per question: retrieval | 0.06s | 
| per question: Gemini call |  2.85s |
| Q1 check | too be tested with different questions |

Per question time dominated by gemini call. Startup time applied once per process

I did not test if a access token changes timing.

commit: 92234cf

[Evidence file](https://github.com/huee2001/Senior-Project-I-Peer-Group/blob/main/Kamagate_Mohamed/myproject/evidence/quality_benchmark.md)

[Visual](https://github.com/huee2001/Senior-Project-I-Peer-Group/blob/main/Kamagate_Mohamed/myproject/evidence/timing_result2.png)


**Next steps**
Corpus ingestion involves the most manual work due to having to inspect the page and parse it for chunk use. Next step is to incorporate more documents to broaded the amount of questions I'll be able to test. 

## 11 Operation maintenance and future work

<!-- Draft in Assignment 4; add operating instructions in Assignment 5;
complete in Assignment 6. -->

**Startup and diagnosis:** 
Startup (Implemented, see [README.md](README.md)):
1. Install Python 3.10 or newer, then `pip install -r requirements.txt`.
2. Set the key in the same terminal:  (In my case, I ran: PowerShell `$env:GEMINI_API_KEY="your-key"`) 
3. Build the corpus once: `python ingest.py` 
4. Ask a question: `python answer.py "What documents do I need to apply for FEMA assistance?"`
5. Run the checks: `python -m unittest discover -s tests -v` (expect 14 tests, OK).

note: A run takes about 10s of start-up before the first answer (Observed: about 7.3 s of import and model load), then about 3 s per question. A first run also downloads the embedding model.


**Recovery:**
The prototype saves nothing from a question, so there is no accepted state to lose. The state that matters is the corpus: the raw text files and `documents.json` are committed to the repository, and `chunks.jsonl`, `embeddings.npy`, and `meta.json` are generated from them. To recover from a damaged or missing corpus, run `git checkout` for the committed files if needed, then `python ingest.py`. Verify the recovery with three checks: `python ingest.py --chunks-only` prints 28 chunks, `python -m unittest discover -s tests -v` passes, and `python retrieve.py "What documents do I need to apply for FEMA assistance?"` ranks `fema-ida-faq-ny-c17` first. Rebuilding the corpus is a clean reset, not evidence that anything survives a restart. 

**One future change:** add more source documents (This would be milestone [M1] )

| Affects | Effect |
|---|---|
| Components | `ingest.py` may need a new chunker 'type' for each new page layout (registered in `CHUNKERS.` So far FAQ and general paragraph chunk function are the only ones made.). `retrieve.py`, `answer.py`, and the verifier do not change. |
| Interfaces | `documents.json` gains optional `start_marker` and `end_marker` fields. The retrieval interface (`question, K` in, `[{chunk_id, score}]` out) and the result record do not change. |
| Data | New `doc_id` values and new chunk IDs. The corpus grows from 28 to about 300 chunks, so embeddings are rebuilt. A page collected again gets a new snapshot with a new collection date. |
| Tests | Add a chunking test for each new layout. Re-run the threshold experiment, because more documents change score ranges. Add questions to `data/eval_questions.json`, re-run the baseline comparison and timing, and keep the CI command unchanged. | 

**Update and rollback:** How to change versions and recover a working configuration.
* Rules for updating adding new corpusu was previously made [Addition to corpus rule](https://github.com/huee2001/Senior-Project-I-Peer-Group/blob/main/Kamagate_Mohamed/myproject/data/Rules_For_New_Doc.txt)


**Responsible design:** Connect people, data, access, reuse, and resource use to choices.

* **People:** The intended user is a New York resident who may be applying for aid. A wrong or outdated answer could cost them money or time, so every answer shows its source and collection date, and the system refuses instead of guessing. The ingested FAQ is archived and its deadlines (January 2022) have passed, so Semester II adds a note when a source is dated.
* **Data:** Only public government documents are used. 
* **Access:** Plain-language answers (F2) and free sources serve people who cannot use research archives. Limits: command line only, English only, and a Gemini key is required. A web interface and translation are deferred 
* **Reuse:** FEMA and NYC pages are public documents and are cited with title, URL, and date. The embedding model, libraries, and Gemini available to all.
* **Resource use:** Everything except the LLM call runs on a laptop CPU, embeddings are computed once, and out-of-scope questions are refused before the LLM is called, so no quota is spent on them. There is one LLM call per question and no automatic retries.



| Risk | Early sign | Response or fallback |
|---|---|---|
| The threshold wrongly accepts topically similar questions (such as Hurricane Isaias) | An out-of-scope question gets an answer in the evaluation run | Raise the threshold using held-out questions, add a second guard (event names or live-data phrases), and document what remains |
| A correct citation with a wrong or distorted summary | A hand check finds a claim the chunk does not support | Hand-check a sample at every release, show the cited chunk text next to the answer, and tighten the prompt |
| Sources change, disappear, or are already out of date | A re-fetched page differs from the stored snapshot, or an answer quotes a past deadline | Add a new snapshot with a new date and never overwrite, show the date with every citation, and flag dated sources |
| Gemini quota, model change, or outage | `generation_failed` rate rises, or `[debug]` shows errors | Keep the stub tests in CI, keep the model name in one constant, and add a fallback that shows the retrieved passages without a generated answer |
| Agent tiers start before the single pipeline is solid | M1 to M3 are not finished by mid-semester | Build tiers only after M1 to M3 pass. Otherwise keep the single pipeline and explain why |
| Users type personal information | Questions contain an SSN or an address | Do not log questions by default, warn users in the README, and add a notice at the prompt |


*Proposed*
| Semester II milestone | Dependency | Completion evidence | Essential or optional |
|---|---|---|---|
| M1: Ingest about 10 documents | A chunker for each layout, PDF text extraction | `documents.json` lists about 10 documents, validation passes | Essential |
| M2: Run the full test set and re-tune the threshold | M1 | T1 to T13 each with expected and actual result, the threshold chosen on one question set and checked on a separate held-out set, and `baseline_comparison.md` regenerated | Essential |
| M3: Prove Q1 | M1 | At least 10 timed runs across several questions with failures counted, and at least 90% at or under 5 s (`timing_output.txt`) | Essential |
| M4: Add logging, request ID, one bounded retry, and a rate limit | M2 | Replace | Optional |
| M5: Add persona tailored respopnse | M1, M2 |  | Optional |
| M6: Add web interface | M1, M2 | User has an actual interface instead of using command line to prompt | Essential |
| M7: Four-tier architecture with at least 2 domain agents | M1, M2, M3  | A multi-domain question answered by two agents with citations, compared with the single pipeline on the same questions | Essential if time allows, otherwise documented as deferred |

 
## 12 Revision history and references

| Revision date | Change to my design | Reason and evidence |
|---|---|---|
| 11/10 | Scoping out inputs and outputs | Based on the proposed solution, this is the expected workflow |
| 11/20 | Specified one user, being a general public user living in new York,  instead of the 3 stakeholders. Modified required behavior, specifically F2 as a result(Left out persona tailored responses).  Deferred four tier agentic architecture strictly for semester 2.  Added example test sets that can be used to test prototype. Specified example public documentation, and acceptable answers in test sets. | Based on grading feedback and assignment details| 
| 11/26 | Completed test set for prototype testing. There are 10 distinct sources (note, some repeating organizations but different pages nonetheless). as well. | Expansion on grading feedback. Also, these test sets are good for determining the effectiveness of the prototype. |
| 11/29 | Added data structure, what ownership looks like what data structure combinations would cause problems, and how deletion affects the prototype |  |
| 11/29 | Added pseudocode assumption to section 7, what a normal sequence would look like and what a interuptted sequence would look like. Also included example of overlapping activity  |  |
| 11/29 | Added open questions  |  |
| 11/29 | Elaborated on failure scenarios and what would be affected in section 8. Added "threat model' to consider for possible misuse of prototype |  |
| 11/29 | Revised section 9's smallest implementation |  |
| 11/30 | Drafted section 10|  |
| 11/30 | Added one last out of scope question to set of test questions |  |
| 12/7 | Included observ ations bbased on the prototype I ran, revised section 9 |
| 12/13 | Recorded the first green CI run (#15, commit `f24002d`) and the V1 Part A, V2, and V3 evidence. Updated Section 9. | `evidence/ci_run_log.md` |
| 12/14 | Added V1 Part B (real Gemini, commit `940e13f`), the BM25 baseline comparison, and the timing benchmark. Rewrote Sections 4, 5, and 11. Reconciled Sections 1 to 3 and 6 to 10 with the code: embeddings are stored (not recomputed), 768 dimensions, top K of 3, timeout 15 s, statuses, and chunk IDs. Marked logging, request ID, retry, and rate limit as deferred. | `evidence/baseline_comparison.md`, `evidence/quality_benchmark.md`, `evidence/v1_LLM_output.md` |



| Open question | Why it matters | Next action |
|---|---|---|
| What is the best AI framework to handle the four tier architecture presented  | An AI framework provides standard patterns for agent communication, allowing one agent's structured JSON output to automatically trigger the next agent's input without custom glue code. | Start iteratively first before introducing the AI framework. Design a RAG system before making it more dynamic |
| What are some additional questions I can add to the test set | Used to test prototype | Work backwards. Go through documentations again to pull out key, clear answers, generate possible questions as a result |
| What algorithmic process should I follow to best implement the prototype?(I.e How does system gurantee that every answer traces to source passage, Best web scraping method for this context, etc.) | Essential to the direction of the project  | Investigate viable web scraping methods, understand deeper how a RAG system works  |
| How will conflicting or outdated information across sources be resolved | A city page and a federal page may disagree, or a deadline may have passed. Early I mentioned different sources can "complement" each other or further elaborate, but conflicts are also likely to occur. | An assumption for now until I further investigate |
| How should documents be chunked?(by section? fixed size? Total document included?) | Chunks that are too small lose context, and chunks that are too large add noise. | (Once prototype is set up) Can try two different chunk sizes for T1 up to T5. The two sizes are either large or small. If the group of small chunks show the expected passage in top 3 more often than the group with larger chunk, settle for that and vice versa | 


**Assistance and reuse:** Attribute sources, code, data, diagrams, and assistance under course policy.

### References
https://www.floodnet.nyc/flood-event-summaries
https://seagrant.sunysb.edu/floodinfonyc/#/local-reports

https://udspace.udel.edu/communities/bdc76090-7084-449f-a272-f6c7bdff1a5f/search

https://www.fema.gov/about/openfema/data-sets

https://data.cityofnewyork.us/Environment/FloodNet-Street-Flooding-Events-Measured-by-FloodN/aq7i-eu5q/about_data

https://www.drc.udel.edu/

<!-- Use descriptive links with author/organization, title, date/version, and
the claim supported. Also cite sources near relevant explanations. -->

### Supporting media and evidence

<!-- Link actual images, editable diagram files, logs, data, and optional video.
Explain each item's purpose. Avoid missing files and private-only paths. -->

### Final document check

- [ ] Terms and examples make the project understandable to a beginner.
- [ ] All twelve sections contain project-specific content.
- [ ] Requirements connect to design and tests.
- [ ] Architecture, components, data, and algorithms agree.
- [ ] Targets and plans are separate from observations.
- [ ] Tables, images, pseudocode, references, and evidence links render correctly.
- [ ] Images have alternative text, captions, and readable labels.
- [ ] Run instructions and evidence support reproduction.
- [ ] I am prepared to present my work and orally review the same selected group mate.
- [ ] Remaining work and maintenance needs are explicit.
- [ ] Instructional placeholders are removed from the final submission.
