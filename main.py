import argparse
import csv
import io
import os
import sys
import math
from PIL import Image
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.lib.utils import ImageReader
from reportlab.lib import colors
from svglib.svglib import svg2rlg
from reportlab.graphics import renderPDF

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))

TWEMOJI_SVG = os.path.join(PROJECT_DIR, "vendor", "twemoji", "assets", "svg")

ICON_SVG = {
    "Seafood": os.path.join(TWEMOJI_SVG, "1f41f.svg"),
    "Pork": os.path.join(TWEMOJI_SVG, "1f416.svg"),
    "Chicken": os.path.join(TWEMOJI_SVG, "1f357.svg"),
    "Steak": os.path.join(TWEMOJI_SVG, "1f969.svg"),
    "Tacos": os.path.join(TWEMOJI_SVG, "1f32e.svg"),
    "Burgers": os.path.join(TWEMOJI_SVG, "1f354.svg"),
    "Sandwiches": os.path.join(TWEMOJI_SVG, "1f96a.svg"),
    "Pizza": os.path.join(TWEMOJI_SVG, "1f355.svg"),
    "Pasta": os.path.join(TWEMOJI_SVG, "1f35d.svg"),
    "Stir-Fry": os.path.join(TWEMOJI_SVG, "1f961.svg"),
    "Soup": os.path.join(TWEMOJI_SVG, "1f372.svg"),
    "Rice": os.path.join(TWEMOJI_SVG, "1f35a.svg"),
    "BBQ": os.path.join(TWEMOJI_SVG, "1f356.svg"),
    "Vegetables": os.path.join(TWEMOJI_SVG, "1f966.svg"),
    "Popcorn": os.path.join(TWEMOJI_SVG, "1f37f.svg"),
    "Mushrooms": os.path.join(TWEMOJI_SVG, "1f344.svg"),
    "Baking": os.path.join(TWEMOJI_SVG, "1f9c1.svg"),
    "Hot Cocoa": os.path.join(TWEMOJI_SVG, "2615.svg"),
}

CATEGORY_COLORS = {
    "Seafood": (64, 180, 190),
    "Pork": (236, 140, 170),
    "Steak": (200, 70, 70),
    "Chicken": (245, 200, 90),
    "Vegetables": (70, 150, 90),
    "Pasta": (255, 170, 110),
    "Baking": (205, 170, 230),
    "Hot Cocoa": (140, 105, 85),
}

UTILITY_COLOR = (170, 215, 180)

SILVER_RING = (200, 205, 212)
CUTLINE = (0, 0, 0)

SVG_CACHE = {}

def rl_color(rgb, alpha=1.0):
    return colors.Color(rgb[0] / 255.0, rgb[1] / 255.0, rgb[2] / 255.0, alpha=alpha)

def load_rows_csv(path):
    rows = []
    try:
        with open(path, "r", encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            fieldnames = reader.fieldnames or []
            if not fieldnames:
                return rows

            lower_to_actual = {fn.strip().lower(): fn for fn in fieldnames if fn is not None}

            with open("debug_load.txt", "w", encoding="utf-8") as dbg:
                dbg.write(f"fieldnames: {fieldnames}\n")
                dbg.write(f"lower_fields: {[fn.lower() for fn in fieldnames]}\n")

            if "icons" in lower_to_actual:
                icons_key = lower_to_actual["icons"]
                spice_key = lower_to_actual.get("spice", fieldnames[0])

                for r in reader:
                    spice = (r.get(spice_key) or "").strip()
                    icons = (r.get(icons_key) or "").strip()
                    if not icons:
                        continue
                    parts = [p.strip() for p in icons.split("|") if p.strip()]
                    if not parts:
                        continue
                    rows.append((spice, parts))
                return rows

            spice_col = lower_to_actual.get("spice", fieldnames[0])
            category_cols = [fn for fn in fieldnames if fn != spice_col]

            for r in reader:
                spice = (r.get(spice_col) or "").strip()
                parts = []
                for cat in category_cols:
                    val = (r.get(cat) or "").strip()
                    if not val:
                        continue
                    v = val.lower()
                    if v in ("x", "true", "1", "yes", "y"):
                        parts.append(cat)
                if parts:
                    rows.append((spice, parts))

    except Exception as e:
        print(f"Error in load_rows_csv: {e}")
        import traceback
        traceback.print_exc()

    return rows

def icon_positions(cx, cy, radius, n):
    r = radius
    if n <= 1:
        return [(cx, cy)]
    if n == 2:
        dx = r * 0.38
        return [(cx - dx, cy), (cx + dx, cy)]
    if n == 3:
        dx = r * 0.40
        dy = r * 0.26
        return [(cx, cy + dy), (cx - dx, cy - dy), (cx + dx, cy - dy)]
    # 4 icons: tighter grid
    dx = r * 0.32
    dy = r * 0.32
    return [(cx - dx, cy + dy), (cx + dx, cy + dy), (cx - dx, cy - dy), (cx + dx, cy - dy)]

def colors_for_categories(cats):
    out = []
    for cat in cats:
        c = CATEGORY_COLORS.get(cat)
        if c is not None:
            out.append(c)
    if not out:
        out = [UTILITY_COLOR]
    uniq = []
    for c in out:
        if c not in uniq:
            uniq.append(c)
    return uniq[:3]

def clamp(v):
    if v < 0:
        return 0
    if v > 255:
        return 255
    return v

def mix(c0, c1, t):
    return (
        clamp(int(c0[0] + (c1[0] - c0[0]) * t)),
        clamp(int(c0[1] + (c1[1] - c0[1]) * t)),
        clamp(int(c0[2] + (c1[2] - c0[2]) * t)),
    )

def lighten(c, amt):
    return (
        clamp(int(c[0] + (255 - c[0]) * amt)),
        clamp(int(c[1] + (255 - c[1]) * amt)),
        clamp(int(c[2] + (255 - c[2]) * amt)),
    )

def make_gradient_png(width_px, height_px, stops):
    if not stops:
        stops = [UTILITY_COLOR]

    img = Image.new("RGB", (width_px, height_px))
    px = img.load()

    cx = (width_px - 1) / 2.0
    cy = (height_px - 1) / 2.0
    maxd = (cx * cx + cy * cy) ** 0.5

    n = len(stops)

    for y in range(height_px):
        dy = y - cy
        for x in range(width_px):
            dx = x - cx
            d = (dx * dx + dy * dy) ** 0.5
            r = min(1.0, d / maxd)

            angle = (math.atan2(dy, dx) + math.pi) / (2 * math.pi)
            pos = angle * n
            i0 = int(pos) % n
            i1 = (i0 + 1) % n
            t = pos - int(pos)

            base = mix(stops[i0], stops[i1], t)

            center = lighten(base, 0.40)
            edge = mix(base, (0, 0, 0), 0.10)

            c = mix(center, edge, r * r)
            px[x, y] = c

    return img

def draw_filled_circle(c, cx, cy, radius, stops, dpi=220):
    d_in = (radius * 2) / inch
    px = max(64, int(d_in * dpi))
    img = make_gradient_png(px, px, stops)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)

    fill_radius = radius - max(0.4, radius * 0.015)

    c.saveState()
    path = c.beginPath()
    path.circle(cx, cy, fill_radius)
    c.clipPath(path, stroke=0, fill=0)
    c.drawImage(ImageReader(buf), cx - radius, cy - radius, width=radius * 2, height=radius * 2, mask="auto")
    c.restoreState()

def draw_icon_badge(c, cx, cy, size):
    r = size * 0.66
    c.saveState()
    c.setFillColor(rl_color((255, 255, 255), alpha=0.70))
    c.setStrokeColor(rl_color((255, 255, 255), alpha=0.22))
    c.setLineWidth(max(0.6, size * 0.06))
    c.circle(cx, cy, r, stroke=1, fill=1)
    c.restoreState()

def get_svg_drawing(path):
    d = SVG_CACHE.get(path)
    if d is not None:
        return d
    d = svg2rlg(path)
    SVG_CACHE[path] = d
    return d

def draw_svg_icon(c, path, cx, cy, size):
    if not os.path.exists(path):
        return
    d = get_svg_drawing(path)
    w = d.width or 1
    h = d.height or 1
    scale = size / max(w, h)

    c.saveState()
    c.translate(cx - (w * scale) / 2, cy - (h * scale) / 2)
    c.scale(scale, scale)
    renderPDF.draw(d, c, 0, 0)
    c.restoreState()

def avery_22612_centers(page_w, page_h, left_margin_in, top_margin_in, h_pitch_in, v_pitch_in, label_diameter_in, x_offset_in, y_offset_in):
    cols = 3
    rows = 4
    left = (left_margin_in + x_offset_in) * inch
    top = (top_margin_in + y_offset_in) * inch
    pitch_x = h_pitch_in * inch
    pitch_y = v_pitch_in * inch
    d = label_diameter_in * inch

    centers = []
    for r in range(rows):
        for c in range(cols):
            cx = left + c * pitch_x + d / 2
            cy = page_h - (top + r * pitch_y + d / 2)
            centers.append((cx, cy))
    return centers

def make_pdf(
    data_rows,
    out_path,
    content_diameter_in,
    show_cut_lines=True,
    template="grid",
    margin_in=0.35,
    gap_in=0.18,
    avery_left_margin_in=0.625,
    avery_top_margin_in=0.625,
    avery_h_pitch_in=2.625,
    avery_v_pitch_in=2.5833333333,
    avery_label_diameter_in=2.0,
    x_offset_in=0.0,
    y_offset_in=0.0,
    show_label_outline=False,
):
    w, h = letter
    d = content_diameter_in * inch

    c = canvas.Canvas(out_path, pagesize=letter)

    if template == "avery22612":
        centers = avery_22612_centers(
            w,
            h,
            left_margin_in=avery_left_margin_in,
            top_margin_in=avery_top_margin_in,
            h_pitch_in=avery_h_pitch_in,
            v_pitch_in=avery_v_pitch_in,
            label_diameter_in=avery_label_diameter_in,
            x_offset_in=x_offset_in,
            y_offset_in=y_offset_in,
        )
        per_page = len(centers)
    else:
        margin = margin_in * inch
        gap = gap_in * inch

        usable_w = w - 2 * margin
        usable_h = h - 2 * margin
        step = d + gap
        cols = int((usable_w + gap) // step)
        rows_n = int((usable_h + gap) // step)
        per_page = max(1, cols * rows_n)

    i = 0
    while i < len(data_rows):
        page = data_rows[i:i + per_page]

        if template == "avery22612":
            page_centers = centers
        else:
            margin = margin_in * inch
            gap = gap_in * inch
            usable_w = w - 2 * margin
            usable_h = h - 2 * margin
            step = d + gap
            cols = int((usable_w + gap) // step)
            start_x = margin + (usable_w - (cols * d + (cols - 1) * gap)) / 2 + d / 2
            start_y = margin + (usable_h - (((per_page + cols - 1) // cols) * d + (((per_page + cols - 1) // cols) - 1) * gap)) / 2 + d / 2

            page_centers = []
            for idx in range(len(page)):
                rr = idx // cols
                cc = idx % cols
                cx = start_x + cc * step
                cy = h - (start_y + rr * step)
                page_centers.append((cx, cy))

        for (cx, cy), (_, cats) in zip(page_centers, page):
            radius = d / 2

            stops = colors_for_categories(cats)
            draw_filled_circle(c, cx, cy, radius, stops)

            ring_width = max(1.6, radius * 0.085)
            ring_inset = max(0.3, radius * 0.01)
            c.setLineWidth(ring_width)
            c.setStrokeColor(rl_color(SILVER_RING, alpha=0.95))
            c.circle(cx, cy, radius - ring_inset)

            if show_cut_lines:
                c.setLineWidth(0.6)
                c.setStrokeColor(rl_color(CUTLINE, alpha=0.18))
                c.circle(cx, cy, radius)

            if template == "avery22612" and show_label_outline:
                label_r = (avery_label_diameter_in * inch) / 2
                c.setLineWidth(0.6)
                c.setStrokeColor(rl_color((120, 120, 120), alpha=0.18))
                c.circle(cx, cy, label_r)

            icons = []
            for cat in cats:
                p = ICON_SVG.get(cat)
                if p:
                    icons.append(p)
            icons = icons[:4]
            if not icons:
                continue

            n = len(icons)
            pts = icon_positions(cx, cy, radius, n)

            # Scale icons smaller when there are multiple, to prevent overlap
            if n == 1:
                scale = 0.90
            elif n == 2:
                scale = 0.55
            elif n == 3:
                scale = 0.48
            else:
                scale = 0.45
            base_size = radius * scale
            base_size = max(12, min(base_size, 36))

            for (x, y), path in zip(pts, icons):
                draw_icon_badge(c, x, y, base_size)
                draw_svg_icon(c, path, x, y, base_size)

        c.showPage()
        i += per_page

    c.save()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True, help="CSV with columns: spice, icons (pipe-separated categories)")
    ap.add_argument("--mode", choices=["small", "large"], required=True)
    ap.add_argument("--out", default=None)
    ap.add_argument("--no-cut-lines", action="store_true")

    ap.add_argument("--template", choices=["grid", "avery22612"], default="grid")
    ap.add_argument("--content-diameter-in", type=float, default=None)

    ap.add_argument("--x-offset-in", type=float, default=0.0)
    ap.add_argument("--y-offset-in", type=float, default=0.0)

    ap.add_argument("--avery-left-margin-in", type=float, default=0.5)
    ap.add_argument("--avery-top-margin-in", type=float, default=0.5625)
    ap.add_argument("--avery-h-pitch-in", type=float, default=2.75)
    ap.add_argument("--avery-v-pitch-in", type=float, default=2.625)
    ap.add_argument("--avery-label-diameter-in", type=float, default=2.0)
    ap.add_argument("--show-label-outline", action="store_true")

    if len(sys.argv) == 1:
        args = argparse.Namespace(
            input="spices_icons.csv",
            mode="large",
            out=None,
            no_cut_lines=False,
            template="avery22612",
            content_diameter_in=2.0,     # Full 2in sticker artwork size
            x_offset_in=0.0,
            y_offset_in=0.0,
            avery_left_margin_in=0.625,
            avery_top_margin_in=0.625,
            avery_h_pitch_in=2.625,
            avery_v_pitch_in=2.5833333333,
            avery_label_diameter_in=2.0, # physical Avery label size (DO NOT CHANGE)
            show_label_outline=False,
        )

    else:
        args = ap.parse_args()

    rows = load_rows_csv(args.input)
    if not rows:
        raise SystemExit("No rows found. Make sure your CSV has 'icons' values.")

    if args.mode == "small":
        default_content_diameter = 1.05
        default_out = "stickers_small_1in.pdf"
    else:
        default_content_diameter = 2.0
        default_out = "stickers_large_2in.pdf"

    if args.template == "avery22612":
        content_diameter_in = args.content_diameter_in if args.content_diameter_in is not None else args.avery_label_diameter_in
    else:
        content_diameter_in = args.content_diameter_in if args.content_diameter_in is not None else default_content_diameter

    out_path = args.out or default_out

    make_pdf(
        data_rows=rows,
        out_path=out_path,
        content_diameter_in=content_diameter_in,
        show_cut_lines=(not args.no_cut_lines),
        template=args.template,
        avery_left_margin_in=args.avery_left_margin_in,
        avery_top_margin_in=args.avery_top_margin_in,
        avery_h_pitch_in=args.avery_h_pitch_in,
        avery_v_pitch_in=args.avery_v_pitch_in,
        avery_label_diameter_in=args.avery_label_diameter_in,
        x_offset_in=args.x_offset_in,
        y_offset_in=args.y_offset_in,
        show_label_outline=args.show_label_outline,
    )

    print(f"Wrote: {out_path}")

if __name__ == "__main__":
    main()
