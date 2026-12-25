# Energy Cost Model Audit & Verification Report

**Stamp:** `RELATIVE UNITS, NOT mJ` (ANALYTICAL_ESTIMATE)
**Night Duration:** 8.0 hours (960 30-second epochs)

---

## 1. Reference Subset Energy Consumption

| Subset | Active Features | Active Sensors | Sensing Energy | Preprocessing | Compute | Total Energy | % of Full |
|---|---|---|---|---|---|---|---|
| **Full Feature Set** | 40 | ACC, EDA, PPG, TEMP | 12.00 | 105.60 | 163.20 | **281.76** | 100.0% |
| **PPG-Only** | 20 | PPG | 8.00 | 57.60 | 126.72 | **193.28** | 68.6% |
| **ACC-Only** | 12 | ACC | 1.20 | 28.80 | 28.80 | **59.76** | 21.2% |
| **EDA-Only** | 4 | EDA | 2.40 | 14.40 | 3.84 | **21.60** | 7.7% |
| **TEMP-Only** | 3 | TEMP | 0.40 | 4.80 | 2.88 | **9.04** | 3.2% |

---

## 2. Matched-Energy Comparison Tiers

These fixed pre-set budgets are established for baseline comparisons and search front evaluation:

| Budget Tier | Fraction of Full | Budget Threshold (Relative Units) | Target Sensing Equivalence |
|---|---|---|---|
| **10% Budget** | 0.10 | 28.176 | Ultra-low power (ACC-only subset) |
| **25% Budget** | 0.25 | 70.440 | Low-power multimodal (ACC + selective TEMP) |
| **50% Budget** | 0.50 | 140.880 | Medium-power (ACC + intermittent/selective PPG) |
| **75% Budget** | 0.75 | 211.320 | High-power (ACC + full PPG without high-cost preproc) |

---

## 3. Sub-Additivity & Shared-Node Savings Verification

- **Full Set Structured Energy:** 281.76
- **Full Set Naive Additive Sum:** 1600.80
- **Shared-Node & Multi-Sensor Savings:** 82.4% reduction compared to independent feature evaluation.

### Exact Accounting: Sensor-Only Sum (283.68) vs. Full Set (281.76):
- The sum of individual sensor-only subsets ($193.28 + 59.76 + 21.60 + 9.04 = 283.68$) exceeds the full set ($281.76$) by exactly $1.92$ relative units.
- **Inference Deduplication (-2.88):** Each isolated sensor-only evaluation pays the baseline inference cost ($0.96$ per night; $4 \times 0.96 = 3.84$). In the consolidated full set, inference is charged only once ($0.96$), saving $2.88$.
- **Cross-Sensor Feature (+0.96):** The full set includes the 40th feature (`cross_acc_bvp_corr`, $+0.96$ compute cost), which belongs to no single sensor alone.
- **Net Balance:** $283.68 - 2.88 + 0.96 = 281.76$.

---

## 4. Monte Carlo Parameter Sensitivity Analysis

- **Perturbation Range:** ±35% log-uniform parameter variation.
- **Monte Carlo Realizations:** 200 draws.
- **Mean Spearman Rank Correlation ($\rho$):** **0.9822** (SD = 0.0093)
- **Minimum Spearman Rank Correlation:** **0.9543**
- **95th Percentile Spearman Correlation:** **0.9963**
- **Conclusion:** Under the assumed ±35% parameter range, rankings are stable (mean $\rho > 0.95$). However, PPG dominates total system energy (68.6%), and all quantitative conclusions depend heavily on the assumed relative sensor and compute weights.
- **Sensitivity Figure Saved:** `docs/figures/fig5_sensitivity.png`

