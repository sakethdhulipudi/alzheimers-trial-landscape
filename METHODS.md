# Alzheimer's trial landscape — cohort construction and name resolution

Working methods note. Every number here was computed from the ClinicalTrials.gov
API v2 records pulled on 2026-12-23; nothing is quoted from memory.

## 1. Cohort

Query: condition `Alzheimer Disease`, study type `INTERVENTIONAL`, phases 1-3.
That returns **1,608** trials with start dates from 1995 to 2027.

The returned set is contaminated, because the registry's condition matching is
generous. Trials were kept only if a condition string named Alzheimer's,
dementia, MCI or a cognitive-impairment term, and no condition named an
off-target disease. Trials failing that test were readmitted if they shared an
intervention with a kept trial, or if the intervention fell in an AD-specific
mechanism class (amyloid, tau, cholinergic).

**Analysis cohort: 1,543 trials. 65 excluded.** The excluded set is dominated by:

- transthyretin (ATTR) amyloidosis programmes - acoramidis, tafamidis,
  revusiran, Fx-1006A, AG10. These match because "amyloid" is shared vocabulary,
  not shared biology.
- COVID-19 vaccine trials run in elderly or dementia cohorts.
- caregiver-support and caregiver-burden studies.
- imaging-only protocols and healthy-volunteer PK studies of non-AD assets.

One readmission is worth naming: the atabecestat phase 3 (NCT02569398) lists its
condition as "Asymptomatic Amyloid-positive" and so names no AD term. It was
initially dropped. It is the same molecule as JNJ-54861911, which appears in
kept trials under that code - the string comparison could not see it. It is now
readmitted on mechanism. Synonymy, not filtering, was the failure.

| phase | trials |
|---|---|
| 1 | 482 |
| 2 | 692 |
| 3 | 369 |

## 2. Attrition rises with phase

Of trials that reached a terminal state (completed, terminated or withdrawn),
the share stopped early rises with phase under every cohort definition tried:

| cohort definition | trials | phase 1 | phase 2 | phase 3 |
|---|---|---|---|---|
| all AD trials (section 1) | 1,543 | 13.5% | 19.8% | 28.9% |
| caregiver trials removed | 1,531 | 13.6% | 20.0% | 29.3% |
| also comorbidity removed | 1,512 | 13.6% | 20.3% | 29.9% |
| core only (no neuropsychiatric, no comorbidity) | 1,412 | 13.6% | 20.3% | **30.7%** |

**Between roughly 29% and 31% of phase 3 Alzheimer's trials do not reach their
endpoint**, against about 14% at phase 1. The figure is quoted as a range because
it depends on a cohort choice (section 9), and tightening the cohort *raises* it:
the trials being removed are smaller academic studies that complete more often
than industry phase 3 programmes do. The direction of that sensitivity is itself
reassuring - the finding does not depend on keeping marginal trials in.

The gradient also holds on the uncleaned 1,608-trial set, before any filtering.

`TERMINATED` and `WITHDRAWN` are registry states, not verdicts. They mix
futility, safety, enrolment failure and business decisions. Separating those
requires the `whyStopped` field, which is not in the search payload and is not
yet collected.

## 3. Why a keyword classifier is not enough

A curated regex over intervention strings assigns a mechanism class to 56.4% of
the cohort. The failures are not random:

| start years | trials | unclassified |
|---|---|---|
| 95-99 | 17 | 29.4% |
| 00-04 | 87 | 33.3% |
| 05-09 | 309 | 40.1% |
| 10-14 | 279 | 30.5% |
| 15-19 | 314 | 38.9% |
| 20-24 | 342 | 56.4% |
| 25-27 | 177 | 62.1% |

Coverage collapses on the recent pipeline, because modern trials register under
company development codes - `SAR448851`, `HT-4253`, `BEY2153`, `SPG302`,
`ONO-2020`. By phase, phase 3 is well covered (20.3% unclassified) and phases 1
and 2 are not (49.4% and 52.0%).

**A mechanism breakdown published off this classifier would be biased toward old,
well-known drugs, and the bias would be invisible in the output.** That is the
reason for stage 4.

## 4. Two-stage name resolution

575 distinct intervention names are *unclassified* by the regex: 54 at phase 3,
327 at phase 2, 194 at phase 1.

Those 575 are only the visibly unsourced part. The regex classified 870 trials by
recognising drug names, and that recognition has the same provenance as the
`AR1001` assist in section 5: the model's own, uncorroborated. Across the cohort
there are roughly 1,430 distinct names, so resolving the 575 gaps would have left
the classified majority resting on recall while the gaps carried ChEMBL IDs - a
provenance column implying a rigour that covered only part of the table.

The scope is therefore every distinct name in a tier, not just the gaps. Phase 3
has **183** distinct drug names, of which 162 were outstanding when the bulk pass
began; section 7 reports that pass. Phases 1 and 2 are not yet done and are
labelled author-classified until they are.

**Stage 1 - ChEMBL.** Look the code name up, then fetch its mechanism. The first
pass did this through an MCP connector one name at a time; section 7 supersedes it
with `resolve_names.py` against the REST API, which is what produced the final
table. Two things make this better than expected: ChEMBL's
synonym table often carries the development code, and the USAN stem frequently
encodes the mechanism outright. `-filam` is defined as "filamin A binders",
`-mesine` as "sigma receptor ligands", `-clidine` as "muscarinic receptor
agonists/antagonists", `-zotan` as "5-HT1A receptor agonists/antagonists".
7 of the first 11 resolutions came from the stem alone.

**Stage 2 - literature.** For names ChEMBL does not carry, PubMed, recording the
PMID and DOI against the mechanism.

### Measured hit rate, first 16 names (connector era, superseded by section 7)

| outcome | n |
|---|---|
| resolved directly by ChEMBL | 11 |
| resolved from literature | 2 |
| resolved only with an unverified assist (see below) | 1 |
| still open | 2 |

ChEMBL's coverage of development codes is real but patchy. It resolved
`LY-2062430`, `SR-57746`, `UE-2343`, `WAL-2014FU`, `COR-388`, `GV-1001` and
`PTI-125`. It returned nothing for `AR1001`, `AGB101`, `ACP-204`, `3APS` or
`ENA713` - a mix of recent and legacy codes, so age alone does not predict it.

### Resolutions that change a trial's class

- `LY2062430` is **solanezumab**. Three phase 3 trials were sitting in
  "unclassified" that belong in anti-amyloid antibody.
- `AGB101` is **extended-release levetiracetam at 220 mg**, aimed at hippocampal
  hyperactivity rather than at amyloid. Its phase 3, HOPE4MCI, missed its primary
  endpoint: CDR-SB difference -0.10, 95% CI -0.85 to 0.58
  (PubMed 38356475, doi:10.1002/trc2.12446). A later imaging paper reports an
  APOE4 non-carrier subgroup effect and carries a published correction
  (doi:10.1002/trc2.70004; correction doi:10.1002/trc2.70131).
- `ACP-204` is a **selective 5-HT2A inverse agonist** for Alzheimer's disease
  psychosis, not a disease-modifying agent
  (PubMed 42208178, doi:10.1016/j.jpet.2026.104932).
- `COR388` is **atuzaginstat**, the gingipain-inhibitor programme built on the
  *P. gingivalis* hypothesis.
- `3APS` and `ENA713` are legacy codes for drugs already in the taxonomy under
  their generic names, so resolving them merges duplicates rather than adding a
  class.

## 5. Provenance rule

Each row of `name_resolution.csv` carries a `source` and a `verified` column.

`AR1001` is recorded as `chembl_via_recall`, `verified = False`. ChEMBL returned
nothing for the code. It resolved only because a candidate generic name was
supplied from the model's own memory and ChEMBL then confirmed *that* name. The
molecule is probably right. "Probably right from memory" is not a source, so the
row stays flagged until a PMID or DOI backs it.

**No row enters this dataset from recall.** ChEMBL, or a DOI, or it stays open.
This costs coverage, and the coverage number is then honest.

## 6. Not done yet

*Written before §§7-14. Items since completed are struck through and
cross-referenced; the rest still stand.*

- **Phases 1 and 2 are not resolved.** Phase 3 is done (section 7); roughly 1,250
  distinct names across phases 1 and 2 are still classified by regex alone, i.e.
  by uncorroborated recognition. Any mechanism breakdown must either restrict
  itself to phase 3 or label the other tiers as author-classified.
- ~~40 phase 3 names remain unresolved~~ **Done in §8:** 30 unresolved, 14 not
  drugs, 6 combinations, after the registry and literature channels.
- ~~`whyStopped` not collected~~ **Done in §§10-12:** collected for all 230
  terminated or withdrawn trials and collapsed to 47 phase 3 and 72 phase 2
  decisions. The attrition rate is now reported as 29-31% across cohort
  definitions (§2), not 28.9%.
- Sponsor strings are unnormalised; Wyeth and Pfizer are still separate rows.
- Trials with no posted results are not distinguished from trials with results.
- Other diagnostic agents are probably still mis-filed as drugs. `XTR006` was
  caught only by reading its protocol title; a code name carries no signal that
  it is a tracer. The 37 unresolved names should each have their protocol title
  checked for this before any count is published.


## 7. Phase 3 name resolution, completed

All **183** distinct drug-name strings in the 369 phase 3 trials were resolved by
`resolve_names.py`, which is in this repository and can be re-run against a later
ChEMBL release. One script produced every row, so the whole tier shares one
method and one provenance vocabulary.

| tier | n | what it means |
|---|---|---|
| `chembl_exact` | 115 | matched a ChEMBL synonym or preferred name exactly |
| `unresolved` | 40 | no corroborated identity; deliberately blank |
| `not_a_drug` | 12 | device, surgery, imaging or assessment mis-filed as a drug |
| `chembl_fuzzy_confirmed` | 11 | full-text hit accepted after a token test |
| `literature_sourced` | 3 | ChEMBL has nothing; mechanism carries a DOI |
| `combination` | 2 | two molecules; components resolved separately |

**97 of 183 rows carry a mechanism statement; 57 carry a PubMed reference.** Of
the 115 exact matches, 54 have a curated mechanism with refs, 40 without, 12 have
only a USAN stem, 5 only an ATC code, and 4 an identity with no mechanism.

### Precedence rule

Curated ChEMBL mechanism > DOI-backed literature > ATC code > USAN stem >
unresolved. A literature row is never discarded because ChEMBL lacks the name:
that absence is *why* the literature was consulted. This had to be stated
explicitly after a first attempt regenerated the tier from the script alone and
silently dropped three DOI-backed rows - `AGB101`, `ACP-204` and
`oligo-mannurarate` - on the reasoning that one method should supersede another.
Supersession is right for two sources of the same kind and wrong across kinds.

USAN stem definitions are kept in `stem_note`, never in `mechanism`, so
`ANAVEX2-73` shows "USAN series: sigma receptor ligands" rather than claiming
that as its pharmacology.

### Resolutions that change a trial's classification

`LY2062430` is solanezumab. `MPC-7869` is tarenflurbil. `LY450139` is
semagacestat. `TRx0237` and `LMTM` are hydromethylthionine. `RVT-101` is
intepirdine. `ATH-1017` is fosgonimeton. `EVP-6124` and `MT-4666` are both
encenicline. `NE3107` is bezisterim. `AC-1204` and `caprylic triglyceride` are
both tricaprilin. `T3D-959` is a PPAR-delta/gamma dual agonist, which the first
pass missed entirely. `buntanetap` and `posiphen` are one molecule under two
names; `xanomeline/trospium` is genuinely two.

### What the precision guard caught

Full-text search is accepted only when the query reappears in the hit's own
synonym list, or survives a token test. Without it the top hits would have
entered the dataset as: `active tdcs` as the alkylating agent canfosfamide;
`deep cervical lymphatic-venous anastomosis` (surgery) as the anticoagulant
desirudin; `neurocognitive testing` as the PDE4 inhibitor zatolmilast; `dha` as
DHA-paclitaxel; `alum` as poison ivy extract.

The guard costs recall, deliberately. `octohydroaminoacridine` is rejected
against OCTAHYDROAMINOACRIDINE SUCCINATE at a string ratio of 0.792, because
admitting it would also admit IMMUNE GLOBULIN INTRAVENOUS PENTETATE for plain
IVIG at 0.847. The false negative was preferred.

### Four bugs found by reading the output

1. **USAN stem definitions used as mechanisms.** `-mantine` is defined as
   "antivirals/antiparkinsonians (adamantane derivatives)"; memantine is an NMDA
   antagonist. Stem definitions name a chemical series.
2. **Mechanisms queried on the wrong key.** ChEMBL attaches curated mechanism to
   the dosed form, which for salt-formulated drugs is the salt, not the parent.
   `molecule_chembl_id` alone returned nothing for memantine, donepezil,
   galantamine, sertraline, quetiapine, citalopram, escitalopram, trazodone,
   pioglitazone, metformin, atorvastatin, pimavanserin and zolpidem. The union
   with `parent_molecule_chembl_id` recovered 15 rows.
3. **Substring matching on short names.** `dha` is a substring of DHA-paclitaxel,
   `alum` of "alum precipitated".
4. **Cross-kind supersession.** Regenerating the tier from one source dropped
   DOI-backed rows that source does not contain (see the precedence rule).

Bug 2 was the dangerous one: a mechanism column 67/162 full reads as sparse
source data rather than a broken query, and it suppressed exactly the drugs a
reader checks first. It was caught only because the memantine row said
"antivirals" and that was visibly wrong.

### What ChEMBL will not corroborate

21 unresolved names were given a candidate canonical name from the model's own
knowledge, then tested by asking whether ChEMBL's record for that candidate lists
the original string among its synonyms. **None of the 21 was confirmed.** ChEMBL's
bupropion record does not list Elontril; its hydromethylthionine record does not
list LMTM. It does carry some development codes - PTI-125, SR-57746, UE-2343,
WAL-2014FU - so coverage is real but partial, and brand names are largely absent.

Several of those guesses are very likely right as chemistry. They are recorded as
unresolved anyway. Their route is the literature, as for AGB101 and ACP-204.


## 8. A third resolution channel: the registry's own synonyms

ClinicalTrials.gov records carry `armsInterventionsModule.interventions[].otherNames`,
a sponsor-supplied synonym list. It was not used in sections 4-7 and it resolves
names ChEMBL has never heard of, because the sponsor registering a trial knows
what its own code name refers to.

Of the 40 names left unresolved after section 7, **12 carried a registry synonym**:

| code name | registry otherNames |
|---|---|
| `XTR006` | `[18F]MK 6240`, Florquinitau |
| `EXV-801` | deramciclane |
| `EXV-802` | Dextromethorphan + EXV-801 |
| `DMB-I` | Latrepirdine, Dimebon |
| `ALZT-OP1a` | Cromolyn |
| `ALZT-OP1b` | Ibuprofen |
| `KarXT` | BMS-986510 |
| `KarX-EC` | BMS-986519, Xanomeline Enteric-coated |
| `Immune Globulin Intravenous` | Gammagard Liquid, KIOVIG |
| `INM-176` | KR-WAP-026 |
| `DHA` | Neuromins |
| `long-chain triglyceride` | sunflower oil + maltodextrin |

Chaining those synonyms into ChEMBL resolved 5 names outright and reclassified 5
more. `XTR006` is confirmed as a tau PET tracer by its own registry synonyms, which
independently corroborates the inference drawn from its protocol title in section 6.
`long-chain triglyceride` is a comparator vehicle, not a therapeutic.

**Only `otherNames` is used, not the sponsor's prose.** The same records carry a
free-text mechanism description, and ALZT-OP1a's reads "mast cell stabilizer,
neuroinflammatory microglial modulator, A-beta oligomerization inhibitor, and
anti-inflammatory". That is a sponsor characterising its own asset in a regulatory
filing. The synonym is a checkable fact; the prose is a claim. ChEMBL's curated
value for cromolyn is "Unknown", and that disagreement is the reason for the rule.

### Channels and their strength

| channel | supplies | provenance |
|---|---|---|
| ClinicalTrials.gov `otherNames` | a factual synonym for a code name | registry-curated |
| ChEMBL | identity, curated mechanism, PubMed refs | strongest for mechanism |
| PubMed | mechanism where ChEMBL has no record | DOI-backed |

They compose: registry supplies the link, ChEMBL the mechanism, so a two-step
resolution rests on two independent sources and on no recall at either step. Rows
resolved this way are tiered `registry_then_chembl` and their `basis` names both
hops.

### Phase 3 after all three channels

| tier | n |
|---|---|
| `chembl_exact` | 115 |
| `unresolved` | 30 |
| `not_a_drug` | 14 |
| `chembl_fuzzy_confirmed` | 10 |
| `combination` | 6 |
| `registry_then_chembl` | 5 |
| `literature_sourced` | 3 |

**107 of 183 names carry a mechanism statement**, up from 82 before the
salt-record fix, 97 before the registry channel and 100 before the fuzzy-tier
mechanism fetch (defect 13, §14). 30 remain unresolved and are left blank.

The fuzzy tier is 10 rather than 11, and combinations 6 rather than 5, because
`zydena + donepezil` was reclassified when defect 12 was found.

## 9. A contamination class not yet checked

`Tylex` resolves to no drug record, and its trial (NCT07323914, Xuanwu Hospital) is
titled "A Clinical Study on the Efficacy of Analgesic Treatments for Chronic Pain".
That is pain management in a population that has Alzheimer's, not a trial of an
Alzheimer's therapeutic. The section 1 filter removes trials whose *condition* is
another disease; it does not remove trials whose *intervention* targets a
comorbidity in an AD population. `Zoplicone` ("Z-Drugs for the Treatment of Sleep
Disorders in Alzheimer's Disease") is the same shape.

Whether those belong depends on the question. For "what has been tried against
Alzheimer's disease" they do not. For "what is prescribed to people with
Alzheimer's" they do. The cohort currently includes them, unexamined and uncounted.


## 10. Caregiver trials: a filter defect, now fixed

Twelve trials survived section 1 whose intervention acts on the caregiver, not on
the person with the disease: "Meditation for Alzheimer Caregivers", "iCare Stress
Management e-Training for Dementia Family Caregivers", "Reducing Family Caregiver
Upset With Disruptive Behavior", and nine more. Section 1 excluded trials whose
*conditions* named caregivers; these name Alzheimer's in conditions and target
caregivers only in the title, so they passed.

They are removed in cohort v3 (`ad_cohort_v3.csv`, 1,531 trials). The subject of
the intervention is a different person from the subject of the disease, so they
cannot belong in a count of Alzheimer's treatments however the other questions are
settled.

## 11. Trial purpose: a cohort choice, not a bug

Every trial now carries a `purpose` read from its protocol title and conditions:

| purpose | trials | what it covers |
|---|---|---|
| `core` | 1,412 | disease modification, cognition, prevention |
| `neuropsychiatric` | 100 | agitation, psychosis, apathy, depression in AD |
| `comorbidity` | 19 | pain, sleep disorders, sleep apnea, falls, delirium |

The boundary between the second and third is the real judgement. Agitation and
psychosis are manifestations *of* Alzheimer's, so trials treating them are
treating the disease. Chronic pain and obstructive sleep apnea are not, so
NCT07323914 ("Analgesic Treatments for Chronic Pain in Patients With Dementia")
is a pain trial conducted in an AD population.

Which belong depends on the question: for "what has been tried against Alzheimer's"
the comorbidity trials do not; for "what is prescribed to people with Alzheimer's"
they do. The column is carried so either analysis can be run, and section 2 reports
the attrition figure under all of them rather than picking one silently.

The `purpose` assignment reads what each protocol title states the trial is for.
That is reading a document rather than recalling a fact, but the category
boundaries are the author's, so it is labelled as such and not as sourced.

## 12. Why phase 3 trials stopped

`whyStopped` was collected for all 230 early-stopped trials in cohort v3. **189
(82.2%) give a reason**; at phase 3 the coverage is 70 of 79 (88.6%).

### The unit of analysis is the decision, not the trial

Reading the text first showed that trial counts over-weight programmes that ran
several parallel trials. One Roche decision on gantenerumab terminated four trials
and 3,526 participants with identical text; one Pfizer decision on bapineuzumab
terminated four more; one Otsuka decision on AVP-786 terminated three. Clustering
on sponsor plus near-identical reason text (ratio >= 0.85), **70 phase 3 trial
terminations collapse to 47 independent decisions**, 15 of which ended more than
one trial.

Clustering on text similarity has the opposite failure: it **under-merges** when
one programme is wound down in stages or described differently across its trials.
Four programmes are split across more than one decision - aducanumab (2),
gantenerumab (3), lanabecestat (2), solanezumab (3). Merging those gives **41
programme-level units**. Both counts are reported below, because neither is simply
right: text-clustering splits a programme that was ended in stages, and drug-merging
collapses genuinely separate read-outs years apart.

| unit of analysis | n | efficacy share of participants | no-reason share |
|---|---|---|---|
| trials | 70 | - | - |
| text-clustered decisions | 47 | 65.5% | 18.4% |
| programme-level units | 41 | 71.3% | 12.5% |

Every figure below is per decision (the 47), with trials and participants carried
along; the programme-level column above shows how much the conclusion moves.

| reason | decisions | trials | participants | % of participants |
|---|---|---|---|---|
| efficacy / futility | 20 | 34 | 30,498 | 65.5% |
| programme ended, no reason given | 7 | 12 | 8,559 | 18.4% |
| safety / benefit-risk | 5 | 7 | 5,095 | 10.9% |
| reason not in this field | 2 | 4 | 1,037 | 2.2% |
| operational / administrative | 6 | 6 | 987 | 2.1% |
| enrolment | 6 | 6 | 247 | 0.5% |
| programme objectives met | 1 | 1 | 139 | 0.3% |

**Efficacy is the main cause: 43% of decisions and 66% of participants.** The
futility analyses are named and dated in the text - solanezumab EXPEDITION, Takeda,
AstraZeneca lanabecestat, Biogen aducanumab, Roche crenezumab and gantenerumab,
Lilly, vTv azeliragon, Eisai E2609, Intra-Cellular, Axovant intepirdine.

**Safety stopped five decisions**, including the only two with a named mechanism of
harm: atabecestat for liver-enzyme elevations (NCT02569398) and a Janssen trial
halted by its DSMB over "a pre-specified imbalance of deaths between treatment
groups" (NCT00679627, 2,051 participants).

**Enrolment is a minor cause at phase 3** - 6 decisions and 247 participants, all
small academic studies. It is not what ends large programmes.

### What the field does not say

Seven decisions covering **12 trials and 8,559 participants** state no reason:
Biogen "Sponsor's Decision" (2,723 participants), Filana "Sponsor decision"
(2,206), Myrexis "has discontinued the development of Flurizan" (1,800), Otsuka
"the AVP-786 program was discontinued" (1,622), Alzheon "Sponsor business decision"
(163), Janssen "a change in the strategic direction of the company" (33), GE
Healthcare "Changed focus of the program" (12).

Those are outcomes, not reasons. A further 2 decisions (4 trials, 1,037
participants) point at a free-text field this analysis has not fetched.

**So between an eighth and a fifth of phase 3 participants were in trials whose
sponsor ended them without stating why** - 12.5% at programme level, 18.4% at
decision level.

One of those is instructive. Biogen's "Sponsor's Decision" (2 trials, 2,723
participants, 2020 and 2022 starts) concerns aducanumab, and a *sibling* decision
in this same dataset - on aducanumab trials that started in 2015 - states "discontinued
based on futility analysis done and not based on safety concerns". The reason is on
record; it is simply absent from the field for the later trials. So "no reason given"
is a statement about the registry field, not about whether the reason is knowable,
and the honest reading of the opacity is the lower 12.5%. That is the ceiling on what this field can establish:
the efficacy share is a share of the *disclosed* reasons, and the undisclosed
group is not a random sample of the rest - a sponsor with an unflattering reason
has the most incentive to leave the field blank. The true efficacy share is
therefore a lower bound at best.

### Provenance of this section

`whyStopped` is sponsor-authored free text with no controlled vocabulary, so every
category here is the author's reading of that text, not a sourced classification
like a ChEMBL mechanism. `phase3_stop_decisions.csv` carries the verbatim text
beside every assignment so each one can be checked. Categories were corrected
twice after reading the assignments against their text: "recruitment was stopped"
had been read as an enrolment failure when it describes a consequence of a
programme ending, and two gantenerumab decisions and one sponsor typo ("did't
meet") had fallen through to unclassified.


## 13. Phase 2 against phase 3: where does this field detect failure?

The same decision-level collapse was applied to phase 2 (73 reasons, 72 decisions;
text clustering merges almost nothing at phase 2, because phase 2 trials are not
run in parallel sets the way phase 3 programmes are).

Comparing the two needed one new distinction that phase 3 alone had hidden. A
trial can be stopped by **its own** read-out, or as **collateral** from a sibling
or parent study's read-out - an open-label extension killed by the pivotal trial
it extends, a feeder study killed when the trial it feeds stops. Applying that
split to both phases moves ten of phase 3's twenty efficacy decisions into
collateral, including the Roche gantenerumab wind-down (4 trials), Pfizer's
bapineuzumab decision (4 trials), the AstraZeneca feeder study, the Axovant
lead-in, and GSK's "preliminary parent study results".

### Terminations per 100 trials started

Shares of terminations are not rates, so these are over the trials *started* in
each phase (cohort v3: 684 phase 2, 366 phase 3).

| reason | phase 2 | phase 3 |
|---|---|---|
| collateral: another study's read-out | 1.61 | **5.46** |
| own futility / lack of efficacy | 1.90 | **3.83** |
| no reason given | 1.46 | 3.28 |
| safety / benefit-risk | 0.73 | 1.91 |
| operational / administrative | 2.05 | 1.64 |
| enrolment | 1.32 | 1.64 |
| sponsor ran out of money or closed | 1.02 | **0.00** |
| COVID disruption | 0.44 | 0.00 |

### Two patterns, neither significant

Both of the following were written up as findings on first pass and then failed
significance testing. They are kept, with their tests, because the direction is
worth recording and the failure is worth recording more.

**Phase 2 may not be where this field detects failure - but the data cannot
establish it.** Own-futility terminations per 100 trials started run 1.90 at
phase 2 against 3.83 at phase 3, a ratio of 2.0x. Era-matched to 2000-2019 starts,
where everything has had at least six years to fail, 2.63 against 5.51, a ratio of
2.1x. The direction survives era-matching, but the counts are small and the
intervals overlap:

| | trials | rate per 100 | 95% CI | |
|---|---|---|---|---|
| phase 2, 2000-2019 | 11 / 419 | 2.63 | 1.40 - 4.50 | |
| phase 3, 2000-2019 | 13 / 236 | 5.51 | 3.12 - 8.98 | Fisher p = 0.081 |

**p = 0.081 all years, p = 0.067 era-matched. Not significant at any conventional
threshold.** A doubling of the rate is consistent with the data and so is no
difference at all. This is a hypothesis worth testing on a larger registry pull -
all indications, not just Alzheimer's - not a result.

**The "collateral exceeds own read-out" claim was circular.** At trial level phase
3 shows 20 collateral against 14 own. At *decision* level it is 10 against 10,
exactly even. The trial-level excess exists because collateral decisions terminate
more trials each - which is what collateral means. Counting trials to show that
collateral affects more trials restates the definition. Binomial p for 20 of 34 is
0.392 in any case.

What does survive is the descriptive point that motivated the split: **ten of
phase 3's twenty efficacy decisions were triggered by another study's read-out**,
so the 70 phase 3 terminations represent fewer than 70 independent drug failures.
That is a statement about structure, not a rate comparison, and it needs no test.

**Sponsor insolvency is a phase 2 phenomenon, probably.** Seven decisions at phase
2 ("company dissolved", "company closure", "funding ran out"), zero at phase 3:
1.02 per 100 against 0.00. But zero of 366 is consistent with a true rate as high
as 0.68 per 100, and Fisher p = 0.103. The earlier draft of this section said
"companies that reach phase 3 do not run out of money mid-trial; companies that do
not, do". That sentence asserts a mechanism from a null result and has been
removed.

### Provenance

As in section 12, the categories are the author's reading of sponsor free text.
`phase2_stop_decisions.csv` and `phase3_stop_decisions.csv` carry the verbatim
text beside every assignment. Four phase 2 assignments were corrected after reading
them against their text, including one trial whose stated reason is that its PET
tracer had "limited blood-brain barrier permeation" and which the classifier had
filed under COVID because the sponsor mentioned supply-chain disruption in the same
sentence.

One entry is worth naming for anyone coming to this from the TREM2 side: the
Alector trial NCT05744401 (197 participants) was terminated because "parent study
failed to meet the primary endpoint and there were no treatment effects that
favored AL002 on secondary clinical and functional endpoints" - the anti-TREM2
agonist antibody programme, ended as collateral from its own pivotal read-out.


## 14. Why there is no mechanism landscape in this document

The resolution table carries a curated mechanism for 107 of 183 phase 3 names. The
obvious next step is to group those into target classes and report what the phase 3
pipeline consists of. I built the join (316 of 366 trials match a resolved name; 218
carry a mechanism) and then did not publish the breakdown, for two reasons found by
reading the mechanism strings rather than by any check failing.

**Curation is thinnest where the science is newest.** Every phase 3 agent in this
cohort whose mechanism is novel or antibody-mediated resolved to a confirmed identity
with an empty mechanism field: TRx0237 (hydromethylthionine), E2814 (etalanetug),
GV1001 (tertomotide), ANAVEX2-73 (blarcamesine), Xanamem (emestedastat), COR388
(atuzaginstat). Verubecestat, semagacestat and tramiprosate -- older small molecules
against well-characterised targets -- all carry curated mechanisms with PubMed refs.
A breakdown built on this field would report **zero tau-directed phase 3 programmes**,
no sigma-receptor programme and no gingipain programme. TauRx ran a large phase 3 on
TRx0237. The gap is in the resource, not the field.

**A curated mechanism is the molecule's pharmacology, not its rationale in this
indication.** ChEMBL gives albumin "Bilirubin sequestering agent" -- correct for the
molecule, irrelevant to AMBAR, where albumin is the replacement fluid in plasma
exchange intended to shift plasma amyloid-beta. Rifampin returns "Bacterial
DNA-directed RNA polymerase inhibitor"; nilotinib returns "Bcr/Abl fusion protein
inhibitor". Both are in AD trials for reasons unrelated to those mechanisms. Grouping
by this field files repurposed drugs under the indication they were developed for,
which is the opposite of informative, and repurposed drugs are a large share of this
pipeline.

Either bias alone would make the breakdown misleading. Together they bias it in a
consistent direction: toward a tidy picture of a pipeline that is mostly amyloid and
neurotransmitters, with the novel and the repurposed both vanishing. That picture
would look more authoritative than the regex classification it replaced while being
wrong in a way a reader could not detect.

What the field does support is the narrower claim it was built for: **identity**. 115
names resolved exactly, 11 by confirmed fuzzy match, 5 via the registry, 3 from
literature. That is what lets `LY2062430` be recognised as solanezumab and `AGB101`
as levetiracetam ER. Mechanism, where present, is a sourced attribute of the molecule
and is recorded as such -- not as a classification axis.

### Two further defects, found in this section's work

12. **Combination detection keyed on `/` only.** `zydena + donepezil or` resolved to
    donepezil alone, silently dropping udenafil. Six other conjunction queries were
    already unresolved so lost nothing. Corrected to `combination`.
13. **Fuzzy-tier rows never had a mechanism fetched.** 11 rows had a canonical name
    and no mechanism lookup. Re-querying by canonical name recovered 8, including
    nilotinib and perphenazine -- and surfaced the albumin problem above.
