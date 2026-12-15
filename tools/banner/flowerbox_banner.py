#!/usr/bin/env python3
"""Draw docs/flowerbox.svg, the README banner: a white flowerbox of smiling
daisies in a crayon picture-book style. See docs/banners.md.

Usage: python3 tools/banner/flowerbox_banner.py docs/flowerbox.svg"""
import math, random, sys

random.seed(7)
W, H = 1200, 400
INK = "#5b4170"      # outline colour (plum, not black)
out = []
a = out.append

a(f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="A white flowerbox full of smiling daisies">
<title>flowerbox</title>
<defs>
  <filter id="crayon" x="-5%" y="-5%" width="110%" height="110%">
    <feTurbulence type="fractalNoise" baseFrequency="0.035" numOctaves="2" seed="3" result="n"/>
    <feDisplacementMap in="SourceGraphic" in2="n" scale="3.5" xChannelSelector="R" yChannelSelector="G"/>
  </filter>
  <filter id="grain" x="0" y="0" width="100%" height="100%">
    <feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="1" seed="9" result="g"/>
    <feColorMatrix in="g" type="matrix" values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 -1.2 0.9" result="m"/>
    <feComposite in="SourceGraphic" in2="m" operator="in"/>
  </filter>
  <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#bfe6f7"/>
    <stop offset="0.6" stop-color="#e3f4f2"/>
    <stop offset="1" stop-color="#fbf6d8"/>
  </linearGradient>
  <pattern id="dotsBack" width="34" height="30" patternUnits="userSpaceOnUse">
    <ellipse cx="8" cy="8" rx="5" ry="4" fill="#c4e6b0"/>
    <ellipse cx="25" cy="23" rx="4" ry="3.5" fill="#c4e6b0"/>
  </pattern>
  <pattern id="dotsFront" width="46" height="36" patternUnits="userSpaceOnUse">
    <ellipse cx="11" cy="10" rx="7" ry="5" fill="#8fcf6b"/>
    <ellipse cx="34" cy="27" rx="5" ry="4" fill="#8fcf6b"/>
  </pattern>
  <pattern id="stripes" width="22" height="22" patternUnits="userSpaceOnUse" patternTransform="rotate(-35)">
    <rect width="10" height="22" fill="#fde9a6"/>
  </pattern>
  <radialGradient id="center" cx="0.4" cy="0.35" r="0.7">
    <stop offset="0" stop-color="#ffe97a"/>
    <stop offset="0.7" stop-color="#ffc93c"/>
    <stop offset="1" stop-color="#f7a72c"/>
  </radialGradient>
  <linearGradient id="boxShade" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#ffffff"/>
    <stop offset="1" stop-color="#e6e9f7"/>
  </linearGradient>
  <g id="petal">
    <ellipse cx="0" cy="-31" rx="11.5" ry="24" fill="#fff" stroke="{INK}" stroke-width="2.6"/>
    <path d="M0 -14 Q-3 -31 0 -47" fill="none" stroke="#e5e0f2" stroke-width="2.4" stroke-linecap="round"/>
  </g>
  <g id="daisy">
''')
for i in range(12):
    a(f'    <use xlink:href="#petal" transform="rotate({i*30+8})"/>\n')
a(f'''    <circle r="25" fill="url(#center)" stroke="{INK}" stroke-width="3"/>
    <ellipse cx="-12" cy="5" rx="6" ry="4" fill="#ff8fa3" opacity="0.75"/>
    <ellipse cx="12" cy="5" rx="6" ry="4" fill="#ff8fa3" opacity="0.75"/>
  </g>
  <g id="faceOpen">
    <ellipse cx="-7.5" cy="-5" rx="3.4" ry="6" fill="{INK}"/>
    <ellipse cx="7.5" cy="-5" rx="3.4" ry="6" fill="{INK}"/>
    <circle cx="-6.6" cy="-7.5" r="1.4" fill="#fff"/>
    <circle cx="8.4" cy="-7.5" r="1.4" fill="#fff"/>
    <path d="M-8 4 Q0 14 8 4 Z" fill="#e0475f" stroke="{INK}" stroke-width="2.4" stroke-linejoin="round"/>
  </g>
  <g id="faceSmile">
    <ellipse cx="-7.5" cy="-5" rx="3.4" ry="6" fill="{INK}"/>
    <ellipse cx="7.5" cy="-5" rx="3.4" ry="6" fill="{INK}"/>
    <circle cx="-6.6" cy="-7.5" r="1.4" fill="#fff"/>
    <circle cx="8.4" cy="-7.5" r="1.4" fill="#fff"/>
    <path d="M-9 4 Q0 13 9 4" fill="none" stroke="{INK}" stroke-width="2.8" stroke-linecap="round"/>
  </g>
  <g id="faceHappy">
    <path d="M-11 -4 Q-7.5 -10 -4 -4" fill="none" stroke="{INK}" stroke-width="2.8" stroke-linecap="round"/>
    <path d="M4 -4 Q7.5 -10 11 -4" fill="none" stroke="{INK}" stroke-width="2.8" stroke-linecap="round"/>
    <path d="M-8 3 Q0 15 8 3 Z" fill="#e0475f" stroke="{INK}" stroke-width="2.4" stroke-linejoin="round"/>
  </g>
  <g id="faceWink">
    <ellipse cx="-7.5" cy="-5" rx="3.4" ry="6" fill="{INK}"/>
    <circle cx="-6.6" cy="-7.5" r="1.4" fill="#fff"/>
    <path d="M4 -4 Q7.5 -9 11 -4" fill="none" stroke="{INK}" stroke-width="2.8" stroke-linecap="round"/>
    <path d="M-9 4 Q0 13 9 4" fill="none" stroke="{INK}" stroke-width="2.8" stroke-linecap="round"/>
  </g>
  <g id="cloud">
    <path d="M-60 18 Q-78 18 -74 2 Q-70 -14 -50 -10 Q-46 -34 -20 -30 Q-6 -48 18 -36 Q40 -44 50 -20 Q76 -20 72 2 Q70 18 52 18 Z"
      fill="#fff" stroke="#9cc9e6" stroke-width="3" stroke-linejoin="round"/>
    <path d="M-50 8 Q-20 14 30 8" fill="none" stroke="#e0f0fa" stroke-width="5" stroke-linecap="round"/>
  </g>
</defs>

<rect width="{W}" height="{H}" fill="url(#sky)"/>
''')

# sun with soft rays
a(f'''<g filter="url(#crayon)" transform="translate(1090 78)">
''')
for i in range(12):
    ang = i * 30
    a(f'  <rect x="-5" y="-66" width="10" height="20" rx="5" fill="#ffd95a" stroke="#f2a93b" stroke-width="2.5" transform="rotate({ang})"/>\n')
a(f'''  <circle r="38" fill="#ffe680" stroke="#f2a93b" stroke-width="3.5"/>
  <circle r="38" fill="url(#stripes)" opacity="0.6"/>
</g>
''')

# clouds
for x, y, s in [(140, 70, 1.0), (430, 46, 0.7), (790, 84, 0.85), (980, 190, 0.55)]:
    a(f'<use xlink:href="#cloud" transform="translate({x} {y}) scale({s})" filter="url(#crayon)"/>\n')

# back hills
a(f'''<g filter="url(#crayon)">
  <path d="M-10 300 Q60 170 170 200 Q230 120 330 190 Q380 230 420 260 L420 420 L-10 420 Z" fill="#d6efc4" stroke="#86b97a" stroke-width="3.5"/>
  <path d="M-10 300 Q60 170 170 200 Q230 120 330 190 Q380 230 420 260 L420 420 L-10 420 Z" fill="url(#dotsBack)"/>
  <path d="M760 270 Q840 150 960 180 Q1040 120 1130 170 Q1180 190 1210 220 L1210 420 L760 420 Z" fill="#d6efc4" stroke="#86b97a" stroke-width="3.5"/>
  <path d="M760 270 Q840 150 960 180 Q1040 120 1130 170 Q1180 190 1210 220 L1210 420 L760 420 Z" fill="url(#dotsBack)"/>
</g>
<g filter="url(#crayon)">
  <path d="M-10 330 Q90 250 200 290 Q290 240 380 300 L380 420 L-10 420 Z" fill="#a9de8c" stroke="#5f9a52" stroke-width="3.5"/>
  <path d="M-10 330 Q90 250 200 290 Q290 240 380 300 L380 420 L-10 420 Z" fill="url(#dotsFront)"/>
  <path d="M820 300 Q920 230 1020 270 Q1110 230 1210 280 L1210 420 L820 420 Z" fill="#a9de8c" stroke="#5f9a52" stroke-width="3.5"/>
  <path d="M820 300 Q920 230 1020 270 Q1110 230 1210 280 L1210 420 L820 420 Z" fill="url(#dotsFront)"/>
</g>
''')

# ground (unfiltered underlay so the crayon wobble leaves no gap at the edge)
a(f'<rect x="0" y="370" width="{W}" height="{H-370}" fill="#8fd16f"/>\n')
a(f'''<g filter="url(#crayon)">
  <path d="M-10 360 Q300 340 600 352 Q900 362 1210 345 L1210 410 L-10 410 Z" fill="#8fd16f" stroke="#5f9a52" stroke-width="3.5"/>
</g>
''')

# little background flowers (simple)
def tiny(x, y, c):
    s = ''
    for i in range(5):
        ang = math.radians(i * 72)
        s += f'<circle cx="{x+7*math.cos(ang):.1f}" cy="{y+7*math.sin(ang):.1f}" r="5" fill="{c}" stroke="{INK}" stroke-width="1.6"/>'
    s += f'<circle cx="{x}" cy="{y}" r="4" fill="#ffd23f" stroke="{INK}" stroke-width="1.6"/>'
    return s
a('<g filter="url(#crayon)">')
for x, y, c in [(70, 352, "#ff9cb5"), (150, 368, "#b9a4ff"), (240, 350, "#ffb36b"),
                (1000, 352, "#ff9cb5"), (1080, 368, "#b9a4ff"), (1150, 350, "#ffb36b"),
                (300, 300, "#ff9cb5"), (930, 290, "#b9a4ff")]:
    a(f'<path d="M{x} {y+6} L{x} {y+22}" stroke="#4e9a43" stroke-width="3" stroke-linecap="round"/>' + tiny(x, y, c))
a('</g>\n')

# daisies: x of stem base, head (x, y), scale, face, leaf side
BOX_L, BOX_R, BOX_T, BOX_B = 350, 850, 268, 382
daisies = [
    (395, (360, 150), 0.88, "faceSmile", 1),
    (455, (445, 92), 1.05, "faceOpen", -1),
    (530, (528, 170), 0.85, "faceHappy", 1),
    (600, (602, 70), 1.18, "faceOpen", -1),
    (670, (680, 160), 0.9, "faceWink", 1),
    (740, (752, 98), 1.04, "faceHappy", -1),
    (805, (842, 158), 0.86, "faceSmile", 1),
]

def stem_path(bx, hx, hy):
    by = BOX_T + 6
    c1x, c1y = bx, by - (by - hy) * 0.5
    c2x, c2y = hx + (bx - hx) * 0.2, hy + 40
    return f"M{bx} {by} C{c1x} {c1y} {c2x:.1f} {c2y:.1f} {hx} {hy}"

a('<g filter="url(#crayon)">\n')
for bx, (hx, hy), s, face, side in daisies:
    p = stem_path(bx, hx, hy)
    a(f'  <path d="{p}" fill="none" stroke="{INK}" stroke-width="11" stroke-linecap="round"/>\n')
    a(f'  <path d="{p}" fill="none" stroke="#5cc24a" stroke-width="6" stroke-linecap="round"/>\n')
    # leaf
    ly = BOX_T - (BOX_T - hy) * 0.35
    lx = bx + (hx - bx) * 0.25
    d = side
    a(f'  <path d="M{lx:.1f} {ly:.1f} Q{lx+d*22:.1f} {ly-34:.1f} {lx+d*52:.1f} {ly-26:.1f} Q{lx+d*34:.1f} {ly+4:.1f} {lx:.1f} {ly:.1f} Z" '
      f'fill="#7bd65e" stroke="{INK}" stroke-width="2.8" stroke-linejoin="round"/>\n')
    a(f'  <path d="M{lx+d*4:.1f} {ly-3:.1f} Q{lx+d*24:.1f} {ly-18:.1f} {lx+d*44:.1f} {ly-24:.1f}" fill="none" stroke="#4aa23c" stroke-width="2" stroke-linecap="round"/>\n')
for bx, (hx, hy), s, face, side in daisies:
    rot = (hx - bx) * 0.25
    a(f'  <g transform="translate({hx} {hy}) rotate({rot:.1f}) scale({s})"><use xlink:href="#daisy"/><use xlink:href="#{face}"/></g>\n')
a('</g>\n')

# flowerbox
a(f'''<g filter="url(#crayon)">
  <ellipse cx="600" cy="392" rx="280" ry="12" fill="#5f9a52" opacity="0.35"/>
  <path d="M{BOX_L-10} {BOX_T-4} Q470 {BOX_T-22} 600 {BOX_T-14} Q740 {BOX_T-24} {BOX_R+10} {BOX_T-4} L{BOX_R+10} {BOX_T+8} L{BOX_L-10} {BOX_T+8} Z"
    fill="#8a5a3c" stroke="{INK}" stroke-width="3"/>
''')
for i in range(26):
    x = BOX_L + 6 + i * 19 + random.uniform(-4, 4)
    y = BOX_T - 8 + random.uniform(-6, 4)
    a(f'  <ellipse cx="{x:.1f}" cy="{y:.1f}" rx="{random.uniform(3,5):.1f}" ry="{random.uniform(2,3.5):.1f}" fill="#6b4329"/>\n')
a(f'''  <path d="M{BOX_L} {BOX_T+8} L{BOX_R} {BOX_T+8} L{BOX_R-16} {BOX_B} Q600 {BOX_B+6} {BOX_L+16} {BOX_B} Z"
    fill="url(#boxShade)" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>
  <rect x="{BOX_L-18}" y="{BOX_T-2}" width="{BOX_R-BOX_L+36}" height="24" rx="10" fill="#fff" stroke="{INK}" stroke-width="4"/>
  <path d="M{BOX_L-8} {BOX_T+15} L{BOX_R+8} {BOX_T+15}" stroke="#dfe3f5" stroke-width="5" stroke-linecap="round"/>
  <path d="M{BOX_L+6} {BOX_T+60} Q600 {BOX_T+64} {BOX_R-6} {BOX_T+60}" fill="none" stroke="#c9cde8" stroke-width="3" stroke-linecap="round"/>
  <path d="M{BOX_L+12} {BOX_T+90} Q600 {BOX_T+94} {BOX_R-12} {BOX_T+90}" fill="none" stroke="#c9cde8" stroke-width="3" stroke-linecap="round"/>
  <path d="M{BOX_L+18} {BOX_T+34} L{BOX_L+18} {BOX_B-14}" stroke="#ffffff" stroke-width="7" stroke-linecap="round" opacity="0.9"/>
''')
# painted daisy motifs on the box front
for x in (460, 600, 740):
    y = BOX_T + 72
    for i in range(8):
        ang = i * 45
        a(f'  <ellipse cx="0" cy="-10" rx="4" ry="8" fill="#fdf3c4" stroke="#c9b25a" stroke-width="1.5" transform="translate({x} {y}) rotate({ang})"/>\n')
    a(f'  <circle cx="{x}" cy="{y}" r="6" fill="#ffc93c" stroke="#c9952a" stroke-width="1.5"/>\n')
a('</g>\n')

# grass tufts in front of the box
a('<g filter="url(#crayon)">')
for x in (330, 372, 830, 872, 120, 1060, 520, 690):
    y = 392 if 300 < x < 900 else 380
    a(f'<path d="M{x-12} {y} Q{x-12} {y-10} {x-18} {y-22} Q{x-6} {y-14} {x-4} {y-8} Q{x-4} {y-20} {x} {y-30} Q{x+5} {y-18} {x+4} {y-8} Q{x+8} {y-16} {x+18} {y-20} Q{x+12} {y-10} {x+12} {y} Z" '
      f'fill="#6cc552" stroke="{INK}" stroke-width="2.4" stroke-linejoin="round"/>')
a('</g>\n')

# sparkles
for x, y, s in [(250, 150, 1), (950, 130, 0.8), (300, 60, 0.6), (880, 40, 0.7), (520, 30, 0.6)]:
    a(f'<path transform="translate({x} {y}) scale({s})" d="M0 -14 Q2 -2 14 0 Q2 2 0 14 Q-2 2 -14 0 Q-2 -2 0 -14 Z" fill="#fff6b0" stroke="#e8b84a" stroke-width="2.2" stroke-linejoin="round"/>\n')

# crayon paper grain over everything
a(f'<rect width="{W}" height="{H}" fill="#fff" filter="url(#grain)" opacity="0.18"/>\n')
a('</svg>\n')

open(sys.argv[1], "w").write("".join(out))
