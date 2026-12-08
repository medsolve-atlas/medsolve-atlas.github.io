# Evidence-availability workups based on SBU review requests

The Swedish Agency for Health Technology Assessment and Assessment of Social Services (SBU) maintains a register of scientific evidence gaps. The frozen English index in this release has 34 review/update-request records with population and outcome metadata. We selected 32 distinct records. We omitted the broad child quality-of-life item and the UngDOK documentation-system item. Each selected row has an individually specified population, measurement, comparison or reference, and endpoint. Age ranges, instruments, time windows and thresholds in MedSolve are project choices wherever they narrow a parent PICO. SBU has not endorsed these specifications. These IDs remain linked to the source-gap index and must not be counted again as 32 additional upstream gaps.

Use the two named searches as starting points, register the final search expansion before screening, and archive the dated result sets. Two independent reviewers establish that the search and extraction meet the protocol. Inaccessible full text requires a recorded reason. Multiple papers on the same cohort count once. An empty search is insufficient to establish absence of relevant evidence. The endpoint is availability of eligible, extractable aggregate data and does not entail proof of an intervention effect or validation of a clinical tool.

- [Official SBU registry](https://www.sbu.se/en/search-evidence-gaps/)
- [SBU open-data attribution and rights](https://www.sbu.se/sv/datasets/)
- [CC BY 4.0 terms](https://creativecommons.org/licenses/by/4.0/)

The source identifiers and English titles are from SBU. MedSolve added Japanese translations, endpoint selection, search strings, computational rules and original code. The frozen registry manifest records the source hashes. No patient-level data are included.

## Rebuild and audit

Run `python3 scripts/build_sbu_workups.py` in the assembled source tree. Run `python3 dist/verification/sbu_evidence_accounting.py --help` to see the offline input contract. Supply an archived list of deduplicated report identifiers and a separate consensus extraction CSV with independent screen decisions. Keep both independent sets of extraction worksheets for third-party inspection. Numeric inputs must represent published aggregate values with appropriate numerators/denominators or counts/uncertainty as specified by the endpoint. An adjudicator verifies their semantics, denominators, exact table locations, overlapping enrolment and any sensitivity analysis.

The checker enforces exact coverage, unique identifiers, valid adjudication classes and reasons, source links, locators and numeric data on extractable rows. It computes unique cohort counts and reviewer agreement. It cannot verify that a declared identity represents independent cohorts, that a search is exhaustive or that cells were transcribed correctly. These require source review. No example audit is represented as a real medical result.
