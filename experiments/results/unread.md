## Passing without opening the handoff (exploratory)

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
