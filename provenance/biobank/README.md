# Cross-cohort replication benchmarks

The frozen Sakaue–Kanai atlas supplies a Japanese discovery GWAS and a separate European GWAS for each registered clinical phenotype. Each problem refers to a distinct author-defined endpoint with original accession, archive names, sample counts, Japanese ICD-10 and European phenotype codes. All records are retrospective MedSolve benchmarks. The original atlas already studied cross-population genetics.

The Japanese registry and European record definitions sometimes have different breadth. Compare case and control eligibility before interpreting replication. In particular, Finland's colorectal endpoint is labelled colon, so the two endpoint definitions need an explicit comparison. Clinical interpretability of positive and negative results requires independent review. All included datasets use publicly downloadable aggregate human association statistics.

## Access and attribution

NHA000162 is the unrestricted-access GWAS dataset originally reported by Sakaue, Kanai and colleagues from BioBank Japan, UK Biobank and FinnGen. It is distributed by the NBDC Human Database at the Database Division for Life Science, BioData Science Initiative, National Institute of Genetics. The rules in §§5.2.1 and 5.3.1 of the current NBDC Guidelines limit data use to research and development, prohibit reidentification and military or weapons-development use, and call for the latest files. Participants should confirm the accession's current release before running locally. A changed archive digest requires a separate versioned evaluation. Research results may be published subject to the applicable conditions, with the original study, acknowledgement of the provider, and accession. The MedSolve materials contain team-authored questions, code, source URLs, codes and study-level counts. They do not bundle archive contents, expressive source descriptions or individual genetic or clinical records.

## Rebuild the problem registry

Python 3.11 or newer, standard library. From the repository root run the following.

```sh
python scripts/refresh_biobank_sources.py --checked YYYY-MM-DD
python scripts/build_biobank_catalog.py
python tests/test_biobank_replication.py
```

Use the actual date of the repeat review. The first command reads phenotype counts and external cohort labels from the author's manifest, then cross-checks both archive URLs and obtains the Japanese ICD-10 definitions from the NBDC dataset index. The curated endpoint table explicitly selects disease phenotypes. The manifest retains the source spelling alongside localized display names. This release requires at least 100 cases in each population and excludes infections, medication-use/blood traits and comparisons with unresolved duplicate or ambiguous definitions. The Japanese and European metadata must each satisfy cases + controls = total. Published problem IDs are stored in the first column and remain stable when the table is reordered.

## Run one benchmark

Download the two original summary archives linked from its problem. Run the shared script on a participant's computer, using the respective release code (e.g. BC for breast cancer).

```sh
python dist/docs/check-biobank.py BC hum0197.v3.BBJ.BC.v1.zip hum0197.v3.EUR.BC.v1.zip > audit.json
```

The program streams the autosomal members directly from each ZIP. It first freezes one eligible discovery SNP per chromosome. Ties in the reported P value are broken by genomic position and literal REF/ALT. It matches only the exact ordered reference/alternative pair and drops palindromic substitutions. A missing chromosome or missing/ineligible European statistic contributes a P value of 1 to a fixed 22-test Holm correction. It reports 22 chromosome results, both file digests, and the numbers selected, matched and replicated. There is no assumed positive result. No patient rows are used. Downloaded archives can be several GB. Full-data analysis runs on participant resources. The site's unit fixtures check software and do not constitute disease evidence.

[Atlas article](https://doi.org/10.1038/s41588-021-00931-x) · [Phenotype crosswalk](https://pheweb.jp/downloads) · [NHA000162, unrestricted GWAS release](https://humandbs.dbcls.jp/en/dataset/NHA000162) · [NBDC sharing guidelines](https://humandbs.dbcls.jp/en/guidelines/data-sharing-guidelines)
