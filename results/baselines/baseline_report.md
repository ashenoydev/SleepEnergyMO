# Baseline Performance Evaluation Report

**Primary Task:** 3class (0=Wake, 1=NREM [N1+N2+N3], 2=REM)
**Outer Folds Evaluated:** 1 (Subject-Grouped Stratified CV, zero leakage)
**Energy Stamp:** `RELATIVE UNITS, NOT mJ`

---

## 1. Summary Performance Across Methods

| Method / Budget Tier | Mean Energy | Active Feats | Cohen's Kappa (Mean ± SD) | Macro-F1 (Mean ± SD) | TST MAE (min ± SD) | SE MAE (% ± SD) | WASO MAE (min ± SD) |
|---|---|---|---|---|---|---|---|
| `majority_class` | 0.00 | 0.0 | **0.0000** ± 0.0000 | 0.2564 ± 0.0000 | 128.0 ± 0.0 | 32.62% ± 0.00% | 97.2 ± 0.0 |
| `full_set` | 281.76 | 40.0 | **-0.0117** ± 0.0000 | 0.3133 ± 0.0000 | 97.8 ± 0.0 | 23.85% ± 0.00% | 126.8 ± 0.0 |
| `acc_only` | 59.76 | 12.0 | **-0.0106** ± 0.0000 | 0.2577 ± 0.0000 | 110.8 ± 0.0 | 28.97% ± 0.00% | 133.5 ± 0.0 |
| `ppg_only` | 193.28 | 20.0 | **0.0739** ± 0.0000 | 0.2600 ± 0.0000 | 138.2 ± 0.0 | 33.85% ± 0.00% | 127.8 ± 0.0 |
| `random_10%` | 25.68 | 2.0 | **0.0542** ± 0.0000 | 0.2721 ± 0.0000 | 101.2 ± 0.0 | 26.23% ± 0.00% | 127.0 ± 0.0 |
| `mrmr_10%` | 28.00 | 4.0 | **0.0917** ± 0.0000 | 0.3559 ± 0.0000 | 31.5 ± 0.0 | 7.94% ± 0.00% | 61.5 ± 0.0 |
| `greedy_10%` | 21.44 | 3.0 | **0.0685** ± 0.0000 | 0.2352 ± 0.0000 | 51.0 ± 0.0 | 13.53% ± 0.00% | 76.8 ± 0.0 |
| `random_25%` | 68.48 | 2.0 | **0.1631** ± 0.0000 | 0.3656 ± 0.0000 | 60.2 ± 0.0 | 15.75% ± 0.00% | 68.5 ± 0.0 |
| `mrmr_25%` | 70.40 | 4.0 | **0.1163** ± 0.0000 | 0.3236 ± 0.0000 | 110.8 ± 0.0 | 27.01% ± 0.00% | 133.8 ± 0.0 |
| `greedy_25%` | 70.40 | 4.0 | **0.0979** ± 0.0000 | 0.2796 ± 0.0000 | 44.8 ± 0.0 | 11.70% ± 0.00% | 70.8 ± 0.0 |
| `random_50%` | 148.40 | 8.0 | **0.1053** ± 0.0000 | 0.3301 ± 0.0000 | 144.0 ± 0.0 | 35.77% ± 0.00% | 165.5 ± 0.0 |
| `mrmr_50%` | 140.16 | 23.0 | **0.1445** ± 0.0000 | 0.4028 ± 0.0000 | 80.0 ± 0.0 | 20.01% ± 0.00% | 103.0 ± 0.0 |
| `greedy_50%` | 134.88 | 29.0 | **-0.0051** ± 0.0000 | 0.2845 ± 0.0000 | 144.0 ± 0.0 | 35.96% ± 0.00% | 171.2 ± 0.0 |
| `random_75%` | 190.56 | 20.0 | **0.0063** ± 0.0000 | 0.2672 ± 0.0000 | 205.2 ± 0.0 | 51.50% ± 0.00% | 191.2 ± 0.0 |
| `mrmr_75%` | 196.80 | 25.0 | **0.0889** ± 0.0000 | 0.3711 ± 0.0000 | 103.8 ± 0.0 | 25.74% ± 0.00% | 131.0 ± 0.0 |
| `greedy_75%` | 204.00 | 34.0 | **0.0031** ± 0.0000 | 0.2959 ± 0.0000 | 130.8 ± 0.0 | 32.58% ± 0.00% | 157.8 ± 0.0 |

---

## 2. Key Findings & Sanity Checks

- **Majority Class Kappa:** 0.0000 (verifies zero chance agreement baseline).
- **Full Feature Set Kappa:** -0.0117 ± 0.0000 at 281.8 energy.
- **ACC-Only Kappa:** -0.0106 at 59.8 energy.
- **PPG-Only Kappa:** 0.0739 at 193.3 energy.
- **Data Leakage & Input Verification:** Zero subject overlap strictly verified across all outer folds. Automated column checks confirmed input features match the registry's 40 features with zero metadata/label contamination.

