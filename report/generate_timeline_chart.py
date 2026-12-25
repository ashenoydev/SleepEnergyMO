#!/usr/bin/env python3
import cairo

def create_timeline_chart(output_path):
    W, H = 1800, 950
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surface)

    # Background
    ctx.set_source_rgb(1.0, 1.0, 1.0)
    ctx.paint()

    # Colors matching reference
    DARK_BLUE = (0.09, 0.18, 0.25)      # #172e40
    WARM_BROWN = (0.64, 0.44, 0.28)     # #a37047
    BAR_OCHRE = (0.86, 0.61, 0.35)      # #dba05a
    BAR_DARK = (0.11, 0.22, 0.28)       # #1c3847
    GRID_LINE = (0.80, 0.80, 0.80)      # #cccccc
    TEXT_DARK = (0.12, 0.12, 0.12)

    # 1. Header: Project Title on Left
    ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(24)
    ctx.set_source_rgb(*TEXT_DARK)
    
    title_lines = [
        "PROJECT -",
        "ENERGY-AWARE WEARABLE",
        "SLEEP STAGING"
    ]
    y_text = 68
    for line in title_lines:
        ctx.move_to(50, y_text)
        ctx.show_text(line)
        y_text += 32

    # 2. Header: Chevrons on Right
    grid_left = 440
    grid_right = 1740
    grid_width = grid_right - grid_left
    
    phase_w = grid_width / 4.0  # 325 px each
    chevron_h = 62
    chevron_y = 55
    arrow_depth = 28

    phases = [
        ("Phase 1 (Aug-Oct)", DARK_BLUE),
        ("Phase 2 (Oct- Jan)", WARM_BROWN),
        ("Phase 3 (Jan - Apr)", DARK_BLUE),
        ("Phase 4 (Apr - Jun)", WARM_BROWN),
    ]

    for i, (p_text, p_col) in enumerate(phases):
        x0 = grid_left + i * phase_w
        x1 = x0 + phase_w
        
        ctx.new_path()
        if i == 0:
            ctx.move_to(x0 + 8, chevron_y)
            ctx.line_to(x1 - arrow_depth, chevron_y)
            ctx.line_to(x1, chevron_y + chevron_h / 2.0)
            ctx.line_to(x1 - arrow_depth, chevron_y + chevron_h)
            ctx.line_to(x0 + 8, chevron_y + chevron_h)
            ctx.curve_to(x0, chevron_y + chevron_h, x0, chevron_y, x0 + 8, chevron_y)
        else:
            prev_x1 = x0
            ctx.move_to(prev_x1 - arrow_depth + 4, chevron_y)
            ctx.line_to(x1 - arrow_depth, chevron_y)
            ctx.line_to(x1, chevron_y + chevron_h / 2.0)
            ctx.line_to(x1 - arrow_depth, chevron_y + chevron_h)
            ctx.line_to(prev_x1 - arrow_depth + 4, chevron_y + chevron_h)
            ctx.line_to(prev_x1 + 4, chevron_y + chevron_h / 2.0)
            ctx.close_path()

        ctx.set_source_rgb(*p_col)
        ctx.fill()

        # Phase Text
        ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(18)
        ctx.set_source_rgb(1.0, 1.0, 1.0)
        ext = ctx.text_extents(p_text)
        text_cx = x0 + phase_w / 2.0 - (arrow_depth / 4.0 if i > 0 else 0)
        ctx.move_to(text_cx - ext.width / 2.0, chevron_y + chevron_h / 2.0 + ext.height / 2.0 - 2)
        ctx.show_text(p_text)

    # 3. Main Grid Layout
    grid_top = 175
    grid_bottom = 875
    grid_height = grid_bottom - grid_top
    
    # 3 Categories
    row_height = grid_height / 3.0  # 233.3 px each
    row_y0 = grid_top
    row_y1 = grid_top + row_height
    row_y2 = grid_top + 2 * row_height
    row_y3 = grid_bottom

    # Category Labels on the Left
    categories = [
        ("Research proposal", row_y0, row_y1),
        ("Practical\nImplementation", row_y1, row_y2),
        ("Qualitative\nAssessment", row_y2, row_y3)
    ]

    for cat_text, cy_top, cy_bot in categories:
        ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(24)
        ctx.set_source_rgb(*TEXT_DARK)
        
        lines = cat_text.split("\n")
        total_text_h = len(lines) * 34
        cur_y = (cy_top + cy_bot) / 2.0 - total_text_h / 2.0 + 24
        for line in lines:
            ctx.move_to(50, cur_y)
            ctx.show_text(line)
            cur_y += 34

    # Draw Outer Grid & Horizontal Dividers
    ctx.set_line_width(2.0)
    ctx.set_source_rgb(*GRID_LINE)
    ctx.rectangle(grid_left, grid_top, grid_width, grid_height)
    ctx.stroke()

    for y in [row_y1, row_y2]:
        ctx.move_to(grid_left, y)
        ctx.line_to(grid_right, y)
        ctx.stroke()

    # Draw Vertical Grid Dividers (for the 4 quarters)
    ctx.set_line_width(1.5)
    for i in range(1, 4):
        x = grid_left + i * phase_w
        ctx.move_to(x, grid_top)
        ctx.line_to(x, grid_bottom)
        ctx.stroke()

    # 4. Helper function for drawing rounded bars with text
    def draw_bar(t_start, t_end, y, h, text, color, font_size=15):
        bx = grid_left + t_start * grid_width
        bw = (t_end - t_start) * grid_width
        
        # Rounded rectangle
        r = 2.0
        ctx.new_path()
        ctx.rectangle(bx, y, bw, h)
        ctx.set_source_rgb(*color)
        ctx.fill()
        
        # Center text inside bar
        ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        
        # Adjust font size if text is too wide for bar
        cur_fs = font_size
        while cur_fs > 9:
            ctx.set_font_size(cur_fs)
            ext = ctx.text_extents(text)
            if ext.width <= bw - 14:
                break
            cur_fs -= 1
            
        ctx.set_source_rgb(1.0, 1.0, 1.0)
        ext = ctx.text_extents(text)
        ctx.move_to(bx + (bw - ext.width) / 2.0, y + (h + ext.height) / 2.0 - 2)
        ctx.show_text(text)

    bar_h = 44

    # --- ROW 1: Research proposal ---
    # Bar 1: Literature Review (Spans Phase 1 across into Phase 3)
    draw_bar(0.005, 0.740, row_y0 + 15, bar_h, "Literature Review", BAR_OCHRE, 16)
    
    # Bar 2: Project Topic Selection
    draw_bar(0.005, 0.245, row_y0 + 74, bar_h, "Project Topic Selection", BAR_DARK, 15)
    
    # Bar 3: Data Collection & Setup
    draw_bar(0.248, 0.495, row_y0 + 133, bar_h, "Data Collection & Setup", BAR_OCHRE, 15)

    # --- ROW 2: Practical Implementation ---
    # Bar 4: Implement Existing System / Baseline
    draw_bar(0.380, 0.700, row_y1 + 18, bar_h, "Implement Existing System", BAR_DARK, 15)
    
    # Bar 5: Report Drafting & Refining (Long bar through end)
    draw_bar(0.465, 0.995, row_y1 + 77, bar_h, "Report Drafting & Refining", BAR_OCHRE, 16)
    
    # Bar 6: Rephrase Problem Statement & Objectives
    draw_bar(0.505, 0.835, row_y1 + 136, bar_h, "Rephrase Problem Statement & Objectives", BAR_DARK, 13)

    # --- ROW 3: Qualitative Assessment ---
    # Bar 7: Implement Objectives, Rephrase Project Title
    draw_bar(0.520, 0.885, row_y2 + 20, bar_h, "Implement Objectives, Rephrase Project Title", BAR_OCHRE, 13)
    
    # Bar 8: Refine code work/ Limitations & Future Scope
    draw_bar(0.660, 0.965, row_y2 + 82, bar_h, "Refine code work/ Limitations & Future Scope", BAR_DARK, 13)
    
    # Bar 9: Paper Publication
    draw_bar(0.810, 0.995, row_y2 + 144, bar_h, "Paper Publication", BAR_OCHRE, 14)

    surface.write_to_png(output_path)
    print(f"Predicted Timeline Chart written to: {output_path}")

if __name__ == "__main__":
    create_timeline_chart("/home/shenoy/lab_projects/Syncthing/Code/Report/stageproject/images/predicted_timeline_chart.png")
