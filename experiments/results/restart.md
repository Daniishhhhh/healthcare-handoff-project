## Guess and restart at every miss (exploratory)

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
