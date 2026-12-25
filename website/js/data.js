/**
 * SleepEnergyMO Project Data Registry & Empirical Results
 * Academic Data Definition for M.Tech Stage-1 Dissertation
 * Department of Computer Science & Engineering, VJTI Mumbai
 */

const PROJECT_META = {
  title: "Energy-Aware Multi-Objective Feature Selection for Wearable-Based Sleep Architecture and Quality Prediction",
  shortTitle: "SleepEnergyMO",
  degree: "M.Tech Project Stage-1 Report",
  department: "Department of Computer Science & Engineering",
  institution: "Veermata Jijabai Technological Institute (VJTI), Mumbai",
  guide: "Dr. Sandip T. Shingade",
  student: "Adithya Shenoy",
  academicYear: "2025–2026",
  status: "Stage 1: Formulation & Feasibility Completed | Stage 2: Optimization Planned",
  energyDisclaimer: "Analytical relative units, not physical millijoules. Physical calibration on ARM Cortex-M is scheduled for Stage 2.",
  cohortSummary: {
    dataset: "DREAMT (PhysioNet)",
    sensorDevice: "Empatica E4 Wristband",
    referenceModality: "Polysomnography (PSG) 30-second epoch scoring",
    totalSlots: 103,
    curatedCohort: 100,
    excludedUpstream: "S001, S041, S060 (withheld upstream during clinical data curation)",
    totalEpochs: 105960,
    prepEpochsExcluded: 25751,
    prepEpochsPercent: "24.30%",
    validSleepEpochs: 80147,
    validSleepPercent: "75.70%",
    postLightsOffWake: 20126,
    primaryTask: "3-Class Staging (Wake, NREM [N1+N2+N3], REM)",
    taskRationale: "Adopted a priori due to deep sleep (N3) sparsity: 3.37% of valid epochs; only 34/100 subjects have ≥10 N3 epochs."
  }
};

const SENSOR_MODALITIES = [
  {
    id: "ppg",
    name: "PPG / BVP",
    fullName: "Photoplethysmography / Blood Volume Pulse",
    sensorHardware: "Dual green LEDs (525 nm) + photodiode front-end",
    samplingRate: "64 Hz",
    relativePower: "50× (Reference: 1.00)",
    measures: "Pulsatile optical absorption, heart rate, beat intervals (IBI), pulse rate variability (PRV), autonomic tone.",
    warmupConstraint: "10–15 s optical stabilization required upon activation",
    dwellConstraint: "5 min minimum dwell time to mitigate switching overhead",
    sqiFallback: "Reverts to accelerometry if SNR < 0.0 dB or <3 systolic peaks detected in 30 s",
    strengths: "Differentiates quiet wakefulness from deep sleep and REM autonomic surges.",
    limitations: "Highest power consumption; susceptible to motion artifacts."
  },
  {
    id: "acc",
    name: "ACC (3-Axis)",
    fullName: "Tri-Axial MEMS Accelerometer",
    sensorHardware: "Ultra-low power MEMS (±2g dynamic range)",
    samplingRate: "32 Hz",
    relativePower: "10× (Relative: 0.15)",
    measures: "Gross motor movement, calibrated ENMO, zero-crossing rate, tilt angles (pitch, roll), posture transitions.",
    warmupConstraint: "<10 ms wake-up from low-power sleep mode",
    dwellConstraint: "Continuously active baseline sensing modality",
    sqiFallback: "Primary fallback destination during high motion",
    strengths: "Minimal energy footprint; reliably identifies motor activity and nocturnal restlessness.",
    limitations: "Cannot differentiate motionless quiet wakefulness from calm sleep stages."
  },
  {
    id: "eda",
    name: "EDA / GSR",
    fullName: "Electrodermal Activity",
    sensorHardware: "Ag/AgCl contact electrodes with constant current excitation",
    samplingRate: "4 Hz",
    relativePower: "5× (Relative: 0.30)",
    measures: "Tonic skin conductance level (SCL) baseline drift and phasic skin conductance response (SCR) transient peaks.",
    warmupConstraint: "~1 s contact impedance settling",
    dwellConstraint: "Low-frequency sampled modality",
    sqiFallback: "Bounded range validity check against detachment",
    strengths: "Reflects sympathetic arousal, micro-arousals, and autonomic fragmentation.",
    limitations: "Slow temporal response; contact impedance varies with perspiration."
  },
  {
    id: "temp",
    name: "TEMP",
    fullName: "Skin Temperature",
    sensorHardware: "Calibrated thermistor (0.02 °C resolution)",
    samplingRate: "4 Hz",
    relativePower: "5× (Relative: 0.05)",
    measures: "Peripheral distal skin temperature and nocturnal vasodilation / cooling rate.",
    warmupConstraint: "Thermal equilibrium response (~15–30 s)",
    dwellConstraint: "Ultra-low power monitoring",
    sqiFallback: "Physiological bounds filter [20 °C, 42 °C]",
    strengths: "Tracks circadian distal vasodilation associated with sleep onset.",
    limitations: "Slow time constant; insufficient for fine-grained 30 s epoch transitions."
  },
  {
    id: "cross",
    name: "CROSS-MODAL",
    fullName: "Motion–Cardiac Interaction",
    sensorHardware: "Synchronized ACC and BVP time-series correlation",
    samplingRate: "Evaluated per 30 s epoch",
    relativePower: "Marginal compute (5×)",
    measures: "Correlation between acceleration envelope and BVP waveform amplitude.",
    warmupConstraint: "Requires both ACC and PPG operational",
    dwellConstraint: "Computed synchronously",
    sqiFallback: "High negative correlation indicates motion contamination",
    strengths: "Quantifies the degree to which pulse variations are driven by physical limb movement.",
    limitations: "Requires simultaneous acquisition of both modalities."
  }
];

const DATASET_DISTRIBUTION = [
  { stage: "Wake", label: "0", epochs: 20126, percent: 25.11, color: "#475569", note: "Post-lights-off awakenings (pre-sleep preparation excluded)" },
  { stage: "N1 (Light)", label: "1", epochs: 8832, percent: 11.02, color: "#64748b", note: "Transitional light sleep; grouped into NREM for 3-class task" },
  { stage: "N2 (Core NREM)", label: "2", epochs: 40077, percent: 50.01, color: "#0f172a", note: "Dominant sleep stage, comprising half the valid dataset" },
  { stage: "N3 (Deep/SWS)", label: "3", epochs: 2704, percent: 3.37, color: "#94a3b8", note: "Severe minority; only 34 of 100 subjects have ≥10 epochs" },
  { stage: "REM", label: "4", epochs: 8408, percent: 10.49, color: "#334155", note: "Rapid eye movement sleep with phasic autonomic variability" }
];

const PHYSIOLOGICAL_DYNAMICS = [
  { stage: "Wake", hrMean: "74.6 bpm", rmssdMean: "152.4 ms", tempMean: "33.49 °C", note: "Highest heart rate; RMSSD influenced by wrist motion peak jitter" },
  { stage: "N1", hrMean: "70.0 bpm", rmssdMean: "144.4 ms", tempMean: "33.89 °C", note: "Transitional autonomic deceleration; peripheral vasodilation" },
  { stage: "N2", hrMean: "68.5 bpm", rmssdMean: "109.3 ms", tempMean: "33.97 °C", note: "Stable parasympathetic tone; highest mean skin temperature" },
  { stage: "N3", hrMean: "64.1 bpm", rmssdMean: "99.8 ms", tempMean: "33.77 °C", note: "Lowest mean heart rate; intense slow-wave parasympathetic dominance" },
  { stage: "REM", hrMean: "68.5 bpm", rmssdMean: "103.3 ms", tempMean: "33.96 °C", note: "Autonomic instability; transient pulse rate surges" }
];

const FEATURE_REGISTRY = [
  // PPG Time-domain (6)
  { id: "ppg_hr_mean", name: "PPG HR Mean", sensor: "PPG", group: "time_domain", ops: 5000, nodes: ["bandpass_filter", "peak_detection"], desc: "Mean heart rate in bpm derived from systolic peaks across the 30-second epoch." },
  { id: "ppg_hr_std", name: "PPG HR Std", sensor: "PPG", group: "time_domain", ops: 5000, nodes: ["bandpass_filter", "peak_detection"], desc: "Standard deviation of instantaneous heart rate within the epoch." },
  { id: "ppg_ibi_mean", name: "PPG IBI Mean", sensor: "PPG", group: "time_domain", ops: 4000, nodes: ["bandpass_filter", "peak_detection", "ibi_cleaning"], desc: "Mean inter-beat interval in milliseconds following outlier jump rejection." },
  { id: "ppg_ibi_std", name: "PPG IBI Std (SDNN)", sensor: "PPG", group: "time_domain", ops: 4000, nodes: ["bandpass_filter", "peak_detection", "ibi_cleaning"], desc: "Standard deviation of normal inter-beat intervals (SDNN equivalent)." },
  { id: "ppg_rmssd", name: "PPG RMSSD", sensor: "PPG", group: "time_domain", ops: 5000, nodes: ["bandpass_filter", "peak_detection", "ibi_cleaning"], desc: "Root mean square of successive IBI differences; primary parasympathetic index." },
  { id: "ppg_pnn50", name: "PPG pNN50", sensor: "PPG", group: "time_domain", ops: 5000, nodes: ["bandpass_filter", "peak_detection", "ibi_cleaning"], desc: "Proportion of adjacent inter-beat intervals differing by more than 50 ms." },

  // PPG Frequency-domain (4)
  { id: "ppg_vlf_power", name: "PPG VLF Power", sensor: "PPG", group: "frequency_domain", ops: 15000, nodes: ["bandpass_filter", "peak_detection", "fft"], desc: "Spectral power in very-low-frequency band (0.01–0.04 Hz)." },
  { id: "ppg_lf_power", name: "PPG LF Power", sensor: "PPG", group: "frequency_domain", ops: 15000, nodes: ["bandpass_filter", "peak_detection", "fft"], desc: "Spectral power in low-frequency band (0.04–0.15 Hz); baroreflex proxy." },
  { id: "ppg_hf_power", name: "PPG HF Power", sensor: "PPG", group: "frequency_domain", ops: 15000, nodes: ["bandpass_filter", "peak_detection", "fft"], desc: "Spectral power in high-frequency band (0.15–0.40 Hz); respiratory sinus arrhythmia." },
  { id: "ppg_lf_hf_ratio", name: "PPG LF/HF Ratio", sensor: "PPG", group: "frequency_domain", ops: 16000, nodes: ["bandpass_filter", "peak_detection", "fft"], desc: "Ratio of LF to HF spectral power; sympathovagal balance indicator." },

  // PPG Nonlinear (4)
  { id: "ppg_sd1", name: "PPG Poincaré SD1", sensor: "PPG", group: "nonlinear", ops: 6000, nodes: ["bandpass_filter", "peak_detection", "ibi_cleaning"], desc: "Poincaré plot short-term variability descriptor (|r| = 1.000 identity to RMSSD)." },
  { id: "ppg_sd2", name: "PPG Poincaré SD2", sensor: "PPG", group: "nonlinear", ops: 6000, nodes: ["bandpass_filter", "peak_detection", "ibi_cleaning"], desc: "Poincaré plot long-term variability descriptor (|r| = 0.9608 collinear with IBI Std)." },
  { id: "ppg_sd_ratio", name: "PPG SD Ratio", sensor: "PPG", group: "nonlinear", ops: 6500, nodes: ["bandpass_filter", "peak_detection", "ibi_cleaning"], desc: "Ratio of SD1 to SD2 dispersion axes." },
  { id: "ppg_sample_entropy", name: "PPG Sample Entropy", sensor: "PPG", group: "nonlinear", ops: 25000, nodes: ["bandpass_filter", "peak_detection", "ibi_cleaning"], desc: "Sample entropy evaluating complexity of normalized pulse interval time-series." },

  // PPG Morphology & SQI (6)
  { id: "ppg_perfusion_index", name: "PPG Perfusion Index", sensor: "PPG", group: "morphology", ops: 7000, nodes: ["bandpass_filter", "peak_detection"], desc: "Ratio of pulsatile AC component to static DC baseline." },
  { id: "ppg_amplitude_mean", name: "PPG Amplitude Mean", sensor: "PPG", group: "morphology", ops: 6000, nodes: ["bandpass_filter", "peak_detection"], desc: "Mean peak-to-trough pulse amplitude across detected beats." },
  { id: "ppg_amplitude_std", name: "PPG Amplitude Std", sensor: "PPG", group: "morphology", ops: 6000, nodes: ["bandpass_filter", "peak_detection"], desc: "Standard deviation of pulse amplitudes within epoch." },
  { id: "ppg_snr", name: "PPG SNR", sensor: "PPG", group: "sqi", ops: 12000, nodes: ["bandpass_filter"], desc: "Signal-to-noise ratio in 0.5–3.5 Hz band relative to high-frequency residuals." },
  { id: "ppg_skewness", name: "PPG Skewness", sensor: "PPG", group: "sqi", ops: 5000, nodes: ["bandpass_filter"], desc: "Statistical skewness of filtered blood volume pulse waveform." },
  { id: "ppg_kurtosis", name: "PPG Kurtosis", sensor: "PPG", group: "sqi", ops: 5000, nodes: ["bandpass_filter"], desc: "Statistical kurtosis of filtered blood volume pulse distribution." },

  // ACC Features (12)
  { id: "acc_mag_mean", name: "ACC Magnitude Mean", sensor: "ACC", group: "time_domain", ops: 6000, nodes: ["bandpass_filter"], desc: "Mean acceleration vector magnitude sqrt(x^2 + y^2 + z^2)." },
  { id: "acc_mag_std", name: "ACC Magnitude Std", sensor: "ACC", group: "time_domain", ops: 6000, nodes: ["bandpass_filter"], desc: "Standard deviation of acceleration magnitude." },
  { id: "acc_mag_max", name: "ACC Magnitude Max", sensor: "ACC", group: "time_domain", ops: 4000, nodes: ["bandpass_filter"], desc: "Maximum peak acceleration magnitude observed within 30 s." },
  { id: "acc_mag_mad", name: "ACC Magnitude MAD", sensor: "ACC", group: "time_domain", ops: 7000, nodes: ["bandpass_filter"], desc: "Median absolute deviation of acceleration magnitude." },
  { id: "acc_enmo_mean", name: "ACC ENMO Mean", sensor: "ACC", group: "time_domain", ops: 7000, nodes: ["activity_count"], desc: "Euclidean Norm Minus One: max(0, norm - 1g) calibrated dynamic acceleration." },
  { id: "acc_activity_count", name: "ACC Activity Count", sensor: "ACC", group: "time_domain", ops: 6000, nodes: ["activity_count"], desc: "Time integral of acceleration exceeding threshold." },
  { id: "acc_zero_crossings", name: "ACC Zero Crossings", sensor: "ACC", group: "time_domain", ops: 5000, nodes: ["bandpass_filter"], desc: "Zero-crossing rate of mean-subtracted acceleration magnitude." },
  { id: "acc_pitch_mean", name: "ACC Pitch Mean", sensor: "ACC", group: "time_domain", ops: 8000, nodes: ["bandpass_filter"], desc: "Mean pitch tilt angle atan2(x, sqrt(y^2 + z^2))." },
  { id: "acc_roll_mean", name: "ACC Roll Mean", sensor: "ACC", group: "time_domain", ops: 8000, nodes: ["bandpass_filter"], desc: "Mean roll tilt angle atan2(y, z)." },
  { id: "acc_posture_changes", name: "ACC Posture Changes", sensor: "ACC", group: "time_domain", ops: 9000, nodes: ["bandpass_filter"], desc: "Count of significant body orientation shifts (>15° angle change)." },
  { id: "acc_dominant_freq", name: "ACC Dominant Freq", sensor: "ACC", group: "frequency_domain", ops: 15000, nodes: ["bandpass_filter", "fft"], desc: "Dominant frequency peak in acceleration magnitude power spectrum." },
  { id: "acc_spectral_entropy", name: "ACC Spectral Entropy", sensor: "ACC", group: "frequency_domain", ops: 18000, nodes: ["bandpass_filter", "fft"], desc: "Normalized Shannon entropy of acceleration power spectrum." },

  // EDA Features (4)
  { id: "eda_mean", name: "EDA Mean SCL", sensor: "EDA", group: "time_domain", ops: 2000, nodes: ["resampling"], desc: "Mean skin conductance level in microSiemens." },
  { id: "eda_std", name: "EDA Std Dev", sensor: "EDA", group: "time_domain", ops: 2000, nodes: ["resampling"], desc: "Standard deviation of skin conductance across the epoch." },
  { id: "eda_slope", name: "EDA Tonic Slope", sensor: "EDA", group: "time_domain", ops: 3500, nodes: ["resampling"], desc: "Linear rate of drift in tonic skin conductance level." },
  { id: "eda_scr_peaks", name: "EDA Phasic SCR Peaks", sensor: "EDA", group: "time_domain", ops: 6000, nodes: ["resampling", "bandpass_filter"], desc: "Count of transient skin conductance response peaks." },

  // TEMP Features (3)
  { id: "temp_mean", name: "TEMP Mean", sensor: "TEMP", group: "time_domain", ops: 2000, nodes: ["resampling"], desc: "Mean peripheral skin temperature in degrees Celsius." },
  { id: "temp_std", name: "TEMP Std Dev", sensor: "TEMP", group: "time_domain", ops: 2000, nodes: ["resampling"], desc: "Standard deviation of skin temperature." },
  { id: "temp_slope", name: "TEMP Slope", sensor: "TEMP", group: "time_domain", ops: 3500, nodes: ["resampling"], desc: "Linear rate of temperature change (°C/epoch)." },

  // Cross-modal (1)
  { id: "cross_acc_bvp_corr", name: "Cross ACC-BVP Correlation", sensor: "CROSS", group: "time_domain", ops: 8000, nodes: ["bandpass_filter"], desc: "Pearson correlation between ACC magnitude and BVP envelope (motion artifact proxy)." }
];

const PREPROCESSING_NODES = [
  { id: "bandpass_filter", name: "FIR Bandpass Filter", appliesTo: ["PPG", "ACC", "EDA", "CROSS"], costWeight: 15, desc: "Removes baseline wander and high-frequency noise; shared once per active sensor." },
  { id: "peak_detection", name: "Systolic Peak Detection", appliesTo: ["PPG"], costWeight: 20, desc: "Identifies arterial pulse systolic peaks from filtered BVP waveform." },
  { id: "ibi_cleaning", name: "IBI Outlier Cleaning", appliesTo: ["PPG"], costWeight: 10, desc: "Enforces [300, 2000 ms] window and >50% median-jump filter (4.61% cohort mean removed)." },
  { id: "fft", name: "FFT Spectral Estimation", appliesTo: ["PPG", "ACC"], costWeight: 15, desc: "Computes discrete Fourier transform for spectral power density." },
  { id: "activity_count", name: "ENMO / Actigraphy Integration", appliesTo: ["ACC"], costWeight: 2, desc: "Integrates dynamic acceleration exceeding 1g threshold." },
  { id: "resampling", name: "Uniform Resampling", appliesTo: ["EDA", "TEMP"], costWeight: 1, desc: "Standardizes 4 Hz sampling into epoch-aligned matrices." }
];

const BENCHMARK_RESULTS = [
  { method: "majority_class", name: "Majority Class Baseline", tier: "Baseline", energy: 0.00, features: 0, kappa: 0.0000, macroF1: 0.2564, tstMae: 128.0, seMae: 32.62, wasoMae: 97.2, note: "Zero-energy reference" },
  { method: "full_set", name: "Full 40-Feature Set", tier: "Full (100%)", energy: 281.76, features: 40, kappa: -0.0117, macroF1: 0.3133, tstMae: 97.8, seMae: 23.85, wasoMae: 126.8, note: "Highest energy, negative agreement" },
  { method: "acc_only", name: "ACC-Only Baseline", tier: "Sensor (21%)", energy: 59.76, features: 12, kappa: -0.0106, macroF1: 0.2577, tstMae: 110.8, seMae: 28.97, wasoMae: 133.5, note: "Motion-only, negative agreement" },
  { method: "ppg_only", name: "PPG-Only Baseline", tier: "Sensor (69%)", energy: 193.28, features: 20, kappa: 0.0739, macroF1: 0.2600, tstMae: 138.2, seMae: 33.85, wasoMae: 127.8, note: "Positive agreement, elevated TST error" },
  { method: "random_10%", name: "Random (10% Tier)", tier: "10%", energy: 25.68, features: 2, kappa: 0.0542, macroF1: 0.2721, tstMae: 101.2, seMae: 26.23, wasoMae: 127.0, note: "Matched budget baseline" },
  { method: "mrmr_10%", name: "mRMR (10% Tier)", tier: "10%", energy: 28.00, features: 4, kappa: 0.0917, macroF1: 0.3559, tstMae: 31.5, seMae: 7.94, wasoMae: 61.5, note: "Lowest clinical TST error (31.5 min)" },
  { method: "greedy_10%", name: "Greedy (10% Tier)", tier: "10%", energy: 21.44, features: 3, kappa: 0.0685, macroF1: 0.2352, tstMae: 51.0, seMae: 13.53, wasoMae: 76.8, note: "Low-energy greedy baseline" },
  { method: "random_25%", name: "Random (25% Tier)", tier: "25%", energy: 68.48, features: 2, kappa: 0.1631, macroF1: 0.3656, tstMae: 60.2, seMae: 15.75, wasoMae: 68.5, note: "Highest observed kappa (0.1631)" },
  { method: "mrmr_25%", name: "mRMR (25% Tier)", tier: "25%", energy: 70.40, features: 4, kappa: 0.1163, macroF1: 0.3236, tstMae: 110.8, seMae: 27.01, wasoMae: 133.8, note: "Intermediate budget baseline" },
  { method: "greedy_25%", name: "Greedy (25% Tier)", tier: "25%", energy: 70.40, features: 4, kappa: 0.0979, macroF1: 0.2796, tstMae: 44.8, seMae: 11.70, wasoMae: 70.8, note: "Moderate clinical error" },
  { method: "random_50%", name: "Random (50% Tier)", tier: "50%", energy: 148.40, features: 8, kappa: 0.1053, macroF1: 0.3301, tstMae: 144.0, seMae: 35.77, wasoMae: 165.5, note: "Mid-budget random baseline" },
  { method: "mrmr_50%", name: "mRMR (50% Tier)", tier: "50%", energy: 140.16, features: 23, kappa: 0.1445, macroF1: 0.4028, tstMae: 80.0, seMae: 20.01, wasoMae: 103.0, note: "Highest observed Macro-F1 (0.4028)" },
  { method: "greedy_50%", name: "Greedy (50% Tier)", tier: "50%", energy: 134.88, features: 29, kappa: -0.0051, macroF1: 0.2845, tstMae: 144.0, seMae: 35.96, wasoMae: 171.2, note: "Negative agreement degradation" },
  { method: "random_75%", name: "Random (75% Tier)", tier: "75%", energy: 190.56, features: 20, kappa: 0.0063, macroF1: 0.2672, tstMae: 205.2, seMae: 51.50, wasoMae: 191.2, note: "High energy, degraded clinical error" },
  { method: "mrmr_75%", name: "mRMR (75% Tier)", tier: "75%", energy: 196.80, features: 25, kappa: 0.0889, macroF1: 0.3711, tstMae: 103.8, seMae: 25.74, wasoMae: 131.0, note: "Diminishing returns" },
  { method: "greedy_75%", name: "Greedy (75% Tier)", tier: "75%", energy: 204.00, features: 34, kappa: 0.0031, macroF1: 0.2959, tstMae: 130.8, seMae: 32.58, wasoMae: 157.8, note: "Redundant high-dimensional set" }
];

const STAGE2_ROADMAP = [
  { id: "P5", title: "Nested 5-Fold Grouped Cross-Validation", month: "Month 1", status: "Ready to Execute", desc: "Scale from single outer fold to full nested 5-fold cross-validation with subject-level grouping and bootstrap confidence intervals." },
  { id: "P6", title: "NSGA-II Multi-Objective Optimization", month: "Month 2", status: "Algorithm Implemented", desc: "Execute evolutionary Pareto optimization across classification loss (1-κ), normalized clinical error, and group energy." },
  { id: "P7", title: "Dynamic Sensing Cascade Simulation", month: "Months 2–3", status: "Design Complete", desc: "Model adaptive sensor transitions: ACC baseline with conditional PPG activation, enforcing 10–15 s warm-up, 5 min dwell time, and SQI fallback." },
  { id: "P8", title: "Clinical Agreement (Bland–Altman) Analysis", month: "Month 3", status: "Framework Ready", desc: "Evaluate clinical bias and 95% limits of agreement across all six clinical architecture targets (TST, SE, SOL, WASO, REM%, N3%)." },
  { id: "P9", title: "External Cohort Validation (MESA Dataset)", month: "Month 4", status: "Access Approved", desc: "Evaluate out-of-distribution generalizability on the multi-center MESA sleep study cohort." },
  { id: "P10", title: "Comparison Against Deep Learning Baselines", month: "Month 4", status: "Planned", desc: "Benchmark selected tabular feature subsets against lightweight recurrent neural architectures (TinySleepNet) under matched compute budgets." },
  { id: "P11", title: "Physical Microcontroller Energy Calibration", month: "Months 4–5", status: "Hardware Ready", desc: "Measure physical current draw (mA / mJ) on an ARM Cortex-M4 microcontroller testbed using an Otii Arc current probe." }
];

const VIVA_QUESTIONS = [
  {
    q: "1. What is the exact research problem addressed in this dissertation?",
    a: "The project addresses energy-constrained sleep staging on wearable devices. Standard approaches either acquire all sensor signals continuously (rapidly draining battery life) or optimize epoch-level accuracy alone. We formulate a multi-objective optimization problem that balances three competing axes: (1) epoch-level sleep staging agreement (Cohen's kappa), (2) whole-night clinical sleep architecture fidelity (Total Sleep Time, Sleep Efficiency, WASO), and (3) realistic hardware sensing and computation energy modeled through a group-structured dependency graph.",
    category: "Problem Definition",
    keyPoint: "Balancing epoch staging agreement, whole-night clinical error, and group-structured energy."
  },
  {
    q: "2. Why did the Full 40-Feature model fail (negative kappa of −0.0117)?",
    a: "In Table 5.1, the full feature set consumed the highest relative energy (281.76) yet yielded negative Cohen's kappa (−0.0117) and 97.8 minutes of TST MAE. This behavior is attributed to severe collinear redundancy (|r| = 1.000 between RMSSD and SD1; |r| = 0.9608 between IBI Std and SD2), noisy high-dimensional representation, and decision-tree overfitting in subject-grouped validation. Adding more features degraded generalization while maximizing battery drain.",
    category: "Empirical Results",
    keyPoint: "Collinear redundancy and overfitting degrade generalization at maximal energy cost."
  },
  {
    q: "3. Why is Cohen's kappa (κ) used as Objective 1 instead of standard accuracy?",
    a: "Our data audit revealed severe class imbalance: stage N2 constitutes 50.01% of all epochs, Wake represents 25.11%, and N3 constitutes only 3.37%. A trivial classifier that unconditionally predicts N2 would achieve ~50% raw accuracy while having zero clinical diagnostic utility. Cohen's kappa corrects for agreement expected by chance: κ = (p_o - p_e) / (1 - p_e). Our majority class baseline yielded κ = 0.0000, confirming that kappa correctly assigns zero credit to chance predictions.",
    category: "Methodology",
    keyPoint: "Kappa adjusts for 50% N2 dominance; majority class baseline achieves exactly κ = 0.0000."
  },
  {
    q: "4. What is the role of mRMR in Stage 1? Is mRMR your proposed optimizer?",
    a: "No. mRMR (minimum Redundancy Maximum Relevance) is a standard feature selection baseline used in Stage 1 to establish feasibility, not our proposed multi-objective optimization algorithm. It demonstrates that compact, non-redundant feature subsets can outperform the full feature set. The complete multi-objective Pareto search using NSGA-II is scheduled for Stage 2.",
    category: "Scope & Algorithms",
    keyPoint: "mRMR is a Stage-1 baseline selector; NSGA-II Pareto optimization is planned for Stage 2."
  },
  {
    q: "5. What has been completed in Stage 1 versus what remains for Stage 2?",
    a: "Stage 1 completes: (1) full data audit of the 100-subject DREAMT dataset (80,147 valid epochs), (2) definition and verification of the 40-feature registry, (3) implementation of the group-structured analytical energy model, (4) leakage-safe validation protocol, and (5) single outer fold baseline benchmarks. Stage 2 will execute: full nested 5-fold CV, NSGA-II Pareto search, dynamic sensing cascade simulation, Bland–Altman agreement analysis, external MESA validation, and physical ARM Cortex-M current calibration.",
    category: "Scope & Deliverables",
    keyPoint: "Stage 1 establishes the data audit, energy graph, and baseline proof-of-concept; optimization and physical calibration are Stage 2."
  },
  {
    q: "6. How is data leakage strictly prevented across the pipeline?",
    a: "We enforce subject-grouped stratified partitioning: all 30-second epochs from a participant remain strictly on one side of a train/test split. Cross-subject epoch shuffling is barred. Furthermore, all preprocessing transformations, imputation statistics, and feature selection masks are computed strictly on training participants and applied causally to held-out test participants.",
    category: "Methodology",
    keyPoint: "Subject-grouped splits prevent identity leakage; transforms fitted strictly on training participants."
  },
  {
    q: "7. Are the reported energy figures physical millijoules?",
    a: "No. The energy values are analytical relative units based on relative power ratios motivated by sensor datasheets (PPG optical acquisition = 50×, ACC = 10×, EDA = 5×, TEMP = 5×) and computational complexity for shared preprocessing nodes (FIR filter = 15×, peak detection = 20×, FFT = 15×). Calibrating these analytical weights against physical current probe measurements on an ARM Cortex-M microcontroller is an explicit deliverable of Stage 2 (P11).",
    category: "Energy Model",
    keyPoint: "Analytical relative units, not physical mJ. Hardware calibration is planned for Stage 2."
  },
  {
    q: "8. Does κ = 0.0917 indicate that mRMR 10% is ready for clinical deployment?",
    a: "No. κ = 0.0917 represents positive chance-corrected agreement, but it remains modest. The scientific significance of this result is comparative: using only 4 features and 28.00 relative energy (~10% budget), mRMR 10% reduced Total Sleep Time MAE to 31.5 minutes—a 67.8% error reduction relative to the full set (97.8 minutes). It confirms that compact subsets are viable, establishing the empirical foundation for our Stage 2 search.",
    category: "Empirical Results",
    keyPoint: "Modest agreement, but strong comparative evidence: 4 features beat 40 while cutting TST error by 67.8%."
  },
  {
    q: "9. Why did the ACC-Only baseline yield negative kappa (−0.0106)?",
    a: "Accelerometry measures physical movement. During quiet wakefulness, a participant lying still produces near-zero movement variance, appearing identical to deep or core sleep. In a 3-class model evaluated with balanced class weights, motion alone cannot resolve quiet wakefulness from calm sleep, yielding agreement slightly below chance expectations. This motivates the necessity of cardiac PPG sensing to disambiguate resting states.",
    category: "Sensors & Physiology",
    keyPoint: "Motionlessness cannot distinguish quiet wakefulness from calm sleep; PPG cardiac signals are required."
  },
  {
    q: "10. Why is NSGA-II required if mRMR 10% already yielded low Total Sleep Time error?",
    a: "Because different configurations optimize different objectives. In Table 5.1: Random 25% achieved the highest Cohen's kappa (0.1631) but had a TST MAE of 60.2 minutes; mRMR 50% achieved the highest Macro-F1 (0.4028) at 140.16 energy; mRMR 10% achieved the lowest TST MAE (31.5 minutes) at 28.00 energy. No single baseline dominates across all three metrics. NSGA-II is required to identify the non-dominated Pareto frontier.",
    category: "Multi-Objective Optimization",
    keyPoint: "Different baselines win different metrics; NSGA-II charts the non-dominated Pareto trade-off curve."
  },
  {
    q: "11. What is the core scientific novelty of SleepEnergyMO?",
    a: "Existing wearable sleep studies either deploy deep neural networks with fixed continuous multi-sensor inputs or use naive additive feature selection (charging each feature independently). Our framework contributes: (1) a tri-objective formulation linking epoch kappa, whole-night clinical sleep architecture error, and energy; (2) a group-structured preprocessing DAG that charges shared sensor front-ends and filtering once per group; and (3) realistic hardware constraints (optical warm-up, dwell time, and SQI fallback).",
    category: "Novelty & Contributions",
    keyPoint: "Tri-objective formulation, group-structured preprocessing DAG, and hardware-constrained dynamic sensing."
  },
  {
    q: "12. What is the primary limitation of the Stage 1 report?",
    a: "The baseline benchmarks are evaluated on a single outer fold rather than nested 5-fold cross-validation, and the energy model uses analytical relative units rather than physically calibrated millijoules. While adequate for establishing feasibility, statistical confidence intervals and physical current calibration remain to be completed in Stage 2.",
    category: "Limitations",
    keyPoint: "Single outer fold evaluation and uncalibrated analytical energy units; both addressed in Stage 2."
  },
  {
    q: "13. Why was the primary classification task formulated as 3-class rather than 5-class?",
    a: "Our data audit revealed extreme class sparsity for stage N3 (slow-wave sleep): only 2,704 epochs (3.37% of valid epochs) existed across all 100 participants. Furthermore, only 34 of 100 subjects had ≥10 epochs of N3, and only 26 had ≥30 epochs. Attempting subject-grouped 5-class cross-validation would cause severe partition instability for minority classes. We made the decision a priori from cohort statistics to adopt 3-class staging (Wake, NREM, REM) for primary evaluation while retaining 5-class audit distributions.",
    category: "Methodology",
    keyPoint: "Formulation decision made a priori due to severe N3 sparsity (3.37% of epochs; 66/100 subjects have <10 epochs)."
  }
];

if (typeof module !== "undefined" && module.exports) {
  module.exports = {
    PROJECT_META,
    SENSOR_MODALITIES,
    DATASET_DISTRIBUTION,
    PHYSIOLOGICAL_DYNAMICS,
    FEATURE_REGISTRY,
    PREPROCESSING_NODES,
    BENCHMARK_RESULTS,
    STAGE2_ROADMAP,
    VIVA_QUESTIONS
  };
}
