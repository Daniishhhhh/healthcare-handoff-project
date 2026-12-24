## E1 again: the changed gate on new cases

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
