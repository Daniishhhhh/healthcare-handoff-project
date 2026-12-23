# Frozen baseline

`original_readiness_service.py.txt` is a byte-for-byte copy of
`healthcare-handoff-backend/app/services/readiness_service.py` at commit `d631086`,
the last commit before the `receiver-verified` branch. It is the "original 7 rules" baseline.
Do not edit it. Check it with:

    git show d631086:healthcare-handoff-backend/app/services/readiness_service.py | diff - experiments/baseline/original_readiness_service.py.txt

The original code as a whole, used for the custody comparison, is commit `d631086`.
