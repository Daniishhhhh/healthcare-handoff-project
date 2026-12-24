## E1, exploratory: what each rule contributes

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
