#!/usr/bin/env python3
import cairo

def create_architecture_diagram(output_path):
    W, H = 1920, 1080
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surface)

    # Clean off-white background
    ctx.set_source_rgb(0.98, 0.98, 0.99)
    ctx.paint()

    # Color Palette
    C_HEADER_BG = (0.10, 0.20, 0.30)
    
    # 4 Pillar Themes
    PILLARS = [
        {
            "num": "01",
            "title": "DATA INGESTION & QUALITY CONTROL",
            "subtitle": "DREAMT Multisensor Cohort (100 Subjects)",
            "primary": (0.12, 0.44, 0.70),    # Blue
            "light": (0.93, 0.96, 1.00),
            "border": (0.70, 0.82, 0.94)
        },
        {
            "num": "02",
            "title": "PREPROCESSING & FEATURE REGISTRY",
            "subtitle": "Hierarchical Preprocessing DAG (40 Features)",
            "primary": (0.08, 0.52, 0.44),    # Teal
            "light": (0.92, 0.98, 0.96),
            "border": (0.68, 0.88, 0.82)
        },
        {
            "num": "03",
            "title": "ENERGY MODEL & OPTIMIZATION",
            "subtitle": "Group Costing & Multi-Objective Search",
            "primary": (0.38, 0.24, 0.62),    # Purple/Indigo
            "light": (0.96, 0.94, 0.99),
            "border": (0.82, 0.74, 0.92)
        },
        {
            "num": "04",
            "title": "ADAPTIVE SENSING CASCADE",
            "subtitle": "Dynamic Tiered Deployment & Guards",
            "primary": (0.78, 0.40, 0.12),    # Amber/Rust
            "light": (0.99, 0.95, 0.92),
            "border": (0.92, 0.80, 0.70)
        }
    ]

    # Helper: draw rounded rectangle
    def round_rect(x, y, w, h, r):
        ctx.new_path()
        ctx.arc(x + r, y + r, r, 3.14159, 1.5 * 3.14159)
        ctx.arc(x + w - r, y + r, r, 1.5 * 3.14159, 2.0 * 3.14159)
        ctx.arc(x + w - r, y + h - r, r, 0, 0.5 * 3.14159)
        ctx.arc(x + r, y + h - r, r, 0.5 * 3.14159, 3.14159)
        ctx.close_path()

    # Helper: draw card container
    def draw_card(x, y, w, h, bg, border, r=8):
        round_rect(x, y, w, h, r)
        ctx.set_source_rgb(*bg)
        ctx.fill_preserve()
        ctx.set_line_width(1.5)
        ctx.set_source_rgb(*border)
        ctx.stroke()

    # Top Diagram Title Banner
    round_rect(40, 25, W - 80, 72, 8)
    ctx.set_source_rgb(*C_HEADER_BG)
    ctx.fill()

    ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(23)
    ctx.set_source_rgb(1.0, 1.0, 1.0)
    ctx.move_to(65, 68)
    ctx.show_text("END-TO-END SYSTEM ARCHITECTURE: ENERGY-AWARE WEARABLE SLEEP STAGING")

    ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(14)
    ctx.set_source_rgb(0.85, 0.90, 0.95)
    ctx.move_to(W - 470, 68)
    ctx.show_text("Multisensor Ingestion  →  Optimization  →  Edge Cascade")

    # Layout dimensions for 4 columns
    top_y = 120
    col_w = 430
    gap_x = 18
    col_h = 925

    # Helper to draw key-value pairs without overlap
    def draw_kv_list(items, start_x, start_y, y_step, val_x_offset=190, fs_key=10.5, fs_val=10):
        cur_y = start_y
        for k, v in items:
            ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            ctx.set_font_size(fs_key)
            ctx.set_source_rgb(0.12, 0.12, 0.12)
            ctx.move_to(start_x, cur_y)
            ctx.show_text(k)
            
            ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
            ctx.set_font_size(fs_val)
            ctx.set_source_rgb(0.25, 0.25, 0.25)
            ctx.move_to(start_x + val_x_offset, cur_y)
            ctx.show_text(v)
            cur_y += y_step

    for i, p in enumerate(PILLARS):
        cx = 40 + i * (col_w + gap_x)
        
        # Pillar Outer Card
        draw_card(cx, top_y, col_w, col_h, (1.0, 1.0, 1.0), p["border"], r=10)

        # Pillar Header Box
        round_rect(cx, top_y, col_w, 75, 10)
        ctx.set_source_rgb(*p["primary"])
        ctx.fill()
        ctx.rectangle(cx, top_y + 65, col_w, 10)
        ctx.fill()

        # Step badge (01, 02...)
        round_rect(cx + 14, top_y + 14, 34, 46, 5)
        ctx.set_source_rgba(1.0, 1.0, 1.0, 0.25)
        ctx.fill()
        ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(18)
        ctx.set_source_rgb(1.0, 1.0, 1.0)
        ctx.move_to(cx + 20, top_y + 43)
        ctx.show_text(p["num"])

        # Pillar Titles
        ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(14)
        ctx.set_source_rgb(1.0, 1.0, 1.0)
        ctx.move_to(cx + 58, top_y + 35)
        ctx.show_text(p["title"])

        ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
        ctx.set_font_size(12)
        ctx.set_source_rgb(0.90, 0.94, 0.98)
        ctx.move_to(cx + 58, top_y + 55)
        ctx.show_text(p["subtitle"])

        # --- PILLAR 1: Data Ingestion & Quality Control ---
        if i == 0:
            # Box 1.1: Physical Sensing Input
            draw_card(cx + 12, top_y + 90, col_w - 24, 215, p["light"], p["border"])
            ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            ctx.set_font_size(13)
            ctx.set_source_rgb(*p["primary"])
            ctx.move_to(cx + 25, top_y + 115)
            ctx.show_text("Empatica E4 Wearable Signals")
            
            items_11 = [
                ("Optical PPG (BVP):", "64 Hz (Blood Volume Pulse)"),
                ("Triaxial ACC:", "32 Hz (±2g Dynamic Range)"),
                ("Electrodermal (EDA):", "4 Hz (Sympathetic Conductance)"),
                ("Skin Temperature:", "4 Hz (0.02°C Thermistor)"),
                ("PSG Gold Standard:", "Concurrent In-Lab Sleep Polygraph"),
                ("Epoch Resolution:", "AASM 30-Second Granularity")
            ]
            draw_kv_list(items_11, cx + 24, top_y + 142, 24, val_x_offset=150)

            # Box 1.2: Rigorous QC Audit Engine
            draw_card(cx + 12, top_y + 320, col_w - 24, 295, p["light"], p["border"])
            ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            ctx.set_font_size(13)
            ctx.set_source_rgb(*p["primary"])
            ctx.move_to(cx + 25, top_y + 345)
            ctx.show_text("QC Auditing & Harmonization Rules")

            qc_items = [
                ("Pre-Sleep (P) Analysis:", "100% Contiguity Verified"),
                ("Preparation Exclusion:", "25,751 P-Epochs Excluded"),
                ("Valid Sleep Retention:", "80,147 Nocturnal Epochs (75.6%)"),
                ("Preserved Wakefulness:", "20,126 True Wake Epochs (25.1%)"),
                ("Strict NaN Policy:", "Zero Silent Imputation Allowed"),
                ("Low-SQI Thresholding:", "SNR < 0 dB Flagged as NaN"),
                ("SQI Validity Rate:", "99.98% True Valid PRV Epochs"),
                ("Physiological IBI Filter:", "300–2000 ms Window (>50% Jump)")
            ]
            draw_kv_list(qc_items, cx + 24, top_y + 372, 25, val_x_offset=175)

            # Box 1.3: Cohort Sleep Imbalance Summary
            draw_card(cx + 12, top_y + 630, col_w - 24, 270, (0.97, 0.98, 1.00), p["border"])
            ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            ctx.set_font_size(13)
            ctx.set_source_rgb(*p["primary"])
            ctx.move_to(cx + 25, top_y + 658)
            ctx.show_text("AASM Stage Distribution (100 Patients)")

            imb_items = [
                ("Wake (Stage 0):", "20,126 epochs (25.11%)"),
                ("N1 Light (Stage 1):", "8,832 epochs (11.02%)"),
                ("N2 Light (Stage 2):", "40,077 epochs (50.01% - Dominant)"),
                ("N3 Deep (Stage 3):", "2,704 epochs (3.37% - Severe Minority!)"),
                ("REM Sleep (Stage 4):", "8,408 epochs (10.49%)"),
                ("Clinical Consequence:", "Requires Cohen's κ & Macro-F1"),
                ("Total Valid Cohort:", "80,147 Nocturnal Epochs")
            ]
            draw_kv_list(imb_items, cx + 24, top_y + 688, 25, val_x_offset=165)

        # --- PILLAR 2: Preprocessing & Feature Registry ---
        elif i == 1:
            # Box 2.1: Preprocessing DAG Nodes
            draw_card(cx + 12, top_y + 90, col_w - 24, 250, p["light"], p["border"])
            ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            ctx.set_font_size(13)
            ctx.set_source_rgb(*p["primary"])
            ctx.move_to(cx + 25, top_y + 115)
            ctx.show_text("Shared Digital Preprocessing DAG Nodes")

            dag_items = [
                ("Node 1: FIR Bandpass:", "0.5–5.0 Hz Butterworth (PPG)"),
                ("Node 2: Peak Detection:", "Systolic Adaptive Thresholding (IBI)"),
                ("Node 3: Interval Cleaning:", "Artifact Rejection (300–2000 ms)"),
                ("Node 4: Motion Filtering:", "Gravity Removal & ENMO Metric"),
                ("Node 5: Spectral FFT:", "ACC Power Spectral Density"),
                ("Node 6: EDA Decomposition:", "Tonic SCL & Phasic SCR Peaks"),
                ("Key Principle:", "Shared cost charged ONCE per group!")
            ]
            draw_kv_list(dag_items, cx + 24, top_y + 142, 25, val_x_offset=175)

            # Box 2.2: 40-Feature Multi-Modal Registry
            draw_card(cx + 12, top_y + 355, col_w - 24, 395, p["light"], p["border"])
            ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            ctx.set_font_size(13)
            ctx.set_source_rgb(*p["primary"])
            ctx.move_to(cx + 25, top_y + 380)
            ctx.show_text("Unified 40-Feature Registry (5 Domains)")

            feat_cats = [
                ("PPG Time-Domain (6):", "HR mean/std, IBI mean/std, RMSSD, pNN50"),
                ("PPG Frequency (4):", "VLF, LF, HF power, LF/HF balance ratio"),
                ("PPG Non-Linear (4):", "Poincaré SD1, SD2, Ratio, Sample Entropy"),
                ("PPG Morphology & SQI (6):", "Perfusion index, Amplitude, SNR, Kurtosis"),
                ("ACC Magnitude & ENMO (5):", "Mean, STD, Max, MAD, ENMO mean"),
                ("ACC Activity & Posture (5):", "Activity count, Zero crossings, Pitch, Roll"),
                ("ACC Spectral Dynamics (2):", "Dominant frequency, Spectral entropy"),
                ("Electrodermal Activity (4):", "EDA mean, STD, Drift slope, SCR peaks"),
                ("Skin Temperature (3):", "Mean temp, STD, Circadian cooling slope"),
                ("Cross-Sensor Coupling (1):", "ACC-BVP motion artifact correlation")
            ]
            y_it = top_y + 406
            for label, desc in feat_cats:
                ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
                ctx.set_font_size(10.5)
                ctx.set_source_rgb(0.12, 0.12, 0.12)
                ctx.move_to(cx + 22, y_it)
                ctx.show_text(label)
                ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
                ctx.set_font_size(10)
                ctx.set_source_rgb(0.30, 0.30, 0.30)
                ctx.move_to(cx + 22, y_it + 13)
                ctx.show_text(desc)
                y_it += 34

            # Box 2.3: Collinearity Pruning
            draw_card(cx + 12, top_y + 765, col_w - 24, 135, (0.95, 0.99, 0.97), p["border"])
            ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            ctx.set_font_size(12)
            ctx.set_source_rgb(*p["primary"])
            ctx.move_to(cx + 25, top_y + 790)
            ctx.show_text("Collinearity Pruning Targets (|r| ≥ 0.95)")

            collin = [
                ("RMSSD vs. SD1:", "|r| = 1.0000 (Mathematical Identity)"),
                ("IBI STD vs. SD2:", "|r| = 0.9608 (Poincaré Scatter Duplication)"),
                ("Pruning Impact:", "Eliminates duplicate energy with zero entropy loss")
            ]
            draw_kv_list(collin, cx + 24, top_y + 816, 24, val_x_offset=135)

        # --- PILLAR 3: Group-Structured Energy & Optimization ---
        elif i == 2:
            # Box 3.1: Group-Structured Energy Formulation
            draw_card(cx + 12, top_y + 90, col_w - 24, 250, p["light"], p["border"])
            ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            ctx.set_font_size(13)
            ctx.set_source_rgb(*p["primary"])
            ctx.move_to(cx + 25, top_y + 115)
            ctx.show_text("Group-Structured Analytical Energy Model")

            cost_items = [
                ("Sensor Acquisition Cost:", "PPG (50×), ACC (10×), EDA/TEMP (5×)"),
                ("Shared Digital Preprocessing:", "FIR (15×), Peak (20×), Cleaning (10×)"),
                ("Marginal Feature Extraction:", "Time PRV (1–2×), Non-linear (8×)"),
                ("Hardware State Transitions:", "Switching power penalties modeled"),
                ("Relative Energy Baseline:", "Stamped: RELATIVE UNITS, NOT mJ"),
                ("Full Feature Set Cost:", "281.76 Relative Energy Units"),
                ("10% Budget Selector Cost:", "28.00 Relative Units (10× Lower!)")
            ]
            draw_kv_list(cost_items, cx + 24, top_y + 142, 25, val_x_offset=195)

            # Box 3.2: Multi-Objective Pareto Formulation
            draw_card(cx + 12, top_y + 355, col_w - 24, 255, p["light"], p["border"])
            ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            ctx.set_font_size(13)
            ctx.set_source_rgb(*p["primary"])
            ctx.move_to(cx + 25, top_y + 380)
            ctx.show_text("3-Objective Optimization Formulation")

            obj_items = [
                ("Objective 1 (Staging Loss):", "O₁ = 1 − Cohen's κ (Chance-Corrected)"),
                ("Objective 2 (Sleep Arch):", "O₂ = Composite MAE across targets:"),
                ("  • Total Sleep Time (TST)", "Duration error in minutes"),
                ("  • Sleep Efficiency (SE)", "Time asleep / Time in bed (%)"),
                ("  • Architecture Metrics", "WASO, SOL, N3%, REM% Proportions"),
                ("Objective 3 (Total Energy):", "O₃ = Enight(S) [Group Structured]"),
                ("Optimization Algorithm:", "NSGA-II Non-Dominated Sorting Search")
            ]
            draw_kv_list(obj_items, cx + 24, top_y + 406, 24, val_x_offset=185)

            # Box 3.3: Leakage-Safe Subject-Grouped CV
            draw_card(cx + 12, top_y + 625, col_w - 24, 275, (0.97, 0.95, 1.00), p["border"])
            ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            ctx.set_font_size(13)
            ctx.set_source_rgb(*p["primary"])
            ctx.move_to(cx + 25, top_y + 652)
            ctx.show_text("Subject-Grouped Stratified CV Safeguards")

            leak_items = [
                ("Subject Isolation:", "Zero subject overlap across train/test"),
                ("Strict Feature Scoping:", "Normalization fit ONLY on train folds"),
                ("Zero Target Leakage:", "Runtime assertion guards enforced"),
                ("Empirical Discovery:", "Performance is NON-MONOTONIC!"),
                ("Full Set (40 Feats):", "κ = −0.0117, TST MAE = 97.8 min"),
                ("mRMR 10% (4 Feats):", "κ = +0.0917, TST MAE = 31.5 min!"),
                ("mRMR 50% (23 Feats):", "κ = +0.1445, Macro-F1 = 0.4028")
            ]
            draw_kv_list(leak_items, cx + 24, top_y + 680, 25, val_x_offset=165)

        # --- PILLAR 4: Adaptive Sensing Cascade ---
        elif i == 3:
            # Box 4.1: Multi-Tier Dynamic Sensing Architecture
            draw_card(cx + 12, top_y + 90, col_w - 24, 275, p["light"], p["border"])
            ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            ctx.set_font_size(13)
            ctx.set_source_rgb(*p["primary"])
            ctx.move_to(cx + 25, top_y + 115)
            ctx.show_text("Multi-Tier Dynamic Sensing Hierarchy")

            tiers = [
                ("TIER 0: ACC-Only (Minimal Energy)", "E ≈ 60 Units", "Continuous monitoring during quiescent, consolidated sleep"),
                ("TIER 1: ACC + Heart Rate (Medium)", "E ≈ 140 Units", "Triggered when uncertainty Δp < τ₁ during sleep transitions"),
                ("TIER 2: Full Multi-Modal (Max Fidelity)", "E ≈ 280 Units", "Deep HRV + EDA + TEMP for complex N3/REM ambiguity")
            ]
            y_it = top_y + 138
            for t_title, t_cost, t_desc in tiers:
                draw_card(cx + 20, y_it, col_w - 40, 62, (1.0, 1.0, 1.0), p["border"], r=5)
                ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
                ctx.set_font_size(11)
                ctx.set_source_rgb(*p["primary"])
                ctx.move_to(cx + 28, y_it + 22)
                ctx.show_text(t_title)
                
                ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
                ctx.set_font_size(10.5)
                ctx.set_source_rgb(0.2, 0.2, 0.2)
                ctx.move_to(cx + col_w - 145, y_it + 22)
                ctx.show_text(t_cost)

                ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
                ctx.set_font_size(9.8)
                ctx.set_source_rgb(0.35, 0.35, 0.35)
                ctx.move_to(cx + 28, y_it + 45)
                ctx.show_text(t_desc)
                y_it += 70

            # Box 4.2: Physical Embedded Hardware Constraints
            draw_card(cx + 12, top_y + 380, col_w - 24, 255, p["light"], p["border"])
            ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            ctx.set_font_size(13)
            ctx.set_source_rgb(*p["primary"])
            ctx.move_to(cx + 25, top_y + 405)
            ctx.show_text("Physical Operating Safeguards")

            guards = [
                ("Optical Warm-Up (Twarm):", "10–15 s delay for LED bias & AGC settling"),
                ("Warm-Up Action:", "Falls back to Tier 0 during optical startup"),
                ("Minimum Dwell (Tmin_on):", "5-minute sensor hold prevents chattering"),
                ("Switching Cost Guard:", "Eliminates high-frequency transition power"),
                ("Signal Quality Guard:", "Optical SNR < 0 dB triggers graceful fallback"),
                ("Fall-Back State:", "Instantly reverts to robust ACC-only inference"),
                ("Causality Compliance:", "Trailing windows only; zero future lookahead")
            ]
            draw_kv_list(guards, cx + 24, top_y + 433, 25, val_x_offset=175)

            # Box 4.3: Edge Target Deployment & Evaluation
            draw_card(cx + 12, top_y + 650, col_w - 24, 250, (0.99, 0.96, 0.94), p["border"])
            ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            ctx.set_font_size(13)
            ctx.set_source_rgb(*p["primary"])
            ctx.move_to(cx + 25, top_y + 678)
            ctx.show_text("Embedded Validation & Clinical Delivery")

            edge_items = [
                ("Target Microcontroller:", "ARM Cortex-M4 / M33 (Tens of MHz)"),
                ("Memory Budget:", "Strict < 256 KB SRAM footprint"),
                ("Hardware Profiling:", "Physical shunt current probe (mJ calibrated)"),
                ("Clinical Diagnostics:", "Bland-Altman 95% Agreement (TST, SE, WASO)"),
                ("Final Delivery Target:", "Multi-day battery life for ambulatory sleep tracking")
            ]
            draw_kv_list(edge_items, cx + 24, top_y + 708, 30, val_x_offset=165)

    # Inter-pillar flow arrows
    for i in range(3):
        ax = 40 + (i + 1) * col_w + i * gap_x
        ay = top_y + col_h / 2.0
        
        ctx.new_path()
        ctx.set_line_width(2.5)
        ctx.set_source_rgb(0.50, 0.55, 0.65)
        ctx.move_to(ax - 2, ay)
        ctx.line_to(ax + gap_x - 6, ay)
        ctx.stroke()
        
        ctx.new_path()
        ctx.move_to(ax + gap_x - 6, ay - 6)
        ctx.line_to(ax + gap_x, ay)
        ctx.line_to(ax + gap_x - 6, ay + 6)
        ctx.close_path()
        ctx.set_source_rgb(0.50, 0.55, 0.65)
        ctx.fill()

    surface.write_to_png(output_path)
    print(f"Architecture diagram written to: {output_path}")

if __name__ == "__main__":
    create_architecture_diagram("/home/shenoy/lab_projects/Syncthing/Code/Report/stageproject/images/architecture_diagram.png")
