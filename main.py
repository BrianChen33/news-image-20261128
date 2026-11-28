#!/usr/bin/env python3
"""news-image-20261128: one 1024x1024 PNG summing up Saturday 28 Nov 2026.

Renders at 2048x2048 and downscales to 1024x1024 with LANCZOS.
Deterministic: no network, no randomness, no timestamps in the image.
Run:  python3 main.py            (writes entry.png next to this file,
                                  or to $MAKEFUN_OUTPUT_DIR/entry.png)

v2 (2026-11-29): all GPT one-shot review fixes applied (verdict FIX FIRST).
- Facts: Kunar cause qualified; Taiwan names the nuclear-power referendum;
  floods caption drops the 34-dead-as-flood-toll framing; Russia keeps
  "Moscow claims" + "Ukrainian", drops "near-record"; Saudi attributed to
  the coalition; Gaza leads with Saturday's MSF suspension announcement;
  Kamchatka prints "13:15 UTC", no damage clause, not offshore; Greece is
  the Saturday-only brief (41 rescued, two bodies on Gavdos); Algeria
  prints municipal turnout 21.9% by 4 p.m. (never "24 million voted");
  Victoria "Coalition"; India "850-seat Lok Sabha"; Adobe label
  "U.S. RETAIL"; Brentford fixed ("Win 4-0 at Old Trafford"); cricket
  "at stumps"; Spain drops the polling clause.
- Rendering: para() FAILS LOUDLY on uncapped overflow (no silent line
  drop); per-row brief rules removed (rule ran through 3rd-line
  descenders); wrap/draw spacing unified (inter-word gap always measured
  with the preceding word's font); every brief shortened to one complete
  fact, usually 2 lines; place bold, repeated date small + muted.
- Illustrations: pencil rests on the desk; Taiwan silhouette widened,
  labels enlarged.
- Packaging: fonts load only from the vendored fonts/ dir; output-dir
  fallback prefers /output when the script dir is not writable.
"""
import os
import sys
from PIL import Image, ImageDraw, ImageFont

S = 2  # render scale: author in 1024-space, draw at 2048

BASE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(BASE, "fonts")

# ---------------------------------------------------------------- palette
BG      = (248, 244, 236)   # warm white
PANEL   = (241, 233, 218)   # hero panel tint
INK     = (25, 21, 18)      # near-black type
MUTED   = (107, 98, 87)     # grey-brown secondary text
RULE    = (207, 199, 180)   # faint rule
RED     = (140, 43, 35)     # Kunar accent
TEAL    = (15, 107, 92)     # Taiwan accent
BLUE    = (31, 90, 138)     # floods accent
DESK    = (122, 84, 52)     # desk wood
DESK_D  = (94, 62, 36)
PAPER   = (255, 253, 247)
WATER   = (58, 122, 168)
WATER_D = (38, 94, 138)
ROAD    = (96, 96, 96)

# ---------------------------------------------------------------- fonts
def font(name, size):
    path = os.path.join(FONTS, name)
    if not os.path.isfile(path):
        raise RuntimeError(f"vendored font missing: {path}")
    return ImageFont.truetype(path, size * S)

F_SERIF_B = lambda sz: font("DejaVuSerif-Bold.ttf", sz)
F_SANS    = lambda sz: font("DejaVuSans.ttf", sz)
F_SANS_B  = lambda sz: font("DejaVuSans-Bold.ttf", sz)

# ---------------------------------------------------------------- helpers
def sc(v):
    return int(round(v * S))

def line(draw, x1, y1, x2, y2, fill, width=1):
    draw.line([(sc(x1), sc(y1)), (sc(x2), sc(y2))], fill=fill, width=sc(width))

def rect(draw, x, y, w, h, fill=None, outline=None, width=1):
    draw.rectangle([sc(x), sc(y), sc(x + w), sc(y + h)], fill=fill,
                   outline=outline, width=sc(width))

def poly(draw, pts, fill=None, outline=None):
    draw.polygon([(sc(x), sc(y)) for x, y in pts], fill=fill, outline=outline)

def ellipse(draw, x, y, w, h, fill=None, outline=None):
    draw.ellipse([sc(x), sc(y), sc(x + w), sc(y + h)], fill=fill, outline=outline)

def text(draw, x, y, s, fnt, fill=INK, anchor="la"):
    draw.text((sc(x), sc(y)), s, font=fnt, fill=fill, anchor=anchor)

def wrap_words(draw, segments, max_w):
    """Greedy word wrap over [(txt, font, fill)] segments. Returns lines of
    [(word, font, fill)] lists, measured in 1024-space widths.

    The gap between two words is measured with the PRECEDING word's font,
    exactly as draw_lines advances it -- one rule for measuring and
    drawing, so the bold-label-to-regular-body transition cannot drift.
    """
    words = []
    for txt, fnt, fill in segments:
        for w in txt.split(" "):
            if w != "":
                words.append((w, fnt, fill))
    lines, cur, cur_w = [], [], 0.0
    prev_fnt = None
    for w, fnt, fill in words:
        ww = fnt.getlength(w) / S
        if not cur:
            add = ww
        else:
            add = ww + prev_fnt.getlength(" ") / S
        if cur and cur_w + add > max_w:
            lines.append(cur)
            cur, cur_w = [(w, fnt, fill)], ww
        else:
            cur.append((w, fnt, fill))
            cur_w += add
        prev_fnt = fnt
    if cur:
        lines.append(cur)
    return lines

def draw_lines(draw, x, y, lines, leading):
    for i, ln in enumerate(lines):
        cx = x
        for w, fnt, fill in ln:
            text(draw, cx, y + i * leading, w, fnt, fill=fill)
            # gap after this word uses THIS word's font == the preceding
            # word's font for the next word: same rule as wrap_words.
            cx += fnt.getlength(w) / S + fnt.getlength(" ") / S

def check_lines(lines, max_lines, label):
    """FAIL LOUDLY on uncapped overflow: never silently drop a line."""
    if len(lines) > max_lines:
        joined = " ".join(w for ln in lines for w, _, _ in ln)
        raise RuntimeError(
            f"OVERFLOW {label}: {len(lines)} uncapped lines "
            f"(max {max_lines}): {joined!r}")
    return len(lines)

def para(draw, x, y, width, segments, size, leading, max_lines=None,
         label=""):
    """Draw a mixed bold/regular paragraph. Returns lines used.
    Raises on uncapped overflow instead of truncating (v1 silently
    dropped the final word of two briefs)."""
    lines = wrap_words(draw, segments, width)
    if max_lines is not None:
        check_lines(lines, max_lines, label)
    draw_lines(draw, x, y, lines, leading)
    return len(lines)

DEBUG = os.environ.get("NEWS28_DEBUG") == "1"

# ---------------------------------------------------------------- content
# (place, body) -- every brief is one complete fact, usually 2 lines.
# Place bold, repeated date small + muted, body regular.
BRIEFS = [
    ("THE WORLD", [
        ("RUSSIA", "Moscow claims 1,246 Ukrainian drones downed."),
        ("SAUDI", "Coalition downs Riyadh-bound Houthi missile."),
        ("GAZA", "MSF suspends clinic; Friday strike killed two watchmen."),
        ("KAMCHATKA", "M6.7 quake 62 km from Yelizovo, 13:15 UTC."),
        ("ALBANIA", "Crowds demand Rama quit; tear gas, 30 hurt."),
        ("GREECE", "41 rescued, two bodies recovered on Gavdos."),
    ]),
    ("POLITICS", [
        ("VICTORIA", "Coalition ends Labor rule; Wilson to be premier."),
        ("INDIA", "Gandhi calls 850-seat Lok Sabha plan \u2018escape plan\u2019."),
        ("SPAIN", "Campaign falls silent before Sunday\u2019s vote."),
        ("ALGERIA", "Municipal turnout reaches 21.9% by 4 p.m."),
        ("ROME", "Thousands march past Colosseum against femicide."),
        ("MEXICO", "Albanese reaches Mexico after Costa Rica bars her."),
    ]),
    ("SPORT & MONEY", [
        ("BRENTFORD", "Wilson scores twice as Brentford win 4-0."),
        ("LEEDS", "Leeds beat Coventry 3-0; Longstaff scores twice."),
        ("DAVIS CUP", "Spain beat Britain 2-0 to reach Sunday\u2019s final."),
        ("FORMULA 1", "Russell on pole, 0.128s ahead of Antonelli."),
        ("CRICKET", "NZ make 356; India 116-6 at stumps on day two."),
        ("U.S. RETAIL", "Black Friday online sales hit $13.1bn, up 11%."),
    ]),
]

# ---------------------------------------------------------------- heroes
def draw_kunar(draw, x, y, w, h):
    """Hero 1: school blast. Kicker, headline, desk+book illustration, caption."""
    rect(draw, x, y, w, h, fill=PANEL, outline=RULE, width=1)
    px, py = x + 24, y + 18
    text(draw, px, py, "KUNAR, AFGHANISTAN  \u00b7  28 NOV", F_SANS_B(15), fill=RED)
    # headline, 2 lines
    hl = wrap_words(draw, [("School blast kills 10,", F_SERIF_B(34), INK),
                            ("wounds 110 in Kunar", F_SERIF_B(34), INK)], w - 48)
    check_lines(hl, 2, "hero kunar headline")
    draw_lines(draw, px, py + 26, hl, 40)
    hy = py + 26 + len(hl) * 40 + 12
    # illustration band: desk, open exercise book, pencil
    ix, iy, iw, ih = px, hy, w - 48, 110
    rect(draw, ix, iy, iw, ih, fill=(232, 222, 200))
    # desk
    rect(draw, ix + 40, iy + 72, iw - 80, 12, fill=DESK)
    rect(draw, ix + 52, iy + 84, 10, ih - 84, fill=DESK_D)
    rect(draw, ix + iw - 62, iy + 84, 10, ih - 84, fill=DESK_D)
    # open exercise book on the desk
    bx, by, bw, bh = ix + iw // 2 - 105, iy + 28, 210, 48
    poly(draw, [(bx, by + 8), (bx + bw // 2, by), (bx + bw // 2, by + bh),
                (bx, by + bh)], fill=PAPER, outline=(180, 170, 150))
    poly(draw, [(bx + bw // 2, by), (bx + bw, by + 8), (bx + bw, by + bh),
                (bx + bw // 2, by + bh)], fill=(247, 243, 233),
         outline=(180, 170, 150))
    for i in range(3):
        line(draw, bx + 14, by + 16 + i * 11, bx + bw // 2 - 14, by + 12 + i * 11,
             (150, 140, 125), 1)
        line(draw, bx + bw // 2 + 14, by + 12 + i * 11, bx + bw - 14,
             by + 16 + i * 11, (150, 140, 125), 1)
    # pencil resting ON the desk beside the book (bottom edge at desk top)
    poly(draw, [(bx + bw + 18, by + 36), (bx + bw + 62, by + 28),
                (bx + bw + 62, by + 36), (bx + bw + 18, by + 44)],
         fill=(214, 164, 60))
    poly(draw, [(bx + bw + 62, by + 28), (bx + bw + 74, by + 32),
                (bx + bw + 62, by + 36)], fill=(232, 205, 160))
    # caption, 2 lines (cause qualified; time dropped for the qualification)
    cy = iy + ih + 12
    cap = [("Most of the wounded are children. Blast appeared to start at "
            "a nearby depot for mining explosives.", F_SANS(18), INK)]
    n = para(draw, px, cy, w - 48, cap, 18, 22, max_lines=2,
             label="hero kunar caption")
    if DEBUG:
        print(f"hero kunar: headline {len(hl)} lines, caption {n} lines",
              file=sys.stderr)

def taiwan_shape(draw, ox, oy, scale=1.0):
    """Simplified Taiwan island outline (tall, leaning) with two dots.
    Widened silhouette (x * 1.5) and larger labels per review."""
    pts = [(0, 0), (21, 2), (30, 18), (24, 44), (30, 70), (18, 96),
           (6, 108), (-3, 92), (-9, 64), (-6, 36), (-12, 14)]
    pts = [(ox + px * scale, oy + py * scale) for px, py in pts]
    poly(draw, pts, fill=(206, 226, 214), outline=TEAL)
    # Taipei (north), Taichung (mid-west)
    tp = (ox + 9 * scale, oy + 10 * scale)
    tc = (ox - 3 * scale, oy + 52 * scale)
    ellipse(draw, tp[0] - 4, tp[1] - 4, 8, 8, fill=TEAL)
    ellipse(draw, tc[0] - 4, tc[1] - 4, 8, 8, fill=TEAL)
    text(draw, tp[0] + 8, tp[1] - 8, "Taipei", F_SANS_B(15), fill=INK)
    text(draw, tc[0] + 8, tc[1] - 8, "Taichung", F_SANS_B(15), fill=INK)

def draw_taiwan(draw, x, y, w, h):
    """Hero 2: Taiwan elections with two-dot locator.
    Headline spans the full panel width; caption left, locator right."""
    rect(draw, x, y, w, h, fill=PANEL, outline=RULE, width=1)
    px, py = x + 20, y + 12
    text(draw, px, py, "TAIWAN  \u00b7  28 NOV", F_SANS_B(14), fill=TEAL)
    hl = wrap_words(draw, [("DPP retakes Taichung; KMT holds Taipei",
                            F_SANS_B(24), INK)], 320)
    check_lines(hl, 2, "hero taiwan headline")
    draw_lines(draw, px, py + 20, hl, 28)
    cap = [("KMT 11, DPP 10 of 22. Nuclear-power referendum passes.",
            F_SANS(17), INK)]
    n = para(draw, px, py + 20 + len(hl) * 28 + 8, 300, cap, 17, 21,
             max_lines=2, label="hero taiwan caption")
    if DEBUG:
        print(f"hero taiwan: headline {len(hl)} lines, caption {n} lines",
              file=sys.stderr)
    taiwan_shape(draw, x + w - 118, y + 40, scale=1.0)

def draw_floods(draw, x, y, w, h):
    """Hero 3: Peru/Ecuador floods.
    Headline spans the full panel width; caption left, art right."""
    rect(draw, x, y, w, h, fill=PANEL, outline=RULE, width=1)
    px, py = x + 20, y + 12
    text(draw, px, py, "PERU & ECUADOR  \u00b7  28 NOV", F_SANS_B(14), fill=BLUE)
    hl = wrap_words(draw, [("Floods swamp Piura and the coast", F_SANS_B(24), INK)],
                    270)
    check_lines(hl, 2, "hero floods headline")
    draw_lines(draw, px, py + 20, hl, 28)
    cap = [("Overflowing rivers force rescues and evacuations.",
            F_SANS(17), INK)]
    n = para(draw, px, py + 20 + len(hl) * 28 + 8, 252, cap, 17, 21,
             max_lines=2, label="hero floods caption")
    if DEBUG:
        print(f"hero floods: headline {len(hl)} lines, caption {n} lines",
              file=sys.stderr)
    # illustration: submerged road, right side
    ix, iy, iw, ih = x + w - 158, y + 44, 140, h - 56
    rect(draw, ix, iy, iw, ih, fill=(214, 228, 236))
    # distant house roof poking out of water
    poly(draw, [(ix + 18, iy + 38), (ix + 52, iy + 16), (ix + 86, iy + 38)],
         fill=(150, 90, 70))
    rect(draw, ix + 26, iy + 38, 52, 14, fill=(196, 178, 150))
    # road band under water
    rect(draw, ix, iy + 56, iw, 26, fill=ROAD)
    line(draw, ix + 8, iy + 69, ix + 34, iy + 69, (240, 220, 90), 3)
    line(draw, ix + 52, iy + 69, ix + 78, iy + 69, (240, 220, 90), 3)
    line(draw, ix + 96, iy + 69, ix + 122, iy + 69, (240, 220, 90), 3)
    # water over the road with wave tops
    poly(draw, [(ix, iy + 48), (ix + 18, iy + 42), (ix + 36, iy + 50),
                (ix + 56, iy + 42), (ix + 76, iy + 50), (ix + 96, iy + 42),
                (ix + 118, iy + 50), (ix + iw, iy + 44), (ix + iw, ih + iy),
                (ix, ih + iy)], fill=WATER)
    poly(draw, [(ix, iy + 72), (ix + 22, iy + 66), (ix + 44, iy + 74),
                (ix + 70, iy + 66), (ix + 94, iy + 74), (ix + 118, iy + 66),
                (ix + iw, iy + 72), (ix + iw, ih + iy), (ix, ih + iy)],
         fill=WATER_D)

# ---------------------------------------------------------------- page
def render():
    img = Image.new("RGB", (sc(1024), sc(1024)), BG)
    d = ImageDraw.Draw(img)

    # masthead
    text(d, 28, 30, "World in Brief", F_SERIF_B(52))
    text(d, 996, 44, "Saturday  \u00b7  28 November 2026", F_SANS(21),
         fill=MUTED, anchor="ra")
    line(d, 28, 104, 996, 104, INK, 2)
    line(d, 28, 108, 996, 108, RULE, 1)

    # heroes: Kunar left (500x320), Taiwan + floods stacked right (452x152)
    draw_kunar(d, 28, 112, 500, 320)
    draw_taiwan(d, 544, 112, 452, 152)
    draw_floods(d, 544, 280, 452, 152)

    # briefs: three columns x six; no per-row rules (v1 rule at +68 px
    # ran through third-line descenders reaching +71 px)
    col_x = [28, 356, 684]
    col_w = 312
    head_y = 452
    for ci, (head, items) in enumerate(BRIEFS):
        x = col_x[ci]
        text(d, x, head_y, head, F_SANS_B(16), fill=INK)
        line(d, x, head_y + 26, x + col_w, head_y + 26, INK, 1)
        by = head_y + 38
        slot = 76
        for pi, (place, body) in enumerate(items):
            segs = [(place + " ", F_SANS_B(17), INK),
                    ("\u00b7 28 NOV ", F_SANS(12), MUTED),
                    (body, F_SANS(17), INK)]
            n = para(d, x, by, col_w, segs, 17, 21, max_lines=3,
                     label=f"brief {head}/{place}")
            if DEBUG:
                print(f"brief {head}/{place}: {n} lines", file=sys.stderr)
            by += slot

    # footer
    line(d, 28, 958, 996, 958, RULE, 1)
    text(d, 28, 970, "28 Nov edition  \u00b7  Events and new reports from Saturday.",
         F_SANS(17), fill=MUTED)
    text(d, 996, 970, "Sources: AP, Reuters, BBC, Al Jazeera, AFP, USGS",
         F_SANS(15), fill=MUTED, anchor="ra")

    return img.resize((1024, 1024), Image.LANCZOS)

def resolve_out_dir():
    """$MAKEFUN_OUTPUT_DIR wins. Otherwise the script dir if writable;
    else /output (the competition runner writes /output/entry.png and
    the repo may be read-only)."""
    env = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if env:
        return env
    if os.access(BASE, os.W_OK):
        return BASE
    return "/output"

def main():
    out_dir = resolve_out_dir()
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, "entry.png")
    render().save(out, format="PNG")
    print(out)

if __name__ == "__main__":
    main()
