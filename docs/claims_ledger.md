# Claims Ledger

All quantitative and qualitative scientific claims made regarding dataset properties, model performance, and energy savings must be tracked here with their verification status and supporting artifacts.

Status taxonomy:
- `VERIFIED`: Backed by a verified result file from a logged pipeline run.
- `PENDING`: Awaiting experimental execution or verification.
- `ASSUMPTION`: Unverified premise, placeholder parameter, or heuristic.
- `POST-HOC`: Hypothesis or analysis formulated after inspecting results.

| ID | Claim Description | Supporting File | Run ID / Hash | Status | Date Recorded |
|---|---|---|---|---|---|
| CLM-001 | Relative energy weights represent sensor & processing power ratios | `configs/energy/relative_units.yaml` | N/A | ASSUMPTION | 2026-10-08 |
| CLM-002 | Overnight sleep duration is 8 hours for energy modeling | `configs/experiment/feasibility.yaml` | N/A | ASSUMPTION | 2026-10-08 |
| CLM-003 | DREAMT data contains 100 subjects in data_64Hz (13.8 GB) and data_100Hz (102 GB) | `docs/dataset_status.md` | `inspection_s1` | VERIFIED | 2026-10-08 |
| CLM-004 | Multi-objective NSGA-II Pareto front identifies energy-accurate trade-offs | PENDING | PENDING | PENDING | 2026-10-08 |
| CLM-005 | Matched-energy subsets achieve competitive kappa against full set | PENDING | PENDING | PENDING | 2026-10-08 |
