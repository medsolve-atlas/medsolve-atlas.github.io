# Review-specific literature ranking

146 distinct Cochrane review series are represented by one retrospective ranking problem each. Every case is a Type B, project-defined algorithm benchmark. The task evaluates discovery of included publications in an archived review. It provides no new treatment evidence. The checked date marks inspection of the versioned records and their computational specifications. It does not certify the clinical review topic as an unsolved medical question.

## Primary sources and attribution

- Gary C. K. Chan, Estrid He, Janni Leung and Karin Verspoor published *A comprehensive systematic review dataset is a rich resource for training and evaluation of AI systems for title and abstract screening*. Research Synthesis Methods (2025). [Study and split definitions](https://doi.org/10.1017/rsm.2025.1)
- The same authors deposited *Title and Abstract Screening Data for Systematic Review*, version 1. The repository labels it [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). This release adds selection, Japanese translations, deterministic record filters, scoring and lexical reference measurements. Each catalog entry identifies its historical Cochrane review DOI. The source corpus includes published abstracts with respective rightsholders. This repository publishes case descriptions and aggregate counts and metrics. Fetch the source archive directly for local evaluation. [Dataset and terms](https://doi.org/10.17632/7sgmg89zb6.1)

## Eligibility and interpretation

The authors held out cardiovascular reviews as a topic-level external test and randomly selected a separate test set of reviews from other fields. We used the two published held-out CSVs below. Both are retrospective public tests with known labels. They do not simulate a fresh database search or determine whether a screening tool can safely replace clinicians. The authors' large dataset uses additional references to approximate a different stage of review. The MedSolve cases omit them, and use only included and full-text-excluded references.

For each clinical question, normalize publication titles using Unicode NFKC, case folding, sequences of alphanumeric characters separated by single spaces, and SHA-256 of the result. Require at least 12 normalized title characters and at least 20 whitespace-separated abstract tokens. Retain one copy of each title in file order and remove groups with conflicting labels. Require the review title, objective, and selection criteria, plus 10 retained publications in each class. A trial can contribute more than one publication. Select distinct, in-scope noninfectious clinical and health services topics with individually translated descriptions. Neither exclusion of full-text records with short abstracts nor approximate title matching guarantees a complete review or perfect trial deduplication.

In these two CSVs, 166 review series met the numerical and fields gate. The curated registry includes 146. It excludes 20 topics based on scope and subject selection. Neither the full archive's 8,608 reviews nor any individual citations are counted as additional MedSolve questions. Companion reports, review updates, retractions or amended eligibility after the archived review may change the present-day evidence base. All evaluations pertain to the literal deposited review version.

## Reproduction

Download 20240827_Systematic_Review_Data.zip from the linked version 1 dataset. The publisher lists SHA-256 1eed13c9a18cbefd36a5ea4ad2d761f4c77a99980a09e007e02a88c7bc09e14d for the entire 466689365-byte archive. Only these members are needed. Their uncompressed hashes are checked by the program on every read.

| Member | SHA-256 |
|---|---|
| 20240827_heart_test_set.csv | 754ebfd720007cbfadbd076f0f10a7faa0d28baa7ef9d6e93ff9bf457e991669 |
| 20240827_random_test_set.csv | 44b85385342ede2a56779514b97519b36e3dbc7eecee37db4ff50def34dfa40c |

From the project root, run the following commands with Python 3. The verifier uses only the standard library. Replace data-directory with the directory containing the CSVs. The sample review DOI must match its archived version.

```sh
python3 scripts/build_review_cases.py data-directory
python3 dist/verification/review_screening.py prepare data-directory/20240827_heart_test_set.csv 10.1002/14651858.CD001561.pub3 case_input
python3 dist/verification/review_screening.py baseline data-directory/20240827_heart_test_set.csv 10.1002/14651858.CD001561.pub3
python3 dist/verification/review_screening.py score data-directory/20240827_heart_test_set.csv 10.1002/14651858.CD001561.pub3 submitted_order.csv
```

The evaluator keeps labels.csv separate. The model receives query.json and input.csv. Submitted CSV must contain exactly one column named id, ordered best to worst, and every candidate exactly once. The title-only query BM25 reference uses NFKC word tokens, k1=1.2 and b=0.75, binary query term occurrence and document IDs as deterministic tie-breakers. Precision and recall statistics are finite-corpus values. Comparisons use unrounded AP and integer depth, with all candidates retained. A single case result cannot establish higher performance on new reviews. Independent evaluation of a generalization claim requires unseen reviews, overlap controls for articles and trial families, and a prespecified multi-review analysis.

## Executed checks on 9 December 2026

The downloaded CSVs passed the source ZIP member CRC32 checks (heart 33487275, random b4cc4b65). Their full uncompressed SHA-256 hashes matched the manifest above. The generated catalog contains 63 heart-test cases and 83 random-test cases across 73 disease or health-service tags. The 14,082 case–citation pairs range from 20 to 586 records per review. A citation reused across reviews counts once in each corresponding evaluation pool.

All 146 lexical-reference scores were recomputed. Each AP agreed with an independent implementation (scikit-learn average_precision_score on strictly ordered scores, absolute tolerance 1e-12) and all 146 integer depths matched a separately calculated cutoff. A real CLI prepare/score round trip on CD001561.pub3 retained 102 records. Tests rejected duplicate, missing and foreign candidate identifiers and an unversioned input file. These checks cover the dataset and scorer. They do not constitute independently verified participant research or prospective clinical validation.
