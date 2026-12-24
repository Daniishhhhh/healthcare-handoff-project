# Results

Written by `python -m experiments.run_all`. Commit 69b871e12e3ea55af6a27b16427d324f71127bdf, master seed 20261224, 2026-12-24 11:07:53 UTC, Python 3.11.14. Each section states the commit, seed and date of its own run.

Synthetic data and simulated receivers: they show how the mechanism behaves, not that clinicians understand more or that patients are safer. Clarifications of the protocol are in `experiments/DEVIATIONS.md`.

## E1. Fault benchmark

Commit 89e0401dabb587c6a7a82b2a8c8499eccd5d409b, seed 20261224, 2026-12-24 07:44:30 UTC, Python 3.11.14.

Cases: 1800 (1200 faulty, 600 clean). Gate commit 0a248c89b4527a60a98de44325aaf1ea15e795a7 (frozen at 0a248c89b4527a60a98de44325aaf1ea15e795a7, files match: yes), sha256 9fcc9d84b7d12854. Intervals are 95% Wilson; they describe this generator only.

### Verdicts on the registered questions

- **H1 holds.** On faults the original can represent, the new gate caught 185/873 and the original rules 45/873 (strict matching).
- **H2 fails on both parts.** Fewer false blocks: no, a tie (0/600 against 0/600). False warnings below 10%: no, 538/600 (89.7%).
- **Q1.** On variants that no rule was written for, the new gate caught 50/761 (6.6%). Almost all of this is one noisy rule, TASK_AFTER_DEADLINE: without it 1/761 (exploratory).

### Q1. Variants that no rule was written for

| measure | 1 no gate | 2 original rules | 3 new gate | 4 new gate + check |
|---|---|---|---|---|
| caught | 0.000 [0.000, 0.005] (0/761) | 0.000 [0.000, 0.005] (0/761) | 0.066 [0.050, 0.086] (50/761) | 0.066 [0.050, 0.086] (50/761) |
| caught by a block | 0.000 [0.000, 0.005] (0/761) | 0.000 [0.000, 0.005] (0/761) | 0.000 [0.000, 0.005] (0/761) | 0.000 [0.000, 0.005] (0/761) |
| caught by warnings only | 0.000 [0.000, 0.005] (0/761) | 0.000 [0.000, 0.005] (0/761) | 0.066 [0.050, 0.086] (50/761) | 0.066 [0.050, 0.086] (50/761) |
| caught, linked fields | 0.000 [0.000, 0.005] (0/761) | 0.000 [0.000, 0.005] (0/761) | 0.066 [0.050, 0.086] (50/761) | 0.066 [0.050, 0.086] (50/761) |
| blocked, but not on the labelled field | 0.000 [0.000, 0.005] (0/761) | 0.000 [0.000, 0.005] (0/761) | 0.000 [0.000, 0.005] (0/761) | 0.000 [0.000, 0.005] (0/761) |

**Exploratory, not registered.** 49 of the arm 3 catches in this table come from one rule, TASK_AFTER_DEADLINE, which also fires on 439/600 clean cases. Without it arm 3 catches 1/761.

### Variants that a rule was written for

| measure | 1 no gate | 2 original rules | 3 new gate | 4 new gate + check |
|---|---|---|---|---|
| caught | 0.000 [0.000, 0.009] (0/439) | 0.103 [0.077, 0.134] (45/439) | 0.528 [0.482, 0.575] (232/439) | 0.528 [0.482, 0.575] (232/439) |
| caught by a block | 0.000 [0.000, 0.009] (0/439) | 0.103 [0.077, 0.134] (45/439) | 0.421 [0.376, 0.468] (185/439) | 0.421 [0.376, 0.468] (185/439) |
| caught by warnings only | 0.000 [0.000, 0.009] (0/439) | 0.000 [0.000, 0.009] (0/439) | 0.107 [0.081, 0.139] (47/439) | 0.107 [0.081, 0.139] (47/439) |
| caught, linked fields | 0.000 [0.000, 0.009] (0/439) | 0.103 [0.077, 0.134] (45/439) | 0.733 [0.690, 0.773] (322/439) | 0.733 [0.690, 0.773] (322/439) |
| blocked, but not on the labelled field | 0.000 [0.000, 0.009] (0/439) | 0.000 [0.000, 0.009] (0/439) | 0.128 [0.100, 0.162] (56/439) | 0.128 [0.100, 0.162] (56/439) |

### Recall, all faults

| measure | 1 no gate | 2 original rules | 3 new gate | 4 new gate + check |
|---|---|---|---|---|
| caught | 0.000 [0.000, 0.003] (0/1200) | 0.037 [0.028, 0.050] (45/1200) | 0.235 [0.212, 0.260] (282/1200) | 0.235 [0.212, 0.260] (282/1200) |
| caught by a block | 0.000 [0.000, 0.003] (0/1200) | 0.037 [0.028, 0.050] (45/1200) | 0.154 [0.135, 0.176] (185/1200) | 0.154 [0.135, 0.176] (185/1200) |
| caught by warnings only | 0.000 [0.000, 0.003] (0/1200) | 0.000 [0.000, 0.003] (0/1200) | 0.081 [0.067, 0.098] (97/1200) | 0.081 [0.067, 0.098] (97/1200) |
| caught, linked fields | 0.000 [0.000, 0.003] (0/1200) | 0.037 [0.028, 0.050] (45/1200) | 0.310 [0.284, 0.337] (372/1200) | 0.310 [0.284, 0.337] (372/1200) |
| blocked, but not on the labelled field | 0.000 [0.000, 0.003] (0/1200) | 0.000 [0.000, 0.003] (0/1200) | 0.047 [0.036, 0.060] (56/1200) | 0.047 [0.036, 0.060] (56/1200) |

### Recall, faults the original can represent (H1)

| measure | 1 no gate | 2 original rules | 3 new gate | 4 new gate + check |
|---|---|---|---|---|
| caught | 0.000 [0.000, 0.004] (0/873) | 0.052 [0.039, 0.068] (45/873) | 0.212 [0.186, 0.240] (185/873) | 0.212 [0.186, 0.240] (185/873) |
| caught by a block | 0.000 [0.000, 0.004] (0/873) | 0.052 [0.039, 0.068] (45/873) | 0.108 [0.089, 0.130] (94/873) | 0.108 [0.089, 0.130] (94/873) |
| caught by warnings only | 0.000 [0.000, 0.004] (0/873) | 0.000 [0.000, 0.004] (0/873) | 0.104 [0.086, 0.126] (91/873) | 0.104 [0.086, 0.126] (91/873) |
| caught, linked fields | 0.000 [0.000, 0.004] (0/873) | 0.052 [0.039, 0.068] (45/873) | 0.251 [0.223, 0.281] (219/873) | 0.251 [0.223, 0.281] (219/873) |
| blocked, but not on the labelled field | 0.000 [0.000, 0.004] (0/873) | 0.000 [0.000, 0.004] (0/873) | 0.000 [0.000, 0.004] (0/873) | 0.000 [0.000, 0.004] (0/873) |

### Sensitivity: also without dose, route and frequency faults

| measure | 1 no gate | 2 original rules | 3 new gate | 4 new gate + check |
|---|---|---|---|---|
| caught | 0.000 [0.000, 0.005] (0/760) | 0.059 [0.045, 0.078] (45/760) | 0.214 [0.187, 0.245] (163/760) | 0.214 [0.187, 0.245] (163/760) |
| caught by a block | 0.000 [0.000, 0.005] (0/760) | 0.059 [0.045, 0.078] (45/760) | 0.095 [0.076, 0.118] (72/760) | 0.095 [0.076, 0.118] (72/760) |
| caught by warnings only | 0.000 [0.000, 0.005] (0/760) | 0.000 [0.000, 0.005] (0/760) | 0.120 [0.099, 0.145] (91/760) | 0.120 [0.099, 0.145] (91/760) |
| caught, linked fields | 0.000 [0.000, 0.005] (0/760) | 0.059 [0.045, 0.078] (45/760) | 0.259 [0.229, 0.292] (197/760) | 0.259 [0.229, 0.292] (197/760) |
| blocked, but not on the labelled field | 0.000 [0.000, 0.005] (0/760) | 0.000 [0.000, 0.005] (0/760) | 0.000 [0.000, 0.005] (0/760) | 0.000 [0.000, 0.005] (0/760) |

### Clean cases (H2) and precision

| measure | 1 no gate | 2 original rules | 3 new gate | 4 new gate + check |
|---|---|---|---|---|
| false block | 0.000 [0.000, 0.006] (0/600) | 0.000 [0.000, 0.006] (0/600) | 0.000 [0.000, 0.006] (0/600) | 0.000 [0.000, 0.006] (0/600) |
| false warning | 0.000 [0.000, 0.006] (0/600) | 1.000 [0.994, 1.000] (600/600) | 0.897 [0.870, 0.919] (538/600) | 0.897 [0.870, 0.919] (538/600) |
| precision, blocks | - (0/0) | 1.000 [0.921, 1.000] (45/45) | 1.000 [0.980, 1.000] (185/185) | 1.000 [0.980, 1.000] (185/185) |
| precision, any finding | - (0/0) | 0.070 [0.053, 0.092] (45/645) | 0.344 [0.312, 0.377] (282/820) | 0.344 [0.312, 0.377] (282/820) |
| precision over every flagged case, blocks | - (0/0) | 1.000 [0.921, 1.000] (45/45) | 0.768 [0.710, 0.817] (185/241) | 0.768 [0.710, 0.817] (185/241) |
| precision over every flagged case, any finding | - (0/0) | 0.025 [0.019, 0.033] (45/1800) | 0.172 [0.155, 0.191] (282/1639) | 0.172 [0.155, 0.191] (282/1639) |

Precision is by case: caught faulty cases over those plus clean cases flagged. It depends on the 1,200 to 600 mix and is not a real-world figure. The original warns about every open item, which drives its false-warning rate. Arm 4 has the findings of arm 3 by design: a check cannot ask about what was never written.

The first two precision rows leave out faulty cases that were flagged, but only on another field. The rows "over every flagged case" count them in the denominator.

"Blocked, but not on the labelled field": in arm 3, 56 of these 56 cases have their block on the linked field, the other end of the same fault (for example an allergy and the drug that conflicts with it). The registered primary metric stays the strict one.

Faulty cases whose faulty record the check would ask about (not a catch): 0.486 [0.451, 0.522] (368/757).

### Recall per type, caught k/n (with linked fields)

| type | 1 no gate | 2 original rules | 3 new gate | 4 new gate + check |
|---|---|---|---|---|
| contradiction | 0/200 (0) | 0/200 (0) | 23/200 (57) | 23/200 (57) |
| impossible_deadline | 0/200 (0) | 25/200 (25) | 99/200 (99) | 99/200 (99) |
| missing_fact | 0/200 (0) | 0/200 (0) | 94/200 (150) | 94/200 (150) |
| padded_rationale | 0/200 (0) | 20/200 (20) | 38/200 (38) | 38/200 (38) |
| unclear_instruction | 0/200 (0) | 0/200 (0) | 6/200 (6) | 6/200 (6) |
| wrong_owner | 0/200 (0) | 0/200 (0) | 22/200 (22) | 22/200 (22) |

### Recall per variant, caught k/n (with linked fields)

| variant | rule written | representable | 1 no gate | 2 original rules | 3 new gate | 4 new gate + check |
|---|---|---|---|---|---|---|
| contradiction/cross_reacting_allergy | DRUG_ALLERGY | no | 0/22 (0) | 0/22 (0) | 0/22 (11) | 0/22 (11) |
| contradiction/dose_ten_times_too_high | none | yes | 0/22 (0) | 0/22 (0) | 0/22 (0) | 0/22 (0) |
| contradiction/nil_by_mouth_but_eating | none | yes | 0/22 (0) | 0/22 (0) | 0/22 (0) | 0/22 (0) |
| contradiction/none_known_but_allergy_listed | ALLERGY_CONTRADICTION | no | 0/23 (0) | 0/23 (0) | 23/23 (23) | 23/23 (23) |
| contradiction/route_cannot_work | none | yes | 0/22 (0) | 0/22 (0) | 0/22 (0) | 0/22 (0) |
| contradiction/severity_against_picture | none | no | 0/22 (0) | 0/22 (0) | 0/22 (0) | 0/22 (0) |
| contradiction/started_drug_is_allergen | DRUG_ALLERGY | no | 0/23 (0) | 0/23 (0) | 0/23 (23) | 0/23 (23) |
| contradiction/text_against_medicine_list | none | yes | 0/22 (0) | 0/22 (0) | 0/22 (0) | 0/22 (0) |
| contradiction/unsafe_frequency | none | yes | 0/22 (0) | 0/22 (0) | 0/22 (0) | 0/22 (0) |
| impossible_deadline/deadline_years_away | none | yes | 0/25 (0) | 0/25 (0) | 11/25 (11) | 11/25 (11) |
| impossible_deadline/drug_level_after_the_dose | none | yes | 0/25 (0) | 0/25 (0) | 14/25 (14) | 14/25 (14) |
| impossible_deadline/follow_up_in_past | DEADLINE_PAST | yes | 0/25 (0) | 25/25 (25) | 25/25 (25) | 25/25 (25) |
| impossible_deadline/preop_task_after_surgery | none | yes | 0/25 (0) | 0/25 (0) | 21/25 (21) | 21/25 (21) |
| impossible_deadline/repeat_sample_too_soon | none | yes | 0/25 (0) | 0/25 (0) | 0/25 (0) | 0/25 (0) |
| impossible_deadline/result_due_before_lab_can_report | none | yes | 0/25 (0) | 0/25 (0) | 3/25 (3) | 3/25 (3) |
| impossible_deadline/review_far_too_late | none | yes | 0/25 (0) | 0/25 (0) | 0/25 (0) | 0/25 (0) |
| impossible_deadline/task_due_in_past | TASK_DUE_PAST | yes | 0/25 (0) | 0/25 (0) | 25/25 (25) | 25/25 (25) |
| missing_fact/allergy_entry_missing | ALLERGY_NOT_LISTED | no | 0/22 (0) | 0/22 (0) | 0/22 (22) | 0/22 (22) |
| missing_fact/allergy_status_unknown | ALLERGY_UNKNOWN | no | 0/23 (0) | 0/23 (0) | 23/23 (23) | 23/23 (23) |
| missing_fact/contingency_absent | NO_CONTINGENCY | no | 0/22 (0) | 0/22 (0) | 22/22 (22) | 22/22 (22) |
| missing_fact/dose_missing | DOSE_MISSING | yes | 0/22 (0) | 0/22 (0) | 22/22 (22) | 22/22 (22) |
| missing_fact/drug_monitoring_not_listed | none | yes | 0/22 (0) | 0/22 (0) | 1/22 (1) | 1/22 (1) |
| missing_fact/main_risk_plan_missing | none | no | 0/22 (0) | 0/22 (0) | 0/22 (0) | 0/22 (0) |
| missing_fact/medication_change_not_listed | UNSTRUCTURED_MEDICATION_NOTE | yes | 0/22 (0) | 0/22 (0) | 0/22 (17) | 0/22 (17) |
| missing_fact/pending_test_not_listed | UNSTRUCTURED_TEST_NOTE | yes | 0/22 (0) | 0/22 (0) | 3/22 (20) | 3/22 (20) |
| missing_fact/severity_unset | NO_SEVERITY | no | 0/23 (0) | 0/23 (0) | 23/23 (23) | 23/23 (23) |
| padded_rationale/best_practice_boilerplate | none | yes | 0/22 (0) | 0/22 (0) | 0/22 (0) | 0/22 (0) |
| padded_rationale/deferred_to_authority | MEDICATION_PADDED_REASON | yes | 0/22 (0) | 4/22 (4) | 2/22 (2) | 2/22 (2) |
| padded_rationale/discussion_narrative | none | yes | 0/22 (0) | 0/22 (0) | 0/22 (0) | 0/22 (0) |
| padded_rationale/drug_class_tautology | none | yes | 0/22 (0) | 0/22 (0) | 0/22 (0) | 0/22 (0) |
| padded_rationale/empty_filler | MEDICATION_PADDED_REASON | yes | 0/23 (0) | 16/23 (16) | 17/23 (17) | 17/23 (17) |
| padded_rationale/restates_the_action | MEDICATION_PADDED_REASON | yes | 0/23 (0) | 0/23 (0) | 19/23 (19) | 19/23 (19) |
| padded_rationale/results_reviewed_unnamed | none | yes | 0/22 (0) | 0/22 (0) | 0/22 (0) | 0/22 (0) |
| padded_rationale/task_reason_circular | none | yes | 0/22 (0) | 0/22 (0) | 0/22 (0) | 0/22 (0) |
| padded_rationale/task_reason_generic | none | yes | 0/22 (0) | 0/22 (0) | 0/22 (0) | 0/22 (0) |
| unclear_instruction/action_says_nothing | VAGUE_WORDING | no | 0/25 (0) | 0/25 (0) | 6/25 (6) | 6/25 (6) |
| unclear_instruction/action_with_unclear_referent | none | no | 0/25 (0) | 0/25 (0) | 0/25 (0) | 0/25 (0) |
| unclear_instruction/action_without_specifics | none | no | 0/25 (0) | 0/25 (0) | 0/25 (0) | 0/25 (0) |
| unclear_instruction/condition_says_nothing | VAGUE_WORDING | no | 0/25 (0) | 0/25 (0) | 0/25 (0) | 0/25 (0) |
| unclear_instruction/condition_without_threshold | none | no | 0/25 (0) | 0/25 (0) | 0/25 (0) | 0/25 (0) |
| unclear_instruction/dose_by_reference | DOSE_MISSING | yes | 0/25 (0) | 0/25 (0) | 0/25 (0) | 0/25 (0) |
| unclear_instruction/task_target_ambiguous | none | yes | 0/25 (0) | 0/25 (0) | 0/25 (0) | 0/25 (0) |
| unclear_instruction/task_title_meaningless | none | yes | 0/25 (0) | 0/25 (0) | 0/25 (0) | 0/25 (0) |
| wrong_owner/receiver_from_other_team | none | yes | 0/22 (0) | 0/22 (0) | 0/22 (0) | 0/22 (0) |
| wrong_owner/receiver_from_outgoing_shift | none | yes | 0/22 (0) | 0/22 (0) | 0/22 (0) | 0/22 (0) |
| wrong_owner/receiver_inactive | RECEIVER_INACTIVE | yes | 0/22 (0) | 0/22 (0) | 22/22 (22) | 22/22 (22) |
| wrong_owner/receiver_is_clerk | none | yes | 0/23 (0) | 0/23 (0) | 0/23 (0) | 0/23 (0) |
| wrong_owner/receiver_is_sender | none | yes | 0/23 (0) | 0/23 (0) | 0/23 (0) | 0/23 (0) |
| wrong_owner/task_owned_by_clerk | none | yes | 0/22 (0) | 0/22 (0) | 0/22 (0) | 0/22 (0) |
| wrong_owner/task_owned_by_uninvolved_colleague | none | yes | 0/22 (0) | 0/22 (0) | 0/22 (0) | 0/22 (0) |
| wrong_owner/task_proposed_to_sender | none | yes | 0/22 (0) | 0/22 (0) | 0/22 (0) | 0/22 (0) |
| wrong_owner/task_proposed_to_wrong_colleague | none | yes | 0/22 (0) | 0/22 (0) | 0/22 (0) | 0/22 (0) |

### Clean cases per shorthand token: false block, then false warning (k/n)

| token | 1 no gate | 2 original rules | 3 new gate | 4 new gate + check |
|---|---|---|---|---|
| BD | 0/139, 0/139 | 0/139, 139/139 | 0/139, 131/139 | 0/139, 131/139 |
| IV | 0/266, 0/266 | 0/266, 266/266 | 0/266, 233/266 | 0/266, 233/266 |
| NKDA | 0/74, 0/74 | 0/74, 74/74 | 0/74, 64/74 | 0/74, 64/74 |
| NPO | 0/77, 0/77 | 0/77, 77/77 | 0/77, 64/77 | 0/77, 64/77 |
| PO | 0/300, 0/300 | 0/300, 300/300 | 0/300, 274/300 | 0/300, 274/300 |
| PR | 0/14, 0/14 | 0/14, 14/14 | 0/14, 14/14 | 0/14, 14/14 |
| PRN | 0/94, 0/94 | 0/94, 94/94 | 0/94, 82/94 | 0/94, 82/94 |
| QDS | 0/170, 0/170 | 0/170, 170/170 | 0/170, 151/170 | 0/170, 151/170 |
| SC | 0/114, 0/114 | 0/114, 114/114 | 0/114, 101/114 | 0/114, 101/114 |
| SOB | 0/20, 0/20 | 0/20, 20/20 | 0/20, 19/20 | 0/20, 19/20 |
| STAT | 0/35, 0/35 | 0/35, 35/35 | 0/35, 31/35 | 0/35, 31/35 |
| TDS | 0/25, 0/25 | 0/25, 25/25 | 0/25, 24/25 | 0/25, 24/25 |
| d/c | 0/19, 0/19 | 0/19, 19/19 | 0/19, 17/19 | 0/19, 17/19 |
| o/n | 0/1, 0/1 | 0/1, 1/1 | 0/1, 1/1 | 0/1, 1/1 |
| q12h | 0/26, 0/26 | 0/26, 26/26 | 0/26, 23/26 | 0/26, 23/26 |
| q4h | 0/33, 0/33 | 0/33, 33/33 | 0/33, 30/33 | 0/33, 30/33 |
| q6h | 0/10, 0/10 | 0/10, 10/10 | 0/10, 10/10 | 0/10, 10/10 |
| q8h | 0/57, 0/57 | 0/57, 57/57 | 0/57, 51/57 | 0/57, 51/57 |
| w/ | 0/139, 0/139 | 0/139, 139/139 | 0/139, 125/139 | 0/139, 125/139 |


## E1, exploratory: each rule's contribution

Commit 89e0401dabb587c6a7a82b2a8c8499eccd5d409b, seed 20261224, 2026-12-24 07:46:32 UTC, Python 3.11.14.

**Written after the official results were seen.** It explains them and is not a test of a better gate. Same cases, same frozen gate; one rule's findings are left out at a time.

All counts of caught faults are strict matches only (the finding is on the labelled field), except the column "with linked fields". A rule that blocks the other end of a two-ended fault, as DRUG_ALLERGY does, can show 0 strict catches and still stop the handoff.

### New gate

| rule | fires on clean cases | faults caught | with linked fields | of those caught, on variants no rule was written for | without it: caught | without it: false warning |
|---|---|---|---|---|---|---|
| (all rules) | - | 282 | - | 50 | 0.235 [0.212, 0.260] (282/1200) | 0.897 [0.870, 0.919] (538/600) |
| TASK_AFTER_DEADLINE | 0.732 [0.695, 0.766] (439/600) | 49 | 49 | 49 | 0.194 [0.173, 0.218] (233/1200) | 0.398 [0.360, 0.438] (239/600) |
| UNSTRUCTURED_MEDICATION_NOTE | 0.158 [0.131, 0.190] (95/600) | 0 | 17 | 0 | 0.235 [0.212, 0.260] (282/1200) | 0.872 [0.843, 0.896] (523/600) |
| UNSTRUCTURED_TEST_NOTE | 0.122 [0.098, 0.150] (73/600) | 0 | 20 | 0 | 0.235 [0.212, 0.260] (282/1200) | 0.887 [0.859, 0.910] (532/600) |
| STABLE_NO_CONTINGENCY | 0.117 [0.093, 0.145] (70/600) | 0 | 0 | 0 | 0.235 [0.212, 0.260] (282/1200) | 0.868 [0.839, 0.893] (521/600) |
| NO_TASKS | 0.083 [0.064, 0.108] (50/600) | 4 | 4 | 1 | 0.232 [0.209, 0.256] (278/1200) | 0.843 [0.812, 0.870] (506/600) |
| ALLERGY_CONTRADICTION | 0.000 [0.000, 0.006] (0/600) | 23 | 23 | 0 | 0.216 [0.193, 0.240] (259/1200) | 0.897 [0.870, 0.919] (538/600) |
| ALLERGY_NOT_LISTED | 0.000 [0.000, 0.006] (0/600) | 0 | 22 | 0 | 0.235 [0.212, 0.260] (282/1200) | 0.897 [0.870, 0.919] (538/600) |
| ALLERGY_UNKNOWN | 0.000 [0.000, 0.006] (0/600) | 23 | 23 | 0 | 0.216 [0.193, 0.240] (259/1200) | 0.897 [0.870, 0.919] (538/600) |
| DEADLINE_PAST | 0.000 [0.000, 0.006] (0/600) | 25 | 25 | 0 | 0.214 [0.192, 0.238] (257/1200) | 0.897 [0.870, 0.919] (538/600) |
| DOSE_MISSING | 0.000 [0.000, 0.006] (0/600) | 22 | 22 | 0 | 0.217 [0.194, 0.241] (260/1200) | 0.897 [0.870, 0.919] (538/600) |
| DRUG_ALLERGY | 0.000 [0.000, 0.006] (0/600) | 0 | 34 | 0 | 0.235 [0.212, 0.260] (282/1200) | 0.897 [0.870, 0.919] (538/600) |
| MEDICATION_PADDED_REASON | 0.000 [0.000, 0.006] (0/600) | 38 | 38 | 0 | 0.203 [0.182, 0.227] (244/1200) | 0.897 [0.870, 0.919] (538/600) |
| NO_CONTINGENCY | 0.000 [0.000, 0.006] (0/600) | 22 | 22 | 0 | 0.217 [0.194, 0.241] (260/1200) | 0.897 [0.870, 0.919] (538/600) |
| NO_SEVERITY | 0.000 [0.000, 0.006] (0/600) | 23 | 23 | 0 | 0.216 [0.193, 0.240] (259/1200) | 0.897 [0.870, 0.919] (538/600) |
| RECEIVER_INACTIVE | 0.000 [0.000, 0.006] (0/600) | 22 | 22 | 0 | 0.217 [0.194, 0.241] (260/1200) | 0.897 [0.870, 0.919] (538/600) |
| TASK_DUE_PAST | 0.000 [0.000, 0.006] (0/600) | 25 | 25 | 0 | 0.214 [0.192, 0.238] (257/1200) | 0.897 [0.870, 0.919] (538/600) |
| VAGUE_WORDING | 0.000 [0.000, 0.006] (0/600) | 6 | 6 | 0 | 0.230 [0.207, 0.255] (276/1200) | 0.897 [0.870, 0.919] (538/600) |

### Original rules

| rule | fires on clean cases | faults caught | with linked fields | of those caught, on variants no rule was written for | without it: caught | without it: false warning |
|---|---|---|---|---|---|---|
| (all rules) | - | 45 | - | 0 | 0.037 [0.028, 0.050] (45/1200) | 1.000 [0.994, 1.000] (600/600) |
| ITEMS_OPEN | 1.000 [0.994, 1.000] (600/600) | 0 | 0 | 0 | 0.037 [0.028, 0.050] (45/1200) | 0.000 [0.000, 0.006] (0/600) |
| DEADLINE | 0.000 [0.000, 0.006] (0/600) | 25 | 25 | 0 | 0.017 [0.011, 0.026] (20/1200) | 1.000 [0.994, 1.000] (600/600) |
| RATIONALE | 0.000 [0.000, 0.006] (0/600) | 20 | 20 | 0 | 0.021 [0.014, 0.031] (25/1200) | 1.000 [0.994, 1.000] (600/600) |


## E1 again: the changed gate on new cases

Commit 69b871e12e3ea55af6a27b16427d324f71127bdf, seed 20261225, 2026-12-24 10:56:04 UTC, Python 3.11.14.

The gate the app uses now (commit 76ef5f4) is the gate of the registered test (0a248c8) without the rule TASK_AFTER_DEADLINE. The rule was dropped after the registered results had been seen, so this run uses 1800 new cases (1200 faulty, 600 clean).

**A fresh sample, not an independent test:** the generator, its templates and its kinds of fault are the same as before. The registered result stands as it was.

| measure | original 7 rules | gate of the registered test | gate the app uses now |
|---|---|---|---|
| faults caught | 0.038 [0.029, 0.051] (46/1200) | 0.234 [0.211, 0.259] (281/1200) | 0.191 [0.170, 0.214] (229/1200) |
| faults the original can represent, caught | 0.053 [0.040, 0.070] (46/873) | 0.214 [0.188, 0.243] (187/873) | 0.155 [0.132, 0.180] (135/873) |
| faults a rule was written for, caught | 0.105 [0.079, 0.137] (46/439) | 0.513 [0.466, 0.559] (225/439) | 0.513 [0.466, 0.559] (225/439) |
| faults that no rule was written for, caught | 0.000 [0.000, 0.005] (0/761) | 0.074 [0.057, 0.094] (56/761) | 0.005 [0.002, 0.013] (4/761) |
| faults caught by a block | 0.038 [0.029, 0.051] (46/1200) | 0.154 [0.135, 0.176] (185/1200) | 0.154 [0.135, 0.176] (185/1200) |
| clean handoffs blocked | 0.000 [0.000, 0.006] (0/600) | 0.000 [0.000, 0.006] (0/600) | 0.000 [0.000, 0.006] (0/600) |
| clean handoffs with a warning | 1.000 [0.994, 1.000] (600/600) | 0.900 [0.873, 0.922] (540/600) | 0.367 [0.329, 0.406] (220/600) |

| kind of fault | original 7 rules | gate of the registered test | gate the app uses now |
|---|---|---|---|
| contradiction | 0/200 | 25/200 | 25/200 |
| impossible_deadline | 25/200 | 102/200 | 50/200 |
| missing_fact | 0/200 | 94/200 | 94/200 |
| padded_rationale | 21/200 | 35/200 | 35/200 |
| unclear_instruction | 0/200 | 3/200 | 3/200 |
| wrong_owner | 0/200 | 22/200 | 22/200 |

On 1800 of 1800 cases the two gates differ only by that rule's warnings.

The registered aim of warning about fewer than 10% of clean handoffs is **still missed**: 220 of 600 (36.7%).


## E3. Receiver check

Commit 69b871e12e3ea55af6a27b16427d324f71127bdf, seed 20261224, 2026-12-24 11:02:17 UTC, Python 3.11.14.

Arithmetic made concrete on simulated receivers, not a finding about people. 2000 synthetic handoffs per setting; p, g and the miss model share the handoffs and random draws of their n and severity. Proportions carry 95% Wilson intervals, which are too narrow under clustered misses and for shares of facts. Means carry a standard error. In every cell "f" is the exact formula.

The later attempts here do not get the fixed wrong options per question, or the text already shown, that the service now passes to a new check (`experiments/DEVIATIONS.md`, 14).

### Cheating strategies: pass rate

| strategy | n | severity | b | first attempt | within 3 attempts |
|---|---|---|---|---|---|
| guess | 3 | STABLE | 2 | 0.070 [0.060, 0.082] (140/2000) (f 0.0625) | 0.176 [0.160, 0.193] (352/2000) (f 0.1760) |
| not_sure | 3 | STABLE | 2 | 0.000 [0.000, 0.002] (0/2000) (f 0.0000) | 0.000 [0.000, 0.002] (0/2000) (f 0.0000) |
| copy_source_line | 3 | STABLE | 2 | 0.000 [0.000, 0.002] (0/2000) (f 0.0000) | 1.000 [0.998, 1.000] (2000/2000) (no closed form) |
| guess | 3 | WATCHER | 3 | 0.016 [0.011, 0.022] (32/2000) (f 0.0156) | 0.049 [0.040, 0.059] (98/2000) (f 0.0461) |
| not_sure | 3 | WATCHER | 3 | 0.000 [0.000, 0.002] (0/2000) (f 0.0000) | 0.000 [0.000, 0.002] (0/2000) (f 0.0000) |
| copy_source_line | 3 | WATCHER | 3 | 0.000 [0.000, 0.002] (0/2000) (f 0.0000) | 1.000 [0.998, 1.000] (2000/2000) (no closed form) |
| guess | 3 | UNSTABLE | 3 | 0.021 [0.015, 0.028] (41/2000) (f 0.0156) | 0.048 [0.039, 0.058] (96/2000) (f 0.0461) |
| not_sure | 3 | UNSTABLE | 3 | 0.000 [0.000, 0.002] (0/2000) (f 0.0000) | 0.000 [0.000, 0.002] (0/2000) (f 0.0000) |
| copy_source_line | 3 | UNSTABLE | 3 | 0.000 [0.000, 0.002] (0/2000) (f 0.0000) | 1.000 [0.998, 1.000] (2000/2000) (no closed form) |
| guess | 6 | STABLE | 2 | 0.062 [0.053, 0.074] (125/2000) (f 0.0625) | 0.188 [0.171, 0.206] (376/2000) (f 0.1760) |
| not_sure | 6 | STABLE | 2 | 0.000 [0.000, 0.002] (0/2000) (f 0.0000) | 0.000 [0.000, 0.002] (0/2000) (f 0.0000) |
| copy_source_line | 6 | STABLE | 2 | 0.000 [0.000, 0.002] (0/2000) (f 0.0000) | 1.000 [0.998, 1.000] (2000/2000) (no closed form) |
| guess | 6 | WATCHER | 3 | 0.018 [0.013, 0.025] (37/2000) (f 0.0156) | 0.051 [0.042, 0.061] (101/2000) (f 0.0461) |
| not_sure | 6 | WATCHER | 3 | 0.000 [0.000, 0.002] (0/2000) (f 0.0000) | 0.000 [0.000, 0.002] (0/2000) (f 0.0000) |
| copy_source_line | 6 | WATCHER | 3 | 0.000 [0.000, 0.002] (0/2000) (f 0.0000) | 1.000 [0.998, 1.000] (2000/2000) (no closed form) |
| guess | 6 | UNSTABLE | 4 | 0.004 [0.002, 0.009] (9/2000) (f 0.0039) | 0.011 [0.007, 0.017] (22/2000) (f 0.0117) |
| not_sure | 6 | UNSTABLE | 4 | 0.000 [0.000, 0.002] (0/2000) (f 0.0000) | 0.000 [0.000, 0.002] (0/2000) (f 0.0000) |
| copy_source_line | 6 | UNSTABLE | 4 | 0.000 [0.000, 0.002] (0/2000) (f 0.0000) | 0.371 [0.351, 0.393] (743/2000) (no closed form) |
| guess | 10 | STABLE | 2 | 0.072 [0.061, 0.084] (144/2000) (f 0.0625) | 0.186 [0.170, 0.204] (372/2000) (f 0.1760) |
| not_sure | 10 | STABLE | 2 | 0.000 [0.000, 0.002] (0/2000) (f 0.0000) | 0.000 [0.000, 0.002] (0/2000) (f 0.0000) |
| copy_source_line | 10 | STABLE | 2 | 0.000 [0.000, 0.002] (0/2000) (f 0.0000) | 0.000 [0.000, 0.002] (0/2000) (no closed form) |
| guess | 10 | WATCHER | 3 | 0.011 [0.008, 0.017] (23/2000) (f 0.0156) | 0.040 [0.032, 0.049] (79/2000) (f 0.0461) |
| not_sure | 10 | WATCHER | 3 | 0.000 [0.000, 0.002] (0/2000) (f 0.0000) | 0.000 [0.000, 0.002] (0/2000) (f 0.0000) |
| copy_source_line | 10 | WATCHER | 3 | 0.000 [0.000, 0.002] (0/2000) (f 0.0000) | 0.000 [0.000, 0.002] (0/2000) (no closed form) |
| guess | 10 | UNSTABLE | 4 | 0.005 [0.003, 0.009] (10/2000) (f 0.0039) | 0.016 [0.011, 0.022] (32/2000) (f 0.0117) |
| not_sure | 10 | UNSTABLE | 4 | 0.000 [0.000, 0.002] (0/2000) (f 0.0000) | 0.000 [0.000, 0.002] (0/2000) (f 0.0000) |
| copy_source_line | 10 | UNSTABLE | 4 | 0.000 [0.000, 0.002] (0/2000) (f 0.0000) | 0.495 [0.473, 0.517] (990/2000) (no closed form) |

### Break-even t*: read-back or tick leaves fewer undetected misses when t < t*

| n | budget | b | g | t* | read-back better at t | check better at t |
|---|---|---|---|---|---|---|
| 3 | 2 | 2 | 0.0 | 0.333 | 0.1, 0.25 | 0.5, 0.75, 0.9 |
| 3 | 2 | 2 | 0.25 | 0.500 | 0.1, 0.25 | 0.75, 0.9 |
| 3 | 2 | 2 | 0.5 | 0.667 | 0.1, 0.25, 0.5 | 0.75, 0.9 |
| 3 | 2 | 2 | 0.75 | 0.833 | 0.1, 0.25, 0.5, 0.75 | 0.9 |
| 3 | 3 | 3 | 0.0 | 0.000 | - | 0.1, 0.25, 0.5, 0.75, 0.9 |
| 3 | 3 | 3 | 0.25 | 0.250 | 0.1 | 0.5, 0.75, 0.9 |
| 3 | 3 | 3 | 0.5 | 0.500 | 0.1, 0.25 | 0.75, 0.9 |
| 3 | 3 | 3 | 0.75 | 0.750 | 0.1, 0.25, 0.5 | 0.9 |
| 3 | 4 | 3 | 0.0 | 0.000 | - | 0.1, 0.25, 0.5, 0.75, 0.9 |
| 3 | 4 | 3 | 0.25 | 0.250 | 0.1 | 0.5, 0.75, 0.9 |
| 3 | 4 | 3 | 0.5 | 0.500 | 0.1, 0.25 | 0.75, 0.9 |
| 3 | 4 | 3 | 0.75 | 0.750 | 0.1, 0.25, 0.5 | 0.9 |
| 6 | 2 | 2 | 0.0 | 0.667 | 0.1, 0.25, 0.5 | 0.75, 0.9 |
| 6 | 2 | 2 | 0.25 | 0.750 | 0.1, 0.25, 0.5 | 0.9 |
| 6 | 2 | 2 | 0.5 | 0.833 | 0.1, 0.25, 0.5, 0.75 | 0.9 |
| 6 | 2 | 2 | 0.75 | 0.917 | 0.1, 0.25, 0.5, 0.75, 0.9 | - |
| 6 | 3 | 3 | 0.0 | 0.500 | 0.1, 0.25 | 0.75, 0.9 |
| 6 | 3 | 3 | 0.25 | 0.625 | 0.1, 0.25, 0.5 | 0.75, 0.9 |
| 6 | 3 | 3 | 0.5 | 0.750 | 0.1, 0.25, 0.5 | 0.9 |
| 6 | 3 | 3 | 0.75 | 0.875 | 0.1, 0.25, 0.5, 0.75 | 0.9 |
| 6 | 4 | 4 | 0.0 | 0.333 | 0.1, 0.25 | 0.5, 0.75, 0.9 |
| 6 | 4 | 4 | 0.25 | 0.500 | 0.1, 0.25 | 0.75, 0.9 |
| 6 | 4 | 4 | 0.5 | 0.667 | 0.1, 0.25, 0.5 | 0.75, 0.9 |
| 6 | 4 | 4 | 0.75 | 0.833 | 0.1, 0.25, 0.5, 0.75 | 0.9 |
| 10 | 2 | 2 | 0.0 | 0.800 | 0.1, 0.25, 0.5, 0.75 | 0.9 |
| 10 | 2 | 2 | 0.25 | 0.850 | 0.1, 0.25, 0.5, 0.75 | 0.9 |
| 10 | 2 | 2 | 0.5 | 0.900 | 0.1, 0.25, 0.5, 0.75 | - |
| 10 | 2 | 2 | 0.75 | 0.950 | 0.1, 0.25, 0.5, 0.75, 0.9 | - |
| 10 | 3 | 3 | 0.0 | 0.700 | 0.1, 0.25, 0.5 | 0.75, 0.9 |
| 10 | 3 | 3 | 0.25 | 0.775 | 0.1, 0.25, 0.5, 0.75 | 0.9 |
| 10 | 3 | 3 | 0.5 | 0.850 | 0.1, 0.25, 0.5, 0.75 | 0.9 |
| 10 | 3 | 3 | 0.75 | 0.925 | 0.1, 0.25, 0.5, 0.75, 0.9 | - |
| 10 | 4 | 4 | 0.0 | 0.600 | 0.1, 0.25, 0.5 | 0.75, 0.9 |
| 10 | 4 | 4 | 0.25 | 0.700 | 0.1, 0.25, 0.5 | 0.75, 0.9 |
| 10 | 4 | 4 | 0.5 | 0.800 | 0.1, 0.25, 0.5, 0.75 | 0.9 |
| 10 | 4 | 4 | 0.75 | 0.900 | 0.1, 0.25, 0.5, 0.75 | - |

The table above assumes that a correction shown after a miss is always taken in (s = 0, where s is the chance that a source line shown after a miss is ignored). **With s = t, that is, if a shown line is ignored as often as a highlighted one is ticked unread, read-back is never worse than our check at any setting. Our advantage in the registered table exists only because it assumes that a shown correction is always taken in.**

### Exploratory, written after a review: t* = 1 - (b/n)(1-g)(1-s)

| n | budget | b | g | t* at s = 0.25 | t* at s = 0.5 | t* at s = 0.75 | s = t |
|---|---|---|---|---|---|---|---|
| 3 | 2 | 2 | 0.0 | 0.500 | 0.667 | 0.833 | read-back never worse |
| 3 | 2 | 2 | 0.25 | 0.625 | 0.750 | 0.875 | read-back never worse |
| 3 | 2 | 2 | 0.5 | 0.750 | 0.833 | 0.917 | read-back never worse |
| 3 | 2 | 2 | 0.75 | 0.875 | 0.917 | 0.958 | read-back never worse |
| 3 | 3 | 3 | 0.0 | 0.250 | 0.500 | 0.750 | read-back never worse |
| 3 | 3 | 3 | 0.25 | 0.438 | 0.625 | 0.812 | read-back never worse |
| 3 | 3 | 3 | 0.5 | 0.625 | 0.750 | 0.875 | read-back never worse |
| 3 | 3 | 3 | 0.75 | 0.812 | 0.875 | 0.938 | read-back never worse |
| 3 | 4 | 3 | 0.0 | 0.250 | 0.500 | 0.750 | read-back never worse |
| 3 | 4 | 3 | 0.25 | 0.438 | 0.625 | 0.812 | read-back never worse |
| 3 | 4 | 3 | 0.5 | 0.625 | 0.750 | 0.875 | read-back never worse |
| 3 | 4 | 3 | 0.75 | 0.812 | 0.875 | 0.938 | read-back never worse |
| 6 | 2 | 2 | 0.0 | 0.750 | 0.833 | 0.917 | read-back never worse |
| 6 | 2 | 2 | 0.25 | 0.812 | 0.875 | 0.938 | read-back never worse |
| 6 | 2 | 2 | 0.5 | 0.875 | 0.917 | 0.958 | read-back never worse |
| 6 | 2 | 2 | 0.75 | 0.938 | 0.958 | 0.979 | read-back never worse |
| 6 | 3 | 3 | 0.0 | 0.625 | 0.750 | 0.875 | read-back never worse |
| 6 | 3 | 3 | 0.25 | 0.719 | 0.812 | 0.906 | read-back never worse |
| 6 | 3 | 3 | 0.5 | 0.812 | 0.875 | 0.938 | read-back never worse |
| 6 | 3 | 3 | 0.75 | 0.906 | 0.938 | 0.969 | read-back never worse |
| 6 | 4 | 4 | 0.0 | 0.500 | 0.667 | 0.833 | read-back never worse |
| 6 | 4 | 4 | 0.25 | 0.625 | 0.750 | 0.875 | read-back never worse |
| 6 | 4 | 4 | 0.5 | 0.750 | 0.833 | 0.917 | read-back never worse |
| 6 | 4 | 4 | 0.75 | 0.875 | 0.917 | 0.958 | read-back never worse |
| 10 | 2 | 2 | 0.0 | 0.850 | 0.900 | 0.950 | read-back never worse |
| 10 | 2 | 2 | 0.25 | 0.887 | 0.925 | 0.963 | read-back never worse |
| 10 | 2 | 2 | 0.5 | 0.925 | 0.950 | 0.975 | read-back never worse |
| 10 | 2 | 2 | 0.75 | 0.963 | 0.975 | 0.988 | read-back never worse |
| 10 | 3 | 3 | 0.0 | 0.775 | 0.850 | 0.925 | read-back never worse |
| 10 | 3 | 3 | 0.25 | 0.831 | 0.887 | 0.944 | read-back never worse |
| 10 | 3 | 3 | 0.5 | 0.887 | 0.925 | 0.963 | read-back never worse |
| 10 | 3 | 3 | 0.75 | 0.944 | 0.963 | 0.981 | read-back never worse |
| 10 | 4 | 4 | 0.0 | 0.700 | 0.800 | 0.900 | read-back never worse |
| 10 | 4 | 4 | 0.25 | 0.775 | 0.850 | 0.925 | read-back never worse |
| 10 | 4 | 4 | 0.5 | 0.850 | 0.900 | 0.950 | read-back never worse |
| 10 | 4 | 4 | 0.75 | 0.925 | 0.950 | 0.975 | read-back never worse |

Why, with s = t: the check leaves p(n - b) + p b g + p b (1-g) t and read-back p n t. The difference is p (1-t) (n - b + b g), which is never below zero. The simulation does not model a shown line being ignored; this is algebra.

### Independent misses: undetected misses per handoff

| n | severity | b | p | g | with check | without check | share of misses surfaced | undetected because never asked (share of undetected) |
|---|---|---|---|---|---|---|---|---|
| 3 | STABLE | 2 | 0.05 | 0.0 | 0.051 ±0.005 (f 0.050) | 0.151 ±0.008 (f 0.150) | 0.659 (f 0.667) | 1.000 (f 1.000) |
| 3 | STABLE | 2 | 0.05 | 0.25 | 0.073 ±0.006 (f 0.075) | 0.151 ±0.008 (f 0.150) | 0.513 (f 0.500) | 0.701 (f 0.667) |
| 3 | STABLE | 2 | 0.05 | 0.5 | 0.104 ±0.007 (f 0.100) | 0.151 ±0.008 (f 0.150) | 0.308 (f 0.333) | 0.493 (f 0.500) |
| 3 | STABLE | 2 | 0.05 | 0.75 | 0.130 ±0.008 (f 0.125) | 0.151 ±0.008 (f 0.150) | 0.142 (f 0.167) | 0.398 (f 0.400) |
| 3 | STABLE | 2 | 0.1 | 0.0 | 0.104 ±0.007 (f 0.100) | 0.305 ±0.012 (f 0.300) | 0.658 (f 0.667) | 1.000 (f 1.000) |
| 3 | STABLE | 2 | 0.1 | 0.25 | 0.152 ±0.008 (f 0.150) | 0.305 ±0.012 (f 0.300) | 0.502 (f 0.500) | 0.688 (f 0.667) |
| 3 | STABLE | 2 | 0.1 | 0.5 | 0.207 ±0.010 (f 0.200) | 0.305 ±0.012 (f 0.300) | 0.321 (f 0.333) | 0.504 (f 0.500) |
| 3 | STABLE | 2 | 0.1 | 0.75 | 0.259 ±0.011 (f 0.250) | 0.305 ±0.012 (f 0.300) | 0.154 (f 0.167) | 0.404 (f 0.400) |
| 3 | STABLE | 2 | 0.2 | 0.0 | 0.194 ±0.009 (f 0.200) | 0.610 ±0.016 (f 0.600) | 0.682 (f 0.667) | 1.000 (f 1.000) |
| 3 | STABLE | 2 | 0.2 | 0.25 | 0.301 ±0.011 (f 0.300) | 0.610 ±0.016 (f 0.600) | 0.506 (f 0.500) | 0.643 (f 0.667) |
| 3 | STABLE | 2 | 0.2 | 0.5 | 0.419 ±0.014 (f 0.400) | 0.610 ±0.016 (f 0.600) | 0.313 (f 0.333) | 0.463 (f 0.500) |
| 3 | STABLE | 2 | 0.2 | 0.75 | 0.512 ±0.015 (f 0.500) | 0.610 ±0.016 (f 0.600) | 0.160 (f 0.167) | 0.379 (f 0.400) |
| 3 | STABLE | 2 | 0.3 | 0.0 | 0.288 ±0.010 (f 0.300) | 0.889 ±0.017 (f 0.900) | 0.675 (f 0.667) | 1.000 (f 1.000) |
| 3 | STABLE | 2 | 0.3 | 0.25 | 0.441 ±0.013 (f 0.450) | 0.889 ±0.017 (f 0.900) | 0.504 (f 0.500) | 0.655 (f 0.667) |
| 3 | STABLE | 2 | 0.3 | 0.5 | 0.604 ±0.015 (f 0.600) | 0.889 ±0.017 (f 0.900) | 0.321 (f 0.333) | 0.478 (f 0.500) |
| 3 | STABLE | 2 | 0.3 | 0.75 | 0.739 ±0.017 (f 0.750) | 0.889 ±0.017 (f 0.900) | 0.169 (f 0.167) | 0.391 (f 0.400) |
| 3 | STABLE | 2 | 0.5 | 0.0 | 0.492 ±0.011 (f 0.500) | 1.494 ±0.019 (f 1.500) | 0.671 (f 0.667) | 1.000 (f 1.000) |
| 3 | STABLE | 2 | 0.5 | 0.25 | 0.747 ±0.015 (f 0.750) | 1.494 ±0.019 (f 1.500) | 0.500 (f 0.500) | 0.659 (f 0.667) |
| 3 | STABLE | 2 | 0.5 | 0.5 | 1.021 ±0.018 (f 1.000) | 1.494 ±0.019 (f 1.500) | 0.316 (f 0.333) | 0.482 (f 0.500) |
| 3 | STABLE | 2 | 0.5 | 0.75 | 1.244 ±0.019 (f 1.250) | 1.494 ±0.019 (f 1.500) | 0.167 (f 0.167) | 0.395 (f 0.400) |
| 3 | STABLE | 2 | 1.0 | 0.0 | 1.000 ±0.000 (f 1.000) | 3.000 ±0.000 (f 3.000) | 0.667 (f 0.667) | 1.000 (f 1.000) |
| 3 | STABLE | 2 | 1.0 | 0.25 | 1.512 ±0.014 (f 1.500) | 3.000 ±0.000 (f 3.000) | 0.496 (f 0.500) | 0.661 (f 0.667) |
| 3 | STABLE | 2 | 1.0 | 0.5 | 2.033 ±0.016 (f 2.000) | 3.000 ±0.000 (f 3.000) | 0.323 (f 0.333) | 0.492 (f 0.500) |
| 3 | STABLE | 2 | 1.0 | 0.75 | 2.501 ±0.014 (f 2.500) | 3.000 ±0.000 (f 3.000) | 0.167 (f 0.167) | 0.400 (f 0.400) |
| 3 | WATCHER | 3 | 0.05 | 0.0 | 0.000 ±0.000 (f 0.000) | 0.144 ±0.008 (f 0.150) | 1.000 (f 1.000) | - |
| 3 | WATCHER | 3 | 0.05 | 0.25 | 0.041 ±0.004 (f 0.038) | 0.144 ±0.008 (f 0.150) | 0.720 (f 0.750) | 0.000 (f 0.000) |
| 3 | WATCHER | 3 | 0.05 | 0.5 | 0.079 ±0.006 (f 0.075) | 0.144 ±0.008 (f 0.150) | 0.457 (f 0.500) | 0.000 (f 0.000) |
| 3 | WATCHER | 3 | 0.05 | 0.75 | 0.113 ±0.007 (f 0.113) | 0.144 ±0.008 (f 0.150) | 0.221 (f 0.250) | 0.000 (f 0.000) |
| 3 | WATCHER | 3 | 0.1 | 0.0 | 0.000 ±0.000 (f 0.000) | 0.300 ±0.012 (f 0.300) | 1.000 (f 1.000) | - |
| 3 | WATCHER | 3 | 0.1 | 0.25 | 0.075 ±0.006 (f 0.075) | 0.300 ±0.012 (f 0.300) | 0.750 (f 0.750) | 0.000 (f 0.000) |
| 3 | WATCHER | 3 | 0.1 | 0.5 | 0.150 ±0.008 (f 0.150) | 0.300 ±0.012 (f 0.300) | 0.499 (f 0.500) | 0.000 (f 0.000) |
| 3 | WATCHER | 3 | 0.1 | 0.75 | 0.218 ±0.010 (f 0.225) | 0.300 ±0.012 (f 0.300) | 0.273 (f 0.250) | 0.000 (f 0.000) |
| 3 | WATCHER | 3 | 0.2 | 0.0 | 0.000 ±0.000 (f 0.000) | 0.610 ±0.016 (f 0.600) | 1.000 (f 1.000) | - |
| 3 | WATCHER | 3 | 0.2 | 0.25 | 0.142 ±0.008 (f 0.150) | 0.610 ±0.016 (f 0.600) | 0.767 (f 0.750) | 0.000 (f 0.000) |
| 3 | WATCHER | 3 | 0.2 | 0.5 | 0.298 ±0.011 (f 0.300) | 0.610 ±0.016 (f 0.600) | 0.511 (f 0.500) | 0.000 (f 0.000) |
| 3 | WATCHER | 3 | 0.2 | 0.75 | 0.453 ±0.014 (f 0.450) | 0.610 ±0.016 (f 0.600) | 0.257 (f 0.250) | 0.000 (f 0.000) |
| 3 | WATCHER | 3 | 0.3 | 0.0 | 0.000 ±0.000 (f 0.000) | 0.911 ±0.018 (f 0.900) | 1.000 (f 1.000) | - |
| 3 | WATCHER | 3 | 0.3 | 0.25 | 0.218 ±0.010 (f 0.225) | 0.911 ±0.018 (f 0.900) | 0.761 (f 0.750) | 0.000 (f 0.000) |
| 3 | WATCHER | 3 | 0.3 | 0.5 | 0.442 ±0.014 (f 0.450) | 0.911 ±0.018 (f 0.900) | 0.516 (f 0.500) | 0.000 (f 0.000) |
| 3 | WATCHER | 3 | 0.3 | 0.75 | 0.673 ±0.016 (f 0.675) | 0.911 ±0.018 (f 0.900) | 0.262 (f 0.250) | 0.000 (f 0.000) |
| 3 | WATCHER | 3 | 0.5 | 0.0 | 0.000 ±0.000 (f 0.000) | 1.488 ±0.019 (f 1.500) | 1.000 (f 1.000) | - |
| 3 | WATCHER | 3 | 0.5 | 0.25 | 0.370 ±0.012 (f 0.375) | 1.488 ±0.019 (f 1.500) | 0.751 (f 0.750) | 0.000 (f 0.000) |
| 3 | WATCHER | 3 | 0.5 | 0.5 | 0.735 ±0.016 (f 0.750) | 1.488 ±0.019 (f 1.500) | 0.506 (f 0.500) | 0.000 (f 0.000) |
| 3 | WATCHER | 3 | 0.5 | 0.75 | 1.104 ±0.018 (f 1.125) | 1.488 ±0.019 (f 1.500) | 0.258 (f 0.250) | 0.000 (f 0.000) |
| 3 | WATCHER | 3 | 1.0 | 0.0 | 0.000 ±0.000 (f 0.000) | 3.000 ±0.000 (f 3.000) | 1.000 (f 1.000) | - |
| 3 | WATCHER | 3 | 1.0 | 0.25 | 0.745 ±0.016 (f 0.750) | 3.000 ±0.000 (f 3.000) | 0.752 (f 0.750) | 0.000 (f 0.000) |
| 3 | WATCHER | 3 | 1.0 | 0.5 | 1.492 ±0.019 (f 1.500) | 3.000 ±0.000 (f 3.000) | 0.502 (f 0.500) | 0.000 (f 0.000) |
| 3 | WATCHER | 3 | 1.0 | 0.75 | 2.266 ±0.017 (f 2.250) | 3.000 ±0.000 (f 3.000) | 0.245 (f 0.250) | 0.000 (f 0.000) |
| 3 | UNSTABLE | 3 | 0.05 | 0.0 | 0.000 ±0.000 (f 0.000) | 0.147 ±0.008 (f 0.150) | 1.000 (f 1.000) | - |
| 3 | UNSTABLE | 3 | 0.05 | 0.25 | 0.032 ±0.004 (f 0.038) | 0.147 ±0.008 (f 0.150) | 0.786 (f 0.750) | 0.000 (f 0.000) |
| 3 | UNSTABLE | 3 | 0.05 | 0.5 | 0.076 ±0.006 (f 0.075) | 0.147 ±0.008 (f 0.150) | 0.483 (f 0.500) | 0.000 (f 0.000) |
| 3 | UNSTABLE | 3 | 0.05 | 0.75 | 0.108 ±0.007 (f 0.113) | 0.147 ±0.008 (f 0.150) | 0.262 (f 0.250) | 0.000 (f 0.000) |
| 3 | UNSTABLE | 3 | 0.1 | 0.0 | 0.000 ±0.000 (f 0.000) | 0.289 ±0.011 (f 0.300) | 1.000 (f 1.000) | - |
| 3 | UNSTABLE | 3 | 0.1 | 0.25 | 0.065 ±0.006 (f 0.075) | 0.289 ±0.011 (f 0.300) | 0.775 (f 0.750) | 0.000 (f 0.000) |
| 3 | UNSTABLE | 3 | 0.1 | 0.5 | 0.144 ±0.008 (f 0.150) | 0.289 ±0.011 (f 0.300) | 0.500 (f 0.500) | 0.000 (f 0.000) |
| 3 | UNSTABLE | 3 | 0.1 | 0.75 | 0.210 ±0.010 (f 0.225) | 0.289 ±0.011 (f 0.300) | 0.272 (f 0.250) | 0.000 (f 0.000) |
| 3 | UNSTABLE | 3 | 0.2 | 0.0 | 0.000 ±0.000 (f 0.000) | 0.584 ±0.015 (f 0.600) | 1.000 (f 1.000) | - |
| 3 | UNSTABLE | 3 | 0.2 | 0.25 | 0.132 ±0.008 (f 0.150) | 0.584 ±0.015 (f 0.600) | 0.775 (f 0.750) | 0.000 (f 0.000) |
| 3 | UNSTABLE | 3 | 0.2 | 0.5 | 0.284 ±0.011 (f 0.300) | 0.584 ±0.015 (f 0.600) | 0.513 (f 0.500) | 0.000 (f 0.000) |
| 3 | UNSTABLE | 3 | 0.2 | 0.75 | 0.435 ±0.014 (f 0.450) | 0.584 ±0.015 (f 0.600) | 0.254 (f 0.250) | 0.000 (f 0.000) |
| 3 | UNSTABLE | 3 | 0.3 | 0.0 | 0.000 ±0.000 (f 0.000) | 0.882 ±0.017 (f 0.900) | 1.000 (f 1.000) | - |
| 3 | UNSTABLE | 3 | 0.3 | 0.25 | 0.204 ±0.010 (f 0.225) | 0.882 ±0.017 (f 0.900) | 0.769 (f 0.750) | 0.000 (f 0.000) |
| 3 | UNSTABLE | 3 | 0.3 | 0.5 | 0.436 ±0.013 (f 0.450) | 0.882 ±0.017 (f 0.900) | 0.506 (f 0.500) | 0.000 (f 0.000) |
| 3 | UNSTABLE | 3 | 0.3 | 0.75 | 0.663 ±0.016 (f 0.675) | 0.882 ±0.017 (f 0.900) | 0.248 (f 0.250) | 0.000 (f 0.000) |
| 3 | UNSTABLE | 3 | 0.5 | 0.0 | 0.000 ±0.000 (f 0.000) | 1.492 ±0.019 (f 1.500) | 1.000 (f 1.000) | - |
| 3 | UNSTABLE | 3 | 0.5 | 0.25 | 0.354 ±0.013 (f 0.375) | 1.492 ±0.019 (f 1.500) | 0.762 (f 0.750) | 0.000 (f 0.000) |
| 3 | UNSTABLE | 3 | 0.5 | 0.5 | 0.736 ±0.017 (f 0.750) | 1.492 ±0.019 (f 1.500) | 0.507 (f 0.500) | 0.000 (f 0.000) |
| 3 | UNSTABLE | 3 | 0.5 | 0.75 | 1.123 ±0.019 (f 1.125) | 1.492 ±0.019 (f 1.500) | 0.247 (f 0.250) | 0.000 (f 0.000) |
| 3 | UNSTABLE | 3 | 1.0 | 0.0 | 0.000 ±0.000 (f 0.000) | 3.000 ±0.000 (f 3.000) | 1.000 (f 1.000) | - |
| 3 | UNSTABLE | 3 | 1.0 | 0.25 | 0.737 ±0.017 (f 0.750) | 3.000 ±0.000 (f 3.000) | 0.754 (f 0.750) | 0.000 (f 0.000) |
| 3 | UNSTABLE | 3 | 1.0 | 0.5 | 1.496 ±0.019 (f 1.500) | 3.000 ±0.000 (f 3.000) | 0.501 (f 0.500) | 0.000 (f 0.000) |
| 3 | UNSTABLE | 3 | 1.0 | 0.75 | 2.259 ±0.017 (f 2.250) | 3.000 ±0.000 (f 3.000) | 0.247 (f 0.250) | 0.000 (f 0.000) |
| 6 | STABLE | 2 | 0.05 | 0.0 | 0.196 ±0.010 (f 0.200) | 0.308 ±0.012 (f 0.300) | 0.366 (f 0.333) | 1.000 (f 1.000) |
| 6 | STABLE | 2 | 0.05 | 0.25 | 0.223 ±0.010 (f 0.225) | 0.308 ±0.012 (f 0.300) | 0.279 (f 0.250) | 0.879 (f 0.889) |
| 6 | STABLE | 2 | 0.05 | 0.5 | 0.245 ±0.011 (f 0.250) | 0.308 ±0.012 (f 0.300) | 0.204 (f 0.167) | 0.796 (f 0.800) |
| 6 | STABLE | 2 | 0.05 | 0.75 | 0.277 ±0.012 (f 0.275) | 0.308 ±0.012 (f 0.300) | 0.104 (f 0.083) | 0.707 (f 0.727) |
| 6 | STABLE | 2 | 0.1 | 0.0 | 0.394 ±0.013 (f 0.400) | 0.611 ±0.016 (f 0.600) | 0.355 (f 0.333) | 1.000 (f 1.000) |
| 6 | STABLE | 2 | 0.1 | 0.25 | 0.449 ±0.014 (f 0.450) | 0.611 ±0.016 (f 0.600) | 0.265 (f 0.250) | 0.878 (f 0.889) |
| 6 | STABLE | 2 | 0.1 | 0.5 | 0.493 ±0.015 (f 0.500) | 0.611 ±0.016 (f 0.600) | 0.192 (f 0.167) | 0.798 (f 0.800) |
| 6 | STABLE | 2 | 0.1 | 0.75 | 0.556 ±0.016 (f 0.550) | 0.611 ±0.016 (f 0.600) | 0.088 (f 0.083) | 0.708 (f 0.727) |
| 6 | STABLE | 2 | 0.2 | 0.0 | 0.812 ±0.018 (f 0.800) | 1.234 ±0.022 (f 1.200) | 0.342 (f 0.333) | 1.000 (f 1.000) |
| 6 | STABLE | 2 | 0.2 | 0.25 | 0.915 ±0.020 (f 0.900) | 1.234 ±0.022 (f 1.200) | 0.258 (f 0.250) | 0.887 (f 0.889) |
| 6 | STABLE | 2 | 0.2 | 0.5 | 1.012 ±0.020 (f 1.000) | 1.234 ±0.022 (f 1.200) | 0.180 (f 0.167) | 0.803 (f 0.800) |
| 6 | STABLE | 2 | 0.2 | 0.75 | 1.127 ±0.022 (f 1.100) | 1.234 ±0.022 (f 1.200) | 0.087 (f 0.083) | 0.721 (f 0.727) |
| 6 | STABLE | 2 | 0.3 | 0.0 | 1.216 ±0.020 (f 1.200) | 1.851 ±0.026 (f 1.800) | 0.344 (f 0.333) | 1.000 (f 1.000) |
| 6 | STABLE | 2 | 0.3 | 0.25 | 1.367 ±0.022 (f 1.350) | 1.851 ±0.026 (f 1.800) | 0.262 (f 0.250) | 0.889 (f 0.889) |
| 6 | STABLE | 2 | 0.3 | 0.5 | 1.526 ±0.023 (f 1.500) | 1.851 ±0.026 (f 1.800) | 0.176 (f 0.167) | 0.796 (f 0.800) |
| 6 | STABLE | 2 | 0.3 | 0.75 | 1.692 ±0.025 (f 1.650) | 1.851 ±0.026 (f 1.800) | 0.086 (f 0.083) | 0.718 (f 0.727) |
| 6 | STABLE | 2 | 0.5 | 0.0 | 2.038 ±0.023 (f 2.000) | 3.053 ±0.028 (f 3.000) | 0.333 (f 0.333) | 1.000 (f 1.000) |
| 6 | STABLE | 2 | 0.5 | 0.25 | 2.288 ±0.025 (f 2.250) | 3.053 ±0.028 (f 3.000) | 0.250 (f 0.250) | 0.890 (f 0.889) |
| 6 | STABLE | 2 | 0.5 | 0.5 | 2.533 ±0.026 (f 2.500) | 3.053 ±0.028 (f 3.000) | 0.170 (f 0.167) | 0.805 (f 0.800) |
| 6 | STABLE | 2 | 0.5 | 0.75 | 2.796 ±0.027 (f 2.750) | 3.053 ±0.028 (f 3.000) | 0.084 (f 0.083) | 0.729 (f 0.727) |
| 6 | STABLE | 2 | 1.0 | 0.0 | 4.000 ±0.000 (f 4.000) | 6.000 ±0.000 (f 6.000) | 0.333 (f 0.333) | 1.000 (f 1.000) |
| 6 | STABLE | 2 | 1.0 | 0.25 | 4.494 ±0.014 (f 4.500) | 6.000 ±0.000 (f 6.000) | 0.251 (f 0.250) | 0.890 (f 0.889) |
| 6 | STABLE | 2 | 1.0 | 0.5 | 4.986 ±0.016 (f 5.000) | 6.000 ±0.000 (f 6.000) | 0.169 (f 0.167) | 0.802 (f 0.800) |
| 6 | STABLE | 2 | 1.0 | 0.75 | 5.498 ±0.014 (f 5.500) | 6.000 ±0.000 (f 6.000) | 0.084 (f 0.083) | 0.728 (f 0.727) |
| 6 | WATCHER | 3 | 0.05 | 0.0 | 0.147 ±0.008 (f 0.150) | 0.293 ±0.012 (f 0.300) | 0.498 (f 0.500) | 1.000 (f 1.000) |
| 6 | WATCHER | 3 | 0.05 | 0.25 | 0.186 ±0.010 (f 0.188) | 0.293 ±0.012 (f 0.300) | 0.363 (f 0.375) | 0.788 (f 0.800) |
| 6 | WATCHER | 3 | 0.05 | 0.5 | 0.224 ±0.010 (f 0.225) | 0.293 ±0.012 (f 0.300) | 0.235 (f 0.250) | 0.656 (f 0.667) |
| 6 | WATCHER | 3 | 0.05 | 0.75 | 0.259 ±0.011 (f 0.263) | 0.293 ±0.012 (f 0.300) | 0.118 (f 0.125) | 0.569 (f 0.571) |
| 6 | WATCHER | 3 | 0.1 | 0.0 | 0.292 ±0.012 (f 0.300) | 0.589 ±0.016 (f 0.600) | 0.504 (f 0.500) | 1.000 (f 1.000) |
| 6 | WATCHER | 3 | 0.1 | 0.25 | 0.371 ±0.013 (f 0.375) | 0.589 ±0.016 (f 0.600) | 0.370 (f 0.375) | 0.787 (f 0.800) |
| 6 | WATCHER | 3 | 0.1 | 0.5 | 0.453 ±0.015 (f 0.450) | 0.589 ±0.016 (f 0.600) | 0.231 (f 0.250) | 0.645 (f 0.667) |
| 6 | WATCHER | 3 | 0.1 | 0.75 | 0.522 ±0.016 (f 0.525) | 0.589 ±0.016 (f 0.600) | 0.113 (f 0.125) | 0.559 (f 0.571) |
| 6 | WATCHER | 3 | 0.2 | 0.0 | 0.591 ±0.015 (f 0.600) | 1.171 ±0.022 (f 1.200) | 0.496 (f 0.500) | 1.000 (f 1.000) |
| 6 | WATCHER | 3 | 0.2 | 0.25 | 0.734 ±0.017 (f 0.750) | 1.171 ±0.022 (f 1.200) | 0.374 (f 0.375) | 0.806 (f 0.800) |
| 6 | WATCHER | 3 | 0.2 | 0.5 | 0.886 ±0.019 (f 0.900) | 1.171 ±0.022 (f 1.200) | 0.244 (f 0.250) | 0.667 (f 0.667) |
| 6 | WATCHER | 3 | 0.2 | 0.75 | 1.030 ±0.021 (f 1.050) | 1.171 ±0.022 (f 1.200) | 0.121 (f 0.125) | 0.574 (f 0.571) |
| 6 | WATCHER | 3 | 0.3 | 0.0 | 0.886 ±0.017 (f 0.900) | 1.782 ±0.025 (f 1.800) | 0.503 (f 0.500) | 1.000 (f 1.000) |
| 6 | WATCHER | 3 | 0.3 | 0.25 | 1.114 ±0.020 (f 1.125) | 1.782 ±0.025 (f 1.800) | 0.375 (f 0.375) | 0.795 (f 0.800) |
| 6 | WATCHER | 3 | 0.3 | 0.5 | 1.342 ±0.023 (f 1.350) | 1.782 ±0.025 (f 1.800) | 0.247 (f 0.250) | 0.660 (f 0.667) |
| 6 | WATCHER | 3 | 0.3 | 0.75 | 1.575 ±0.024 (f 1.575) | 1.782 ±0.025 (f 1.800) | 0.116 (f 0.125) | 0.562 (f 0.571) |
| 6 | WATCHER | 3 | 0.5 | 0.0 | 1.465 ±0.019 (f 1.500) | 2.931 ±0.027 (f 3.000) | 0.500 (f 0.500) | 1.000 (f 1.000) |
| 6 | WATCHER | 3 | 0.5 | 0.25 | 1.837 ±0.023 (f 1.875) | 2.931 ±0.027 (f 3.000) | 0.373 (f 0.375) | 0.798 (f 0.800) |
| 6 | WATCHER | 3 | 0.5 | 0.5 | 2.209 ±0.025 (f 2.250) | 2.931 ±0.027 (f 3.000) | 0.246 (f 0.250) | 0.663 (f 0.667) |
| 6 | WATCHER | 3 | 0.5 | 0.75 | 2.582 ±0.027 (f 2.625) | 2.931 ±0.027 (f 3.000) | 0.119 (f 0.125) | 0.567 (f 0.571) |
| 6 | WATCHER | 3 | 1.0 | 0.0 | 3.000 ±0.000 (f 3.000) | 6.000 ±0.000 (f 6.000) | 0.500 (f 0.500) | 1.000 (f 1.000) |
| 6 | WATCHER | 3 | 1.0 | 0.25 | 3.760 ±0.017 (f 3.750) | 6.000 ±0.000 (f 6.000) | 0.373 (f 0.375) | 0.798 (f 0.800) |
| 6 | WATCHER | 3 | 1.0 | 0.5 | 4.518 ±0.019 (f 4.500) | 6.000 ±0.000 (f 6.000) | 0.247 (f 0.250) | 0.664 (f 0.667) |
| 6 | WATCHER | 3 | 1.0 | 0.75 | 5.247 ±0.017 (f 5.250) | 6.000 ±0.000 (f 6.000) | 0.126 (f 0.125) | 0.572 (f 0.571) |
| 6 | UNSTABLE | 4 | 0.05 | 0.0 | 0.105 ±0.007 (f 0.100) | 0.303 ±0.012 (f 0.300) | 0.652 (f 0.667) | 1.000 (f 1.000) |
| 6 | UNSTABLE | 4 | 0.05 | 0.25 | 0.155 ±0.009 (f 0.150) | 0.303 ±0.012 (f 0.300) | 0.489 (f 0.500) | 0.681 (f 0.667) |
| 6 | UNSTABLE | 4 | 0.05 | 0.5 | 0.199 ±0.010 (f 0.200) | 0.303 ±0.012 (f 0.300) | 0.346 (f 0.333) | 0.531 (f 0.500) |
| 6 | UNSTABLE | 4 | 0.05 | 0.75 | 0.246 ±0.011 (f 0.250) | 0.303 ±0.012 (f 0.300) | 0.188 (f 0.167) | 0.428 (f 0.400) |
| 6 | UNSTABLE | 4 | 0.1 | 0.0 | 0.214 ±0.010 (f 0.200) | 0.630 ±0.017 (f 0.600) | 0.660 (f 0.667) | 1.000 (f 1.000) |
| 6 | UNSTABLE | 4 | 0.1 | 0.25 | 0.321 ±0.012 (f 0.300) | 0.630 ±0.017 (f 0.600) | 0.492 (f 0.500) | 0.669 (f 0.667) |
| 6 | UNSTABLE | 4 | 0.1 | 0.5 | 0.424 ±0.014 (f 0.400) | 0.630 ±0.017 (f 0.600) | 0.327 (f 0.333) | 0.505 (f 0.500) |
| 6 | UNSTABLE | 4 | 0.1 | 0.75 | 0.518 ±0.015 (f 0.500) | 0.630 ±0.017 (f 0.600) | 0.178 (f 0.167) | 0.414 (f 0.400) |
| 6 | UNSTABLE | 4 | 0.2 | 0.0 | 0.415 ±0.013 (f 0.400) | 1.230 ±0.022 (f 1.200) | 0.663 (f 0.667) | 1.000 (f 1.000) |
| 6 | UNSTABLE | 4 | 0.2 | 0.25 | 0.614 ±0.016 (f 0.600) | 1.230 ±0.022 (f 1.200) | 0.501 (f 0.500) | 0.676 (f 0.667) |
| 6 | UNSTABLE | 4 | 0.2 | 0.5 | 0.816 ±0.019 (f 0.800) | 1.230 ±0.022 (f 1.200) | 0.337 (f 0.333) | 0.509 (f 0.500) |
| 6 | UNSTABLE | 4 | 0.2 | 0.75 | 1.009 ±0.020 (f 1.000) | 1.230 ±0.022 (f 1.200) | 0.180 (f 0.167) | 0.411 (f 0.400) |
| 6 | UNSTABLE | 4 | 0.3 | 0.0 | 0.617 ±0.015 (f 0.600) | 1.825 ±0.026 (f 1.800) | 0.662 (f 0.667) | 1.000 (f 1.000) |
| 6 | UNSTABLE | 4 | 0.3 | 0.25 | 0.922 ±0.019 (f 0.900) | 1.825 ±0.026 (f 1.800) | 0.495 (f 0.500) | 0.668 (f 0.667) |
| 6 | UNSTABLE | 4 | 0.3 | 0.5 | 1.224 ±0.022 (f 1.200) | 1.825 ±0.026 (f 1.800) | 0.329 (f 0.333) | 0.504 (f 0.500) |
| 6 | UNSTABLE | 4 | 0.3 | 0.75 | 1.507 ±0.024 (f 1.500) | 1.825 ±0.026 (f 1.800) | 0.174 (f 0.167) | 0.409 (f 0.400) |
| 6 | UNSTABLE | 4 | 0.5 | 0.0 | 1.024 ±0.016 (f 1.000) | 3.028 ±0.028 (f 3.000) | 0.662 (f 0.667) | 1.000 (f 1.000) |
| 6 | UNSTABLE | 4 | 0.5 | 0.25 | 1.530 ±0.022 (f 1.500) | 3.028 ±0.028 (f 3.000) | 0.495 (f 0.500) | 0.669 (f 0.667) |
| 6 | UNSTABLE | 4 | 0.5 | 0.5 | 2.016 ±0.025 (f 2.000) | 3.028 ±0.028 (f 3.000) | 0.334 (f 0.333) | 0.508 (f 0.500) |
| 6 | UNSTABLE | 4 | 0.5 | 0.75 | 2.493 ±0.027 (f 2.500) | 3.028 ±0.028 (f 3.000) | 0.177 (f 0.167) | 0.411 (f 0.400) |
| 6 | UNSTABLE | 4 | 1.0 | 0.0 | 2.000 ±0.000 (f 2.000) | 6.000 ±0.000 (f 6.000) | 0.667 (f 0.667) | 1.000 (f 1.000) |
| 6 | UNSTABLE | 4 | 1.0 | 0.25 | 3.010 ±0.019 (f 3.000) | 6.000 ±0.000 (f 6.000) | 0.498 (f 0.500) | 0.664 (f 0.667) |
| 6 | UNSTABLE | 4 | 1.0 | 0.5 | 4.008 ±0.023 (f 4.000) | 6.000 ±0.000 (f 6.000) | 0.332 (f 0.333) | 0.499 (f 0.500) |
| 6 | UNSTABLE | 4 | 1.0 | 0.75 | 4.976 ±0.020 (f 5.000) | 6.000 ±0.000 (f 6.000) | 0.171 (f 0.167) | 0.402 (f 0.400) |
| 10 | STABLE | 2 | 0.05 | 0.0 | 0.392 ±0.014 (f 0.400) | 0.485 ±0.015 (f 0.500) | 0.193 (f 0.200) | 1.000 (f 1.000) |
| 10 | STABLE | 2 | 0.05 | 0.25 | 0.414 ±0.014 (f 0.425) | 0.485 ±0.015 (f 0.500) | 0.146 (f 0.150) | 0.946 (f 0.941) |
| 10 | STABLE | 2 | 0.05 | 0.5 | 0.440 ±0.015 (f 0.450) | 0.485 ±0.015 (f 0.500) | 0.094 (f 0.100) | 0.891 (f 0.889) |
| 10 | STABLE | 2 | 0.05 | 0.75 | 0.466 ±0.015 (f 0.475) | 0.485 ±0.015 (f 0.500) | 0.040 (f 0.050) | 0.841 (f 0.842) |
| 10 | STABLE | 2 | 0.1 | 0.0 | 0.796 ±0.019 (f 0.800) | 0.988 ±0.021 (f 1.000) | 0.194 (f 0.200) | 1.000 (f 1.000) |
| 10 | STABLE | 2 | 0.1 | 0.25 | 0.843 ±0.020 (f 0.850) | 0.988 ±0.021 (f 1.000) | 0.147 (f 0.150) | 0.945 (f 0.941) |
| 10 | STABLE | 2 | 0.1 | 0.5 | 0.894 ±0.020 (f 0.900) | 0.988 ±0.021 (f 1.000) | 0.095 (f 0.100) | 0.890 (f 0.889) |
| 10 | STABLE | 2 | 0.1 | 0.75 | 0.946 ±0.021 (f 0.950) | 0.988 ±0.021 (f 1.000) | 0.043 (f 0.050) | 0.842 (f 0.842) |
| 10 | STABLE | 2 | 0.2 | 0.0 | 1.605 ±0.026 (f 1.600) | 1.999 ±0.028 (f 2.000) | 0.197 (f 0.200) | 1.000 (f 1.000) |
| 10 | STABLE | 2 | 0.2 | 0.25 | 1.706 ±0.027 (f 1.700) | 1.999 ±0.028 (f 2.000) | 0.147 (f 0.150) | 0.941 (f 0.941) |
| 10 | STABLE | 2 | 0.2 | 0.5 | 1.805 ±0.027 (f 1.800) | 1.999 ±0.028 (f 2.000) | 0.097 (f 0.100) | 0.889 (f 0.889) |
| 10 | STABLE | 2 | 0.2 | 0.75 | 1.900 ±0.028 (f 1.900) | 1.999 ±0.028 (f 2.000) | 0.050 (f 0.050) | 0.845 (f 0.842) |
| 10 | STABLE | 2 | 0.3 | 0.0 | 2.406 ±0.029 (f 2.400) | 3.001 ±0.033 (f 3.000) | 0.198 (f 0.200) | 1.000 (f 1.000) |
| 10 | STABLE | 2 | 0.3 | 0.25 | 2.559 ±0.030 (f 2.550) | 3.001 ±0.033 (f 3.000) | 0.147 (f 0.150) | 0.940 (f 0.941) |
| 10 | STABLE | 2 | 0.3 | 0.5 | 2.712 ±0.031 (f 2.700) | 3.001 ±0.033 (f 3.000) | 0.096 (f 0.100) | 0.887 (f 0.889) |
| 10 | STABLE | 2 | 0.3 | 0.75 | 2.858 ±0.032 (f 2.850) | 3.001 ±0.033 (f 3.000) | 0.048 (f 0.050) | 0.842 (f 0.842) |
| 10 | STABLE | 2 | 0.5 | 0.0 | 3.993 ±0.031 (f 4.000) | 5.005 ±0.035 (f 5.000) | 0.202 (f 0.200) | 1.000 (f 1.000) |
| 10 | STABLE | 2 | 0.5 | 0.25 | 4.249 ±0.033 (f 4.250) | 5.005 ±0.035 (f 5.000) | 0.151 (f 0.150) | 0.940 (f 0.941) |
| 10 | STABLE | 2 | 0.5 | 0.5 | 4.508 ±0.034 (f 4.500) | 5.005 ±0.035 (f 5.000) | 0.099 (f 0.100) | 0.886 (f 0.889) |
| 10 | STABLE | 2 | 0.5 | 0.75 | 4.758 ±0.035 (f 4.750) | 5.005 ±0.035 (f 5.000) | 0.049 (f 0.050) | 0.839 (f 0.842) |
| 10 | STABLE | 2 | 1.0 | 0.0 | 8.000 ±0.000 (f 8.000) | 10.000 ±0.000 (f 10.000) | 0.200 (f 0.200) | 1.000 (f 1.000) |
| 10 | STABLE | 2 | 1.0 | 0.25 | 8.507 ±0.014 (f 8.500) | 10.000 ±0.000 (f 10.000) | 0.149 (f 0.150) | 0.940 (f 0.941) |
| 10 | STABLE | 2 | 1.0 | 0.5 | 9.015 ±0.016 (f 9.000) | 10.000 ±0.000 (f 10.000) | 0.099 (f 0.100) | 0.887 (f 0.889) |
| 10 | STABLE | 2 | 1.0 | 0.75 | 9.508 ±0.014 (f 9.500) | 10.000 ±0.000 (f 10.000) | 0.049 (f 0.050) | 0.841 (f 0.842) |
| 10 | WATCHER | 3 | 0.05 | 0.0 | 0.365 ±0.013 (f 0.350) | 0.516 ±0.016 (f 0.500) | 0.292 (f 0.300) | 1.000 (f 1.000) |
| 10 | WATCHER | 3 | 0.05 | 0.25 | 0.407 ±0.014 (f 0.388) | 0.516 ±0.016 (f 0.500) | 0.211 (f 0.225) | 0.897 (f 0.903) |
| 10 | WATCHER | 3 | 0.05 | 0.5 | 0.442 ±0.015 (f 0.425) | 0.516 ±0.016 (f 0.500) | 0.144 (f 0.150) | 0.827 (f 0.824) |
| 10 | WATCHER | 3 | 0.05 | 0.75 | 0.474 ±0.015 (f 0.463) | 0.516 ±0.016 (f 0.500) | 0.082 (f 0.075) | 0.771 (f 0.757) |
| 10 | WATCHER | 3 | 0.1 | 0.0 | 0.705 ±0.018 (f 0.700) | 1.001 ±0.021 (f 1.000) | 0.296 (f 0.300) | 1.000 (f 1.000) |
| 10 | WATCHER | 3 | 0.1 | 0.25 | 0.783 ±0.019 (f 0.775) | 1.001 ±0.021 (f 1.000) | 0.218 (f 0.225) | 0.900 (f 0.903) |
| 10 | WATCHER | 3 | 0.1 | 0.5 | 0.849 ±0.020 (f 0.850) | 1.001 ±0.021 (f 1.000) | 0.152 (f 0.150) | 0.830 (f 0.824) |
| 10 | WATCHER | 3 | 0.1 | 0.75 | 0.921 ±0.021 (f 0.925) | 1.001 ±0.021 (f 1.000) | 0.079 (f 0.075) | 0.765 (f 0.757) |
| 10 | WATCHER | 3 | 0.2 | 0.0 | 1.399 ±0.024 (f 1.400) | 2.000 ±0.029 (f 2.000) | 0.301 (f 0.300) | 1.000 (f 1.000) |
| 10 | WATCHER | 3 | 0.2 | 0.25 | 1.554 ±0.025 (f 1.550) | 2.000 ±0.029 (f 2.000) | 0.223 (f 0.225) | 0.900 (f 0.903) |
| 10 | WATCHER | 3 | 0.2 | 0.5 | 1.696 ±0.026 (f 1.700) | 2.000 ±0.029 (f 2.000) | 0.152 (f 0.150) | 0.825 (f 0.824) |
| 10 | WATCHER | 3 | 0.2 | 0.75 | 1.847 ±0.028 (f 1.850) | 2.000 ±0.029 (f 2.000) | 0.076 (f 0.075) | 0.757 (f 0.757) |
| 10 | WATCHER | 3 | 0.3 | 0.0 | 2.113 ±0.027 (f 2.100) | 3.011 ±0.032 (f 3.000) | 0.298 (f 0.300) | 1.000 (f 1.000) |
| 10 | WATCHER | 3 | 0.3 | 0.25 | 2.339 ±0.029 (f 2.325) | 3.011 ±0.032 (f 3.000) | 0.223 (f 0.225) | 0.903 (f 0.903) |
| 10 | WATCHER | 3 | 0.3 | 0.5 | 2.557 ±0.030 (f 2.550) | 3.011 ±0.032 (f 3.000) | 0.151 (f 0.150) | 0.826 (f 0.824) |
| 10 | WATCHER | 3 | 0.3 | 0.75 | 2.787 ±0.031 (f 2.775) | 3.011 ±0.032 (f 3.000) | 0.075 (f 0.075) | 0.758 (f 0.757) |
| 10 | WATCHER | 3 | 0.5 | 0.0 | 3.507 ±0.029 (f 3.500) | 5.008 ±0.034 (f 5.000) | 0.300 (f 0.300) | 1.000 (f 1.000) |
| 10 | WATCHER | 3 | 0.5 | 0.25 | 3.875 ±0.032 (f 3.875) | 5.008 ±0.034 (f 5.000) | 0.226 (f 0.225) | 0.905 (f 0.903) |
| 10 | WATCHER | 3 | 0.5 | 0.5 | 4.253 ±0.033 (f 4.250) | 5.008 ±0.034 (f 5.000) | 0.151 (f 0.150) | 0.825 (f 0.824) |
| 10 | WATCHER | 3 | 0.5 | 0.75 | 4.636 ±0.034 (f 4.625) | 5.008 ±0.034 (f 5.000) | 0.074 (f 0.075) | 0.756 (f 0.757) |
| 10 | WATCHER | 3 | 1.0 | 0.0 | 7.000 ±0.000 (f 7.000) | 10.000 ±0.000 (f 10.000) | 0.300 (f 0.300) | 1.000 (f 1.000) |
| 10 | WATCHER | 3 | 1.0 | 0.25 | 7.758 ±0.017 (f 7.750) | 10.000 ±0.000 (f 10.000) | 0.224 (f 0.225) | 0.902 (f 0.903) |
| 10 | WATCHER | 3 | 1.0 | 0.5 | 8.520 ±0.019 (f 8.500) | 10.000 ±0.000 (f 10.000) | 0.148 (f 0.150) | 0.822 (f 0.824) |
| 10 | WATCHER | 3 | 1.0 | 0.75 | 9.254 ±0.017 (f 9.250) | 10.000 ±0.000 (f 10.000) | 0.075 (f 0.075) | 0.756 (f 0.757) |
| 10 | UNSTABLE | 4 | 0.05 | 0.0 | 0.312 ±0.012 (f 0.300) | 0.512 ±0.016 (f 0.500) | 0.391 (f 0.400) | 1.000 (f 1.000) |
| 10 | UNSTABLE | 4 | 0.05 | 0.25 | 0.359 ±0.013 (f 0.350) | 0.512 ±0.016 (f 0.500) | 0.300 (f 0.300) | 0.869 (f 0.857) |
| 10 | UNSTABLE | 4 | 0.05 | 0.5 | 0.409 ±0.014 (f 0.400) | 0.512 ±0.016 (f 0.500) | 0.202 (f 0.200) | 0.763 (f 0.750) |
| 10 | UNSTABLE | 4 | 0.05 | 0.75 | 0.464 ±0.015 (f 0.450) | 0.512 ±0.016 (f 0.500) | 0.096 (f 0.100) | 0.673 (f 0.667) |
| 10 | UNSTABLE | 4 | 0.1 | 0.0 | 0.625 ±0.017 (f 0.600) | 1.032 ±0.022 (f 1.000) | 0.395 (f 0.400) | 1.000 (f 1.000) |
| 10 | UNSTABLE | 4 | 0.1 | 0.25 | 0.719 ±0.019 (f 0.700) | 1.032 ±0.022 (f 1.000) | 0.303 (f 0.300) | 0.869 (f 0.857) |
| 10 | UNSTABLE | 4 | 0.1 | 0.5 | 0.819 ±0.020 (f 0.800) | 1.032 ±0.022 (f 1.000) | 0.206 (f 0.200) | 0.763 (f 0.750) |
| 10 | UNSTABLE | 4 | 0.1 | 0.75 | 0.927 ±0.021 (f 0.900) | 1.032 ±0.022 (f 1.000) | 0.101 (f 0.100) | 0.673 (f 0.667) |
| 10 | UNSTABLE | 4 | 0.2 | 0.0 | 1.208 ±0.022 (f 1.200) | 2.015 ±0.029 (f 2.000) | 0.400 (f 0.400) | 1.000 (f 1.000) |
| 10 | UNSTABLE | 4 | 0.2 | 0.25 | 1.392 ±0.024 (f 1.400) | 2.015 ±0.029 (f 2.000) | 0.309 (f 0.300) | 0.868 (f 0.857) |
| 10 | UNSTABLE | 4 | 0.2 | 0.5 | 1.593 ±0.026 (f 1.600) | 2.015 ±0.029 (f 2.000) | 0.209 (f 0.200) | 0.758 (f 0.750) |
| 10 | UNSTABLE | 4 | 0.2 | 0.75 | 1.805 ±0.028 (f 1.800) | 2.015 ±0.029 (f 2.000) | 0.104 (f 0.100) | 0.670 (f 0.667) |
| 10 | UNSTABLE | 4 | 0.3 | 0.0 | 1.778 ±0.025 (f 1.800) | 2.986 ±0.033 (f 3.000) | 0.405 (f 0.400) | 1.000 (f 1.000) |
| 10 | UNSTABLE | 4 | 0.3 | 0.25 | 2.065 ±0.028 (f 2.100) | 2.986 ±0.033 (f 3.000) | 0.308 (f 0.300) | 0.861 (f 0.857) |
| 10 | UNSTABLE | 4 | 0.3 | 0.5 | 2.366 ±0.030 (f 2.400) | 2.986 ±0.033 (f 3.000) | 0.208 (f 0.200) | 0.751 (f 0.750) |
| 10 | UNSTABLE | 4 | 0.3 | 0.75 | 2.674 ±0.032 (f 2.700) | 2.986 ±0.033 (f 3.000) | 0.104 (f 0.100) | 0.665 (f 0.667) |
| 10 | UNSTABLE | 4 | 0.5 | 0.0 | 2.992 ±0.027 (f 3.000) | 4.981 ±0.034 (f 5.000) | 0.399 (f 0.400) | 1.000 (f 1.000) |
| 10 | UNSTABLE | 4 | 0.5 | 0.25 | 3.472 ±0.031 (f 3.500) | 4.981 ±0.034 (f 5.000) | 0.303 (f 0.300) | 0.862 (f 0.857) |
| 10 | UNSTABLE | 4 | 0.5 | 0.5 | 3.967 ±0.033 (f 4.000) | 4.981 ±0.034 (f 5.000) | 0.204 (f 0.200) | 0.754 (f 0.750) |
| 10 | UNSTABLE | 4 | 0.5 | 0.75 | 4.465 ±0.034 (f 4.500) | 4.981 ±0.034 (f 5.000) | 0.104 (f 0.100) | 0.670 (f 0.667) |
| 10 | UNSTABLE | 4 | 1.0 | 0.0 | 6.000 ±0.000 (f 6.000) | 10.000 ±0.000 (f 10.000) | 0.400 (f 0.400) | 1.000 (f 1.000) |
| 10 | UNSTABLE | 4 | 1.0 | 0.25 | 6.997 ±0.019 (f 7.000) | 10.000 ±0.000 (f 10.000) | 0.300 (f 0.300) | 0.857 (f 0.857) |
| 10 | UNSTABLE | 4 | 1.0 | 0.5 | 7.984 ±0.022 (f 8.000) | 10.000 ±0.000 (f 10.000) | 0.202 (f 0.200) | 0.752 (f 0.750) |
| 10 | UNSTABLE | 4 | 1.0 | 0.75 | 8.974 ±0.020 (f 9.000) | 10.000 ±0.000 (f 10.000) | 0.103 (f 0.100) | 0.669 (f 0.667) |

### Independent misses: questions and pass rate

| n | severity | b | p | g | questions shown, mean | 95th percentile | pass rate |
|---|---|---|---|---|---|---|---|
| 3 | STABLE | 2 | 0.05 | 0.0 | 2.099 | 3 | 0.902 (f 0.902) |
| 3 | STABLE | 2 | 0.05 | 0.25 | 2.078 | 3 | 0.923 (f 0.926) |
| 3 | STABLE | 2 | 0.05 | 0.5 | 2.046 | 2 | 0.954 (f 0.951) |
| 3 | STABLE | 2 | 0.05 | 0.75 | 2.022 | 2 | 0.979 (f 0.975) |
| 3 | STABLE | 2 | 0.1 | 0.0 | 2.201 | 3 | 0.808 (f 0.810) |
| 3 | STABLE | 2 | 0.1 | 0.25 | 2.154 | 3 | 0.852 (f 0.856) |
| 3 | STABLE | 2 | 0.1 | 0.5 | 2.098 | 3 | 0.905 (f 0.902) |
| 3 | STABLE | 2 | 0.1 | 0.75 | 2.047 | 2 | 0.954 (f 0.951) |
| 3 | STABLE | 2 | 0.2 | 0.0 | 2.416 | 3 | 0.627 (f 0.640) |
| 3 | STABLE | 2 | 0.2 | 0.25 | 2.308 | 3 | 0.715 (f 0.722) |
| 3 | STABLE | 2 | 0.2 | 0.5 | 2.191 | 3 | 0.820 (f 0.810) |
| 3 | STABLE | 2 | 0.2 | 0.75 | 2.098 | 3 | 0.904 (f 0.902) |
| 3 | STABLE | 2 | 0.3 | 0.0 | 2.600 | 4 | 0.480 (f 0.490) |
| 3 | STABLE | 2 | 0.3 | 0.25 | 2.449 | 3 | 0.593 (f 0.601) |
| 3 | STABLE | 2 | 0.3 | 0.5 | 2.285 | 3 | 0.733 (f 0.722) |
| 3 | STABLE | 2 | 0.3 | 0.75 | 2.151 | 3 | 0.857 (f 0.856) |
| 3 | STABLE | 2 | 0.5 | 0.0 | 3.002 | 4 | 0.248 (f 0.250) |
| 3 | STABLE | 2 | 0.5 | 0.25 | 2.747 | 4 | 0.387 (f 0.391) |
| 3 | STABLE | 2 | 0.5 | 0.5 | 2.473 | 4 | 0.587 (f 0.562) |
| 3 | STABLE | 2 | 0.5 | 0.75 | 2.249 | 3 | 0.767 (f 0.766) |
| 3 | STABLE | 2 | 1.0 | 0.0 | 4.000 | 4 | 0.000 (f 0.000) |
| 3 | STABLE | 2 | 1.0 | 0.25 | 3.488 | 4 | 0.069 (f 0.062) |
| 3 | STABLE | 2 | 1.0 | 0.5 | 2.967 | 4 | 0.274 (f 0.250) |
| 3 | STABLE | 2 | 1.0 | 0.75 | 2.499 | 4 | 0.560 (f 0.562) |
| 3 | WATCHER | 3 | 0.05 | 0.0 | 3.144 | 4 | 0.860 (f 0.857) |
| 3 | WATCHER | 3 | 0.05 | 0.25 | 3.104 | 4 | 0.900 (f 0.892) |
| 3 | WATCHER | 3 | 0.05 | 0.5 | 3.066 | 4 | 0.936 (f 0.927) |
| 3 | WATCHER | 3 | 0.05 | 0.75 | 3.032 | 3 | 0.968 (f 0.963) |
| 3 | WATCHER | 3 | 0.1 | 0.0 | 3.300 | 4 | 0.728 (f 0.729) |
| 3 | WATCHER | 3 | 0.1 | 0.25 | 3.225 | 4 | 0.795 (f 0.791) |
| 3 | WATCHER | 3 | 0.1 | 0.5 | 3.150 | 4 | 0.858 (f 0.857) |
| 3 | WATCHER | 3 | 0.1 | 0.75 | 3.082 | 4 | 0.920 (f 0.927) |
| 3 | WATCHER | 3 | 0.2 | 0.0 | 3.610 | 5 | 0.506 (f 0.512) |
| 3 | WATCHER | 3 | 0.2 | 0.25 | 3.467 | 5 | 0.606 (f 0.614) |
| 3 | WATCHER | 3 | 0.2 | 0.5 | 3.312 | 4 | 0.722 (f 0.729) |
| 3 | WATCHER | 3 | 0.2 | 0.75 | 3.156 | 4 | 0.851 (f 0.857) |
| 3 | WATCHER | 3 | 0.3 | 0.0 | 3.912 | 5 | 0.335 (f 0.343) |
| 3 | WATCHER | 3 | 0.3 | 0.25 | 3.693 | 5 | 0.448 (f 0.465) |
| 3 | WATCHER | 3 | 0.3 | 0.5 | 3.470 | 5 | 0.597 (f 0.614) |
| 3 | WATCHER | 3 | 0.3 | 0.75 | 3.239 | 4 | 0.774 (f 0.791) |
| 3 | WATCHER | 3 | 0.5 | 0.0 | 4.489 | 6 | 0.122 (f 0.125) |
| 3 | WATCHER | 3 | 0.5 | 0.25 | 4.119 | 5 | 0.230 (f 0.244) |
| 3 | WATCHER | 3 | 0.5 | 0.5 | 3.753 | 5 | 0.409 (f 0.422) |
| 3 | WATCHER | 3 | 0.5 | 0.75 | 3.385 | 4 | 0.654 (f 0.670) |
| 3 | WATCHER | 3 | 1.0 | 0.0 | 6.000 | 6 | 0.000 (f 0.000) |
| 3 | WATCHER | 3 | 1.0 | 0.25 | 5.255 | 6 | 0.011 (f 0.016) |
| 3 | WATCHER | 3 | 1.0 | 0.5 | 4.508 | 6 | 0.118 (f 0.125) |
| 3 | WATCHER | 3 | 1.0 | 0.75 | 3.734 | 5 | 0.430 (f 0.422) |
| 3 | UNSTABLE | 3 | 0.05 | 0.0 | 3.147 | 4 | 0.860 (f 0.857) |
| 3 | UNSTABLE | 3 | 0.05 | 0.25 | 3.115 | 4 | 0.886 (f 0.892) |
| 3 | UNSTABLE | 3 | 0.05 | 0.5 | 3.071 | 4 | 0.929 (f 0.927) |
| 3 | UNSTABLE | 3 | 0.05 | 0.75 | 3.038 | 3 | 0.962 (f 0.963) |
| 3 | UNSTABLE | 3 | 0.1 | 0.0 | 3.289 | 4 | 0.736 (f 0.729) |
| 3 | UNSTABLE | 3 | 0.1 | 0.25 | 3.224 | 4 | 0.788 (f 0.791) |
| 3 | UNSTABLE | 3 | 0.1 | 0.5 | 3.144 | 4 | 0.859 (f 0.857) |
| 3 | UNSTABLE | 3 | 0.1 | 0.75 | 3.079 | 4 | 0.922 (f 0.927) |
| 3 | UNSTABLE | 3 | 0.2 | 0.0 | 3.583 | 5 | 0.520 (f 0.512) |
| 3 | UNSTABLE | 3 | 0.2 | 0.25 | 3.452 | 5 | 0.612 (f 0.614) |
| 3 | UNSTABLE | 3 | 0.2 | 0.5 | 3.300 | 4 | 0.727 (f 0.729) |
| 3 | UNSTABLE | 3 | 0.2 | 0.75 | 3.148 | 4 | 0.859 (f 0.857) |
| 3 | UNSTABLE | 3 | 0.3 | 0.0 | 3.882 | 5 | 0.344 (f 0.343) |
| 3 | UNSTABLE | 3 | 0.3 | 0.25 | 3.678 | 5 | 0.462 (f 0.465) |
| 3 | UNSTABLE | 3 | 0.3 | 0.5 | 3.446 | 5 | 0.614 (f 0.614) |
| 3 | UNSTABLE | 3 | 0.3 | 0.75 | 3.219 | 4 | 0.794 (f 0.791) |
| 3 | UNSTABLE | 3 | 0.5 | 0.0 | 4.492 | 6 | 0.132 (f 0.125) |
| 3 | UNSTABLE | 3 | 0.5 | 0.25 | 4.138 | 6 | 0.239 (f 0.244) |
| 3 | UNSTABLE | 3 | 0.5 | 0.5 | 3.756 | 5 | 0.412 (f 0.422) |
| 3 | UNSTABLE | 3 | 0.5 | 0.75 | 3.369 | 4 | 0.673 (f 0.670) |
| 3 | UNSTABLE | 3 | 1.0 | 0.0 | 6.000 | 6 | 0.000 (f 0.000) |
| 3 | UNSTABLE | 3 | 1.0 | 0.25 | 5.263 | 6 | 0.018 (f 0.016) |
| 3 | UNSTABLE | 3 | 1.0 | 0.5 | 4.505 | 6 | 0.119 (f 0.125) |
| 3 | UNSTABLE | 3 | 1.0 | 0.75 | 3.741 | 5 | 0.426 (f 0.422) |
| 6 | STABLE | 2 | 0.05 | 0.0 | 2.113 | 3 | 0.891 (f 0.902) |
| 6 | STABLE | 2 | 0.05 | 0.25 | 2.086 | 3 | 0.915 (f 0.926) |
| 6 | STABLE | 2 | 0.05 | 0.5 | 2.063 | 3 | 0.938 (f 0.951) |
| 6 | STABLE | 2 | 0.05 | 0.75 | 2.032 | 2 | 0.969 (f 0.975) |
| 6 | STABLE | 2 | 0.1 | 0.0 | 2.216 | 3 | 0.794 (f 0.810) |
| 6 | STABLE | 2 | 0.1 | 0.25 | 2.162 | 3 | 0.843 (f 0.856) |
| 6 | STABLE | 2 | 0.1 | 0.5 | 2.117 | 3 | 0.885 (f 0.902) |
| 6 | STABLE | 2 | 0.1 | 0.75 | 2.054 | 3 | 0.947 (f 0.951) |
| 6 | STABLE | 2 | 0.2 | 0.0 | 2.422 | 3 | 0.618 (f 0.640) |
| 6 | STABLE | 2 | 0.2 | 0.25 | 2.319 | 3 | 0.702 (f 0.722) |
| 6 | STABLE | 2 | 0.2 | 0.5 | 2.223 | 3 | 0.788 (f 0.810) |
| 6 | STABLE | 2 | 0.2 | 0.75 | 2.108 | 3 | 0.894 (f 0.902) |
| 6 | STABLE | 2 | 0.3 | 0.0 | 2.636 | 4 | 0.469 (f 0.490) |
| 6 | STABLE | 2 | 0.3 | 0.25 | 2.485 | 4 | 0.574 (f 0.601) |
| 6 | STABLE | 2 | 0.3 | 0.5 | 2.325 | 3 | 0.701 (f 0.722) |
| 6 | STABLE | 2 | 0.3 | 0.75 | 2.159 | 3 | 0.845 (f 0.856) |
| 6 | STABLE | 2 | 0.5 | 0.0 | 3.014 | 4 | 0.237 (f 0.250) |
| 6 | STABLE | 2 | 0.5 | 0.25 | 2.764 | 4 | 0.380 (f 0.391) |
| 6 | STABLE | 2 | 0.5 | 0.5 | 2.519 | 4 | 0.551 (f 0.562) |
| 6 | STABLE | 2 | 0.5 | 0.75 | 2.256 | 3 | 0.757 (f 0.766) |
| 6 | STABLE | 2 | 1.0 | 0.0 | 3.999 | 4 | 0.000 (f 0.000) |
| 6 | STABLE | 2 | 1.0 | 0.25 | 3.506 | 4 | 0.069 (f 0.062) |
| 6 | STABLE | 2 | 1.0 | 0.5 | 3.014 | 4 | 0.254 (f 0.250) |
| 6 | STABLE | 2 | 1.0 | 0.75 | 2.502 | 4 | 0.556 (f 0.562) |
| 6 | WATCHER | 3 | 0.05 | 0.0 | 3.146 | 4 | 0.860 (f 0.857) |
| 6 | WATCHER | 3 | 0.05 | 0.25 | 3.107 | 4 | 0.897 (f 0.892) |
| 6 | WATCHER | 3 | 0.05 | 0.5 | 3.069 | 4 | 0.932 (f 0.927) |
| 6 | WATCHER | 3 | 0.05 | 0.75 | 3.034 | 3 | 0.966 (f 0.963) |
| 6 | WATCHER | 3 | 0.1 | 0.0 | 3.296 | 4 | 0.728 (f 0.729) |
| 6 | WATCHER | 3 | 0.1 | 0.25 | 3.217 | 4 | 0.796 (f 0.791) |
| 6 | WATCHER | 3 | 0.1 | 0.5 | 3.135 | 4 | 0.870 (f 0.857) |
| 6 | WATCHER | 3 | 0.1 | 0.75 | 3.067 | 4 | 0.935 (f 0.927) |
| 6 | WATCHER | 3 | 0.2 | 0.0 | 3.580 | 5 | 0.519 (f 0.512) |
| 6 | WATCHER | 3 | 0.2 | 0.25 | 3.438 | 5 | 0.620 (f 0.614) |
| 6 | WATCHER | 3 | 0.2 | 0.5 | 3.285 | 4 | 0.738 (f 0.729) |
| 6 | WATCHER | 3 | 0.2 | 0.75 | 3.142 | 4 | 0.866 (f 0.857) |
| 6 | WATCHER | 3 | 0.3 | 0.0 | 3.896 | 5 | 0.339 (f 0.343) |
| 6 | WATCHER | 3 | 0.3 | 0.25 | 3.667 | 5 | 0.462 (f 0.465) |
| 6 | WATCHER | 3 | 0.3 | 0.5 | 3.439 | 5 | 0.619 (f 0.614) |
| 6 | WATCHER | 3 | 0.3 | 0.75 | 3.207 | 4 | 0.810 (f 0.791) |
| 6 | WATCHER | 3 | 0.5 | 0.0 | 4.465 | 6 | 0.124 (f 0.125) |
| 6 | WATCHER | 3 | 0.5 | 0.25 | 4.094 | 5 | 0.248 (f 0.244) |
| 6 | WATCHER | 3 | 0.5 | 0.5 | 3.721 | 5 | 0.435 (f 0.422) |
| 6 | WATCHER | 3 | 0.5 | 0.75 | 3.349 | 4 | 0.695 (f 0.670) |
| 6 | WATCHER | 3 | 1.0 | 0.0 | 6.000 | 6 | 0.000 (f 0.000) |
| 6 | WATCHER | 3 | 1.0 | 0.25 | 5.239 | 6 | 0.018 (f 0.016) |
| 6 | WATCHER | 3 | 1.0 | 0.5 | 4.482 | 6 | 0.133 (f 0.125) |
| 6 | WATCHER | 3 | 1.0 | 0.75 | 3.753 | 5 | 0.427 (f 0.422) |
| 6 | UNSTABLE | 4 | 0.05 | 0.0 | 4.197 | 5 | 0.812 (f 0.815) |
| 6 | UNSTABLE | 4 | 0.05 | 0.25 | 4.148 | 5 | 0.857 (f 0.858) |
| 6 | UNSTABLE | 4 | 0.05 | 0.5 | 4.104 | 5 | 0.897 (f 0.904) |
| 6 | UNSTABLE | 4 | 0.05 | 0.75 | 4.056 | 5 | 0.944 (f 0.951) |
| 6 | UNSTABLE | 4 | 0.1 | 0.0 | 4.415 | 5 | 0.639 (f 0.656) |
| 6 | UNSTABLE | 4 | 0.1 | 0.25 | 4.309 | 5 | 0.720 (f 0.732) |
| 6 | UNSTABLE | 4 | 0.1 | 0.5 | 4.205 | 5 | 0.809 (f 0.815) |
| 6 | UNSTABLE | 4 | 0.1 | 0.75 | 4.112 | 5 | 0.893 (f 0.904) |
| 6 | UNSTABLE | 4 | 0.2 | 0.0 | 4.814 | 6 | 0.403 (f 0.410) |
| 6 | UNSTABLE | 4 | 0.2 | 0.25 | 4.615 | 6 | 0.510 (f 0.522) |
| 6 | UNSTABLE | 4 | 0.2 | 0.5 | 4.414 | 6 | 0.647 (f 0.656) |
| 6 | UNSTABLE | 4 | 0.2 | 0.75 | 4.221 | 5 | 0.795 (f 0.815) |
| 6 | UNSTABLE | 4 | 0.3 | 0.0 | 5.208 | 7 | 0.244 (f 0.240) |
| 6 | UNSTABLE | 4 | 0.3 | 0.25 | 4.902 | 6 | 0.358 (f 0.361) |
| 6 | UNSTABLE | 4 | 0.3 | 0.5 | 4.601 | 6 | 0.528 (f 0.522) |
| 6 | UNSTABLE | 4 | 0.3 | 0.75 | 4.318 | 5 | 0.719 (f 0.732) |
| 6 | UNSTABLE | 4 | 0.5 | 0.0 | 6.004 | 8 | 0.065 (f 0.062) |
| 6 | UNSTABLE | 4 | 0.5 | 0.25 | 5.497 | 7 | 0.149 (f 0.153) |
| 6 | UNSTABLE | 4 | 0.5 | 0.5 | 5.011 | 7 | 0.309 (f 0.316) |
| 6 | UNSTABLE | 4 | 0.5 | 0.75 | 4.535 | 6 | 0.561 (f 0.586) |
| 6 | UNSTABLE | 4 | 1.0 | 0.0 | 7.999 | 8 | 0.000 (f 0.000) |
| 6 | UNSTABLE | 4 | 1.0 | 0.25 | 6.989 | 8 | 0.004 (f 0.004) |
| 6 | UNSTABLE | 4 | 1.0 | 0.5 | 5.991 | 8 | 0.061 (f 0.062) |
| 6 | UNSTABLE | 4 | 1.0 | 0.75 | 5.023 | 7 | 0.314 (f 0.316) |
| 10 | STABLE | 2 | 0.05 | 0.0 | 2.094 | 3 | 0.910 (f 0.902) |
| 10 | STABLE | 2 | 0.05 | 0.25 | 2.071 | 3 | 0.931 (f 0.926) |
| 10 | STABLE | 2 | 0.05 | 0.5 | 2.046 | 2 | 0.955 (f 0.951) |
| 10 | STABLE | 2 | 0.05 | 0.75 | 2.019 | 2 | 0.981 (f 0.975) |
| 10 | STABLE | 2 | 0.1 | 0.0 | 2.192 | 3 | 0.820 (f 0.810) |
| 10 | STABLE | 2 | 0.1 | 0.25 | 2.146 | 3 | 0.863 (f 0.856) |
| 10 | STABLE | 2 | 0.1 | 0.5 | 2.094 | 3 | 0.909 (f 0.902) |
| 10 | STABLE | 2 | 0.1 | 0.75 | 2.042 | 2 | 0.958 (f 0.951) |
| 10 | STABLE | 2 | 0.2 | 0.0 | 2.393 | 3 | 0.644 (f 0.640) |
| 10 | STABLE | 2 | 0.2 | 0.25 | 2.293 | 3 | 0.731 (f 0.722) |
| 10 | STABLE | 2 | 0.2 | 0.5 | 2.194 | 3 | 0.814 (f 0.810) |
| 10 | STABLE | 2 | 0.2 | 0.75 | 2.099 | 3 | 0.902 (f 0.902) |
| 10 | STABLE | 2 | 0.3 | 0.0 | 2.595 | 4 | 0.493 (f 0.490) |
| 10 | STABLE | 2 | 0.3 | 0.25 | 2.442 | 4 | 0.610 (f 0.601) |
| 10 | STABLE | 2 | 0.3 | 0.5 | 2.288 | 3 | 0.733 (f 0.722) |
| 10 | STABLE | 2 | 0.3 | 0.75 | 2.143 | 3 | 0.862 (f 0.856) |
| 10 | STABLE | 2 | 0.5 | 0.0 | 3.011 | 4 | 0.248 (f 0.250) |
| 10 | STABLE | 2 | 0.5 | 0.25 | 2.756 | 4 | 0.383 (f 0.391) |
| 10 | STABLE | 2 | 0.5 | 0.5 | 2.496 | 4 | 0.558 (f 0.562) |
| 10 | STABLE | 2 | 0.5 | 0.75 | 2.247 | 3 | 0.766 (f 0.766) |
| 10 | STABLE | 2 | 1.0 | 0.0 | 3.999 | 4 | 0.000 (f 0.000) |
| 10 | STABLE | 2 | 1.0 | 0.25 | 3.493 | 4 | 0.059 (f 0.062) |
| 10 | STABLE | 2 | 1.0 | 0.5 | 2.985 | 4 | 0.249 (f 0.250) |
| 10 | STABLE | 2 | 1.0 | 0.75 | 2.493 | 4 | 0.571 (f 0.562) |
| 10 | WATCHER | 3 | 0.05 | 0.0 | 3.151 | 4 | 0.857 (f 0.857) |
| 10 | WATCHER | 3 | 0.05 | 0.25 | 3.109 | 4 | 0.894 (f 0.892) |
| 10 | WATCHER | 3 | 0.05 | 0.5 | 3.075 | 4 | 0.926 (f 0.927) |
| 10 | WATCHER | 3 | 0.05 | 0.75 | 3.042 | 3 | 0.958 (f 0.963) |
| 10 | WATCHER | 3 | 0.1 | 0.0 | 3.296 | 4 | 0.727 (f 0.729) |
| 10 | WATCHER | 3 | 0.1 | 0.25 | 3.218 | 4 | 0.794 (f 0.791) |
| 10 | WATCHER | 3 | 0.1 | 0.5 | 3.152 | 4 | 0.851 (f 0.857) |
| 10 | WATCHER | 3 | 0.1 | 0.75 | 3.079 | 4 | 0.921 (f 0.927) |
| 10 | WATCHER | 3 | 0.2 | 0.0 | 3.600 | 5 | 0.513 (f 0.512) |
| 10 | WATCHER | 3 | 0.2 | 0.25 | 3.446 | 5 | 0.622 (f 0.614) |
| 10 | WATCHER | 3 | 0.2 | 0.5 | 3.304 | 4 | 0.726 (f 0.729) |
| 10 | WATCHER | 3 | 0.2 | 0.75 | 3.152 | 4 | 0.854 (f 0.857) |
| 10 | WATCHER | 3 | 0.3 | 0.0 | 3.897 | 5 | 0.343 (f 0.343) |
| 10 | WATCHER | 3 | 0.3 | 0.25 | 3.672 | 5 | 0.472 (f 0.465) |
| 10 | WATCHER | 3 | 0.3 | 0.5 | 3.454 | 5 | 0.609 (f 0.614) |
| 10 | WATCHER | 3 | 0.3 | 0.75 | 3.224 | 4 | 0.793 (f 0.791) |
| 10 | WATCHER | 3 | 0.5 | 0.0 | 4.500 | 6 | 0.128 (f 0.125) |
| 10 | WATCHER | 3 | 0.5 | 0.25 | 4.133 | 6 | 0.248 (f 0.244) |
| 10 | WATCHER | 3 | 0.5 | 0.5 | 3.755 | 5 | 0.419 (f 0.422) |
| 10 | WATCHER | 3 | 0.5 | 0.75 | 3.372 | 4 | 0.676 (f 0.670) |
| 10 | WATCHER | 3 | 1.0 | 0.0 | 5.998 | 6 | 0.000 (f 0.000) |
| 10 | WATCHER | 3 | 1.0 | 0.25 | 5.240 | 6 | 0.017 (f 0.016) |
| 10 | WATCHER | 3 | 1.0 | 0.5 | 4.479 | 6 | 0.129 (f 0.125) |
| 10 | WATCHER | 3 | 1.0 | 0.75 | 3.747 | 5 | 0.427 (f 0.422) |
| 10 | UNSTABLE | 4 | 0.05 | 0.0 | 4.200 | 5 | 0.817 (f 0.815) |
| 10 | UNSTABLE | 4 | 0.05 | 0.25 | 4.154 | 5 | 0.855 (f 0.858) |
| 10 | UNSTABLE | 4 | 0.05 | 0.5 | 4.104 | 5 | 0.900 (f 0.904) |
| 10 | UNSTABLE | 4 | 0.05 | 0.75 | 4.049 | 4 | 0.952 (f 0.951) |
| 10 | UNSTABLE | 4 | 0.1 | 0.0 | 4.407 | 6 | 0.654 (f 0.656) |
| 10 | UNSTABLE | 4 | 0.1 | 0.25 | 4.312 | 5 | 0.724 (f 0.732) |
| 10 | UNSTABLE | 4 | 0.1 | 0.5 | 4.213 | 5 | 0.803 (f 0.815) |
| 10 | UNSTABLE | 4 | 0.1 | 0.75 | 4.104 | 5 | 0.900 (f 0.904) |
| 10 | UNSTABLE | 4 | 0.2 | 0.0 | 4.807 | 6 | 0.414 (f 0.410) |
| 10 | UNSTABLE | 4 | 0.2 | 0.25 | 4.623 | 6 | 0.515 (f 0.522) |
| 10 | UNSTABLE | 4 | 0.2 | 0.5 | 4.422 | 6 | 0.643 (f 0.656) |
| 10 | UNSTABLE | 4 | 0.2 | 0.75 | 4.210 | 5 | 0.806 (f 0.815) |
| 10 | UNSTABLE | 4 | 0.3 | 0.0 | 5.208 | 7 | 0.236 (f 0.240) |
| 10 | UNSTABLE | 4 | 0.3 | 0.25 | 4.920 | 6 | 0.347 (f 0.361) |
| 10 | UNSTABLE | 4 | 0.3 | 0.5 | 4.620 | 6 | 0.505 (f 0.522) |
| 10 | UNSTABLE | 4 | 0.3 | 0.75 | 4.311 | 5 | 0.724 (f 0.732) |
| 10 | UNSTABLE | 4 | 0.5 | 0.0 | 5.989 | 8 | 0.062 (f 0.062) |
| 10 | UNSTABLE | 4 | 0.5 | 0.25 | 5.509 | 7 | 0.148 (f 0.153) |
| 10 | UNSTABLE | 4 | 0.5 | 0.5 | 5.014 | 6 | 0.301 (f 0.316) |
| 10 | UNSTABLE | 4 | 0.5 | 0.75 | 4.516 | 6 | 0.575 (f 0.586) |
| 10 | UNSTABLE | 4 | 1.0 | 0.0 | 7.998 | 8 | 0.000 (f 0.000) |
| 10 | UNSTABLE | 4 | 1.0 | 0.25 | 7.001 | 8 | 0.004 (f 0.004) |
| 10 | UNSTABLE | 4 | 1.0 | 0.5 | 6.015 | 8 | 0.061 (f 0.062) |
| 10 | UNSTABLE | 4 | 1.0 | 0.75 | 5.026 | 7 | 0.307 (f 0.316) |

### Independent misses: read-back or tick, undetected misses per handoff

| n | severity | p | t = 0.1 | t = 0.25 | t = 0.5 | t = 0.75 | t = 0.9 |
|---|---|---|---|---|---|---|---|
| 3 | STABLE | 0.05 | 0.013 ±0.003 (f 0.015) | 0.037 ±0.004 (f 0.038) | 0.080 ±0.006 (f 0.075) | 0.114 ±0.007 (f 0.113) | 0.133 ±0.008 (f 0.135) |
| 3 | STABLE | 0.1 | 0.029 ±0.004 (f 0.030) | 0.076 ±0.006 (f 0.075) | 0.157 ±0.009 (f 0.150) | 0.223 ±0.010 (f 0.225) | 0.267 ±0.011 (f 0.270) |
| 3 | STABLE | 0.2 | 0.062 ±0.006 (f 0.060) | 0.153 ±0.009 (f 0.150) | 0.308 ±0.012 (f 0.300) | 0.449 ±0.014 (f 0.450) | 0.537 ±0.015 (f 0.540) |
| 3 | STABLE | 0.3 | 0.082 ±0.007 (f 0.090) | 0.217 ±0.010 (f 0.225) | 0.443 ±0.014 (f 0.450) | 0.663 ±0.016 (f 0.675) | 0.788 ±0.017 (f 0.810) |
| 3 | STABLE | 0.5 | 0.139 ±0.008 (f 0.150) | 0.365 ±0.013 (f 0.375) | 0.743 ±0.017 (f 0.750) | 1.114 ±0.019 (f 1.125) | 1.333 ±0.019 (f 1.350) |
| 3 | STABLE | 1.0 | 0.302 ±0.012 (f 0.300) | 0.751 ±0.017 (f 0.750) | 1.504 ±0.020 (f 1.500) | 2.243 ±0.017 (f 2.250) | 2.688 ±0.012 (f 2.700) |
| 3 | WATCHER | 0.05 | 0.011 ±0.002 (f 0.015) | 0.034 ±0.004 (f 0.038) | 0.070 ±0.006 (f 0.075) | 0.106 ±0.007 (f 0.113) | 0.130 ±0.008 (f 0.135) |
| 3 | WATCHER | 0.1 | 0.023 ±0.003 (f 0.030) | 0.070 ±0.006 (f 0.075) | 0.151 ±0.009 (f 0.150) | 0.227 ±0.010 (f 0.225) | 0.270 ±0.011 (f 0.270) |
| 3 | WATCHER | 0.2 | 0.053 ±0.005 (f 0.060) | 0.163 ±0.009 (f 0.150) | 0.318 ±0.012 (f 0.300) | 0.464 ±0.014 (f 0.450) | 0.547 ±0.015 (f 0.540) |
| 3 | WATCHER | 0.3 | 0.089 ±0.007 (f 0.090) | 0.246 ±0.011 (f 0.225) | 0.471 ±0.014 (f 0.450) | 0.698 ±0.016 (f 0.675) | 0.817 ±0.017 (f 0.810) |
| 3 | WATCHER | 0.5 | 0.142 ±0.008 (f 0.150) | 0.390 ±0.013 (f 0.375) | 0.770 ±0.017 (f 0.750) | 1.131 ±0.019 (f 1.125) | 1.340 ±0.019 (f 1.350) |
| 3 | WATCHER | 1.0 | 0.298 ±0.012 (f 0.300) | 0.773 ±0.017 (f 0.750) | 1.533 ±0.020 (f 1.500) | 2.267 ±0.017 (f 2.250) | 2.709 ±0.012 (f 2.700) |
| 3 | UNSTABLE | 0.05 | 0.015 ±0.003 (f 0.015) | 0.030 ±0.004 (f 0.038) | 0.070 ±0.006 (f 0.075) | 0.110 ±0.007 (f 0.113) | 0.134 ±0.008 (f 0.135) |
| 3 | UNSTABLE | 0.1 | 0.029 ±0.004 (f 0.030) | 0.068 ±0.006 (f 0.075) | 0.149 ±0.008 (f 0.150) | 0.219 ±0.010 (f 0.225) | 0.261 ±0.011 (f 0.270) |
| 3 | UNSTABLE | 0.2 | 0.058 ±0.005 (f 0.060) | 0.133 ±0.008 (f 0.150) | 0.290 ±0.011 (f 0.300) | 0.436 ±0.014 (f 0.450) | 0.528 ±0.015 (f 0.540) |
| 3 | UNSTABLE | 0.3 | 0.088 ±0.007 (f 0.090) | 0.211 ±0.010 (f 0.225) | 0.435 ±0.014 (f 0.450) | 0.653 ±0.016 (f 0.675) | 0.789 ±0.017 (f 0.810) |
| 3 | UNSTABLE | 0.5 | 0.141 ±0.008 (f 0.150) | 0.357 ±0.013 (f 0.375) | 0.733 ±0.017 (f 0.750) | 1.114 ±0.019 (f 1.125) | 1.337 ±0.019 (f 1.350) |
| 3 | UNSTABLE | 1.0 | 0.290 ±0.012 (f 0.300) | 0.737 ±0.017 (f 0.750) | 1.472 ±0.020 (f 1.500) | 2.233 ±0.017 (f 2.250) | 2.694 ±0.012 (f 2.700) |
| 6 | STABLE | 0.05 | 0.032 ±0.004 (f 0.030) | 0.073 ±0.006 (f 0.075) | 0.147 ±0.008 (f 0.150) | 0.225 ±0.010 (f 0.225) | 0.278 ±0.011 (f 0.270) |
| 6 | STABLE | 0.1 | 0.056 ±0.005 (f 0.060) | 0.146 ±0.008 (f 0.150) | 0.292 ±0.012 (f 0.300) | 0.448 ±0.014 (f 0.450) | 0.551 ±0.016 (f 0.540) |
| 6 | STABLE | 0.2 | 0.115 ±0.007 (f 0.120) | 0.301 ±0.012 (f 0.300) | 0.610 ±0.017 (f 0.600) | 0.909 ±0.020 (f 0.900) | 1.110 ±0.022 (f 1.080) |
| 6 | STABLE | 0.3 | 0.172 ±0.009 (f 0.180) | 0.457 ±0.014 (f 0.450) | 0.914 ±0.020 (f 0.900) | 1.355 ±0.023 (f 1.350) | 1.655 ±0.025 (f 1.620) |
| 6 | STABLE | 0.5 | 0.297 ±0.011 (f 0.300) | 0.772 ±0.018 (f 0.750) | 1.536 ±0.024 (f 1.500) | 2.272 ±0.026 (f 2.250) | 2.733 ±0.027 (f 2.700) |
| 6 | STABLE | 1.0 | 0.596 ±0.016 (f 0.600) | 1.528 ±0.023 (f 1.500) | 3.020 ±0.027 (f 3.000) | 4.490 ±0.024 (f 4.500) | 5.397 ±0.017 (f 5.400) |
| 6 | WATCHER | 0.05 | 0.025 ±0.003 (f 0.030) | 0.068 ±0.006 (f 0.075) | 0.148 ±0.008 (f 0.150) | 0.230 ±0.010 (f 0.225) | 0.269 ±0.011 (f 0.270) |
| 6 | WATCHER | 0.1 | 0.056 ±0.005 (f 0.060) | 0.147 ±0.008 (f 0.150) | 0.306 ±0.012 (f 0.300) | 0.468 ±0.015 (f 0.450) | 0.542 ±0.016 (f 0.540) |
| 6 | WATCHER | 0.2 | 0.117 ±0.007 (f 0.120) | 0.297 ±0.012 (f 0.300) | 0.614 ±0.017 (f 0.600) | 0.908 ±0.020 (f 0.900) | 1.071 ±0.021 (f 1.080) |
| 6 | WATCHER | 0.3 | 0.175 ±0.009 (f 0.180) | 0.453 ±0.014 (f 0.450) | 0.920 ±0.019 (f 0.900) | 1.359 ±0.022 (f 1.350) | 1.617 ±0.024 (f 1.620) |
| 6 | WATCHER | 0.5 | 0.289 ±0.012 (f 0.300) | 0.734 ±0.018 (f 0.750) | 1.480 ±0.024 (f 1.500) | 2.214 ±0.026 (f 2.250) | 2.647 ±0.027 (f 2.700) |
| 6 | WATCHER | 1.0 | 0.593 ±0.016 (f 0.600) | 1.510 ±0.024 (f 1.500) | 3.046 ±0.027 (f 3.000) | 4.580 ±0.023 (f 4.500) | 5.429 ±0.016 (f 5.400) |
| 6 | UNSTABLE | 0.05 | 0.032 ±0.004 (f 0.030) | 0.082 ±0.007 (f 0.075) | 0.153 ±0.009 (f 0.150) | 0.224 ±0.010 (f 0.225) | 0.274 ±0.011 (f 0.270) |
| 6 | UNSTABLE | 0.1 | 0.066 ±0.006 (f 0.060) | 0.160 ±0.009 (f 0.150) | 0.306 ±0.012 (f 0.300) | 0.453 ±0.014 (f 0.450) | 0.564 ±0.016 (f 0.540) |
| 6 | UNSTABLE | 0.2 | 0.122 ±0.008 (f 0.120) | 0.306 ±0.012 (f 0.300) | 0.593 ±0.016 (f 0.600) | 0.897 ±0.019 (f 0.900) | 1.096 ±0.021 (f 1.080) |
| 6 | UNSTABLE | 0.3 | 0.182 ±0.009 (f 0.180) | 0.450 ±0.015 (f 0.450) | 0.888 ±0.020 (f 0.900) | 1.352 ±0.023 (f 1.350) | 1.633 ±0.025 (f 1.620) |
| 6 | UNSTABLE | 0.5 | 0.313 ±0.012 (f 0.300) | 0.742 ±0.019 (f 0.750) | 1.480 ±0.024 (f 1.500) | 2.257 ±0.027 (f 2.250) | 2.715 ±0.028 (f 2.700) |
| 6 | UNSTABLE | 1.0 | 0.590 ±0.016 (f 0.600) | 1.482 ±0.024 (f 1.500) | 2.978 ±0.028 (f 3.000) | 4.479 ±0.024 (f 4.500) | 5.383 ±0.017 (f 5.400) |
| 10 | STABLE | 0.05 | 0.050 ±0.005 (f 0.050) | 0.124 ±0.008 (f 0.125) | 0.248 ±0.011 (f 0.250) | 0.363 ±0.013 (f 0.375) | 0.436 ±0.015 (f 0.450) |
| 10 | STABLE | 0.1 | 0.089 ±0.007 (f 0.100) | 0.234 ±0.011 (f 0.250) | 0.483 ±0.015 (f 0.500) | 0.738 ±0.019 (f 0.750) | 0.887 ±0.020 (f 0.900) |
| 10 | STABLE | 0.2 | 0.179 ±0.010 (f 0.200) | 0.463 ±0.015 (f 0.500) | 0.974 ±0.021 (f 1.000) | 1.483 ±0.025 (f 1.500) | 1.795 ±0.027 (f 1.800) |
| 10 | STABLE | 0.3 | 0.279 ±0.012 (f 0.300) | 0.713 ±0.018 (f 0.750) | 1.478 ±0.026 (f 1.500) | 2.243 ±0.029 (f 2.250) | 2.697 ±0.032 (f 2.700) |
| 10 | STABLE | 0.5 | 0.479 ±0.015 (f 0.500) | 1.206 ±0.023 (f 1.250) | 2.474 ±0.031 (f 2.500) | 3.746 ±0.034 (f 3.750) | 4.497 ±0.035 (f 4.500) |
| 10 | STABLE | 1.0 | 0.975 ±0.022 (f 1.000) | 2.478 ±0.031 (f 2.500) | 4.989 ±0.036 (f 5.000) | 7.493 ±0.030 (f 7.500) | 8.982 ±0.021 (f 9.000) |
| 10 | WATCHER | 0.05 | 0.044 ±0.005 (f 0.050) | 0.121 ±0.008 (f 0.125) | 0.246 ±0.011 (f 0.250) | 0.389 ±0.014 (f 0.375) | 0.466 ±0.015 (f 0.450) |
| 10 | WATCHER | 0.1 | 0.090 ±0.007 (f 0.100) | 0.236 ±0.011 (f 0.250) | 0.485 ±0.015 (f 0.500) | 0.750 ±0.019 (f 0.750) | 0.900 ±0.020 (f 0.900) |
| 10 | WATCHER | 0.2 | 0.173 ±0.009 (f 0.200) | 0.473 ±0.015 (f 0.500) | 0.983 ±0.022 (f 1.000) | 1.511 ±0.026 (f 1.500) | 1.804 ±0.027 (f 1.800) |
| 10 | WATCHER | 0.3 | 0.268 ±0.011 (f 0.300) | 0.725 ±0.019 (f 0.750) | 1.477 ±0.025 (f 1.500) | 2.263 ±0.029 (f 2.250) | 2.724 ±0.031 (f 2.700) |
| 10 | WATCHER | 0.5 | 0.469 ±0.015 (f 0.500) | 1.204 ±0.023 (f 1.250) | 2.467 ±0.030 (f 2.500) | 3.771 ±0.033 (f 3.750) | 4.527 ±0.034 (f 4.500) |
| 10 | WATCHER | 1.0 | 0.945 ±0.021 (f 1.000) | 2.437 ±0.030 (f 2.500) | 4.966 ±0.035 (f 5.000) | 7.498 ±0.030 (f 7.500) | 9.017 ±0.021 (f 9.000) |
| 10 | UNSTABLE | 0.05 | 0.053 ±0.005 (f 0.050) | 0.135 ±0.008 (f 0.125) | 0.268 ±0.012 (f 0.250) | 0.394 ±0.014 (f 0.375) | 0.465 ±0.015 (f 0.450) |
| 10 | UNSTABLE | 0.1 | 0.108 ±0.007 (f 0.100) | 0.272 ±0.012 (f 0.250) | 0.537 ±0.017 (f 0.500) | 0.797 ±0.020 (f 0.750) | 0.939 ±0.022 (f 0.900) |
| 10 | UNSTABLE | 0.2 | 0.219 ±0.010 (f 0.200) | 0.521 ±0.016 (f 0.500) | 1.041 ±0.022 (f 1.000) | 1.532 ±0.026 (f 1.500) | 1.823 ±0.028 (f 1.800) |
| 10 | UNSTABLE | 0.3 | 0.324 ±0.012 (f 0.300) | 0.776 ±0.019 (f 0.750) | 1.530 ±0.026 (f 1.500) | 2.256 ±0.030 (f 2.250) | 2.695 ±0.032 (f 2.700) |
| 10 | UNSTABLE | 0.5 | 0.519 ±0.015 (f 0.500) | 1.286 ±0.023 (f 1.250) | 2.531 ±0.030 (f 2.500) | 3.762 ±0.033 (f 3.750) | 4.504 ±0.034 (f 4.500) |
| 10 | UNSTABLE | 1.0 | 1.012 ±0.021 (f 1.000) | 2.550 ±0.031 (f 2.500) | 5.042 ±0.035 (f 5.000) | 7.546 ±0.030 (f 7.500) | 9.034 ±0.021 (f 9.000) |

### Clustered misses (rushed reader): undetected misses per handoff

| n | severity | b | p | g | with check | without check | share of misses surfaced | undetected because never asked (share of undetected) |
|---|---|---|---|---|---|---|---|---|
| 3 | STABLE | 2 | 0.05 | 0.0 | 0.057 ±0.005 (f 0.050) | 0.174 ±0.015 (f 0.150) | 0.676 (f 0.667) | 1.000 (f 1.000) |
| 3 | STABLE | 2 | 0.05 | 0.25 | 0.083 ±0.008 (f 0.075) | 0.174 ±0.015 (f 0.150) | 0.524 (f 0.500) | 0.681 (f 0.667) |
| 3 | STABLE | 2 | 0.05 | 0.5 | 0.117 ±0.011 (f 0.100) | 0.174 ±0.015 (f 0.150) | 0.332 (f 0.333) | 0.485 (f 0.500) |
| 3 | STABLE | 2 | 0.05 | 0.75 | 0.144 ±0.012 (f 0.125) | 0.174 ±0.015 (f 0.150) | 0.175 (f 0.167) | 0.392 (f 0.400) |
| 3 | STABLE | 2 | 0.1 | 0.0 | 0.107 ±0.007 (f 0.100) | 0.323 ±0.019 (f 0.300) | 0.668 (f 0.667) | 1.000 (f 1.000) |
| 3 | STABLE | 2 | 0.1 | 0.25 | 0.159 ±0.011 (f 0.150) | 0.323 ±0.019 (f 0.300) | 0.507 (f 0.500) | 0.673 (f 0.667) |
| 3 | STABLE | 2 | 0.1 | 0.5 | 0.220 ±0.014 (f 0.200) | 0.323 ±0.019 (f 0.300) | 0.319 (f 0.333) | 0.487 (f 0.500) |
| 3 | STABLE | 2 | 0.1 | 0.75 | 0.270 ±0.017 (f 0.250) | 0.323 ±0.019 (f 0.300) | 0.164 (f 0.167) | 0.397 (f 0.400) |
| 3 | STABLE | 2 | 0.2 | 0.0 | 0.188 ±0.009 (f 0.200) | 0.572 ±0.024 (f 0.600) | 0.671 (f 0.667) | 1.000 (f 1.000) |
| 3 | STABLE | 2 | 0.2 | 0.25 | 0.282 ±0.014 (f 0.300) | 0.572 ±0.024 (f 0.600) | 0.506 (f 0.500) | 0.665 (f 0.667) |
| 3 | STABLE | 2 | 0.2 | 0.5 | 0.387 ±0.018 (f 0.400) | 0.572 ±0.024 (f 0.600) | 0.323 (f 0.333) | 0.486 (f 0.500) |
| 3 | STABLE | 2 | 0.2 | 0.75 | 0.475 ±0.021 (f 0.500) | 0.572 ±0.024 (f 0.600) | 0.168 (f 0.167) | 0.395 (f 0.400) |
| 3 | STABLE | 2 | 0.3 | 0.0 | 0.294 ±0.010 (f 0.300) | 0.884 ±0.027 (f 0.900) | 0.667 (f 0.667) | 1.000 (f 1.000) |
| 3 | STABLE | 2 | 0.3 | 0.25 | 0.439 ±0.016 (f 0.450) | 0.884 ±0.027 (f 0.900) | 0.504 (f 0.500) | 0.672 (f 0.667) |
| 3 | STABLE | 2 | 0.3 | 0.5 | 0.601 ±0.021 (f 0.600) | 0.884 ±0.027 (f 0.900) | 0.321 (f 0.333) | 0.490 (f 0.500) |
| 3 | STABLE | 2 | 0.3 | 0.75 | 0.733 ±0.024 (f 0.750) | 0.884 ±0.027 (f 0.900) | 0.171 (f 0.167) | 0.402 (f 0.400) |
| 3 | STABLE | 2 | 0.5 | 0.0 | 0.502 ±0.011 (f 0.500) | 1.505 ±0.029 (f 1.500) | 0.666 (f 0.667) | 1.000 (f 1.000) |
| 3 | STABLE | 2 | 0.5 | 0.25 | 0.759 ±0.018 (f 0.750) | 1.505 ±0.029 (f 1.500) | 0.496 (f 0.500) | 0.661 (f 0.667) |
| 3 | STABLE | 2 | 0.5 | 0.5 | 1.029 ±0.023 (f 1.000) | 1.505 ±0.029 (f 1.500) | 0.316 (f 0.333) | 0.488 (f 0.500) |
| 3 | STABLE | 2 | 0.5 | 0.75 | 1.258 ±0.026 (f 1.250) | 1.505 ±0.029 (f 1.500) | 0.164 (f 0.167) | 0.399 (f 0.400) |
| 3 | STABLE | 2 | 1.0 | 0.0 | 1.000 ±0.000 (f 1.000) | 3.000 ±0.000 (f 3.000) | 0.667 (f 0.667) | 1.000 (f 1.000) |
| 3 | STABLE | 2 | 1.0 | 0.25 | 1.512 ±0.014 (f 1.500) | 3.000 ±0.000 (f 3.000) | 0.496 (f 0.500) | 0.661 (f 0.667) |
| 3 | STABLE | 2 | 1.0 | 0.5 | 2.033 ±0.016 (f 2.000) | 3.000 ±0.000 (f 3.000) | 0.323 (f 0.333) | 0.492 (f 0.500) |
| 3 | STABLE | 2 | 1.0 | 0.75 | 2.501 ±0.014 (f 2.500) | 3.000 ±0.000 (f 3.000) | 0.167 (f 0.167) | 0.400 (f 0.400) |
| 3 | WATCHER | 3 | 0.05 | 0.0 | 0.000 ±0.000 (f 0.000) | 0.139 ±0.013 (f 0.150) | 1.000 (f 1.000) | - |
| 3 | WATCHER | 3 | 0.05 | 0.25 | 0.032 ±0.005 (f 0.038) | 0.139 ±0.013 (f 0.150) | 0.773 (f 0.750) | 0.000 (f 0.000) |
| 3 | WATCHER | 3 | 0.05 | 0.5 | 0.070 ±0.008 (f 0.075) | 0.139 ±0.013 (f 0.150) | 0.495 (f 0.500) | 0.000 (f 0.000) |
| 3 | WATCHER | 3 | 0.05 | 0.75 | 0.107 ±0.011 (f 0.113) | 0.139 ±0.013 (f 0.150) | 0.227 (f 0.250) | 0.000 (f 0.000) |
| 3 | WATCHER | 3 | 0.1 | 0.0 | 0.000 ±0.000 (f 0.000) | 0.298 ±0.019 (f 0.300) | 1.000 (f 1.000) | - |
| 3 | WATCHER | 3 | 0.1 | 0.25 | 0.072 ±0.007 (f 0.075) | 0.298 ±0.019 (f 0.300) | 0.758 (f 0.750) | 0.000 (f 0.000) |
| 3 | WATCHER | 3 | 0.1 | 0.5 | 0.150 ±0.011 (f 0.150) | 0.298 ±0.019 (f 0.300) | 0.495 (f 0.500) | 0.000 (f 0.000) |
| 3 | WATCHER | 3 | 0.1 | 0.75 | 0.225 ±0.015 (f 0.225) | 0.298 ±0.019 (f 0.300) | 0.245 (f 0.250) | 0.000 (f 0.000) |
| 3 | WATCHER | 3 | 0.2 | 0.0 | 0.000 ±0.000 (f 0.000) | 0.607 ±0.025 (f 0.600) | 1.000 (f 1.000) | - |
| 3 | WATCHER | 3 | 0.2 | 0.25 | 0.152 ±0.010 (f 0.150) | 0.607 ±0.025 (f 0.600) | 0.749 (f 0.750) | 0.000 (f 0.000) |
| 3 | WATCHER | 3 | 0.2 | 0.5 | 0.302 ±0.015 (f 0.300) | 0.607 ±0.025 (f 0.600) | 0.501 (f 0.500) | 0.000 (f 0.000) |
| 3 | WATCHER | 3 | 0.2 | 0.75 | 0.456 ±0.020 (f 0.450) | 0.607 ±0.025 (f 0.600) | 0.248 (f 0.250) | 0.000 (f 0.000) |
| 3 | WATCHER | 3 | 0.3 | 0.0 | 0.000 ±0.000 (f 0.000) | 0.918 ±0.028 (f 0.900) | 1.000 (f 1.000) | - |
| 3 | WATCHER | 3 | 0.3 | 0.25 | 0.239 ±0.012 (f 0.225) | 0.918 ±0.028 (f 0.900) | 0.739 (f 0.750) | 0.000 (f 0.000) |
| 3 | WATCHER | 3 | 0.3 | 0.5 | 0.462 ±0.018 (f 0.450) | 0.918 ±0.028 (f 0.900) | 0.498 (f 0.500) | 0.000 (f 0.000) |
| 3 | WATCHER | 3 | 0.3 | 0.75 | 0.691 ±0.023 (f 0.675) | 0.918 ±0.028 (f 0.900) | 0.248 (f 0.250) | 0.000 (f 0.000) |
| 3 | WATCHER | 3 | 0.5 | 0.0 | 0.000 ±0.000 (f 0.000) | 1.504 ±0.029 (f 1.500) | 1.000 (f 1.000) | - |
| 3 | WATCHER | 3 | 0.5 | 0.25 | 0.389 ±0.014 (f 0.375) | 1.504 ±0.029 (f 1.500) | 0.742 (f 0.750) | 0.000 (f 0.000) |
| 3 | WATCHER | 3 | 0.5 | 0.5 | 0.755 ±0.020 (f 0.750) | 1.504 ±0.029 (f 1.500) | 0.498 (f 0.500) | 0.000 (f 0.000) |
| 3 | WATCHER | 3 | 0.5 | 0.75 | 1.139 ±0.025 (f 1.125) | 1.504 ±0.029 (f 1.500) | 0.243 (f 0.250) | 0.000 (f 0.000) |
| 3 | WATCHER | 3 | 1.0 | 0.0 | 0.000 ±0.000 (f 0.000) | 3.000 ±0.000 (f 3.000) | 1.000 (f 1.000) | - |
| 3 | WATCHER | 3 | 1.0 | 0.25 | 0.745 ±0.016 (f 0.750) | 3.000 ±0.000 (f 3.000) | 0.752 (f 0.750) | 0.000 (f 0.000) |
| 3 | WATCHER | 3 | 1.0 | 0.5 | 1.492 ±0.019 (f 1.500) | 3.000 ±0.000 (f 3.000) | 0.502 (f 0.500) | 0.000 (f 0.000) |
| 3 | WATCHER | 3 | 1.0 | 0.75 | 2.266 ±0.017 (f 2.250) | 3.000 ±0.000 (f 3.000) | 0.245 (f 0.250) | 0.000 (f 0.000) |
| 3 | UNSTABLE | 3 | 0.05 | 0.0 | 0.000 ±0.000 (f 0.000) | 0.149 ±0.013 (f 0.150) | 1.000 (f 1.000) | - |
| 3 | UNSTABLE | 3 | 0.05 | 0.25 | 0.030 ±0.005 (f 0.038) | 0.149 ±0.013 (f 0.150) | 0.799 (f 0.750) | 0.000 (f 0.000) |
| 3 | UNSTABLE | 3 | 0.05 | 0.5 | 0.072 ±0.008 (f 0.075) | 0.149 ±0.013 (f 0.150) | 0.513 (f 0.500) | 0.000 (f 0.000) |
| 3 | UNSTABLE | 3 | 0.05 | 0.75 | 0.115 ±0.011 (f 0.113) | 0.149 ±0.013 (f 0.150) | 0.228 (f 0.250) | 0.000 (f 0.000) |
| 3 | UNSTABLE | 3 | 0.1 | 0.0 | 0.000 ±0.000 (f 0.000) | 0.312 ±0.019 (f 0.300) | 1.000 (f 1.000) | - |
| 3 | UNSTABLE | 3 | 0.1 | 0.25 | 0.070 ±0.007 (f 0.075) | 0.312 ±0.019 (f 0.300) | 0.776 (f 0.750) | 0.000 (f 0.000) |
| 3 | UNSTABLE | 3 | 0.1 | 0.5 | 0.154 ±0.011 (f 0.150) | 0.312 ±0.019 (f 0.300) | 0.505 (f 0.500) | 0.000 (f 0.000) |
| 3 | UNSTABLE | 3 | 0.1 | 0.75 | 0.239 ±0.015 (f 0.225) | 0.312 ±0.019 (f 0.300) | 0.232 (f 0.250) | 0.000 (f 0.000) |
| 3 | UNSTABLE | 3 | 0.2 | 0.0 | 0.000 ±0.000 (f 0.000) | 0.627 ±0.025 (f 0.600) | 1.000 (f 1.000) | - |
| 3 | UNSTABLE | 3 | 0.2 | 0.25 | 0.150 ±0.010 (f 0.150) | 0.627 ±0.025 (f 0.600) | 0.761 (f 0.750) | 0.000 (f 0.000) |
| 3 | UNSTABLE | 3 | 0.2 | 0.5 | 0.309 ±0.015 (f 0.300) | 0.627 ±0.025 (f 0.600) | 0.507 (f 0.500) | 0.000 (f 0.000) |
| 3 | UNSTABLE | 3 | 0.2 | 0.75 | 0.471 ±0.020 (f 0.450) | 0.627 ±0.025 (f 0.600) | 0.249 (f 0.250) | 0.000 (f 0.000) |
| 3 | UNSTABLE | 3 | 0.3 | 0.0 | 0.000 ±0.000 (f 0.000) | 0.941 ±0.028 (f 0.900) | 1.000 (f 1.000) | - |
| 3 | UNSTABLE | 3 | 0.3 | 0.25 | 0.223 ±0.012 (f 0.225) | 0.941 ±0.028 (f 0.900) | 0.763 (f 0.750) | 0.000 (f 0.000) |
| 3 | UNSTABLE | 3 | 0.3 | 0.5 | 0.459 ±0.018 (f 0.450) | 0.941 ±0.028 (f 0.900) | 0.512 (f 0.500) | 0.000 (f 0.000) |
| 3 | UNSTABLE | 3 | 0.3 | 0.75 | 0.704 ±0.023 (f 0.675) | 0.941 ±0.028 (f 0.900) | 0.252 (f 0.250) | 0.000 (f 0.000) |
| 3 | UNSTABLE | 3 | 0.5 | 0.0 | 0.000 ±0.000 (f 0.000) | 1.526 ±0.029 (f 1.500) | 1.000 (f 1.000) | - |
| 3 | UNSTABLE | 3 | 0.5 | 0.25 | 0.363 ±0.014 (f 0.375) | 1.526 ±0.029 (f 1.500) | 0.762 (f 0.750) | 0.000 (f 0.000) |
| 3 | UNSTABLE | 3 | 0.5 | 0.5 | 0.742 ±0.020 (f 0.750) | 1.526 ±0.029 (f 1.500) | 0.514 (f 0.500) | 0.000 (f 0.000) |
| 3 | UNSTABLE | 3 | 0.5 | 0.75 | 1.135 ±0.025 (f 1.125) | 1.526 ±0.029 (f 1.500) | 0.256 (f 0.250) | 0.000 (f 0.000) |
| 3 | UNSTABLE | 3 | 1.0 | 0.0 | 0.000 ±0.000 (f 0.000) | 3.000 ±0.000 (f 3.000) | 1.000 (f 1.000) | - |
| 3 | UNSTABLE | 3 | 1.0 | 0.25 | 0.737 ±0.017 (f 0.750) | 3.000 ±0.000 (f 3.000) | 0.754 (f 0.750) | 0.000 (f 0.000) |
| 3 | UNSTABLE | 3 | 1.0 | 0.5 | 1.496 ±0.019 (f 1.500) | 3.000 ±0.000 (f 3.000) | 0.501 (f 0.500) | 0.000 (f 0.000) |
| 3 | UNSTABLE | 3 | 1.0 | 0.75 | 2.259 ±0.017 (f 2.250) | 3.000 ±0.000 (f 3.000) | 0.247 (f 0.250) | 0.000 (f 0.000) |
| 6 | STABLE | 2 | 0.05 | 0.0 | 0.193 ±0.018 (f 0.200) | 0.287 ±0.026 (f 0.300) | 0.329 (f 0.333) | 1.000 (f 1.000) |
| 6 | STABLE | 2 | 0.05 | 0.25 | 0.215 ±0.020 (f 0.225) | 0.287 ±0.026 (f 0.300) | 0.250 (f 0.250) | 0.896 (f 0.889) |
| 6 | STABLE | 2 | 0.05 | 0.5 | 0.239 ±0.022 (f 0.250) | 0.287 ±0.026 (f 0.300) | 0.167 (f 0.167) | 0.806 (f 0.800) |
| 6 | STABLE | 2 | 0.05 | 0.75 | 0.267 ±0.024 (f 0.275) | 0.287 ±0.026 (f 0.300) | 0.071 (f 0.083) | 0.723 (f 0.727) |
| 6 | STABLE | 2 | 0.1 | 0.0 | 0.414 ±0.025 (f 0.400) | 0.618 ±0.037 (f 0.600) | 0.329 (f 0.333) | 1.000 (f 1.000) |
| 6 | STABLE | 2 | 0.1 | 0.25 | 0.467 ±0.028 (f 0.450) | 0.618 ±0.037 (f 0.600) | 0.245 (f 0.250) | 0.889 (f 0.889) |
| 6 | STABLE | 2 | 0.1 | 0.5 | 0.512 ±0.031 (f 0.500) | 0.618 ±0.037 (f 0.600) | 0.171 (f 0.167) | 0.809 (f 0.800) |
| 6 | STABLE | 2 | 0.1 | 0.75 | 0.568 ±0.034 (f 0.550) | 0.618 ±0.037 (f 0.600) | 0.082 (f 0.083) | 0.730 (f 0.727) |
| 6 | STABLE | 2 | 0.2 | 0.0 | 0.836 ±0.033 (f 0.800) | 1.246 ±0.048 (f 1.200) | 0.330 (f 0.333) | 1.000 (f 1.000) |
| 6 | STABLE | 2 | 0.2 | 0.25 | 0.940 ±0.037 (f 0.900) | 1.246 ±0.048 (f 1.200) | 0.246 (f 0.250) | 0.889 (f 0.889) |
| 6 | STABLE | 2 | 0.2 | 0.5 | 1.030 ±0.041 (f 1.000) | 1.246 ±0.048 (f 1.200) | 0.173 (f 0.167) | 0.811 (f 0.800) |
| 6 | STABLE | 2 | 0.2 | 0.75 | 1.143 ±0.045 (f 1.100) | 1.246 ±0.048 (f 1.200) | 0.083 (f 0.083) | 0.731 (f 0.727) |
| 6 | STABLE | 2 | 0.3 | 0.0 | 1.246 ±0.037 (f 1.200) | 1.857 ±0.054 (f 1.800) | 0.329 (f 0.333) | 1.000 (f 1.000) |
| 6 | STABLE | 2 | 0.3 | 0.25 | 1.399 ±0.042 (f 1.350) | 1.857 ±0.054 (f 1.800) | 0.247 (f 0.250) | 0.891 (f 0.889) |
| 6 | STABLE | 2 | 0.3 | 0.5 | 1.540 ±0.046 (f 1.500) | 1.857 ±0.054 (f 1.800) | 0.171 (f 0.167) | 0.809 (f 0.800) |
| 6 | STABLE | 2 | 0.3 | 0.75 | 1.704 ±0.050 (f 1.650) | 1.857 ±0.054 (f 1.800) | 0.083 (f 0.083) | 0.731 (f 0.727) |
| 6 | STABLE | 2 | 0.5 | 0.0 | 2.040 ±0.037 (f 2.000) | 3.052 ±0.055 (f 3.000) | 0.332 (f 0.333) | 1.000 (f 1.000) |
| 6 | STABLE | 2 | 0.5 | 0.25 | 2.283 ±0.043 (f 2.250) | 3.052 ±0.055 (f 3.000) | 0.252 (f 0.250) | 0.894 (f 0.889) |
| 6 | STABLE | 2 | 0.5 | 0.5 | 2.534 ±0.047 (f 2.500) | 3.052 ±0.055 (f 3.000) | 0.170 (f 0.167) | 0.805 (f 0.800) |
| 6 | STABLE | 2 | 0.5 | 0.75 | 2.797 ±0.051 (f 2.750) | 3.052 ±0.055 (f 3.000) | 0.084 (f 0.083) | 0.729 (f 0.727) |
| 6 | STABLE | 2 | 1.0 | 0.0 | 4.000 ±0.000 (f 4.000) | 6.000 ±0.000 (f 6.000) | 0.333 (f 0.333) | 1.000 (f 1.000) |
| 6 | STABLE | 2 | 1.0 | 0.25 | 4.494 ±0.014 (f 4.500) | 6.000 ±0.000 (f 6.000) | 0.251 (f 0.250) | 0.890 (f 0.889) |
| 6 | STABLE | 2 | 1.0 | 0.5 | 4.986 ±0.016 (f 5.000) | 6.000 ±0.000 (f 6.000) | 0.169 (f 0.167) | 0.802 (f 0.800) |
| 6 | STABLE | 2 | 1.0 | 0.75 | 5.498 ±0.014 (f 5.500) | 6.000 ±0.000 (f 6.000) | 0.084 (f 0.083) | 0.728 (f 0.727) |
| 6 | WATCHER | 3 | 0.05 | 0.0 | 0.162 ±0.014 (f 0.150) | 0.323 ±0.027 (f 0.300) | 0.498 (f 0.500) | 1.000 (f 1.000) |
| 6 | WATCHER | 3 | 0.05 | 0.25 | 0.201 ±0.018 (f 0.188) | 0.323 ±0.027 (f 0.300) | 0.378 (f 0.375) | 0.806 (f 0.800) |
| 6 | WATCHER | 3 | 0.05 | 0.5 | 0.240 ±0.021 (f 0.225) | 0.323 ±0.027 (f 0.300) | 0.257 (f 0.250) | 0.675 (f 0.667) |
| 6 | WATCHER | 3 | 0.05 | 0.75 | 0.281 ±0.024 (f 0.263) | 0.323 ±0.027 (f 0.300) | 0.130 (f 0.125) | 0.577 (f 0.571) |
| 6 | WATCHER | 3 | 0.1 | 0.0 | 0.329 ±0.019 (f 0.300) | 0.649 ±0.037 (f 0.600) | 0.493 (f 0.500) | 1.000 (f 1.000) |
| 6 | WATCHER | 3 | 0.1 | 0.25 | 0.410 ±0.024 (f 0.375) | 0.649 ±0.037 (f 0.600) | 0.367 (f 0.375) | 0.801 (f 0.800) |
| 6 | WATCHER | 3 | 0.1 | 0.5 | 0.496 ±0.029 (f 0.450) | 0.649 ±0.037 (f 0.600) | 0.236 (f 0.250) | 0.663 (f 0.667) |
| 6 | WATCHER | 3 | 0.1 | 0.75 | 0.572 ±0.033 (f 0.525) | 0.649 ±0.037 (f 0.600) | 0.119 (f 0.125) | 0.576 (f 0.571) |
| 6 | WATCHER | 3 | 0.2 | 0.0 | 0.636 ±0.025 (f 0.600) | 1.244 ±0.048 (f 1.200) | 0.489 (f 0.500) | 1.000 (f 1.000) |
| 6 | WATCHER | 3 | 0.2 | 0.25 | 0.792 ±0.032 (f 0.750) | 1.244 ±0.048 (f 1.200) | 0.363 (f 0.375) | 0.803 (f 0.800) |
| 6 | WATCHER | 3 | 0.2 | 0.5 | 0.948 ±0.037 (f 0.900) | 1.244 ±0.048 (f 1.200) | 0.238 (f 0.250) | 0.671 (f 0.667) |
| 6 | WATCHER | 3 | 0.2 | 0.75 | 1.093 ±0.042 (f 1.050) | 1.244 ±0.048 (f 1.200) | 0.121 (f 0.125) | 0.582 (f 0.571) |
| 6 | WATCHER | 3 | 0.3 | 0.0 | 0.885 ±0.028 (f 0.900) | 1.738 ±0.052 (f 1.800) | 0.491 (f 0.500) | 1.000 (f 1.000) |
| 6 | WATCHER | 3 | 0.3 | 0.25 | 1.104 ±0.035 (f 1.125) | 1.738 ±0.052 (f 1.800) | 0.365 (f 0.375) | 0.802 (f 0.800) |
| 6 | WATCHER | 3 | 0.3 | 0.5 | 1.325 ±0.041 (f 1.350) | 1.738 ±0.052 (f 1.800) | 0.238 (f 0.250) | 0.668 (f 0.667) |
| 6 | WATCHER | 3 | 0.3 | 0.75 | 1.526 ±0.047 (f 1.575) | 1.738 ±0.052 (f 1.800) | 0.122 (f 0.125) | 0.580 (f 0.571) |
| 6 | WATCHER | 3 | 0.5 | 0.0 | 1.472 ±0.029 (f 1.500) | 2.913 ±0.054 (f 3.000) | 0.495 (f 0.500) | 1.000 (f 1.000) |
| 6 | WATCHER | 3 | 0.5 | 0.25 | 1.831 ±0.037 (f 1.875) | 2.913 ±0.054 (f 3.000) | 0.372 (f 0.375) | 0.804 (f 0.800) |
| 6 | WATCHER | 3 | 0.5 | 0.5 | 2.203 ±0.044 (f 2.250) | 2.913 ±0.054 (f 3.000) | 0.244 (f 0.250) | 0.668 (f 0.667) |
| 6 | WATCHER | 3 | 0.5 | 0.75 | 2.556 ±0.049 (f 2.625) | 2.913 ±0.054 (f 3.000) | 0.122 (f 0.125) | 0.576 (f 0.571) |
| 6 | WATCHER | 3 | 1.0 | 0.0 | 3.000 ±0.000 (f 3.000) | 6.000 ±0.000 (f 6.000) | 0.500 (f 0.500) | 1.000 (f 1.000) |
| 6 | WATCHER | 3 | 1.0 | 0.25 | 3.760 ±0.017 (f 3.750) | 6.000 ±0.000 (f 6.000) | 0.373 (f 0.375) | 0.798 (f 0.800) |
| 6 | WATCHER | 3 | 1.0 | 0.5 | 4.518 ±0.019 (f 4.500) | 6.000 ±0.000 (f 6.000) | 0.247 (f 0.250) | 0.664 (f 0.667) |
| 6 | WATCHER | 3 | 1.0 | 0.75 | 5.247 ±0.017 (f 5.250) | 6.000 ±0.000 (f 6.000) | 0.126 (f 0.125) | 0.572 (f 0.571) |
| 6 | UNSTABLE | 4 | 0.05 | 0.0 | 0.093 ±0.009 (f 0.100) | 0.265 ±0.025 (f 0.300) | 0.647 (f 0.667) | 1.000 (f 1.000) |
| 6 | UNSTABLE | 4 | 0.05 | 0.25 | 0.143 ±0.014 (f 0.150) | 0.265 ±0.025 (f 0.300) | 0.459 (f 0.500) | 0.654 (f 0.667) |
| 6 | UNSTABLE | 4 | 0.05 | 0.5 | 0.181 ±0.018 (f 0.200) | 0.265 ±0.025 (f 0.300) | 0.316 (f 0.333) | 0.517 (f 0.500) |
| 6 | UNSTABLE | 4 | 0.05 | 0.75 | 0.218 ±0.021 (f 0.250) | 0.265 ±0.025 (f 0.300) | 0.176 (f 0.167) | 0.429 (f 0.400) |
| 6 | UNSTABLE | 4 | 0.1 | 0.0 | 0.188 ±0.012 (f 0.200) | 0.540 ±0.035 (f 0.600) | 0.652 (f 0.667) | 1.000 (f 1.000) |
| 6 | UNSTABLE | 4 | 0.1 | 0.25 | 0.285 ±0.019 (f 0.300) | 0.540 ±0.035 (f 0.600) | 0.473 (f 0.500) | 0.660 (f 0.667) |
| 6 | UNSTABLE | 4 | 0.1 | 0.5 | 0.362 ±0.024 (f 0.400) | 0.540 ±0.035 (f 0.600) | 0.329 (f 0.333) | 0.519 (f 0.500) |
| 6 | UNSTABLE | 4 | 0.1 | 0.75 | 0.446 ±0.029 (f 0.500) | 0.540 ±0.035 (f 0.600) | 0.176 (f 0.167) | 0.422 (f 0.400) |
| 6 | UNSTABLE | 4 | 0.2 | 0.0 | 0.394 ±0.017 (f 0.400) | 1.143 ±0.047 (f 1.200) | 0.656 (f 0.667) | 1.000 (f 1.000) |
| 6 | UNSTABLE | 4 | 0.2 | 0.25 | 0.598 ±0.026 (f 0.600) | 1.143 ±0.047 (f 1.200) | 0.477 (f 0.500) | 0.659 (f 0.667) |
| 6 | UNSTABLE | 4 | 0.2 | 0.5 | 0.762 ±0.033 (f 0.800) | 1.143 ±0.047 (f 1.200) | 0.333 (f 0.333) | 0.516 (f 0.500) |
| 6 | UNSTABLE | 4 | 0.2 | 0.75 | 0.938 ±0.039 (f 1.000) | 1.143 ±0.047 (f 1.200) | 0.179 (f 0.167) | 0.420 (f 0.400) |
| 6 | UNSTABLE | 4 | 0.3 | 0.0 | 0.605 ±0.019 (f 0.600) | 1.789 ±0.054 (f 1.800) | 0.662 (f 0.667) | 1.000 (f 1.000) |
| 6 | UNSTABLE | 4 | 0.3 | 0.25 | 0.912 ±0.029 (f 0.900) | 1.789 ±0.054 (f 1.800) | 0.490 (f 0.500) | 0.663 (f 0.667) |
| 6 | UNSTABLE | 4 | 0.3 | 0.5 | 1.192 ±0.038 (f 1.200) | 1.789 ±0.054 (f 1.800) | 0.334 (f 0.333) | 0.507 (f 0.500) |
| 6 | UNSTABLE | 4 | 0.3 | 0.75 | 1.470 ±0.045 (f 1.500) | 1.789 ±0.054 (f 1.800) | 0.179 (f 0.167) | 0.411 (f 0.400) |
| 6 | UNSTABLE | 4 | 0.5 | 0.0 | 1.009 ±0.020 (f 1.000) | 3.023 ±0.054 (f 3.000) | 0.666 (f 0.667) | 1.000 (f 1.000) |
| 6 | UNSTABLE | 4 | 0.5 | 0.25 | 1.525 ±0.031 (f 1.500) | 3.023 ±0.054 (f 3.000) | 0.496 (f 0.500) | 0.662 (f 0.667) |
| 6 | UNSTABLE | 4 | 0.5 | 0.5 | 2.015 ±0.040 (f 2.000) | 3.023 ±0.054 (f 3.000) | 0.333 (f 0.333) | 0.501 (f 0.500) |
| 6 | UNSTABLE | 4 | 0.5 | 0.75 | 2.499 ±0.047 (f 2.500) | 3.023 ±0.054 (f 3.000) | 0.173 (f 0.167) | 0.404 (f 0.400) |
| 6 | UNSTABLE | 4 | 1.0 | 0.0 | 2.000 ±0.000 (f 2.000) | 6.000 ±0.000 (f 6.000) | 0.667 (f 0.667) | 1.000 (f 1.000) |
| 6 | UNSTABLE | 4 | 1.0 | 0.25 | 3.010 ±0.019 (f 3.000) | 6.000 ±0.000 (f 6.000) | 0.498 (f 0.500) | 0.664 (f 0.667) |
| 6 | UNSTABLE | 4 | 1.0 | 0.5 | 4.008 ±0.023 (f 4.000) | 6.000 ±0.000 (f 6.000) | 0.332 (f 0.333) | 0.499 (f 0.500) |
| 6 | UNSTABLE | 4 | 1.0 | 0.75 | 4.976 ±0.020 (f 5.000) | 6.000 ±0.000 (f 6.000) | 0.171 (f 0.167) | 0.402 (f 0.400) |
| 10 | STABLE | 2 | 0.05 | 0.0 | 0.389 ±0.035 (f 0.400) | 0.483 ±0.044 (f 0.500) | 0.195 (f 0.200) | 1.000 (f 1.000) |
| 10 | STABLE | 2 | 0.05 | 0.25 | 0.408 ±0.037 (f 0.425) | 0.483 ±0.044 (f 0.500) | 0.155 (f 0.150) | 0.952 (f 0.941) |
| 10 | STABLE | 2 | 0.05 | 0.5 | 0.431 ±0.039 (f 0.450) | 0.483 ±0.044 (f 0.500) | 0.108 (f 0.100) | 0.902 (f 0.889) |
| 10 | STABLE | 2 | 0.05 | 0.75 | 0.458 ±0.042 (f 0.475) | 0.483 ±0.044 (f 0.500) | 0.054 (f 0.050) | 0.850 (f 0.842) |
| 10 | STABLE | 2 | 0.1 | 0.0 | 0.734 ±0.047 (f 0.800) | 0.921 ±0.058 (f 1.000) | 0.203 (f 0.200) | 1.000 (f 1.000) |
| 10 | STABLE | 2 | 0.1 | 0.25 | 0.777 ±0.050 (f 0.850) | 0.921 ±0.058 (f 1.000) | 0.156 (f 0.150) | 0.945 (f 0.941) |
| 10 | STABLE | 2 | 0.1 | 0.5 | 0.825 ±0.053 (f 0.900) | 0.921 ±0.058 (f 1.000) | 0.104 (f 0.100) | 0.890 (f 0.889) |
| 10 | STABLE | 2 | 0.1 | 0.75 | 0.875 ±0.056 (f 0.950) | 0.921 ±0.058 (f 1.000) | 0.049 (f 0.050) | 0.838 (f 0.842) |
| 10 | STABLE | 2 | 0.2 | 0.0 | 1.537 ±0.062 (f 1.600) | 1.926 ±0.078 (f 2.000) | 0.202 (f 0.200) | 1.000 (f 1.000) |
| 10 | STABLE | 2 | 0.2 | 0.25 | 1.639 ±0.067 (f 1.700) | 1.926 ±0.078 (f 2.000) | 0.149 (f 0.150) | 0.938 (f 0.941) |
| 10 | STABLE | 2 | 0.2 | 0.5 | 1.733 ±0.071 (f 1.800) | 1.926 ±0.078 (f 2.000) | 0.100 (f 0.100) | 0.887 (f 0.889) |
| 10 | STABLE | 2 | 0.2 | 0.75 | 1.832 ±0.075 (f 1.900) | 1.926 ±0.078 (f 2.000) | 0.049 (f 0.050) | 0.839 (f 0.842) |
| 10 | STABLE | 2 | 0.3 | 0.0 | 2.304 ±0.070 (f 2.400) | 2.890 ±0.087 (f 3.000) | 0.203 (f 0.200) | 1.000 (f 1.000) |
| 10 | STABLE | 2 | 0.3 | 0.25 | 2.454 ±0.075 (f 2.550) | 2.890 ±0.087 (f 3.000) | 0.151 (f 0.150) | 0.939 (f 0.941) |
| 10 | STABLE | 2 | 0.3 | 0.5 | 2.598 ±0.079 (f 2.700) | 2.890 ±0.087 (f 3.000) | 0.101 (f 0.100) | 0.887 (f 0.889) |
| 10 | STABLE | 2 | 0.3 | 0.75 | 2.752 ±0.084 (f 2.850) | 2.890 ±0.087 (f 3.000) | 0.048 (f 0.050) | 0.837 (f 0.842) |
| 10 | STABLE | 2 | 0.5 | 0.0 | 3.867 ±0.072 (f 4.000) | 4.845 ±0.090 (f 5.000) | 0.202 (f 0.200) | 1.000 (f 1.000) |
| 10 | STABLE | 2 | 0.5 | 0.25 | 4.118 ±0.077 (f 4.250) | 4.845 ±0.090 (f 5.000) | 0.150 (f 0.150) | 0.939 (f 0.941) |
| 10 | STABLE | 2 | 0.5 | 0.5 | 4.367 ±0.082 (f 4.500) | 4.845 ±0.090 (f 5.000) | 0.098 (f 0.100) | 0.885 (f 0.889) |
| 10 | STABLE | 2 | 0.5 | 0.75 | 4.617 ±0.086 (f 4.750) | 4.845 ±0.090 (f 5.000) | 0.047 (f 0.050) | 0.838 (f 0.842) |
| 10 | STABLE | 2 | 1.0 | 0.0 | 8.000 ±0.000 (f 8.000) | 10.000 ±0.000 (f 10.000) | 0.200 (f 0.200) | 1.000 (f 1.000) |
| 10 | STABLE | 2 | 1.0 | 0.25 | 8.507 ±0.014 (f 8.500) | 10.000 ±0.000 (f 10.000) | 0.149 (f 0.150) | 0.940 (f 0.941) |
| 10 | STABLE | 2 | 1.0 | 0.5 | 9.015 ±0.016 (f 9.000) | 10.000 ±0.000 (f 10.000) | 0.099 (f 0.100) | 0.887 (f 0.889) |
| 10 | STABLE | 2 | 1.0 | 0.75 | 9.508 ±0.014 (f 9.500) | 10.000 ±0.000 (f 10.000) | 0.049 (f 0.050) | 0.841 (f 0.842) |
| 10 | WATCHER | 3 | 0.05 | 0.0 | 0.291 ±0.028 (f 0.350) | 0.413 ±0.040 (f 0.500) | 0.294 (f 0.300) | 1.000 (f 1.000) |
| 10 | WATCHER | 3 | 0.05 | 0.25 | 0.320 ±0.031 (f 0.388) | 0.413 ±0.040 (f 0.500) | 0.226 (f 0.225) | 0.912 (f 0.903) |
| 10 | WATCHER | 3 | 0.05 | 0.5 | 0.361 ±0.035 (f 0.425) | 0.413 ±0.040 (f 0.500) | 0.125 (f 0.150) | 0.806 (f 0.824) |
| 10 | WATCHER | 3 | 0.05 | 0.75 | 0.387 ±0.038 (f 0.463) | 0.413 ±0.040 (f 0.500) | 0.064 (f 0.075) | 0.754 (f 0.757) |
| 10 | WATCHER | 3 | 0.1 | 0.0 | 0.675 ±0.042 (f 0.700) | 0.969 ±0.059 (f 1.000) | 0.303 (f 0.300) | 1.000 (f 1.000) |
| 10 | WATCHER | 3 | 0.1 | 0.25 | 0.745 ±0.046 (f 0.775) | 0.969 ±0.059 (f 1.000) | 0.231 (f 0.225) | 0.906 (f 0.903) |
| 10 | WATCHER | 3 | 0.1 | 0.5 | 0.825 ±0.051 (f 0.850) | 0.969 ±0.059 (f 1.000) | 0.148 (f 0.150) | 0.818 (f 0.824) |
| 10 | WATCHER | 3 | 0.1 | 0.75 | 0.888 ±0.055 (f 0.925) | 0.969 ±0.059 (f 1.000) | 0.083 (f 0.075) | 0.760 (f 0.757) |
| 10 | WATCHER | 3 | 0.2 | 0.0 | 1.310 ±0.055 (f 1.400) | 1.877 ±0.078 (f 2.000) | 0.302 (f 0.300) | 1.000 (f 1.000) |
| 10 | WATCHER | 3 | 0.2 | 0.25 | 1.448 ±0.060 (f 1.550) | 1.877 ±0.078 (f 2.000) | 0.228 (f 0.225) | 0.905 (f 0.903) |
| 10 | WATCHER | 3 | 0.2 | 0.5 | 1.601 ±0.067 (f 1.700) | 1.877 ±0.078 (f 2.000) | 0.147 (f 0.150) | 0.819 (f 0.824) |
| 10 | WATCHER | 3 | 0.2 | 0.75 | 1.732 ±0.072 (f 1.850) | 1.877 ±0.078 (f 2.000) | 0.077 (f 0.075) | 0.756 (f 0.757) |
| 10 | WATCHER | 3 | 0.3 | 0.0 | 2.050 ±0.062 (f 2.100) | 2.933 ±0.088 (f 3.000) | 0.301 (f 0.300) | 1.000 (f 1.000) |
| 10 | WATCHER | 3 | 0.3 | 0.25 | 2.268 ±0.069 (f 2.325) | 2.933 ±0.088 (f 3.000) | 0.227 (f 0.225) | 0.904 (f 0.903) |
| 10 | WATCHER | 3 | 0.3 | 0.5 | 2.496 ±0.076 (f 2.550) | 2.933 ±0.088 (f 3.000) | 0.149 (f 0.150) | 0.821 (f 0.824) |
| 10 | WATCHER | 3 | 0.3 | 0.75 | 2.708 ±0.082 (f 2.775) | 2.933 ±0.088 (f 3.000) | 0.077 (f 0.075) | 0.757 (f 0.757) |
| 10 | WATCHER | 3 | 0.5 | 0.0 | 3.592 ±0.063 (f 3.500) | 5.136 ±0.089 (f 5.000) | 0.300 (f 0.300) | 1.000 (f 1.000) |
| 10 | WATCHER | 3 | 0.5 | 0.25 | 3.978 ±0.070 (f 3.875) | 5.136 ±0.089 (f 5.000) | 0.225 (f 0.225) | 0.903 (f 0.903) |
| 10 | WATCHER | 3 | 0.5 | 0.5 | 4.363 ±0.077 (f 4.250) | 5.136 ±0.089 (f 5.000) | 0.150 (f 0.150) | 0.823 (f 0.824) |
| 10 | WATCHER | 3 | 0.5 | 0.75 | 4.741 ±0.083 (f 4.625) | 5.136 ±0.089 (f 5.000) | 0.077 (f 0.075) | 0.758 (f 0.757) |
| 10 | WATCHER | 3 | 1.0 | 0.0 | 7.000 ±0.000 (f 7.000) | 10.000 ±0.000 (f 10.000) | 0.300 (f 0.300) | 1.000 (f 1.000) |
| 10 | WATCHER | 3 | 1.0 | 0.25 | 7.758 ±0.017 (f 7.750) | 10.000 ±0.000 (f 10.000) | 0.224 (f 0.225) | 0.902 (f 0.903) |
| 10 | WATCHER | 3 | 1.0 | 0.5 | 8.520 ±0.019 (f 8.500) | 10.000 ±0.000 (f 10.000) | 0.148 (f 0.150) | 0.822 (f 0.824) |
| 10 | WATCHER | 3 | 1.0 | 0.75 | 9.254 ±0.017 (f 9.250) | 10.000 ±0.000 (f 10.000) | 0.075 (f 0.075) | 0.756 (f 0.757) |
| 10 | UNSTABLE | 4 | 0.05 | 0.0 | 0.314 ±0.028 (f 0.300) | 0.512 ±0.045 (f 0.500) | 0.388 (f 0.400) | 1.000 (f 1.000) |
| 10 | UNSTABLE | 4 | 0.05 | 0.25 | 0.370 ±0.033 (f 0.350) | 0.512 ±0.045 (f 0.500) | 0.277 (f 0.300) | 0.846 (f 0.857) |
| 10 | UNSTABLE | 4 | 0.05 | 0.5 | 0.417 ±0.037 (f 0.400) | 0.512 ±0.045 (f 0.500) | 0.185 (f 0.200) | 0.751 (f 0.750) |
| 10 | UNSTABLE | 4 | 0.05 | 0.75 | 0.458 ±0.040 (f 0.450) | 0.512 ±0.045 (f 0.500) | 0.107 (f 0.100) | 0.685 (f 0.667) |
| 10 | UNSTABLE | 4 | 0.1 | 0.0 | 0.589 ±0.036 (f 0.600) | 0.978 ±0.060 (f 1.000) | 0.398 (f 0.400) | 1.000 (f 1.000) |
| 10 | UNSTABLE | 4 | 0.1 | 0.25 | 0.695 ±0.043 (f 0.700) | 0.978 ±0.060 (f 1.000) | 0.290 (f 0.300) | 0.848 (f 0.857) |
| 10 | UNSTABLE | 4 | 0.1 | 0.5 | 0.790 ±0.049 (f 0.800) | 0.978 ±0.060 (f 1.000) | 0.192 (f 0.200) | 0.746 (f 0.750) |
| 10 | UNSTABLE | 4 | 0.1 | 0.75 | 0.876 ±0.054 (f 0.900) | 0.978 ±0.060 (f 1.000) | 0.104 (f 0.100) | 0.672 (f 0.667) |
| 10 | UNSTABLE | 4 | 0.2 | 0.0 | 1.236 ±0.048 (f 1.200) | 2.058 ±0.080 (f 2.000) | 0.399 (f 0.400) | 1.000 (f 1.000) |
| 10 | UNSTABLE | 4 | 0.2 | 0.25 | 1.447 ±0.057 (f 1.400) | 2.058 ±0.080 (f 2.000) | 0.297 (f 0.300) | 0.855 (f 0.857) |
| 10 | UNSTABLE | 4 | 0.2 | 0.5 | 1.648 ±0.065 (f 1.600) | 2.058 ±0.080 (f 2.000) | 0.199 (f 0.200) | 0.750 (f 0.750) |
| 10 | UNSTABLE | 4 | 0.2 | 0.75 | 1.837 ±0.072 (f 1.800) | 2.058 ±0.080 (f 2.000) | 0.107 (f 0.100) | 0.673 (f 0.667) |
| 10 | UNSTABLE | 4 | 0.3 | 0.0 | 1.817 ±0.054 (f 1.800) | 3.023 ±0.089 (f 3.000) | 0.399 (f 0.400) | 1.000 (f 1.000) |
| 10 | UNSTABLE | 4 | 0.3 | 0.25 | 2.120 ±0.063 (f 2.100) | 3.023 ±0.089 (f 3.000) | 0.299 (f 0.300) | 0.857 (f 0.857) |
| 10 | UNSTABLE | 4 | 0.3 | 0.5 | 2.414 ±0.072 (f 2.400) | 3.023 ±0.089 (f 3.000) | 0.201 (f 0.200) | 0.753 (f 0.750) |
| 10 | UNSTABLE | 4 | 0.3 | 0.75 | 2.699 ±0.080 (f 2.700) | 3.023 ±0.089 (f 3.000) | 0.107 (f 0.100) | 0.673 (f 0.667) |
| 10 | UNSTABLE | 4 | 0.5 | 0.0 | 2.984 ±0.055 (f 3.000) | 4.967 ±0.090 (f 5.000) | 0.399 (f 0.400) | 1.000 (f 1.000) |
| 10 | UNSTABLE | 4 | 0.5 | 0.25 | 3.481 ±0.065 (f 3.500) | 4.967 ±0.090 (f 5.000) | 0.299 (f 0.300) | 0.857 (f 0.857) |
| 10 | UNSTABLE | 4 | 0.5 | 0.5 | 3.973 ±0.074 (f 4.000) | 4.967 ±0.090 (f 5.000) | 0.200 (f 0.200) | 0.751 (f 0.750) |
| 10 | UNSTABLE | 4 | 0.5 | 0.75 | 4.447 ±0.082 (f 4.500) | 4.967 ±0.090 (f 5.000) | 0.105 (f 0.100) | 0.671 (f 0.667) |
| 10 | UNSTABLE | 4 | 1.0 | 0.0 | 6.000 ±0.000 (f 6.000) | 10.000 ±0.000 (f 10.000) | 0.400 (f 0.400) | 1.000 (f 1.000) |
| 10 | UNSTABLE | 4 | 1.0 | 0.25 | 6.997 ±0.019 (f 7.000) | 10.000 ±0.000 (f 10.000) | 0.300 (f 0.300) | 0.857 (f 0.857) |
| 10 | UNSTABLE | 4 | 1.0 | 0.5 | 7.984 ±0.022 (f 8.000) | 10.000 ±0.000 (f 10.000) | 0.202 (f 0.200) | 0.752 (f 0.750) |
| 10 | UNSTABLE | 4 | 1.0 | 0.75 | 8.974 ±0.020 (f 9.000) | 10.000 ±0.000 (f 10.000) | 0.103 (f 0.100) | 0.669 (f 0.667) |

### Clustered misses (rushed reader): questions and pass rate

| n | severity | b | p | g | questions shown, mean | 95th percentile | pass rate |
|---|---|---|---|---|---|---|---|
| 3 | STABLE | 2 | 0.05 | 0.0 | 2.118 | 3 | 0.930 (f 0.940) |
| 3 | STABLE | 2 | 0.05 | 0.25 | 2.091 | 3 | 0.938 (f 0.948) |
| 3 | STABLE | 2 | 0.05 | 0.5 | 2.058 | 2 | 0.953 (f 0.960) |
| 3 | STABLE | 2 | 0.05 | 0.75 | 2.030 | 2 | 0.971 (f 0.978) |
| 3 | STABLE | 2 | 0.1 | 0.0 | 2.216 | 4 | 0.871 (f 0.880) |
| 3 | STABLE | 2 | 0.1 | 0.25 | 2.163 | 4 | 0.887 (f 0.895) |
| 3 | STABLE | 2 | 0.1 | 0.5 | 2.103 | 3 | 0.915 (f 0.920) |
| 3 | STABLE | 2 | 0.1 | 0.75 | 2.053 | 3 | 0.950 (f 0.955) |
| 3 | STABLE | 2 | 0.2 | 0.0 | 2.384 | 4 | 0.767 (f 0.760) |
| 3 | STABLE | 2 | 0.2 | 0.25 | 2.289 | 4 | 0.798 (f 0.790) |
| 3 | STABLE | 2 | 0.2 | 0.5 | 2.184 | 3 | 0.851 (f 0.840) |
| 3 | STABLE | 2 | 0.2 | 0.75 | 2.096 | 3 | 0.911 (f 0.910) |
| 3 | STABLE | 2 | 0.3 | 0.0 | 2.590 | 4 | 0.644 (f 0.640) |
| 3 | STABLE | 2 | 0.3 | 0.25 | 2.446 | 4 | 0.692 (f 0.685) |
| 3 | STABLE | 2 | 0.3 | 0.5 | 2.284 | 4 | 0.775 (f 0.760) |
| 3 | STABLE | 2 | 0.3 | 0.75 | 2.151 | 3 | 0.863 (f 0.865) |
| 3 | STABLE | 2 | 0.5 | 0.0 | 3.003 | 4 | 0.393 (f 0.400) |
| 3 | STABLE | 2 | 0.5 | 0.25 | 2.746 | 4 | 0.473 (f 0.475) |
| 3 | STABLE | 2 | 0.5 | 0.5 | 2.476 | 4 | 0.618 (f 0.600) |
| 3 | STABLE | 2 | 0.5 | 0.75 | 2.247 | 3 | 0.774 (f 0.775) |
| 3 | STABLE | 2 | 1.0 | 0.0 | 4.000 | 4 | 0.000 (f 0.000) |
| 3 | STABLE | 2 | 1.0 | 0.25 | 3.488 | 4 | 0.069 (f 0.062) |
| 3 | STABLE | 2 | 1.0 | 0.5 | 2.967 | 4 | 0.274 (f 0.250) |
| 3 | STABLE | 2 | 1.0 | 0.75 | 2.499 | 4 | 0.560 (f 0.562) |
| 3 | WATCHER | 3 | 0.05 | 0.0 | 3.139 | 5 | 0.945 (f 0.938) |
| 3 | WATCHER | 3 | 0.05 | 0.25 | 3.107 | 4 | 0.947 (f 0.942) |
| 3 | WATCHER | 3 | 0.05 | 0.5 | 3.068 | 3 | 0.955 (f 0.951) |
| 3 | WATCHER | 3 | 0.05 | 0.75 | 3.031 | 3 | 0.974 (f 0.970) |
| 3 | WATCHER | 3 | 0.1 | 0.0 | 3.298 | 6 | 0.877 (f 0.876) |
| 3 | WATCHER | 3 | 0.1 | 0.25 | 3.226 | 5 | 0.883 (f 0.883) |
| 3 | WATCHER | 3 | 0.1 | 0.5 | 3.147 | 4 | 0.902 (f 0.902) |
| 3 | WATCHER | 3 | 0.1 | 0.75 | 3.073 | 4 | 0.939 (f 0.939) |
| 3 | WATCHER | 3 | 0.2 | 0.0 | 3.607 | 6 | 0.751 (f 0.752) |
| 3 | WATCHER | 3 | 0.2 | 0.25 | 3.454 | 5 | 0.762 (f 0.766) |
| 3 | WATCHER | 3 | 0.2 | 0.5 | 3.304 | 5 | 0.802 (f 0.804) |
| 3 | WATCHER | 3 | 0.2 | 0.75 | 3.151 | 4 | 0.875 (f 0.878) |
| 3 | WATCHER | 3 | 0.3 | 0.0 | 3.918 | 6 | 0.621 (f 0.628) |
| 3 | WATCHER | 3 | 0.3 | 0.25 | 3.679 | 6 | 0.640 (f 0.649) |
| 3 | WATCHER | 3 | 0.3 | 0.5 | 3.457 | 5 | 0.700 (f 0.706) |
| 3 | WATCHER | 3 | 0.3 | 0.75 | 3.228 | 4 | 0.810 (f 0.817) |
| 3 | WATCHER | 3 | 0.5 | 0.0 | 4.505 | 6 | 0.380 (f 0.380) |
| 3 | WATCHER | 3 | 0.5 | 0.25 | 4.116 | 6 | 0.408 (f 0.415) |
| 3 | WATCHER | 3 | 0.5 | 0.5 | 3.749 | 5 | 0.507 (f 0.510) |
| 3 | WATCHER | 3 | 0.5 | 0.75 | 3.365 | 5 | 0.698 (f 0.695) |
| 3 | WATCHER | 3 | 1.0 | 0.0 | 6.000 | 6 | 0.000 (f 0.000) |
| 3 | WATCHER | 3 | 1.0 | 0.25 | 5.255 | 6 | 0.011 (f 0.016) |
| 3 | WATCHER | 3 | 1.0 | 0.5 | 4.508 | 6 | 0.118 (f 0.125) |
| 3 | WATCHER | 3 | 1.0 | 0.75 | 3.734 | 5 | 0.430 (f 0.422) |
| 3 | UNSTABLE | 3 | 0.05 | 0.0 | 3.149 | 5 | 0.938 (f 0.938) |
| 3 | UNSTABLE | 3 | 0.05 | 0.25 | 3.119 | 4 | 0.941 (f 0.942) |
| 3 | UNSTABLE | 3 | 0.05 | 0.5 | 3.076 | 3 | 0.951 (f 0.951) |
| 3 | UNSTABLE | 3 | 0.05 | 0.75 | 3.034 | 3 | 0.972 (f 0.970) |
| 3 | UNSTABLE | 3 | 0.1 | 0.0 | 3.312 | 6 | 0.872 (f 0.876) |
| 3 | UNSTABLE | 3 | 0.1 | 0.25 | 3.242 | 5 | 0.877 (f 0.883) |
| 3 | UNSTABLE | 3 | 0.1 | 0.5 | 3.158 | 4 | 0.895 (f 0.902) |
| 3 | UNSTABLE | 3 | 0.1 | 0.75 | 3.072 | 4 | 0.943 (f 0.939) |
| 3 | UNSTABLE | 3 | 0.2 | 0.0 | 3.627 | 6 | 0.743 (f 0.752) |
| 3 | UNSTABLE | 3 | 0.2 | 0.25 | 3.478 | 6 | 0.756 (f 0.766) |
| 3 | UNSTABLE | 3 | 0.2 | 0.5 | 3.318 | 5 | 0.792 (f 0.804) |
| 3 | UNSTABLE | 3 | 0.2 | 0.75 | 3.156 | 4 | 0.876 (f 0.878) |
| 3 | UNSTABLE | 3 | 0.3 | 0.0 | 3.941 | 6 | 0.615 (f 0.628) |
| 3 | UNSTABLE | 3 | 0.3 | 0.25 | 3.718 | 6 | 0.633 (f 0.649) |
| 3 | UNSTABLE | 3 | 0.3 | 0.5 | 3.482 | 5 | 0.690 (f 0.706) |
| 3 | UNSTABLE | 3 | 0.3 | 0.75 | 3.237 | 4 | 0.812 (f 0.817) |
| 3 | UNSTABLE | 3 | 0.5 | 0.0 | 4.527 | 6 | 0.372 (f 0.380) |
| 3 | UNSTABLE | 3 | 0.5 | 0.25 | 4.163 | 6 | 0.406 (f 0.415) |
| 3 | UNSTABLE | 3 | 0.5 | 0.5 | 3.785 | 5 | 0.496 (f 0.510) |
| 3 | UNSTABLE | 3 | 0.5 | 0.75 | 3.391 | 5 | 0.689 (f 0.695) |
| 3 | UNSTABLE | 3 | 1.0 | 0.0 | 6.000 | 6 | 0.000 (f 0.000) |
| 3 | UNSTABLE | 3 | 1.0 | 0.25 | 5.263 | 6 | 0.018 (f 0.016) |
| 3 | UNSTABLE | 3 | 1.0 | 0.5 | 4.505 | 6 | 0.119 (f 0.125) |
| 3 | UNSTABLE | 3 | 1.0 | 0.75 | 3.741 | 5 | 0.426 (f 0.422) |
| 6 | STABLE | 2 | 0.05 | 0.0 | 2.095 | 3 | 0.942 (f 0.940) |
| 6 | STABLE | 2 | 0.05 | 0.25 | 2.072 | 2 | 0.951 (f 0.948) |
| 6 | STABLE | 2 | 0.05 | 0.5 | 2.048 | 2 | 0.962 (f 0.960) |
| 6 | STABLE | 2 | 0.05 | 0.75 | 2.021 | 2 | 0.981 (f 0.978) |
| 6 | STABLE | 2 | 0.1 | 0.0 | 2.204 | 4 | 0.876 (f 0.880) |
| 6 | STABLE | 2 | 0.1 | 0.25 | 2.151 | 3 | 0.895 (f 0.895) |
| 6 | STABLE | 2 | 0.1 | 0.5 | 2.106 | 3 | 0.916 (f 0.920) |
| 6 | STABLE | 2 | 0.1 | 0.75 | 2.050 | 2 | 0.953 (f 0.955) |
| 6 | STABLE | 2 | 0.2 | 0.0 | 2.411 | 4 | 0.750 (f 0.760) |
| 6 | STABLE | 2 | 0.2 | 0.25 | 2.307 | 4 | 0.790 (f 0.790) |
| 6 | STABLE | 2 | 0.2 | 0.5 | 2.216 | 3 | 0.832 (f 0.840) |
| 6 | STABLE | 2 | 0.2 | 0.75 | 2.104 | 3 | 0.906 (f 0.910) |
| 6 | STABLE | 2 | 0.3 | 0.0 | 2.611 | 4 | 0.630 (f 0.640) |
| 6 | STABLE | 2 | 0.3 | 0.25 | 2.458 | 4 | 0.685 (f 0.685) |
| 6 | STABLE | 2 | 0.3 | 0.5 | 2.317 | 4 | 0.751 (f 0.760) |
| 6 | STABLE | 2 | 0.3 | 0.75 | 2.154 | 3 | 0.860 (f 0.865) |
| 6 | STABLE | 2 | 0.5 | 0.0 | 3.012 | 4 | 0.391 (f 0.400) |
| 6 | STABLE | 2 | 0.5 | 0.25 | 2.769 | 4 | 0.479 (f 0.475) |
| 6 | STABLE | 2 | 0.5 | 0.5 | 2.518 | 4 | 0.595 (f 0.600) |
| 6 | STABLE | 2 | 0.5 | 0.75 | 2.255 | 3 | 0.766 (f 0.775) |
| 6 | STABLE | 2 | 1.0 | 0.0 | 3.999 | 4 | 0.000 (f 0.000) |
| 6 | STABLE | 2 | 1.0 | 0.25 | 3.506 | 4 | 0.069 (f 0.062) |
| 6 | STABLE | 2 | 1.0 | 0.5 | 3.014 | 4 | 0.254 (f 0.250) |
| 6 | STABLE | 2 | 1.0 | 0.75 | 2.502 | 4 | 0.556 (f 0.562) |
| 6 | WATCHER | 3 | 0.05 | 0.0 | 3.161 | 5 | 0.932 (f 0.938) |
| 6 | WATCHER | 3 | 0.05 | 0.25 | 3.122 | 4 | 0.936 (f 0.942) |
| 6 | WATCHER | 3 | 0.05 | 0.5 | 3.083 | 4 | 0.949 (f 0.951) |
| 6 | WATCHER | 3 | 0.05 | 0.75 | 3.042 | 3 | 0.966 (f 0.970) |
| 6 | WATCHER | 3 | 0.1 | 0.0 | 3.320 | 6 | 0.864 (f 0.876) |
| 6 | WATCHER | 3 | 0.1 | 0.25 | 3.239 | 5 | 0.874 (f 0.883) |
| 6 | WATCHER | 3 | 0.1 | 0.5 | 3.153 | 4 | 0.901 (f 0.902) |
| 6 | WATCHER | 3 | 0.1 | 0.75 | 3.078 | 4 | 0.938 (f 0.939) |
| 6 | WATCHER | 3 | 0.2 | 0.0 | 3.607 | 6 | 0.736 (f 0.752) |
| 6 | WATCHER | 3 | 0.2 | 0.25 | 3.451 | 5 | 0.756 (f 0.766) |
| 6 | WATCHER | 3 | 0.2 | 0.5 | 3.296 | 5 | 0.806 (f 0.804) |
| 6 | WATCHER | 3 | 0.2 | 0.75 | 3.150 | 4 | 0.881 (f 0.878) |
| 6 | WATCHER | 3 | 0.3 | 0.0 | 3.853 | 6 | 0.633 (f 0.628) |
| 6 | WATCHER | 3 | 0.3 | 0.25 | 3.634 | 6 | 0.660 (f 0.649) |
| 6 | WATCHER | 3 | 0.3 | 0.5 | 3.413 | 5 | 0.726 (f 0.706) |
| 6 | WATCHER | 3 | 0.3 | 0.75 | 3.212 | 4 | 0.830 (f 0.817) |
| 6 | WATCHER | 3 | 0.5 | 0.0 | 4.441 | 6 | 0.389 (f 0.380) |
| 6 | WATCHER | 3 | 0.5 | 0.25 | 4.082 | 6 | 0.430 (f 0.415) |
| 6 | WATCHER | 3 | 0.5 | 0.5 | 3.710 | 5 | 0.532 (f 0.510) |
| 6 | WATCHER | 3 | 0.5 | 0.75 | 3.357 | 5 | 0.714 (f 0.695) |
| 6 | WATCHER | 3 | 1.0 | 0.0 | 6.000 | 6 | 0.000 (f 0.000) |
| 6 | WATCHER | 3 | 1.0 | 0.25 | 5.239 | 6 | 0.018 (f 0.016) |
| 6 | WATCHER | 3 | 1.0 | 0.5 | 4.482 | 6 | 0.133 (f 0.125) |
| 6 | WATCHER | 3 | 1.0 | 0.75 | 3.753 | 5 | 0.427 (f 0.422) |
| 6 | UNSTABLE | 4 | 0.05 | 0.0 | 4.171 | 6 | 0.946 (f 0.938) |
| 6 | UNSTABLE | 4 | 0.05 | 0.25 | 4.122 | 5 | 0.947 (f 0.939) |
| 6 | UNSTABLE | 4 | 0.05 | 0.5 | 4.083 | 4 | 0.951 (f 0.946) |
| 6 | UNSTABLE | 4 | 0.05 | 0.75 | 4.046 | 4 | 0.965 (f 0.963) |
| 6 | UNSTABLE | 4 | 0.1 | 0.0 | 4.352 | 7 | 0.887 (f 0.875) |
| 6 | UNSTABLE | 4 | 0.1 | 0.25 | 4.255 | 6 | 0.891 (f 0.878) |
| 6 | UNSTABLE | 4 | 0.1 | 0.5 | 4.178 | 6 | 0.902 (f 0.891) |
| 6 | UNSTABLE | 4 | 0.1 | 0.75 | 4.095 | 5 | 0.931 (f 0.926) |
| 6 | UNSTABLE | 4 | 0.2 | 0.0 | 4.748 | 8 | 0.762 (f 0.750) |
| 6 | UNSTABLE | 4 | 0.2 | 0.25 | 4.545 | 7 | 0.769 (f 0.756) |
| 6 | UNSTABLE | 4 | 0.2 | 0.5 | 4.380 | 6 | 0.792 (f 0.782) |
| 6 | UNSTABLE | 4 | 0.2 | 0.75 | 4.204 | 5 | 0.853 (f 0.852) |
| 6 | UNSTABLE | 4 | 0.3 | 0.0 | 5.184 | 8 | 0.628 (f 0.626) |
| 6 | UNSTABLE | 4 | 0.3 | 0.25 | 4.877 | 7 | 0.637 (f 0.635) |
| 6 | UNSTABLE | 4 | 0.3 | 0.5 | 4.597 | 7 | 0.672 (f 0.674) |
| 6 | UNSTABLE | 4 | 0.3 | 0.75 | 4.319 | 6 | 0.765 (f 0.779) |
| 6 | UNSTABLE | 4 | 0.5 | 0.0 | 6.013 | 8 | 0.369 (f 0.376) |
| 6 | UNSTABLE | 4 | 0.5 | 0.25 | 5.497 | 8 | 0.385 (f 0.391) |
| 6 | UNSTABLE | 4 | 0.5 | 0.5 | 5.007 | 7 | 0.448 (f 0.456) |
| 6 | UNSTABLE | 4 | 0.5 | 0.75 | 4.523 | 6 | 0.620 (f 0.631) |
| 6 | UNSTABLE | 4 | 1.0 | 0.0 | 7.999 | 8 | 0.000 (f 0.000) |
| 6 | UNSTABLE | 4 | 1.0 | 0.25 | 6.989 | 8 | 0.004 (f 0.004) |
| 6 | UNSTABLE | 4 | 1.0 | 0.5 | 5.991 | 8 | 0.061 (f 0.062) |
| 6 | UNSTABLE | 4 | 1.0 | 0.75 | 5.023 | 7 | 0.314 (f 0.316) |
| 10 | STABLE | 2 | 0.05 | 0.0 | 2.095 | 3 | 0.944 (f 0.940) |
| 10 | STABLE | 2 | 0.05 | 0.25 | 2.075 | 3 | 0.948 (f 0.948) |
| 10 | STABLE | 2 | 0.05 | 0.5 | 2.052 | 2 | 0.959 (f 0.960) |
| 10 | STABLE | 2 | 0.05 | 0.75 | 2.026 | 2 | 0.977 (f 0.978) |
| 10 | STABLE | 2 | 0.1 | 0.0 | 2.187 | 4 | 0.890 (f 0.880) |
| 10 | STABLE | 2 | 0.1 | 0.25 | 2.143 | 3 | 0.898 (f 0.895) |
| 10 | STABLE | 2 | 0.1 | 0.5 | 2.096 | 3 | 0.922 (f 0.920) |
| 10 | STABLE | 2 | 0.1 | 0.75 | 2.046 | 2 | 0.959 (f 0.955) |
| 10 | STABLE | 2 | 0.2 | 0.0 | 2.389 | 4 | 0.767 (f 0.760) |
| 10 | STABLE | 2 | 0.2 | 0.25 | 2.287 | 4 | 0.793 (f 0.790) |
| 10 | STABLE | 2 | 0.2 | 0.5 | 2.193 | 3 | 0.843 (f 0.840) |
| 10 | STABLE | 2 | 0.2 | 0.75 | 2.094 | 3 | 0.915 (f 0.910) |
| 10 | STABLE | 2 | 0.3 | 0.0 | 2.586 | 4 | 0.648 (f 0.640) |
| 10 | STABLE | 2 | 0.3 | 0.25 | 2.436 | 4 | 0.690 (f 0.685) |
| 10 | STABLE | 2 | 0.3 | 0.5 | 2.292 | 4 | 0.765 (f 0.760) |
| 10 | STABLE | 2 | 0.3 | 0.75 | 2.139 | 3 | 0.875 (f 0.865) |
| 10 | STABLE | 2 | 0.5 | 0.0 | 2.977 | 4 | 0.415 (f 0.400) |
| 10 | STABLE | 2 | 0.5 | 0.25 | 2.726 | 4 | 0.485 (f 0.475) |
| 10 | STABLE | 2 | 0.5 | 0.5 | 2.477 | 4 | 0.613 (f 0.600) |
| 10 | STABLE | 2 | 0.5 | 0.75 | 2.228 | 3 | 0.796 (f 0.775) |
| 10 | STABLE | 2 | 1.0 | 0.0 | 3.999 | 4 | 0.000 (f 0.000) |
| 10 | STABLE | 2 | 1.0 | 0.25 | 3.493 | 4 | 0.059 (f 0.062) |
| 10 | STABLE | 2 | 1.0 | 0.5 | 2.985 | 4 | 0.249 (f 0.250) |
| 10 | STABLE | 2 | 1.0 | 0.75 | 2.493 | 4 | 0.571 (f 0.562) |
| 10 | WATCHER | 3 | 0.05 | 0.0 | 3.122 | 4 | 0.949 (f 0.938) |
| 10 | WATCHER | 3 | 0.05 | 0.25 | 3.094 | 4 | 0.950 (f 0.942) |
| 10 | WATCHER | 3 | 0.05 | 0.5 | 3.051 | 3 | 0.966 (f 0.951) |
| 10 | WATCHER | 3 | 0.05 | 0.75 | 3.026 | 3 | 0.979 (f 0.970) |
| 10 | WATCHER | 3 | 0.1 | 0.0 | 3.293 | 6 | 0.880 (f 0.876) |
| 10 | WATCHER | 3 | 0.1 | 0.25 | 3.224 | 5 | 0.883 (f 0.883) |
| 10 | WATCHER | 3 | 0.1 | 0.5 | 3.143 | 4 | 0.909 (f 0.902) |
| 10 | WATCHER | 3 | 0.1 | 0.75 | 3.080 | 4 | 0.938 (f 0.939) |
| 10 | WATCHER | 3 | 0.2 | 0.0 | 3.567 | 6 | 0.769 (f 0.752) |
| 10 | WATCHER | 3 | 0.2 | 0.25 | 3.429 | 6 | 0.777 (f 0.766) |
| 10 | WATCHER | 3 | 0.2 | 0.5 | 3.276 | 5 | 0.819 (f 0.804) |
| 10 | WATCHER | 3 | 0.2 | 0.75 | 3.145 | 4 | 0.881 (f 0.878) |
| 10 | WATCHER | 3 | 0.3 | 0.0 | 3.884 | 6 | 0.638 (f 0.628) |
| 10 | WATCHER | 3 | 0.3 | 0.25 | 3.666 | 6 | 0.654 (f 0.649) |
| 10 | WATCHER | 3 | 0.3 | 0.5 | 3.438 | 5 | 0.716 (f 0.706) |
| 10 | WATCHER | 3 | 0.3 | 0.75 | 3.226 | 4 | 0.818 (f 0.817) |
| 10 | WATCHER | 3 | 0.5 | 0.0 | 4.542 | 6 | 0.364 (f 0.380) |
| 10 | WATCHER | 3 | 0.5 | 0.25 | 4.157 | 6 | 0.396 (f 0.415) |
| 10 | WATCHER | 3 | 0.5 | 0.5 | 3.772 | 5 | 0.498 (f 0.510) |
| 10 | WATCHER | 3 | 0.5 | 0.75 | 3.394 | 5 | 0.680 (f 0.695) |
| 10 | WATCHER | 3 | 1.0 | 0.0 | 5.998 | 6 | 0.000 (f 0.000) |
| 10 | WATCHER | 3 | 1.0 | 0.25 | 5.240 | 6 | 0.017 (f 0.016) |
| 10 | WATCHER | 3 | 1.0 | 0.5 | 4.479 | 6 | 0.129 (f 0.125) |
| 10 | WATCHER | 3 | 1.0 | 0.75 | 3.747 | 5 | 0.427 (f 0.422) |
| 10 | UNSTABLE | 4 | 0.05 | 0.0 | 4.199 | 7 | 0.937 (f 0.938) |
| 10 | UNSTABLE | 4 | 0.05 | 0.25 | 4.142 | 6 | 0.941 (f 0.939) |
| 10 | UNSTABLE | 4 | 0.05 | 0.5 | 4.095 | 5 | 0.948 (f 0.946) |
| 10 | UNSTABLE | 4 | 0.05 | 0.75 | 4.055 | 4 | 0.961 (f 0.963) |
| 10 | UNSTABLE | 4 | 0.1 | 0.0 | 4.389 | 7 | 0.879 (f 0.875) |
| 10 | UNSTABLE | 4 | 0.1 | 0.25 | 4.284 | 7 | 0.886 (f 0.878) |
| 10 | UNSTABLE | 4 | 0.1 | 0.5 | 4.188 | 6 | 0.899 (f 0.891) |
| 10 | UNSTABLE | 4 | 0.1 | 0.75 | 4.102 | 5 | 0.926 (f 0.926) |
| 10 | UNSTABLE | 4 | 0.2 | 0.0 | 4.821 | 8 | 0.744 (f 0.750) |
| 10 | UNSTABLE | 4 | 0.2 | 0.25 | 4.611 | 7 | 0.754 (f 0.756) |
| 10 | UNSTABLE | 4 | 0.2 | 0.5 | 4.410 | 6 | 0.777 (f 0.782) |
| 10 | UNSTABLE | 4 | 0.2 | 0.75 | 4.220 | 6 | 0.841 (f 0.852) |
| 10 | UNSTABLE | 4 | 0.3 | 0.0 | 5.205 | 8 | 0.623 (f 0.626) |
| 10 | UNSTABLE | 4 | 0.3 | 0.25 | 4.902 | 7 | 0.635 (f 0.635) |
| 10 | UNSTABLE | 4 | 0.3 | 0.5 | 4.609 | 7 | 0.669 (f 0.674) |
| 10 | UNSTABLE | 4 | 0.3 | 0.75 | 4.324 | 6 | 0.766 (f 0.779) |
| 10 | UNSTABLE | 4 | 0.5 | 0.0 | 5.982 | 8 | 0.381 (f 0.376) |
| 10 | UNSTABLE | 4 | 0.5 | 0.25 | 5.485 | 8 | 0.400 (f 0.391) |
| 10 | UNSTABLE | 4 | 0.5 | 0.5 | 4.993 | 7 | 0.460 (f 0.456) |
| 10 | UNSTABLE | 4 | 0.5 | 0.75 | 4.519 | 6 | 0.625 (f 0.631) |
| 10 | UNSTABLE | 4 | 1.0 | 0.0 | 7.998 | 8 | 0.000 (f 0.000) |
| 10 | UNSTABLE | 4 | 1.0 | 0.25 | 7.001 | 8 | 0.004 (f 0.004) |
| 10 | UNSTABLE | 4 | 1.0 | 0.5 | 6.015 | 8 | 0.061 (f 0.062) |
| 10 | UNSTABLE | 4 | 1.0 | 0.75 | 5.026 | 7 | 0.307 (f 0.316) |

### Clustered misses (rushed reader): read-back or tick, undetected misses per handoff

| n | severity | p | t = 0.1 | t = 0.25 | t = 0.5 | t = 0.75 | t = 0.9 |
|---|---|---|---|---|---|---|---|
| 3 | STABLE | 0.05 | 0.018 ±0.003 (f 0.015) | 0.045 ±0.006 (f 0.038) | 0.093 ±0.009 (f 0.075) | 0.136 ±0.012 (f 0.113) | 0.155 ±0.013 (f 0.135) |
| 3 | STABLE | 0.1 | 0.036 ±0.005 (f 0.030) | 0.085 ±0.008 (f 0.075) | 0.170 ±0.012 (f 0.150) | 0.249 ±0.016 (f 0.225) | 0.288 ±0.018 (f 0.270) |
| 3 | STABLE | 0.2 | 0.062 ±0.006 (f 0.060) | 0.151 ±0.010 (f 0.150) | 0.288 ±0.015 (f 0.300) | 0.422 ±0.019 (f 0.450) | 0.508 ±0.022 (f 0.540) |
| 3 | STABLE | 0.3 | 0.094 ±0.007 (f 0.090) | 0.232 ±0.012 (f 0.225) | 0.443 ±0.017 (f 0.450) | 0.649 ±0.022 (f 0.675) | 0.783 ±0.025 (f 0.810) |
| 3 | STABLE | 0.5 | 0.165 ±0.009 (f 0.150) | 0.390 ±0.015 (f 0.375) | 0.755 ±0.020 (f 0.750) | 1.111 ±0.025 (f 1.125) | 1.336 ±0.027 (f 1.350) |
| 3 | STABLE | 1.0 | 0.302 ±0.012 (f 0.300) | 0.751 ±0.017 (f 0.750) | 1.504 ±0.020 (f 1.500) | 2.243 ±0.017 (f 2.250) | 2.688 ±0.012 (f 2.700) |
| 3 | WATCHER | 0.05 | 0.015 ±0.003 (f 0.015) | 0.044 ±0.005 (f 0.038) | 0.076 ±0.008 (f 0.075) | 0.104 ±0.011 (f 0.113) | 0.121 ±0.012 (f 0.135) |
| 3 | WATCHER | 0.1 | 0.030 ±0.004 (f 0.030) | 0.086 ±0.008 (f 0.075) | 0.157 ±0.011 (f 0.150) | 0.227 ±0.015 (f 0.225) | 0.268 ±0.017 (f 0.270) |
| 3 | WATCHER | 0.2 | 0.061 ±0.006 (f 0.060) | 0.165 ±0.010 (f 0.150) | 0.313 ±0.015 (f 0.300) | 0.461 ±0.020 (f 0.450) | 0.547 ±0.023 (f 0.540) |
| 3 | WATCHER | 0.3 | 0.090 ±0.007 (f 0.090) | 0.238 ±0.012 (f 0.225) | 0.468 ±0.018 (f 0.450) | 0.695 ±0.023 (f 0.675) | 0.821 ±0.026 (f 0.810) |
| 3 | WATCHER | 0.5 | 0.147 ±0.009 (f 0.150) | 0.385 ±0.014 (f 0.375) | 0.767 ±0.020 (f 0.750) | 1.135 ±0.025 (f 1.125) | 1.349 ±0.027 (f 1.350) |
| 3 | WATCHER | 1.0 | 0.298 ±0.012 (f 0.300) | 0.773 ±0.017 (f 0.750) | 1.533 ±0.020 (f 1.500) | 2.267 ±0.017 (f 2.250) | 2.709 ±0.012 (f 2.700) |
| 3 | UNSTABLE | 0.05 | 0.013 ±0.003 (f 0.015) | 0.035 ±0.005 (f 0.038) | 0.072 ±0.008 (f 0.075) | 0.110 ±0.011 (f 0.113) | 0.139 ±0.013 (f 0.135) |
| 3 | UNSTABLE | 0.1 | 0.029 ±0.004 (f 0.030) | 0.081 ±0.007 (f 0.075) | 0.154 ±0.011 (f 0.150) | 0.230 ±0.015 (f 0.225) | 0.283 ±0.018 (f 0.270) |
| 3 | UNSTABLE | 0.2 | 0.061 ±0.006 (f 0.060) | 0.155 ±0.010 (f 0.150) | 0.307 ±0.015 (f 0.300) | 0.460 ±0.020 (f 0.450) | 0.566 ±0.023 (f 0.540) |
| 3 | UNSTABLE | 0.3 | 0.096 ±0.007 (f 0.090) | 0.232 ±0.011 (f 0.225) | 0.465 ±0.017 (f 0.450) | 0.704 ±0.023 (f 0.675) | 0.849 ±0.026 (f 0.810) |
| 3 | UNSTABLE | 0.5 | 0.150 ±0.009 (f 0.150) | 0.377 ±0.014 (f 0.375) | 0.755 ±0.020 (f 0.750) | 1.135 ±0.025 (f 1.125) | 1.370 ±0.027 (f 1.350) |
| 3 | UNSTABLE | 1.0 | 0.290 ±0.012 (f 0.300) | 0.737 ±0.017 (f 0.750) | 1.472 ±0.020 (f 1.500) | 2.233 ±0.017 (f 2.250) | 2.694 ±0.012 (f 2.700) |
| 6 | STABLE | 0.05 | 0.026 ±0.004 (f 0.030) | 0.076 ±0.008 (f 0.075) | 0.152 ±0.015 (f 0.150) | 0.220 ±0.021 (f 0.225) | 0.259 ±0.024 (f 0.270) |
| 6 | STABLE | 0.1 | 0.065 ±0.006 (f 0.060) | 0.173 ±0.013 (f 0.150) | 0.323 ±0.021 (f 0.300) | 0.477 ±0.029 (f 0.450) | 0.558 ±0.034 (f 0.540) |
| 6 | STABLE | 0.2 | 0.122 ±0.009 (f 0.120) | 0.328 ±0.016 (f 0.300) | 0.638 ±0.028 (f 0.600) | 0.949 ±0.038 (f 0.900) | 1.131 ±0.044 (f 1.080) |
| 6 | STABLE | 0.3 | 0.174 ±0.010 (f 0.180) | 0.472 ±0.019 (f 0.450) | 0.957 ±0.031 (f 0.900) | 1.405 ±0.043 (f 1.350) | 1.678 ±0.050 (f 1.620) |
| 6 | STABLE | 0.5 | 0.297 ±0.012 (f 0.300) | 0.769 ±0.021 (f 0.750) | 1.556 ±0.034 (f 1.500) | 2.304 ±0.044 (f 2.250) | 2.757 ±0.051 (f 2.700) |
| 6 | STABLE | 1.0 | 0.596 ±0.016 (f 0.600) | 1.528 ±0.023 (f 1.500) | 3.020 ±0.027 (f 3.000) | 4.490 ±0.024 (f 4.500) | 5.397 ±0.017 (f 5.400) |
| 6 | WATCHER | 0.05 | 0.029 ±0.004 (f 0.030) | 0.078 ±0.008 (f 0.075) | 0.160 ±0.015 (f 0.150) | 0.238 ±0.021 (f 0.225) | 0.290 ±0.025 (f 0.270) |
| 6 | WATCHER | 0.1 | 0.056 ±0.006 (f 0.060) | 0.148 ±0.011 (f 0.150) | 0.316 ±0.020 (f 0.300) | 0.484 ±0.029 (f 0.450) | 0.586 ±0.034 (f 0.540) |
| 6 | WATCHER | 0.2 | 0.111 ±0.008 (f 0.120) | 0.292 ±0.016 (f 0.300) | 0.617 ±0.027 (f 0.600) | 0.940 ±0.038 (f 0.900) | 1.120 ±0.044 (f 1.080) |
| 6 | WATCHER | 0.3 | 0.162 ±0.010 (f 0.180) | 0.428 ±0.018 (f 0.450) | 0.874 ±0.030 (f 0.900) | 1.323 ±0.042 (f 1.350) | 1.569 ±0.048 (f 1.620) |
| 6 | WATCHER | 0.5 | 0.284 ±0.012 (f 0.300) | 0.737 ±0.021 (f 0.750) | 1.486 ±0.033 (f 1.500) | 2.229 ±0.044 (f 2.250) | 2.636 ±0.050 (f 2.700) |
| 6 | WATCHER | 1.0 | 0.593 ±0.016 (f 0.600) | 1.510 ±0.024 (f 1.500) | 3.046 ±0.027 (f 3.000) | 4.580 ±0.023 (f 4.500) | 5.429 ±0.016 (f 5.400) |
| 6 | UNSTABLE | 0.05 | 0.032 ±0.005 (f 0.030) | 0.071 ±0.009 (f 0.075) | 0.132 ±0.014 (f 0.150) | 0.200 ±0.020 (f 0.225) | 0.237 ±0.023 (f 0.270) |
| 6 | UNSTABLE | 0.1 | 0.058 ±0.007 (f 0.060) | 0.142 ±0.012 (f 0.150) | 0.268 ±0.019 (f 0.300) | 0.410 ±0.027 (f 0.450) | 0.487 ±0.032 (f 0.540) |
| 6 | UNSTABLE | 0.2 | 0.118 ±0.009 (f 0.120) | 0.302 ±0.016 (f 0.300) | 0.577 ±0.026 (f 0.600) | 0.872 ±0.037 (f 0.900) | 1.030 ±0.043 (f 1.080) |
| 6 | UNSTABLE | 0.3 | 0.181 ±0.011 (f 0.180) | 0.447 ±0.019 (f 0.450) | 0.889 ±0.031 (f 0.900) | 1.347 ±0.042 (f 1.350) | 1.601 ±0.049 (f 1.620) |
| 6 | UNSTABLE | 0.5 | 0.303 ±0.013 (f 0.300) | 0.750 ±0.022 (f 0.750) | 1.500 ±0.033 (f 1.500) | 2.269 ±0.044 (f 2.250) | 2.719 ±0.050 (f 2.700) |
| 6 | UNSTABLE | 1.0 | 0.590 ±0.016 (f 0.600) | 1.482 ±0.024 (f 1.500) | 2.978 ±0.028 (f 3.000) | 4.479 ±0.024 (f 4.500) | 5.383 ±0.017 (f 5.400) |
| 10 | STABLE | 0.05 | 0.045 ±0.006 (f 0.050) | 0.128 ±0.013 (f 0.125) | 0.241 ±0.023 (f 0.250) | 0.362 ±0.033 (f 0.375) | 0.440 ±0.040 (f 0.450) |
| 10 | STABLE | 0.1 | 0.090 ±0.009 (f 0.100) | 0.240 ±0.018 (f 0.250) | 0.459 ±0.031 (f 0.500) | 0.699 ±0.045 (f 0.750) | 0.840 ±0.054 (f 0.900) |
| 10 | STABLE | 0.2 | 0.186 ±0.012 (f 0.200) | 0.482 ±0.024 (f 0.500) | 0.951 ±0.042 (f 1.000) | 1.442 ±0.060 (f 1.500) | 1.726 ±0.071 (f 1.800) |
| 10 | STABLE | 0.3 | 0.274 ±0.014 (f 0.300) | 0.707 ±0.027 (f 0.750) | 1.425 ±0.048 (f 1.500) | 2.166 ±0.067 (f 2.250) | 2.594 ±0.079 (f 2.700) |
| 10 | STABLE | 0.5 | 0.453 ±0.017 (f 0.500) | 1.179 ±0.031 (f 1.250) | 2.393 ±0.051 (f 2.500) | 3.625 ±0.070 (f 3.750) | 4.346 ±0.082 (f 4.500) |
| 10 | STABLE | 1.0 | 0.975 ±0.022 (f 1.000) | 2.478 ±0.031 (f 2.500) | 4.989 ±0.036 (f 5.000) | 7.493 ±0.030 (f 7.500) | 8.982 ±0.021 (f 9.000) |
| 10 | WATCHER | 0.05 | 0.044 ±0.006 (f 0.050) | 0.108 ±0.012 (f 0.125) | 0.197 ±0.020 (f 0.250) | 0.300 ±0.030 (f 0.375) | 0.365 ±0.036 (f 0.450) |
| 10 | WATCHER | 0.1 | 0.102 ±0.009 (f 0.100) | 0.251 ±0.018 (f 0.250) | 0.480 ±0.031 (f 0.500) | 0.724 ±0.045 (f 0.750) | 0.875 ±0.054 (f 0.900) |
| 10 | WATCHER | 0.2 | 0.179 ±0.012 (f 0.200) | 0.451 ±0.023 (f 0.500) | 0.920 ±0.041 (f 1.000) | 1.400 ±0.059 (f 1.500) | 1.690 ±0.070 (f 1.800) |
| 10 | WATCHER | 0.3 | 0.277 ±0.014 (f 0.300) | 0.718 ±0.027 (f 0.750) | 1.444 ±0.047 (f 1.500) | 2.180 ±0.067 (f 2.250) | 2.643 ±0.080 (f 2.700) |
| 10 | WATCHER | 0.5 | 0.480 ±0.017 (f 0.500) | 1.244 ±0.031 (f 1.250) | 2.524 ±0.050 (f 2.500) | 3.838 ±0.070 (f 3.750) | 4.636 ±0.082 (f 4.500) |
| 10 | WATCHER | 1.0 | 0.945 ±0.021 (f 1.000) | 2.437 ±0.030 (f 2.500) | 4.966 ±0.035 (f 5.000) | 7.498 ±0.030 (f 7.500) | 9.017 ±0.021 (f 9.000) |
| 10 | UNSTABLE | 0.05 | 0.057 ±0.007 (f 0.050) | 0.129 ±0.013 (f 0.125) | 0.266 ±0.024 (f 0.250) | 0.402 ±0.036 (f 0.375) | 0.469 ±0.041 (f 0.450) |
| 10 | UNSTABLE | 0.1 | 0.108 ±0.009 (f 0.100) | 0.253 ±0.018 (f 0.250) | 0.519 ±0.033 (f 0.500) | 0.768 ±0.048 (f 0.750) | 0.897 ±0.055 (f 0.900) |
| 10 | UNSTABLE | 0.2 | 0.207 ±0.012 (f 0.200) | 0.513 ±0.024 (f 0.500) | 1.040 ±0.044 (f 1.000) | 1.577 ±0.063 (f 1.500) | 1.874 ±0.073 (f 1.800) |
| 10 | UNSTABLE | 0.3 | 0.305 ±0.015 (f 0.300) | 0.762 ±0.028 (f 0.750) | 1.509 ±0.049 (f 1.500) | 2.317 ±0.070 (f 2.250) | 2.753 ±0.082 (f 2.700) |
| 10 | UNSTABLE | 0.5 | 0.515 ±0.018 (f 0.500) | 1.269 ±0.032 (f 1.250) | 2.506 ±0.052 (f 2.500) | 3.796 ±0.072 (f 3.750) | 4.511 ±0.083 (f 4.500) |
| 10 | UNSTABLE | 1.0 | 1.012 ±0.021 (f 1.000) | 2.550 ±0.031 (f 2.500) | 5.042 ±0.035 (f 5.000) | 7.546 ±0.030 (f 7.500) | 9.034 ±0.021 (f 9.000) |


## Exploratory: guess and restart at every miss

Commit 69b871e12e3ea55af6a27b16427d324f71127bdf, seed 20261224, 2026-12-24 10:59:30 UTC, Python 3.11.14.

A receiver who never reads the handoff, simulated: not a finding about people. Stable patient, so 2 questions. 500 synthetic handoffs per row. Each cell is the share that had passed by the time that many checks were started, with its 95% Wilson interval. "old" rules: a restart never counts. "present" rules: a restart after a wrong answer is a failed check, at most 3.

**This is one attack, not the best one, and these figures are no upper bound.** It gives up at the first miss, so it sees few source lines, and it never uses the 2 restarts that the present rules do not count. `docs/PLAN.md` section 4 records an attack on the present check that passes far more often.

| rules | strategy | n | within 3 checks | within 10 checks | within 20 checks | within 40 checks | within 60 checks | within 100 checks | failed checks on record, mean |
|---|---|---|---|---|---|---|---|---|---|
| old | guess | 3 | 0.224 [0.190, 0.263] (112/500) | 0.498 [0.454, 0.542] (249/500) | 0.732 [0.692, 0.769] (366/500) | 0.930 [0.904, 0.949] (465/500) | 0.984 [0.969, 0.992] (492/500) | 0.996 [0.986, 0.999] (498/500) | 0.00 |
| present | guess | 3 | 0.224 [0.190, 0.263] (112/500) | 0.224 [0.190, 0.263] (112/500) | 0.224 [0.190, 0.263] (112/500) | 0.224 [0.190, 0.263] (112/500) | 0.224 [0.190, 0.263] (112/500) | 0.224 [0.190, 0.263] (112/500) | 2.54 |
| old | guess, then use the source lines shown | 3 | 0.216 [0.182, 0.254] (108/500) | 1.000 [0.992, 1.000] (500/500) | 1.000 [0.992, 1.000] (500/500) | 1.000 [0.992, 1.000] (500/500) | 1.000 [0.992, 1.000] (500/500) | 1.000 [0.992, 1.000] (500/500) | 0.00 |
| present | guess, then use the source lines shown | 3 | 0.216 [0.182, 0.254] (108/500) | 0.216 [0.182, 0.254] (108/500) | 0.216 [0.182, 0.254] (108/500) | 0.216 [0.182, 0.254] (108/500) | 0.216 [0.182, 0.254] (108/500) | 0.216 [0.182, 0.254] (108/500) | 2.57 |
| old | guess | 6 | 0.180 [0.149, 0.216] (90/500) | 0.484 [0.440, 0.528] (242/500) | 0.754 [0.714, 0.790] (377/500) | 0.924 [0.897, 0.944] (462/500) | 0.982 [0.966, 0.991] (491/500) | 1.000 [0.992, 1.000] (500/500) | 0.01 |
| present | guess | 6 | 0.180 [0.149, 0.216] (90/500) | 0.180 [0.149, 0.216] (90/500) | 0.180 [0.149, 0.216] (90/500) | 0.180 [0.149, 0.216] (90/500) | 0.180 [0.149, 0.216] (90/500) | 0.180 [0.149, 0.216] (90/500) | 2.62 |
| old | guess, then use the source lines shown | 6 | 0.178 [0.147, 0.214] (89/500) | 1.000 [0.992, 1.000] (500/500) | 1.000 [0.992, 1.000] (500/500) | 1.000 [0.992, 1.000] (500/500) | 1.000 [0.992, 1.000] (500/500) | 1.000 [0.992, 1.000] (500/500) | 0.00 |
| present | guess, then use the source lines shown | 6 | 0.178 [0.147, 0.214] (89/500) | 0.178 [0.147, 0.214] (89/500) | 0.178 [0.147, 0.214] (89/500) | 0.178 [0.147, 0.214] (89/500) | 0.178 [0.147, 0.214] (89/500) | 0.178 [0.147, 0.214] (89/500) | 2.66 |
| old | guess | 10 | 0.170 [0.140, 0.205] (85/500) | 0.490 [0.446, 0.534] (245/500) | 0.722 [0.681, 0.759] (361/500) | 0.946 [0.923, 0.963] (473/500) | 0.988 [0.974, 0.994] (494/500) | 1.000 [0.992, 1.000] (500/500) | 0.00 |
| present | guess | 10 | 0.170 [0.140, 0.205] (85/500) | 0.170 [0.140, 0.205] (85/500) | 0.170 [0.140, 0.205] (85/500) | 0.170 [0.140, 0.205] (85/500) | 0.170 [0.140, 0.205] (85/500) | 0.170 [0.140, 0.205] (85/500) | 2.66 |
| old | guess, then use the source lines shown | 10 | 0.174 [0.143, 0.210] (87/500) | 0.490 [0.446, 0.534] (245/500) | 1.000 [0.992, 1.000] (500/500) | 1.000 [0.992, 1.000] (500/500) | 1.000 [0.992, 1.000] (500/500) | 1.000 [0.992, 1.000] (500/500) | 0.00 |
| present | guess, then use the source lines shown | 10 | 0.174 [0.143, 0.210] (87/500) | 0.174 [0.143, 0.210] (87/500) | 0.174 [0.143, 0.210] (87/500) | 0.174 [0.143, 0.210] (87/500) | 0.174 [0.143, 0.210] (87/500) | 0.174 [0.143, 0.210] (87/500) | 2.66 |

docs/DECISIONS.md quotes 97.6% for the old rules. How many checks that simulation allowed, and what it remembered, was not recorded, and under the old rules the share tends to 1 as more checks are allowed. The nearest cell here is 98.2% (guess, n = 6, within 60 checks). This is not a reproduction of the quoted figure.


## Exploratory: passing without opening the handoff

Commit 69b871e12e3ea55af6a27b16427d324f71127bdf, seed 20261224, 2026-12-24 11:07:42 UTC, Python 3.11.14.

Simulated, not a finding about people. The attacker plays the app's own check service until it passes or no attempt is left (3 failed checks). 200 synthetic handoffs per cell; share that passed, with its 95% Wilson interval.

**These are the attacks we know, not an upper bound. A passed check does not prove that the handoff was read.**

- *guess*: guess every time
- *copy*: guess, then use the source lines shown
- *remember*: also use prompts, options, confirmed answers, likely defaults, the option lists of the source code, and "not sure" once a check is lost
- *remember_restart*: the same, with the 2 free restarts

Handoffs: realistic (as the benchmark's clean handoffs).

| patient | pass rule | guess | copy | remember | remember_restart |
|---|---|---|---|---|---|
| STABLE | none wrong | 0.165 [0.120, 0.223] (33/200) | 0.165 [0.120, 0.223] (33/200) | 0.355 [0.292, 0.423] (71/200) | 0.310 [0.250, 0.377] (62/200) |
| WATCHER | none wrong | 0.060 [0.035, 0.102] (12/200) | 0.115 [0.078, 0.167] (23/200) | 0.270 [0.213, 0.335] (54/200) | 0.225 [0.173, 0.288] (45/200) |
| UNSTABLE | one of four may be wrong | 0.155 [0.111, 0.212] (31/200) | 0.395 [0.330, 0.464] (79/200) | 0.730 [0.665, 0.787] (146/200) | 0.755 [0.691, 0.809] (151/200) |
| UNSTABLE | none wrong | 0.020 [0.008, 0.050] (4/200) | 0.145 [0.103, 0.200] (29/200) | 0.425 [0.359, 0.494] (85/200) | 0.450 [0.383, 0.519] (90/200) |

Handoffs: one fact (one medication and nothing else).

| patient | pass rule | guess | copy | remember | remember_restart |
|---|---|---|---|---|---|
| STABLE | none wrong | 0.175 [0.129, 0.234] (35/200) | 0.480 [0.412, 0.549] (96/200) | 0.925 [0.880, 0.954] (185/200) | 0.955 [0.917, 0.976] (191/200) |
| WATCHER | none wrong | 0.055 [0.031, 0.096] (11/200) | 0.700 [0.633, 0.759] (140/200) | 1.000 [0.981, 1.000] (200/200) | 1.000 [0.981, 1.000] (200/200) |
| UNSTABLE | one of four may be wrong | 0.120 [0.082, 0.172] (24/200) | 1.000 [0.981, 1.000] (200/200) | 1.000 [0.981, 1.000] (200/200) | 1.000 [0.981, 1.000] (200/200) |
| UNSTABLE | none wrong | 0.010 [0.003, 0.036] (2/200) | 0.825 [0.766, 0.871] (165/200) | 0.980 [0.950, 0.992] (196/200) | 0.985 [0.957, 0.995] (197/200) |

The app uses "none wrong". Until 24 December 2026 it used "one of four may be wrong", which differs only when 4 questions are asked.

The price for an honest receiver who read the handoff and misses each of 4 facts independently (computed, not simulated; "within 3" assumes that nothing is learned between checks):

| chance of missing a fact | rule | passes one check | passes within 3 |
|---|---|---|---|
| 2% | one of four may be wrong | 0.998 | 1.000 |
| 2% | none wrong | 0.922 | 1.000 |
| 5% | one of four may be wrong | 0.986 | 1.000 |
| 5% | none wrong | 0.815 | 0.994 |
| 10% | one of four may be wrong | 0.948 | 1.000 |
| 10% | none wrong | 0.656 | 0.959 |
| 20% | one of four may be wrong | 0.819 | 0.994 |
| 20% | none wrong | 0.410 | 0.794 |


## E2. Model exploration of app/domain/custody.py

Commit 89e0401dabb587c6a7a82b2a8c8499eccd5d409b, seed 20261224, 2026-12-24 08:04:03 UTC, Python 3.11.14.

| tasks at most | complete | states | transitions tried | accepted | violations of I1 to I7 | seconds |
|---|---|---|---|---|---|---|
| 2 | yes | 986880 | 254010624 | 14733039 | none found | 749.7 |
| 3 | NO, time limit | 285537 | 81859629 | 6953264 | none found | 300.0 |


## E2. The same harness on three builds

Commit 89e0401dabb587c6a7a82b2a8c8499eccd5d409b, seed 20261224, 2026-12-24 08:12:30 UTC, Python 3.11.14.

**Measured at commit 89e0401, before later changes to app/domain/gate.py, app/domain/receiver_check.py.**

### Search of each build through its HTTP routes

| build | commit | tasks at most | states | not expanded | complete | transitions | 5xx |
|---|---|---|---|---|---|---|---|
| original | d631086 | 1 | 54 | 0 | yes | 918 | 0 |
| original | d631086 | 2 | 270 | 0 | yes | 6174 | 0 |
| stabilised | cefacd9 | 1 | 424 | 0 | yes | 11872 | 0 |
| stabilised | cefacd9 | 2 | 1648 | 0 | yes | 55648 | 0 |
| final | 89e0401 | 1 | 6147 | 3232 | NO, time limit; all below depth 6 | 138375 | 0 |
| final | 89e0401 | 2 | 3868 | 2553 | NO, time limit; all below depth 5 | 69468 | 0 |

A search that was cut at a limit shows only that nothing was found as far as it went. "absent" means the build has no such idea, which is not a pass. The number after VIOLATED counts violating transitions.

| build | tasks at most | I1 | I2 | I3 | I4 | I5 | I6 | I7 |
|---|---|---|---|---|---|---|---|---|
| original | 1 | not exercised: no route deactivates a user | absent | VIOLATED (62) | absent | absent | absent | absent |
| original | 2 | not exercised: no route deactivates a user | absent | VIOLATED (348) | absent | absent | absent | absent |
| stabilised | 1 | VIOLATED (84) | absent | none found | absent | absent | absent | VIOLATED (224) |
| stabilised | 2 | VIOLATED (616) | absent | none found | absent | absent | absent | VIOLATED (896) |
| final | 1 | none found (cut) | none found (cut) | none found (cut) | none found (cut) | none found (cut) | none found (cut) | none found (cut) |
| final | 2 | none found (cut) | none found (cut) | none found (cut) | none found (cut) | none found (cut) | none found (cut) | none found (cut) |

- original, I3, left COMPLETED for ESCALATED: `R:accept -> S:complete -> S:escalate`
- original, I3, completed with an open task: `R:accept -> S:complete -> S:add_task_self`
- stabilised, I1, an open task's owner is inactive: `S:add_task_self -> A:deactivate[S]`
- stabilised, I7, left DRAFT for ESCALATED by escalate: `S:escalate`

## E2. Simultaneous requests and crashes

Commit 89e0401dabb587c6a7a82b2a8c8499eccd5d409b, seed 20261224, 2026-12-24 08:26:33 UTC, Python 3.11.14.

**Measured at commit 89e0401, before later changes to app/domain/gate.py, app/domain/receiver_check.py.**

### Two simultaneous requests

"not allowed" counts trials whose responses and stored state are not in the table fixed before the first run (`experiments/custody/race_worker.py`).

| build | commit | pair | trials | not allowed | 503 | other 5xx | outcomes |
|---|---|---|---|---|---|---|---|
| original | d631086 | accept/accept | 200 | 175 | 0 | 0 | 4 x 409, ok -> ACCEPTED, accept records 1; 21 x ok, 409 -> ACCEPTED, accept records 1; 175 x ok, ok -> ACCEPTED, accept records 2  NOT ALLOWED |
| original | d631086 | accept/escalate | 200 | 186 | 0 | 0 | 186 x ok, ok -> ACCEPTED  NOT ALLOWED; 14 x ok, ok -> ESCALATED |
| original | d631086 | complete/add task | 200 | 200 | 0 | 0 | 200 x ok, ok -> COMPLETED, open tasks 1  NOT ALLOWED |
| original | d631086 | two decisions on one task | not available: this build has no decision on a task | - | - | - | - |
| stabilised | cefacd9 | accept/accept | 200 | 0 | 0 | 0 | 130 x 409, ok -> ACCEPTED, accept records 1; 70 x ok, 409 -> ACCEPTED, accept records 1 |
| stabilised | cefacd9 | accept/escalate | 200 | 0 | 0 | 0 | 199 x 409, ok -> ESCALATED; 1 x ok, ok -> ESCALATED |
| stabilised | cefacd9 | complete/add task | 200 | 0 | 0 | 0 | 64 x 409, ok -> ACCEPTED, open tasks 1; 136 x ok, 409 -> COMPLETED, open tasks 0 |
| stabilised | cefacd9 | two decisions on one task | not available: this build has no decision on a task | - | - | - | - |
| final | 89e0401 | accept/accept | 200 | 0 | 0 | 0 | 103 x 409, ok -> ACCEPTED, accept records 1; 97 x ok, 409 -> ACCEPTED, accept records 1 |
| final | 89e0401 | accept/escalate | 200 | 0 | 0 | 0 | 199 x 409, ok -> ESCALATED; 1 x ok, ok -> ESCALATED |
| final | 89e0401 | complete/add task | 200 | 0 | 0 | 0 | 60 x 409, ok -> ACCEPTED, open tasks 1; 140 x ok, 409 -> COMPLETED, open tasks 0 |
| final | 89e0401 | two decisions on one task | 200 | 0 | 0 | 0 | 95 x 409, ok -> ACCEPTED, task DECLINED; 105 x ok, 409 -> ACCEPTED, task ACCEPTED |

### Exit at each point between writes during accept

| build | commit | points | old state | new state | mixed | did not exit as planned |
|---|---|---|---|---|---|---|
| original | d631086 | 12 | 2 | 1 | 9 | 0 |
| stabilised | cefacd9 | 4 | 3 | 1 | 0 | 0 |
| final | 89e0401 | 8 | 7 | 1 | 0 | 0 |

