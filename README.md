# Alzheimer's trial landscape

What the Alzheimer's clinical trial record actually contains, built from primary
sources rather than from review articles: **1,531 interventional trials** from
ClinicalTrials.gov, with phase 3 drug names resolved to molecular identity through
ChEMBL and PubMed, and early terminations read back to the decisions behind them.

Every number in this repository was computed from API records pulled on 2026-12-23.
Nothing is quoted from memory. [`METHODS.md`](METHODS.md) documents the construction
in full, including the parts that failed.

## What holds

**Attrition rises with phase, and the gradient is robust.** Of trials reaching a
terminal state, the share stopped early:

![Attrition by phase](attrition_by_phase.png)

*Error bars are Jeffreys 95% intervals. Counts under each phase are stopped/terminal
for the full cohort. The three definitions plotted are the ones reproducible from
`data/ad_trial_cohort.csv`; the fourth row below (1,543 trials) predates the removal of
12 caregiver-support trials and is kept in the table as a record of the sensitivity check.
Phase 1 and phase 3 intervals are separated under all three definitions; phase 1 and
phase 2 overlap slightly.*


| cohort definition | trials | phase 1 | phase 2 | phase 3 |
|---|---|---|---|---|
| all AD trials | 1,543 | 13.5% | 19.8% | 28.9% |
| caregiver trials removed | 1,531 | 13.6% | 20.0% | 29.3% |
| also comorbidity removed | 1,512 | 13.6% | 20.3% | 29.9% |
| core only | 1,412 | 13.6% | 20.3% | **30.7%** |

Roughly **29–31% of phase 3 Alzheimer's trials never reach their endpoint**, against
about 14% at phase 1. Tightening the cohort raises the figure rather than lowering
it, so the result does not depend on keeping marginal trials in. It also holds on the
unfiltered 1,608-trial set.

**70 phase 3 terminations are 47 decisions, not 70 failures.** Fifteen decisions
stopped more than one trial each — Roche's gantenerumab programme accounts for 4
trials and 3,526 participants, Pfizer's bapineuzumab for 4 trials and 2,693. Collapsed
further to the programme level, 41 units. Ten of the twenty phase 3 efficacy
terminations were triggered by *another study's* read-out, so the count of trials
badly overstates the count of independent drug failures.

**Registry stop reasons are more complete than expected.** 189 of 230 terminated or
withdrawn trials give a reason (82.2%); at phase 3, 70 of 79 (88.6%). Among phase 3
decisions: efficacy or futility 20 (65.5% of affected participants), safety 5,
operational 6, enrolment 6, no reason given 7.

That last category shrinks on inspection. Biogen's aducanumab trials are filed as
"Sponsor's Decision" (2,723 participants), while a sibling decision in the same
programme states it was made on futility analysis. "No reason given" describes the
registry field, not the knowable world.

**183 distinct phase 3 drug names resolved**, 115 exactly, through three channels in
precedence order: ClinicalTrials.gov `otherNames` → ChEMBL → PubMed. Resolutions that
change a trial's classification include `LY2062430` = solanezumab, `MPC-7869` =
tarenflurbil, `RVT-101` = intepirdine, `COR388` = atuzaginstat, and `AGB101` =
extended-release levetiracetam 220 mg, whose phase 3 missed its primary endpoint
(CDR-SB −0.10, 95% CI −0.85 to 0.58, [doi:10.1002/trc2.12446](https://doi.org/10.1002/trc2.12446)).

## What does not hold

Kept here deliberately, because the retractions were the most useful part of building it.

- **"Phase 2 is not where this field detects failure."** The point estimate is a
  2× difference in futility terminations (1.90 vs 3.83 per 100; era-matched 2.63 vs
  5.51), but Fisher p = 0.067 and p = 0.081. Not significant. A hypothesis for a
  larger multi-indication pull, not a finding.
- **"Collateral terminations exceed own-readout terminations."** At decision level
  it is 10 versus 10. The trial-level excess (20 vs 14) exists only because collateral
  decisions stop more trials each — which is the definition of collateral, not
  evidence about it.
- **No mechanism breakdown.** ChEMBL carries no mechanism for any tau-directed phase 3
  agent, and returns a repurposed drug's *original* pharmacology (albumin as a
  bilirubin sequestrant, nilotinib as a Bcr/Abl inhibitor). Both biases point the same
  way: toward a tidy picture that is undetectably wrong. §14 of `METHODS.md`.

Thirteen defects were found and fixed during construction, every one by reading output
rather than by a check firing. They are listed in `METHODS.md` because the pattern in
them is more instructive than any single fix.

## Files

| file | rows | contents |
|---|---|---|
| [`METHODS.md`](METHODS.md) | — | Full construction record, 14 sections, including every defect and retraction |
| [`resolve_names.py`](resolve_names.py) | — | Standalone name resolver against the ChEMBL REST API. Precision over recall: a wrong molecule attached to a trial is worse than an unresolved one |
| `data/ad_trial_cohort.csv` | 1,531 | The analysis cohort, 26 columns |
| `data/phase3_resolution.csv` | 183 | Phase 3 names → ChEMBL ID, canonical name, mechanism, PMIDs, ATC, provenance tier |
| `data/phase3_stop_decisions.csv` | 47 | Phase 3 terminations collapsed to decisions |
| `data/phase2_stop_decisions.csv` | 72 | Phase 2 terminations collapsed to decisions |
| `data/why_stopped.csv` | 230 | Verbatim `whyStopped` text for every terminated or withdrawn trial, with phase — the basis for the decision tables |
| `data/trial_purpose.csv` | 1,543 | Purpose classification (core / neuropsychiatric / comorbidity / caregiver) |

## Reproducing the name resolution

```bash
printf '%s\n' LY2062430 COR388 AGB101 > names.txt
python3 resolve_names.py names.txt out.csv
```

Hits the public ChEMBL REST API at ~3 requests/second with backoff on 429 and 5xx.
No API key required.

## Sources and licensing

- **ClinicalTrials.gov** API v2 — US government work, public domain
- **ChEMBL** v34 (EMBL-EBI) — [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/)
- **PubMed / PubMed Central** (NLM) — cited by PMID and DOI throughout

Analysis code in this repository is MIT licensed. Derived tables containing ChEMBL
fields inherit CC BY-SA 3.0.
