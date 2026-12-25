/**
 * SleepEnergyMO Application Logic
 * Academic Minimalist Dashboard & Presentation Deck
 * VJTI Mumbai - M.Tech Stage-1 Dissertation
 */

document.addEventListener("DOMContentLoaded", () => {
  initLucideIcons();
  initClassDistributionChart();
  initResultsCharts();
  renderFeatureRegistry("all");
  renderBenchmarkTable("all", "energy", "asc");
  initEnergyCalculator();
  initPresentationDeck();
  initNavigationScrollSpy();
});

function initLucideIcons() {
  if (typeof lucide !== "undefined") {
    lucide.createIcons();
  }
}

/* ==========================================================================
   1. Clean Academic Charts (Chart.js)
   ========================================================================== */

let classChart = null;
let paretoChart = null;
let tstBarChart = null;
let radarChart = null;

function initClassDistributionChart() {
  const ctx = document.getElementById("classDistributionCanvas");
  if (!ctx) return;

  const labels = DATASET_DISTRIBUTION.map(d => `${d.stage} (${d.percent}%)`);
  const data = DATASET_DISTRIBUTION.map(d => d.epochs);
  const colors = [
    "#475569", // Wake (Slate)
    "#64748b", // N1 (Muted Slate)
    "#0f172a", // N2 (Dark Slate - Dominant)
    "#94a3b8", // N3 (Light Slate - Minority)
    "#334155"  // REM (Charcoal)
  ];

  classChart = new Chart(ctx, {
    type: "doughnut",
    data: {
      labels: labels,
      datasets: [{
        data: data,
        backgroundColor: colors,
        borderColor: "#ffffff",
        borderWidth: 2,
        hoverOffset: 4
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          position: "bottom",
          labels: {
            color: "#334155",
            font: { family: "Inter", size: 11 },
            padding: 12,
            usePointStyle: true,
            boxWidth: 8
          }
        },
        tooltip: {
          backgroundColor: "#0f172a",
          titleFont: { family: "Inter", size: 11 },
          bodyFont: { family: "Inter", size: 11 },
          callbacks: {
            label: function(context) {
              const item = DATASET_DISTRIBUTION[context.dataIndex];
              return ` ${item.stage}: ${item.epochs.toLocaleString()} epochs (${item.percent}%)`;
            }
          }
        }
      },
      cutout: "68%"
    }
  });
}

function initResultsCharts() {
  // Chart 5: Energy vs Cohen's Kappa Scatter Plot
  const paretoCtx = document.getElementById("paretoCanvas");
  if (paretoCtx) {
    const sortedData = [...BENCHMARK_RESULTS].sort((a, b) => a.energy - b.energy);

    const scatterPoints = sortedData.map(d => ({
      x: d.energy,
      y: d.kappa,
      label: d.name,
      method: d.method,
      tstMae: d.tstMae,
      features: d.features
    }));

    paretoChart = new Chart(paretoCtx, {
      type: "scatter",
      data: {
        datasets: [{
          label: "Evaluated Configurations",
          data: scatterPoints,
          backgroundColor: function(context) {
            const raw = context.raw;
            if (!raw) return "#0f172a";
            if (raw.method === "mrmr_10%") return "#0f766e"; // Muted Teal (Best Clinical)
            if (raw.method === "random_25%") return "#1e3a8a"; // Navy (Highest Kappa)
            if (raw.method === "mrmr_50%") return "#334155"; // Dark Slate
            if (raw.method === "full_set") return "#b91c1c"; // Crimson (Full Fail)
            return "#94a3b8"; // Muted Gray
          },
          borderColor: "#0f172a",
          borderWidth: 1,
          pointRadius: function(context) {
            const raw = context.raw;
            if (!raw) return 5;
            if (["mrmr_10%", "random_25%", "mrmr_50%", "full_set"].includes(raw.method)) return 7;
            return 5;
          },
          pointHoverRadius: 9
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        scales: {
          x: {
            title: {
              display: true,
              text: "Analytical Energy Cost (Relative Units)",
              color: "#475569",
              font: { family: "Inter", size: 11, weight: "500" }
            },
            grid: { color: "#f1f5f9" },
            ticks: { color: "#64748b", font: { family: "JetBrains Mono", size: 10 } }
          },
          y: {
            title: {
              display: true,
              text: "Cohen's Kappa (Chance-Corrected Agreement)",
              color: "#475569",
              font: { family: "Inter", size: 11, weight: "500" }
            },
            grid: { color: "#f1f5f9" },
            ticks: { color: "#64748b", font: { family: "JetBrains Mono", size: 10 } }
          }
        },
        plugins: {
          tooltip: {
            backgroundColor: "#0f172a",
            titleFont: { family: "Inter", size: 11 },
            bodyFont: { family: "Inter", size: 11 },
            callbacks: {
              label: function(context) {
                const pt = context.raw;
                return [
                  `${pt.label}`,
                  `Energy: ${pt.x.toFixed(1)} relative units`,
                  `Cohen's Kappa: ${pt.y.toFixed(4)}`,
                  `Features: ${pt.features}`,
                  `TST MAE: ${pt.tstMae.toFixed(1)} min`
                ];
              }
            }
          },
          legend: { display: false }
        }
      }
    });
  }

  // Chart 6: Clinical TST MAE Bar Chart
  const tstCtx = document.getElementById("tstBarCanvas");
  if (tstCtx) {
    const keyMethods = [
      "mrmr_10%", "greedy_25%", "greedy_10%", "random_25%",
      "mrmr_50%", "full_set", "acc_only", "majority_class", "ppg_only", "random_75%"
    ];
    const filtered = BENCHMARK_RESULTS
      .filter(d => keyMethods.includes(d.method))
      .sort((a, b) => a.tstMae - b.tstMae);

    tstBarChart = new Chart(tstCtx, {
      type: "bar",
      data: {
        labels: filtered.map(d => d.name.replace(" Selector", "").replace(" Baseline", "")),
        datasets: [{
          data: filtered.map(d => d.tstMae),
          backgroundColor: filtered.map(d => {
            if (d.method === "mrmr_10%") return "#0f766e"; // Muted Teal
            if (d.method === "full_set") return "#b91c1c"; // Muted Crimson
            return "#cbd5e1"; // Neutral Gray
          }),
          borderColor: "#94a3b8",
          borderWidth: 1,
          borderRadius: 2
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        indexAxis: "y",
        scales: {
          x: {
            title: {
              display: true,
              text: "Total Sleep Time MAE (Minutes)",
              color: "#475569",
              font: { family: "Inter", size: 11 }
            },
            grid: { color: "#f1f5f9" },
            ticks: { color: "#64748b", font: { family: "JetBrains Mono", size: 10 } }
          },
          y: {
            grid: { display: false },
            ticks: { color: "#0f172a", font: { family: "Inter", size: 11 } }
          }
        },
        plugins: {
          legend: { display: false },
          tooltip: {
            backgroundColor: "#0f172a",
            titleFont: { family: "Inter", size: 11 },
            bodyFont: { family: "Inter", size: 11 },
            callbacks: {
              afterLabel: function(context) {
                const item = filtered[context.dataIndex];
                return `Energy: ${item.energy} | Feats: ${item.features} | Kappa: ${item.kappa}`;
              }
            }
          }
        }
      }
    });
  }

  // Chart 7: Multi-Objective Trade-Off Radar Plot
  const radarCtx = document.getElementById("radarCanvas");
  if (radarCtx) {
    const computeScores = (item) => [
      Math.max(0, 100 - (item.energy / 281.76) * 100), // Energy Efficiency
      Math.max(0, ((item.kappa + 0.02) / 0.20) * 100), // Kappa Score
      Math.max(0, 100 - (item.tstMae / 205.2) * 100),   // TST Accuracy
      Math.min(100, (item.macroF1 / 0.45) * 100),       // Macro F1
      Math.max(0, 100 - (item.seMae / 51.5) * 100)       // SE Accuracy
    ];

    const mrmr10 = BENCHMARK_RESULTS.find(d => d.method === "mrmr_10%");
    const fullSet = BENCHMARK_RESULTS.find(d => d.method === "full_set");
    const accOnly = BENCHMARK_RESULTS.find(d => d.method === "acc_only");
    const ppgOnly = BENCHMARK_RESULTS.find(d => d.method === "ppg_only");

    radarChart = new Chart(radarCtx, {
      type: "radar",
      data: {
        labels: ["Energy Economy", "Staging Kappa", "TST Precision", "Macro-F1", "SE Precision"],
        datasets: [
          {
            label: "mRMR 10% (4 Feats)",
            data: computeScores(mrmr10),
            backgroundColor: "rgba(15, 118, 110, 0.15)",
            borderColor: "#0f766e",
            borderWidth: 1.5,
            pointRadius: 3
          },
          {
            label: "Full 40-Feature Set",
            data: computeScores(fullSet),
            backgroundColor: "rgba(185, 28, 28, 0.08)",
            borderColor: "#b91c1c",
            borderWidth: 1.5,
            pointRadius: 3
          },
          {
            label: "ACC-Only Baseline",
            data: computeScores(accOnly),
            backgroundColor: "rgba(71, 85, 105, 0.08)",
            borderColor: "#475569",
            borderWidth: 1.5,
            pointRadius: 3
          },
          {
            label: "PPG-Only Baseline",
            data: computeScores(ppgOnly),
            backgroundColor: "rgba(30, 58, 138, 0.08)",
            borderColor: "#1e3a8a",
            borderWidth: 1.5,
            pointRadius: 3
          }
        ]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        scales: {
          r: {
            angleLines: { color: "#e2e8f0" },
            grid: { color: "#e2e8f0" },
            pointLabels: {
              color: "#334155",
              font: { family: "Inter", size: 10, weight: "500" }
            },
            ticks: { display: false, max: 100, min: 0 }
          }
        },
        plugins: {
          legend: {
            position: "bottom",
            labels: {
              color: "#334155",
              font: { family: "Inter", size: 11 },
              usePointStyle: true,
              boxWidth: 8
            }
          }
        }
      }
    });
  }
}

/* ==========================================================================
   2. Feature Registry Minimalist Rendering
   ========================================================================== */

function renderFeatureRegistry(activeCategory = "all", searchQuery = "") {
  const container = document.getElementById("featureGridContainer");
  if (!container) return;

  let filtered = FEATURE_REGISTRY;
  if (activeCategory !== "all") {
    filtered = filtered.filter(f => f.sensor.toLowerCase() === activeCategory.toLowerCase());
  }
  if (searchQuery.trim() !== "") {
    const q = searchQuery.toLowerCase();
    filtered = filtered.filter(f => 
      f.name.toLowerCase().includes(q) ||
      f.id.toLowerCase().includes(q) ||
      f.desc.toLowerCase().includes(q) ||
      f.group.toLowerCase().includes(q)
    );
  }

  if (filtered.length === 0) {
    container.innerHTML = `
      <div class="col-span-full text-center py-8 text-slate-400 text-xs">
        No registered features matched your filter.
      </div>
    `;
    return;
  }

  container.innerHTML = filtered.map(f => {
    let identityWarning = "";
    if (f.id === "ppg_rmssd" || f.id === "ppg_sd1") {
      identityWarning = `<div class="mt-2 text-[10px] text-amber-700 font-mono">
        Identity: |r| = 1.000 (RMSSD ↔ SD1)
      </div>`;
    } else if (f.id === "ppg_ibi_std" || f.id === "ppg_sd2") {
      identityWarning = `<div class="mt-2 text-[10px] text-amber-700 font-mono">
        Collinear: |r| = 0.9608 (IBI Std ↔ SD2)
      </div>`;
    }

    const nodeBadges = f.nodes.map(n => `<span class="text-[10px] text-slate-500 font-mono mr-1">${n}</span>`).join("·");

    return `
      <div class="paper-card p-3.5 text-xs">
        <div class="flex items-center justify-between mb-1.5">
          <code class="font-bold text-slate-900">${f.id}</code>
          <span class="academic-tag">${f.sensor}</span>
        </div>
        <p class="text-slate-600 text-[11px] leading-relaxed mb-2">${f.desc}</p>
        <div class="pt-2 border-t border-slate-100 flex items-center justify-between text-[10px] text-slate-400 font-mono">
          <span>Ops: ${f.ops.toLocaleString()}</span>
          <span>${nodeBadges}</span>
        </div>
        ${identityWarning}
      </div>
    `;
  }).join("");
}

// Category filter buttons
document.querySelectorAll(".feature-filter-btn").forEach(btn => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".feature-filter-btn").forEach(b => {
      b.classList.remove("academic-tag-accent");
    });
    btn.classList.add("academic-tag-accent");

    const category = btn.getAttribute("data-category");
    const searchVal = document.getElementById("featureSearchInput")?.value || "";
    renderFeatureRegistry(category, searchVal);
  });
});

const searchInput = document.getElementById("featureSearchInput");
if (searchInput) {
  searchInput.addEventListener("input", (e) => {
    const activeBtn = document.querySelector(".feature-filter-btn.academic-tag-accent");
    const category = activeBtn ? activeBtn.getAttribute("data-category") : "all";
    renderFeatureRegistry(category, e.target.value);
  });
}

/* ==========================================================================
   3. Group-Structured Energy Calculator
   ========================================================================== */

function initEnergyCalculator() {
  const ppgCheck = document.getElementById("calc_ppg");
  const accCheck = document.getElementById("calc_acc");
  const edaCheck = document.getElementById("calc_eda");
  const tempCheck = document.getElementById("calc_temp");
  const fftCheck = document.getElementById("calc_fft");
  const sampEnCheck = document.getElementById("calc_sampen");

  function recalculate() {
    let naiveCost = 0;
    let groupCost = 0;

    const isPpg = ppgCheck?.checked ?? true;
    const isAcc = accCheck?.checked ?? true;
    const isEda = edaCheck?.checked ?? false;
    const isTemp = tempCheck?.checked ?? false;
    const isFft = fftCheck?.checked ?? true;
    const isSampEn = sampEnCheck?.checked ?? false;

    const W_PPG_ACQ = 50.0;
    const W_ACC_ACQ = 10.0;
    const W_EDA_ACQ = 5.0;
    const W_TEMP_ACQ = 5.0;

    const W_FIR = 15.0;
    const W_PEAK = 20.0;
    const W_IBI = 10.0;
    const W_FFT = 15.0;
    const W_SAMPEN = 8.0;

    let ppgFeatCount = isPpg ? (isFft ? 10 : 6) : 0;
    let accFeatCount = isAcc ? (isFft ? 8 : 4) : 0;
    let edaFeatCount = isEda ? 3 : 0;
    let tempFeatCount = isTemp ? 2 : 0;

    naiveCost = (ppgFeatCount * (W_PPG_ACQ + W_FIR + W_PEAK)) +
                (accFeatCount * (W_ACC_ACQ + W_FIR)) +
                (edaFeatCount * W_EDA_ACQ) +
                (tempFeatCount * W_TEMP_ACQ);

    if (isPpg) groupCost += W_PPG_ACQ + W_FIR + W_PEAK + W_IBI;
    if (isAcc) groupCost += W_ACC_ACQ + W_FIR;
    if (isEda) groupCost += W_EDA_ACQ;
    if (isTemp) groupCost += W_TEMP_ACQ;
    if (isFft && (isPpg || isAcc)) groupCost += W_FFT;
    if (isSampEn && isPpg) groupCost += W_SAMPEN;

    const totalFeats = ppgFeatCount + accFeatCount + edaFeatCount + tempFeatCount;
    groupCost += totalFeats * 1.5;

    const naiveEl = document.getElementById("calcNaiveEnergy");
    const groupEl = document.getElementById("calcGroupEnergy");
    const savingsEl = document.getElementById("calcSavingsPercent");
    const activeFeatsEl = document.getElementById("calcActiveFeatures");

    if (naiveEl) naiveEl.textContent = naiveCost.toFixed(1);
    if (groupEl) groupEl.textContent = groupCost.toFixed(1);
    if (activeFeatsEl) activeFeatsEl.textContent = totalFeats;

    if (savingsEl) {
      if (naiveCost > 0) {
        const savings = Math.max(0, ((naiveCost - groupCost) / naiveCost) * 100);
        savingsEl.textContent = `${savings.toFixed(1)}% shared`;
      } else {
        savingsEl.textContent = "0% shared";
      }
    }
  }

  [ppgCheck, accCheck, edaCheck, tempCheck, fftCheck, sampEnCheck].forEach(chk => {
    if (chk) chk.addEventListener("change", recalculate);
  });

  recalculate();
}

/* ==========================================================================
   4. Benchmark Table 5.1 Sorting and Filtering
   ========================================================================== */

let currentSortColumn = "energy";
let currentSortDir = "asc";
let currentTierFilter = "all";

function renderBenchmarkTable(tier = "all", sortCol = "energy", sortDir = "asc") {
  const tbody = document.getElementById("benchmarkTableBody");
  if (!tbody) return;

  let filtered = [...BENCHMARK_RESULTS];
  if (tier !== "all") {
    filtered = filtered.filter(row => row.tier.includes(tier));
  }

  filtered.sort((a, b) => {
    let valA = a[sortCol];
    let valB = b[sortCol];
    if (typeof valA === "string") {
      return sortDir === "asc" ? valA.localeCompare(valB) : valB.localeCompare(valA);
    }
    return sortDir === "asc" ? valA - valB : valB - valA;
  });

  tbody.innerHTML = filtered.map(row => {
    const isMrmr10 = row.method === "mrmr_10%";
    const isFull = row.method === "full_set";

    let rowClass = "";
    if (isMrmr10) rowClass = "row-highlight";
    else if (isFull) rowClass = "bg-red-50/50";

    const kappaFormatted = row.kappa < 0 
      ? `<span class="text-red-700">${row.kappa.toFixed(4)}</span>`
      : `<span>${row.kappa.toFixed(4)}</span>`;

    return `
      <tr class="${rowClass}">
        <td>
          <span class="font-mono font-medium text-slate-900">${row.method}</span>
          <span class="text-[11px] text-slate-500 block">${row.note}</span>
        </td>
        <td class="num-col">${row.energy.toFixed(2)}</td>
        <td class="num-col">${row.features}</td>
        <td class="num-col">${kappaFormatted}</td>
        <td class="num-col">${row.macroF1.toFixed(4)}</td>
        <td class="num-col font-medium ${isMrmr10 ? 'text-teal-800' : ''}">${row.tstMae.toFixed(1)}</td>
        <td class="num-col">${row.seMae.toFixed(2)}%</td>
        <td class="num-col">${row.wasoMae.toFixed(1)}</td>
      </tr>
    `;
  }).join("");
}

document.querySelectorAll(".sortable-th").forEach(th => {
  th.addEventListener("click", () => {
    const col = th.getAttribute("data-col");
    if (currentSortColumn === col) {
      currentSortDir = currentSortDir === "asc" ? "desc" : "asc";
    } else {
      currentSortColumn = col;
      currentSortDir = "asc";
    }
    renderBenchmarkTable(currentTierFilter, currentSortColumn, currentSortDir);
  });
});

document.querySelectorAll(".table-filter-btn").forEach(btn => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".table-filter-btn").forEach(b => {
      b.classList.remove("academic-tag-accent");
    });
    btn.classList.add("academic-tag-accent");

    currentTierFilter = btn.getAttribute("data-tier");
    renderBenchmarkTable(currentTierFilter, currentSortColumn, currentSortDir);
  });
});

/* ==========================================================================
   5. Academic Slide Presentation Modal (12 Slides)
   ========================================================================== */

const SLIDES_CONTENT = [
  {
    slideNum: 1,
    title: "Energy-Aware Multi-Objective Feature Selection for Wearable Sleep Staging",
    subtitle: "M.Tech Project Stage-1 Defense | Veermata Jijabai Technological Institute (VJTI), Mumbai",
    html: `
      <div class="space-y-4 text-xs text-slate-700">
        <div class="p-4 bg-slate-50 rounded border border-slate-200">
          <div class="text-[10px] font-mono uppercase text-slate-500 mb-1">Dissertation Metadata</div>
          <p class="font-serif text-lg font-semibold text-slate-900 mb-1">
            Energy-Aware Multi-Objective Feature Selection for Wearable-Based Sleep Architecture and Quality Prediction
          </p>
          <span class="text-slate-600">Framework: <strong class="text-slate-900">SleepEnergyMO</strong></span>
        </div>

        <div class="grid grid-cols-2 gap-4">
          <div class="p-3 border border-slate-200 rounded">
            <span class="text-[10px] font-mono text-slate-400 uppercase">Candidate</span>
            <div class="font-semibold text-slate-900 text-sm">Adithya Shenoy</div>
            <span class="text-slate-500">M.Tech Computer Engineering</span>
          </div>
          <div class="p-3 border border-slate-200 rounded">
            <span class="text-[10px] font-mono text-slate-400 uppercase">Project Guide</span>
            <div class="font-semibold text-slate-900 text-sm">Dr. Sandip T. Shingade</div>
            <span class="text-slate-500">Associate Professor, VJTI Mumbai</span>
          </div>
        </div>

        <div class="p-3 bg-amber-50 rounded border border-amber-200 text-amber-900">
          <strong>Defensive Scope Boundary:</strong> Stage 1 establishes dataset ingestion, quality control audit (80,147 valid epochs), 40-feature registry, group-structured analytical energy model, and single outer fold baseline benchmarks. Full nested 5-fold CV, NSGA-II search, dynamic cascade, and physical ARM Cortex-M calibration are planned for <strong>Stage 2</strong>.
        </div>
      </div>
    `,
    speakerNotes: "Welcome the panel. Emphasize the clear boundary: Stage 1 delivers the data audit, energy graph, and baseline proof-of-concept."
  },
  {
    slideNum: 2,
    title: "Research Motivation & The Wearable Trilemma",
    subtitle: "The tension between staging quality, clinical utility, and battery consumption",
    html: `
      <div class="grid grid-cols-3 gap-3 text-xs mb-4">
        <div class="p-3 border border-slate-200 rounded">
          <span class="font-mono text-slate-400 block text-[10px]">Objective 1</span>
          <strong class="font-serif text-slate-900 text-sm block mb-1">Prediction Quality</strong>
          <p class="text-slate-600">Epoch-level staging agreement (Cohen's kappa) across Wake, NREM, and REM.</p>
        </div>
        <div class="p-3 border border-slate-200 rounded">
          <span class="font-mono text-slate-400 block text-[10px]">Objective 2</span>
          <strong class="font-serif text-slate-900 text-sm block mb-1">Clinical Utility</strong>
          <p class="text-slate-600">Whole-night sleep metrics: Total Sleep Time (TST), Sleep Efficiency (SE), WASO.</p>
        </div>
        <div class="p-3 border border-slate-200 rounded">
          <span class="font-mono text-slate-400 block text-[10px]">Objective 3</span>
          <strong class="font-serif text-slate-900 text-sm block mb-1">Energy Efficiency</strong>
          <p class="text-slate-600">Group-structured acquisition and signal processing cost on resource-limited hardware.</p>
        </div>
      </div>
      <div class="p-3 bg-slate-50 border border-slate-200 rounded text-xs text-slate-700 space-y-1">
        <p>• <strong>The Disconnect:</strong> Epoch-level agreement does not automatically translate into accurate whole-night total sleep time. A model can miss epochs while preserving duration, or achieve higher kappa while misestimating sleep efficiency.</p>
        <p>• <strong>The Hardware Reality:</strong> Sensors and digital filters share operational hardware. An additive independent cost model distorts wearable energy evaluation.</p>
      </div>
    `,
    speakerNotes: "Explain the Wearable Trilemma. Emphasize why single-objective accuracy optimization fails clinical sleep architecture."
  },
  {
    slideNum: 3,
    title: "Adaptive Multi-Modal Sleep Monitoring Pipeline",
    subtitle: "Complete 9-step end-to-end framework linking wearable acquisition to Pareto optimization",
    html: `
      <div class="space-y-3">
        <div class="border border-slate-200 rounded overflow-hidden bg-white max-h-[380px] flex items-center justify-center">
          <img src="assets/adaptive_pipeline.jpg" alt="Adaptive Multi-Modal Sleep Monitoring Pipeline" class="max-h-[380px] w-auto object-contain">
        </div>
        <div class="p-2.5 bg-slate-50 border border-slate-200 rounded text-xs text-slate-700 leading-relaxed">
          <strong>Dissertation Demarcation:</strong> Steps 1–5 form the completed <strong>Stage-1 baseline foundation</strong> (multi-modal preprocessing, 40-feature registry, structured cost DAG, LightGBM classifiers). Steps 6–9 outline the planned <strong>Stage-2 dissertation contributions</strong> (NSGA-II evolutionary search, adaptive sensing cascade, external validation on MESA, and ARM Cortex-M current calibration).
        </div>
      </div>
    `,
    speakerNotes: "Walk through the 9 steps of your adaptive multi-modal pipeline. Emphasize the clear boundary: Steps 1–5 are completed in Stage 1, while Steps 6–9 represent Stage-2 optimization and hardware calibration."
  },
  {
    slideNum: 4,
    title: "Sensor Modalities & Hardware Constraints (Empatica E4)",
    subtitle: "Physics, sampling rates, and practical operational constraints",
    html: `
      <div class="overflow-x-auto mb-3 text-xs">
        <table class="academic-table">
          <thead>
            <tr>
              <th>Sensor</th>
              <th class="num-col">Rate</th>
              <th class="num-col">Relative Power</th>
              <th>Physiological Value & Constraint</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td class="font-semibold text-slate-900">PPG / BVP</td>
              <td class="num-col">64 Hz</td>
              <td class="num-col font-mono">50× (1.00 ref)</td>
              <td>Pulse rate & HRV; 10–15 s optical warm-up time; ~5 min minimum dwell time.</td>
            </tr>
            <tr>
              <td class="font-semibold text-slate-900">ACC</td>
              <td class="num-col">32 Hz</td>
              <td class="num-col font-mono">10× (0.15 ref)</td>
              <td>Gross movement & posture; &lt;10 ms wake-up; motion-blind to quiet wakefulness.</td>
            </tr>
            <tr>
              <td class="font-semibold text-slate-900">EDA</td>
              <td class="num-col">4 Hz</td>
              <td class="num-col font-mono">5× (0.30 ref)</td>
              <td>Sympathetic arousal & nocturnal micro-arousals via tonic/phasic conductance.</td>
            </tr>
            <tr>
              <td class="font-semibold text-slate-900">TEMP</td>
              <td class="num-col">4 Hz</td>
              <td class="num-col font-mono">5× (0.05 ref)</td>
              <td>Circadian distal vasodilation and overnight thermoregulatory cooling trends.</td>
            </tr>
          </tbody>
        </table>
      </div>
      <div class="p-2.5 bg-slate-50 rounded border border-slate-200 text-xs text-slate-600">
        <strong>Constraint:</strong> The system implements Signal Quality Index (SQI) fallback to accelerometry when optical pulse quality degrades below 0.0 dB SNR.
      </div>
    `,
    speakerNotes: "Highlight sensor trade-offs: PPG is physiologically specific but power-heavy; ACC is cheap but blind to motionless wakefulness."
  },
  {
    slideNum: 5,
    title: "DREAMT Dataset Ingestion & Quality Control Audit",
    subtitle: "Cohort verification, preparation period purge, and class imbalance",
    html: `
      <div class="grid grid-cols-4 gap-2 text-center text-xs font-mono mb-3">
        <div class="p-2 border border-slate-200 rounded">
          <span class="text-slate-400 block text-[10px]">Cohort</span>
          <span class="font-bold text-slate-900 text-sm">100 Subjects</span>
        </div>
        <div class="p-2 border border-slate-200 rounded">
          <span class="text-slate-400 block text-[10px]">Total Epochs</span>
          <span class="font-bold text-slate-900 text-sm">105,960</span>
        </div>
        <div class="p-2 border border-slate-200 rounded bg-slate-50">
          <span class="text-slate-500 block text-[10px]">Purged (P)</span>
          <span class="font-bold text-slate-700 text-sm">25,751 (24.3%)</span>
        </div>
        <div class="p-2 border border-slate-200 rounded bg-slate-50">
          <span class="text-slate-500 block text-[10px]">Valid Sleep</span>
          <span class="font-bold text-slate-900 text-sm">80,147</span>
        </div>
      </div>
      <div class="p-3 bg-slate-50 rounded border border-slate-200 text-xs text-slate-700 space-y-1.5">
        <p>• <strong>Strict NaN Retention:</strong> Undefined intervals are preserved as <code class="font-mono">NaN</code> with boolean validity masks (<code class="font-mono">sqi_valid_ppg</code>). LightGBM handles missing branches natively without zero-filling.</p>
        <p>• <strong>IBI Cleaning:</strong> [300, 2000 ms] window with >50% median-jump rejection (4.61% cohort mean removed).</p>
        <p>• <strong>A Priori Formulation:</strong> N2 dominates at 50.01% while N3 is only 3.37% (only 34/100 subjects have ≥10 N3 epochs). 3-class primary staging (Wake, NREM, REM) avoids partition instability.</p>
      </div>
    `,
    speakerNotes: "Walk through the dataset audit. Note that preparation epochs were purged before lights-off and 3-class was adopted a priori."
  },
  {
    slideNum: 6,
    title: "The 40-Feature Registry & Collinear Redundancy",
    subtitle: "20 PPG, 12 ACC, 4 EDA, 3 TEMP, 1 Cross-Modal feature",
    html: `
      <div class="grid grid-cols-2 gap-3 text-xs mb-3">
        <div class="p-3 border border-slate-200 rounded">
          <strong class="font-serif text-slate-900 block mb-1">Registered Feature Families:</strong>
          <ul class="text-slate-600 space-y-0.5">
            <li>• PPG (20): Time-domain (6), Frequency (4), Nonlinear (4), Morphology (3), SQI (3)</li>
            <li>• ACC (12): Magnitude/MAD (4), ENMO/Activity (2), Tilt/Posture (4), Spectral (2)</li>
            <li>• EDA (4): Mean, Std, Drift Slope, Phasic SCR Peaks</li>
            <li>• TEMP (3): Mean, Std, Cooling/Heating Slope</li>
            <li>• CROSS (1): ACC-BVP Motion Artifact Correlation</li>
          </ul>
        </div>
        <div class="p-3 bg-amber-50 border border-amber-200 rounded text-amber-900">
          <strong class="font-serif block mb-1">Collinear Redundancies Identified:</strong>
          <p class="mb-1.5">
            • <strong>Identity:</strong> <code class="font-mono">ppg_rmssd</code> ↔ <code class="font-mono">ppg_sd1</code> exhibit \(|r| = 1.000\). Mathematical identity: \(SD1 = \sqrt{0.5 \cdot RMSSD^2}\). Computing both wastes 6,000 ops.
          </p>
          <p>
            • <strong>Collinearity:</strong> <code class="font-mono">ppg_ibi_std</code> ↔ <code class="font-mono">ppg_sd2</code> exhibit \(|r| = 0.9608\).
          </p>
        </div>
      </div>
      <p class="text-xs text-slate-600 p-2.5 bg-slate-50 rounded border border-slate-200">
        Feature selection eliminates duplicate computational overhead while protecting tree splits from collinear degradation.
      </p>
    `,
    speakerNotes: "Present the 40 features and point out the mathematical identity between RMSSD and SD1 as clear evidence for feature selection."
  },
  {
    slideNum: 7,
    title: "Group-Structured Analytical Energy Model",
    subtitle: "Shared Preprocessing Dependency Directed Acyclic Graph (DAG)",
    html: `
      <div class="academic-math mb-3 text-xs">
        \[ E_{\text{group}}(S) = E_{\text{sensor\_acq}} + E_{\text{shared\_preproc}} + \sum_{f_i \in S} c_{\text{marginal}}(f_i) \]
      </div>
      <p class="text-xs text-slate-700 leading-relaxed mb-3">
        In physical hardware, multiple features share sensor analog front-ends and filtering routines. When multiple PPG features are selected, optical acquisition (50×), FIR bandpass filtering (15×), systolic peak detection (20×), and IBI cleaning (10×) are charged <strong>once per active group</strong>.
      </p>
      <div class="p-3 bg-slate-50 border border-slate-200 rounded text-xs text-slate-600">
        <strong>Academic Disclaimer:</strong> The energy model uses analytical relative units based on sensor ratios and microcontroller operations estimates. Physical current probe calibration on an ARM Cortex-M4 microcontroller is planned for Stage 2.
      </div>
    `,
    speakerNotes: "This is your core contribution. Emphasize the shared DAG: acquisition and peak detection are charged once per group."
  },
  {
    slideNum: 8,
    title: "Tri-Objective Problem Formulation",
    subtitle: "Formalizing staging loss, clinical architecture error, and energy",
    html: `
      <div class="academic-math mb-3 text-xs">
        \[ \min_{S \subseteq F} \Big[\; O_1(S) = 1 - \kappa(S), \; O_2(S) = \frac{1}{6}\sum_{j=1}^6 \frac{\operatorname{MAE}_j}{\sigma_j}, \; O_3(S) = E_{\text{night}}(S) \;\Big] \]
      </div>
      <div class="grid grid-cols-3 gap-2 text-xs mb-3">
        <div class="p-2.5 border border-slate-200 rounded">
          <strong class="font-serif block text-slate-900">\(O_1(S)\): Staging Loss</strong>
          <span class="text-slate-600">Minimizes chance-corrected classification error via Cohen's kappa.</span>
        </div>
        <div class="p-2.5 border border-slate-200 rounded">
          <strong class="font-serif block text-slate-900">\(O_2(S)\): Clinical Error</strong>
          <span class="text-slate-600">Normalized MAE across TST, SE, SOL, WASO, REM%, and N3%.</span>
        </div>
        <div class="p-2.5 border border-slate-200 rounded">
          <strong class="font-serif block text-slate-900">\(O_3(S)\): Group Energy</strong>
          <span class="text-slate-600">Night-level energy computed over the shared dependency graph.</span>
        </div>
      </div>
      <div class="p-2 bg-slate-50 rounded border border-slate-200 text-[11px] text-slate-600">
        Subject to physical constraints: 10–15 s optical warm-up, ~5 min minimum dwell time, and SQI fallback.
      </div>
    `,
    speakerNotes: "Explain the three mathematical objectives and state why O2 evaluates night-level clinical metrics while O1 evaluates epoch-level kappa."
  },
  {
    slideNum: 9,
    title: "Leakage-Safe Validation Architecture",
    subtitle: "Participant-grouped cross-validation and causal pipeline design",
    html: `
      <div class="grid grid-cols-2 gap-3 text-xs mb-3">
        <div class="p-3 border border-slate-200 rounded">
          <strong class="font-serif text-slate-900 block mb-1">Subject-Grouped Partitioning:</strong>
          <p class="text-slate-600">
            All 30-second epochs from a participant remain strictly on one side of a train/test split. Cross-subject epoch shuffling is prevented to force generalization across participants.
          </p>
        </div>
        <div class="p-3 border border-slate-200 rounded">
          <strong class="font-serif text-slate-900 block mb-1">Training-Only Transforms:</strong>
          <p class="text-slate-600">
            Feature normalization statistics, imputation values, and feature selection masks are computed strictly on training subjects, then applied to test subjects.
          </p>
        </div>
      </div>
      <p class="text-xs text-slate-600 p-2.5 bg-slate-50 rounded border border-slate-200 font-mono">
        Classifier: LightGBM with balanced class weights. Automated checks verify zero subject overlap across splits.
      </p>
    `,
    speakerNotes: "Highlight your methodological rigor: zero data leakage, subject-grouped split, training-only transforms."
  },
  {
    slideNum: 10,
    title: "Empirical Baseline Benchmark Results (Table 5.1 & Figure 4)",
    subtitle: "16 baseline configurations evaluated on a single outer fold",
    html: `
      <div class="grid grid-cols-12 gap-3 mb-2">
        <div class="col-span-7 overflow-x-auto text-[10px]">
          <table class="academic-table font-mono">
            <thead>
              <tr>
                <th>Method</th>
                <th class="num-col">Energy</th>
                <th class="num-col">Feats</th>
                <th class="num-col">Kappa</th>
                <th class="num-col">TST MAE</th>
              </tr>
            </thead>
            <tbody>
              <tr><td>majority_class</td><td class="num-col">0.0</td><td class="num-col">0</td><td class="num-col">0.0000</td><td class="num-col">128.0</td></tr>
              <tr class="bg-red-50/50"><td>full_set (40)</td><td class="num-col">281.8</td><td class="num-col">40</td><td class="num-col text-red-700">-0.0117</td><td class="num-col">97.8</td></tr>
              <tr><td>acc_only (12)</td><td class="num-col">59.8</td><td class="num-col">12</td><td class="num-col">-0.0106</td><td class="num-col">110.8</td></tr>
              <tr><td>ppg_only (20)</td><td class="num-col">193.3</td><td class="num-col">20</td><td class="num-col">0.0739</td><td class="num-col">138.2</td></tr>
              <tr class="bg-teal-50/50 font-semibold"><td>mrmr_10% (4)</td><td class="num-col text-teal-900">28.0</td><td class="num-col text-teal-900">4</td><td class="num-col text-teal-900">0.0917</td><td class="num-col text-teal-900 font-bold">31.5</td></tr>
              <tr><td>random_25% (2)</td><td class="num-col">68.5</td><td class="num-col">2</td><td class="num-col font-bold">0.1631</td><td class="num-col">60.2</td></tr>
              <tr><td>mrmr_50% (23)</td><td class="num-col">140.2</td><td class="num-col">23</td><td class="num-col">0.1445</td><td class="num-col">80.0</td></tr>
            </tbody>
          </table>
        </div>
        <div class="col-span-5 border border-slate-200 rounded overflow-hidden">
          <img src="assets/energy_tradeoff.png" alt="Energy vs Kappa Tradeoff" class="w-full h-auto object-contain">
        </div>
      </div>
      <div class="p-2 bg-slate-50 rounded border border-slate-200 text-[11px] text-slate-700">
        <strong>Key Result:</strong> mRMR 10% selects 4 features, achieving 31.5 min TST MAE (a <strong>67.8% error reduction</strong> versus the full set's 97.8 min) at ~90% lower relative energy (28.00 vs 281.76).
      </div>
    `,
    speakerNotes: "Present Table 5.1 and Figure 4. Note that mRMR 10% achieves 31.5 min TST MAE at 28.0 energy, beating the full set on every metric."
  },
  {
    slideNum: 11,
    title: "Energy Model Sensitivity & Stability Analysis",
    subtitle: "Robustness under cost perturbations across 200 Monte Carlo draws",
    html: `
      <div class="grid grid-cols-12 gap-3 mb-2">
        <div class="col-span-7 border border-slate-200 rounded overflow-hidden bg-white">
          <img src="assets/fig5_sensitivity.png" alt="Energy Model Sensitivity Analysis" class="w-full h-auto object-contain">
        </div>
        <div class="col-span-5 space-y-2 text-xs text-slate-700">
          <div class="p-2.5 bg-slate-50 border border-slate-200 rounded">
            <span class="text-[10px] font-mono text-slate-400 uppercase block">Rank Correlation</span>
            <strong class="text-sm font-semibold text-slate-900">Mean Spearman ρ = 0.9822</strong>
            <p class="text-[11px] text-slate-600 mt-1">Minimum ρ = 0.9543 over 200 random draws perturbing hardware cost weights by ±20%.</p>
          </div>
          <div class="p-2.5 border border-slate-200 rounded">
            <strong class="text-slate-900 text-xs block mb-1">Defense Implication:</strong>
            <p class="text-[11px] text-slate-600 leading-relaxed">Even under substantial hardware cost uncertainty, the relative ranking of feature subsets and the Pareto frontier remain virtually identical.</p>
          </div>
        </div>
      </div>
      <div class="p-2 bg-slate-50 rounded border border-slate-200 text-[11px] text-slate-600">
        <strong>Academic Disclaimer:</strong> Energy estimates represent analytical relative units based on sensor ratios and estimated microcontroller ops. Physical current probe calibration on an ARM Cortex-M4 platform is scheduled for Stage 2.
      </div>
    `,
    speakerNotes: "Highlight the sensitivity analysis (Figure 5 in the report): Spearman rho of 0.9822 proves that relative Pareto rankings are extremely robust even if exact hardware parameters shift."
  },
  {
    slideNum: 12,
    title: "Stage 2 Dissertation Roadmap & Conclusions",
    subtitle: "Gantt chart milestones (P5–P11) and core dissertation takeaways",
    html: `
      <div class="space-y-3 text-xs text-slate-700">
        <div class="border border-slate-200 rounded overflow-hidden">
          <img src="assets/gantt-chart.png" alt="Roadmap Gantt Chart" class="w-full h-auto object-contain">
        </div>
        <div class="p-3 bg-slate-50 rounded border border-slate-200 space-y-1.5">
          <strong class="font-serif text-slate-900 block">Core Conclusions for the Committee:</strong>
          <ol class="list-decimal list-inside space-y-1 text-slate-600 text-[11px]">
            <li><strong>Feasibility Confirmed:</strong> Compact 4-feature subsets slash TST error by 67.8% at 90% energy savings.</li>
            <li><strong>Hardware Sharing Proven:</strong> Preprocessing dependency graphs properly model shared hardware costs.</li>
            <li><strong>Pareto Necessity:</strong> Conflicting optima between kappa and clinical sleep architecture demand NSGA-II search in Stage 2.</li>
          </ol>
        </div>
      </div>
    `,
    speakerNotes: "Conclude crisply. Reiterate the three core takeaways and hand over for committee discussion."
  }
];

let currentSlideIndex = 0;

function initPresentationDeck() {
  const modal = document.getElementById("presentationModal");
  const openBtn = document.getElementById("openPresentationBtn");
  const closeBtn = document.getElementById("closePresentationBtn");
  const prevBtn = document.getElementById("prevSlideBtn");
  const nextBtn = document.getElementById("nextSlideBtn");
  const notesToggleBtn = document.getElementById("toggleNotesBtn");
  const notesBox = document.getElementById("slideSpeakerNotes");

  if (!modal || !openBtn) return;

  function renderSlide(idx) {
    if (idx < 0 || idx >= SLIDES_CONTENT.length) return;
    currentSlideIndex = idx;
    const slide = SLIDES_CONTENT[idx];

    const titleEl = document.getElementById("slideTitle");
    const subEl = document.getElementById("slideSubtitle");
    const bodyEl = document.getElementById("slideBody");
    const counterEl = document.getElementById("slideCounter");
    const notesTextEl = document.getElementById("speakerNotesText");

    if (titleEl) titleEl.textContent = slide.title;
    if (subEl) subEl.textContent = slide.subtitle;
    if (bodyEl) bodyEl.innerHTML = slide.html;
    if (counterEl) counterEl.textContent = `${slide.slideNum} / ${SLIDES_CONTENT.length}`;
    if (notesTextEl) notesTextEl.textContent = slide.speakerNotes;

    if (prevBtn) prevBtn.disabled = (idx === 0);
    if (nextBtn) nextBtn.disabled = (idx === SLIDES_CONTENT.length - 1);
  }

  openBtn.addEventListener("click", () => {
    modal.classList.add("active");
    renderSlide(currentSlideIndex);
    document.body.style.overflow = "hidden";
  });

  if (closeBtn) {
    closeBtn.addEventListener("click", () => {
      modal.classList.remove("active");
      document.body.style.overflow = "auto";
    });
  }

  if (prevBtn) {
    prevBtn.addEventListener("click", () => {
      if (currentSlideIndex > 0) renderSlide(currentSlideIndex - 1);
    });
  }

  if (nextBtn) {
    nextBtn.addEventListener("click", () => {
      if (currentSlideIndex < SLIDES_CONTENT.length - 1) renderSlide(currentSlideIndex + 1);
    });
  }

  if (notesToggleBtn && notesBox) {
    notesToggleBtn.addEventListener("click", () => {
      notesBox.classList.toggle("hidden");
    });
  }

  window.addEventListener("keydown", (e) => {
    if (!modal.classList.contains("active")) return;
    if (e.key === "ArrowRight" || e.key === "Space") {
      if (currentSlideIndex < SLIDES_CONTENT.length - 1) renderSlide(currentSlideIndex + 1);
    } else if (e.key === "ArrowLeft") {
      if (currentSlideIndex > 0) renderSlide(currentSlideIndex - 1);
    } else if (e.key === "Escape") {
      modal.classList.remove("active");
      document.body.style.overflow = "auto";
    }
  });
}

/* ==========================================================================
   6. Navigation ScrollSpy
   ========================================================================= */

function initNavigationScrollSpy() {
  const sections = document.querySelectorAll("section[id]");
  const navLinks = document.querySelectorAll(".nav-anchor");

  window.addEventListener("scroll", () => {
    let current = "";
    sections.forEach(section => {
      const sectionTop = section.offsetTop - 120;
      if (window.scrollY >= sectionTop) {
        current = section.getAttribute("id");
      }
    });

    navLinks.forEach(link => {
      link.classList.remove("active");
      if (link.getAttribute("href") === `#${current}`) {
        link.classList.add("active");
      }
    });
  });
}
