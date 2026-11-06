import json, math, os, sys
from string import Template

HERE       = os.path.dirname(os.path.abspath(__file__))          # katalog repo
INSTALL    = os.path.expanduser("~/.config/wezterm/colors")       # jeśli istnieje, TOML-e są tam kopiowane
CLAUDE     = os.path.expanduser("~/.claude/themes")               # jeśli istnieje, motywy Claude Code są tam kopiowane

# ---------- colour math (sRGB <-> OKLCH, WCAG contrast) ----------
def srgb_to_lin(c): return c/12.92 if c <= 0.04045 else ((c+0.055)/1.055)**2.4
def lin_to_srgb(c):
    c = max(0.0, min(1.0, c))
    return 12.92*c if c <= 0.0031308 else 1.055*c**(1/2.4)-0.055
def hex_to_rgb(h): h=h.lstrip('#'); return tuple(int(h[i:i+2],16)/255 for i in (0,2,4))
def rgb_to_hex(rgb): return '#%02x%02x%02x' % tuple(round(max(0,min(1,c))*255) for c in rgb)
def cbrt(x): return math.copysign(abs(x)**(1/3), x)
def lin_to_oklab(r,g,b):
    l = 0.4122214708*r + 0.5363325363*g + 0.0514459929*b
    m = 0.2119034982*r + 0.6806995451*g + 0.1073969566*b
    s = 0.0883024619*r + 0.2817188376*g + 0.6299787005*b
    l_,m_,s_ = cbrt(l),cbrt(m),cbrt(s)
    return (0.2104542553*l_ + 0.7936177850*m_ - 0.0040720468*s_,
            1.9779984951*l_ - 2.4285922050*m_ + 0.4505937099*s_,
            0.0259040371*l_ + 0.7827717662*m_ - 0.8086757660*s_)
def oklab_to_lin(L,a,b):
    l_ = L + 0.3963377774*a + 0.2158037573*b
    m_ = L - 0.1055613458*a - 0.0638541728*b
    s_ = L - 0.0894841775*a - 1.2914855480*b
    l,m,s = l_**3, m_**3, s_**3
    return (4.0767416621*l - 3.3077115913*m + 0.2309699292*s,
            -1.2684380046*l + 2.6097574011*m - 0.3413193965*s,
            -0.0041960863*l - 0.7034186147*m + 1.7076147010*s)
def hex_to_oklch(h):
    r,g,b = (srgb_to_lin(c) for c in hex_to_rgb(h))
    L,a,bb = lin_to_oklab(r,g,b)
    return L, math.hypot(a,bb), math.degrees(math.atan2(bb,a)) % 360
def in_gamut(lin): return all(-0.0005 <= c <= 1.0005 for c in lin)
def ok(L,C,H):
    def lin_of(c):
        return oklab_to_lin(L, c*math.cos(math.radians(H)), c*math.sin(math.radians(H)))
    lin = lin_of(C)
    if not in_gamut(lin):
        lo, hi = 0.0, C
        for _ in range(40):
            mid = (lo+hi)/2
            if in_gamut(lin_of(mid)): lo = mid
            else: hi = mid
        print(f"  ! gamut clip  L={L:.2f} C={C:.3f}->{lo:.3f} H={H}", file=sys.stderr)
        lin = lin_of(lo)
    return rgb_to_hex(tuple(lin_to_srgb(c) for c in lin))
def lum(h):
    r,g,b = (srgb_to_lin(c) for c in hex_to_rgb(h))
    return 0.2126*r + 0.7152*g + 0.0722*b
def contrast(h1,h2):
    a,b = sorted((lum(h1),lum(h2)), reverse=True)
    return (a+0.05)/(b+0.05)

# ---------- Baba Is You default palette (Lospec, 29 colours) ----------
BABA = ["#080808","#0b0a0f","#242424","#737373","#c3c3c3","#ffffff",
        "#15181f","#293040","#3e7687","#5f9dd0","#83c9e5",
        "#411910","#82261b","#e5533a","#e39950",
        "#692e4c","#8e5e9c","#4e5a94","#9183d8","#d9386a","#ea91c9",
        "#303823","#4c5c1d","#5d833a","#a4b13e",
        "#362e23","#503f25","#91673f","#c29e46"]

# ---------- design ----------
# shared accents (OKLCH L, C, H) -- Baba-derived, "przelamane"
ACCENTS = {
    'red':     (0.66, 0.155, 12),   # off-red, rozowawy (miedzy #d9386a i #e5533a)
    'green':   (0.72, 0.130, 128),  # lekko zoltawa zielen (miedzy #5d833a i #a4b13e)
    'yellow':  (0.80, 0.120, 86),   # piaskowy zolty (#c29e46 rozjasniony)
    'blue':    (0.68, 0.110, 245),  # woda Baba #5f9dd0
    'magenta': (0.72, 0.120, 335),  # roz Baba #ea91c9, stonowany
    'cyan':    (0.78, 0.090, 210),  # #83c9e5 lekko w zielen, zeby odbiegal od blue
}
def bright(t):
    L,C,H = t
    return (min(L+0.06, 0.95), C+0.01, H)

VARIANTS = [
    dict(key='cool', name='Baba Is Dark (Cool)', file='baba-is-dark-cool',
         hue=255, bgC=0.012, fgC=0.007, selH=250, selC=0.045,
         label='Chłodny', desc='Tło niebiesko-szare, jak plansze w Baba Is You.'),
    dict(key='warm', name='Baba Is Dark (Warm)', file='baba-is-dark-warm',
         hue=75,  bgC=0.005, fgC=0.005, selH=350, selC=0.040,
         label='Ledwie ciepły', desc='Tło niemal neutralne, z ledwo wyczuwalnym ciepłem; zaznaczenie w kolorze śliwki.'),
]

def build(v):
    H = v['hue']
    p = {}
    p['bg']       = ok(0.195, v['bgC'], H)
    p['bg_dim']   = ok(0.160, v['bgC'], H)
    p['fg']       = ok(0.760, v['fgC'], H)
    p['black']    = ok(0.300, v['bgC']+0.002, H)
    p['brblack']  = ok(0.530, v['bgC']+0.002, H)
    p['white']    = ok(0.740, v['fgC'], H)
    p['brwhite']  = ok(0.900, v['fgC'], H)
    p['sel']      = ok(0.320, v['selC'], v['selH'])
    p['split']    = ok(0.380, v['bgC']+0.002, H)
    p['cursor']   = ok(0.870, 0.100, 97)     # flaga Baba #ede285
    p['orange']   = ok(0.740, 0.130, 62)     # #e39950
    p['pink']     = ok(0.780, 0.110, 345)    # #ea91c9
    for k,t in ACCENTS.items():
        p[k] = ok(*t); p['br'+k] = ok(*bright(t))
    p['ansi'] = [p['black'],p['red'],p['green'],p['yellow'],p['blue'],p['magenta'],p['cyan'],p['white']]
    p['brights'] = [p['brblack'],p['brred'],p['brgreen'],p['bryellow'],p['brblue'],p['brmagenta'],p['brcyan'],p['brwhite']]
    return p

def toml(v, p):
    q = lambda s: f'"{s}"'
    arr = lambda xs: '[' + ', '.join(q(x) for x in xs) + ']'
    return f'''# {v['name']}
# Paleta w klimacie Baba Is You: ciemne, {v['label'].lower()}e szare tło, akcenty nasycone ale przełamane.
# Akcenty są wspólne dla obu wariantów; różnią się tylko neutralne (tło, tekst, szarości, zaznaczenie).

[colors]
foreground = {q(p['fg'])}
background = {q(p['bg'])}

cursor_bg = {q(p['cursor'])}
cursor_fg = {q(p['bg'])}
cursor_border = {q(p['cursor'])}

selection_bg = {q(p['sel'])}
selection_fg = {q(p['brwhite'])}

scrollbar_thumb = {q(p['split'])}
split = {q(p['split'])}

compose_cursor = {q(p['orange'])}
visual_bell = {q(p['black'])}

# black, red, green, yellow, blue, magenta, cyan, white
ansi = {arr(p['ansi'])}
brights = {arr(p['brights'])}

[colors.indexed]
16 = {q(p['orange'])}
17 = {q(p['pink'])}

[colors.tab_bar]
background = {q(p['bg_dim'])}

[colors.tab_bar.active_tab]
bg_color = {q(p['bg'])}
fg_color = {q(p['fg'])}

[colors.tab_bar.inactive_tab]
bg_color = {q(p['bg_dim'])}
fg_color = {q(p['brblack'])}

[colors.tab_bar.inactive_tab_hover]
bg_color = {q(p['black'])}
fg_color = {q(p['fg'])}

[colors.tab_bar.new_tab]
bg_color = {q(p['bg_dim'])}
fg_color = {q(p['brblack'])}

[colors.tab_bar.new_tab_hover]
bg_color = {q(p['black'])}
fg_color = {q(p['fg'])}

[metadata]
name = {q(v['name'])}
author = "Mariusz"
origin_url = ""
'''

def starship(vs):
    out = ["# Palety Starship dopasowane do schematów 'Baba Is Dark' (WezTerm).",
           "# color_fg0 = CIEMNY tekst na pastelowych segmentach (jasny tekst na pastelach był nieczytelny),",
           "# color_fg1 = JASNY tekst na szarych segmentach (czas, pixi),",
           "# color_bg3 = ciemny klin po segmencie języków, color_bg1 = szary segment czasu.",
           "# W starship.toml: palette = 'baba_warm' (albo 'baba_cool').", ""]
    for v,p in vs:
        out += [f"[palettes.baba_{v['key']}]",
                f"color_fg0 = '{p['bg']}'",
                f"color_fg1 = '{p['brwhite']}'",
                f"color_bg1 = '{p['split']}'",
                f"color_bg3 = '{p['black']}'",
                f"color_blue = '{p['blue']}'",
                f"color_aqua = '{p['cyan']}'",
                f"color_green = '{p['green']}'",
                f"color_orange = '{p['orange']}'",
                f"color_purple = '{p['magenta']}'",
                f"color_red = '{p['red']}'",
                f"color_yellow = '{p['yellow']}'", ""]
    return "\n".join(out)

# ---------- preview HTML ----------
CSS = r"""
:root{color-scheme:dark;--page:#0e0f12;--ink:#cfcbc4;--muted:#807c76;--rule:#25272c;--accent:#e6c77a}
*{box-sizing:border-box}
body{margin:0;background:var(--page);color:var(--ink);font-family:'Source Sans 3',system-ui,Segoe UI,sans-serif;font-size:16px;line-height:1.5;padding-block:36px 56px;padding-inline:16px}
.wrap{max-width:1280px;margin:0 auto;display:grid;gap:36px}
header{display:grid;gap:8px}
.eyebrow{font-family:'Pixelify Sans','Source Code Pro',monospace;font-size:13px;letter-spacing:.12em;text-transform:uppercase;color:var(--muted)}
h1{font-family:'Pixelify Sans','Source Code Pro',monospace;font-weight:600;font-size:clamp(30px,4.5vw,46px);line-height:1.05;margin:0;text-wrap:balance;color:#e9e5dd}
h1 em{font-style:normal;color:var(--accent)}
header p{margin:0;max-width:62ch;color:var(--ink)}
.variants{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,470px),1fr));gap:28px}
.variant{display:grid;gap:14px;align-content:start}
.vhead{display:flex;flex-wrap:wrap;align-items:baseline;gap:6px 14px}
.vhead h2{margin:0;font-size:20px;font-weight:600;color:#e9e5dd}
.vhead .meta{font-family:'Source Code Pro',ui-monospace,Consolas,monospace;font-size:12.5px;color:var(--muted);font-variant-numeric:tabular-nums}
.vhead .meta b{color:var(--ink);font-weight:500}
.term{background:var(--bg);color:var(--fg);border-radius:10px;overflow:hidden;box-shadow:0 24px 60px rgba(0,0,0,.5),0 0 0 1px rgba(255,255,255,.04);font-family:'Source Code Pro',ui-monospace,Consolas,monospace;font-weight:500;font-size:13px;line-height:1.55}
.tabs{display:flex;align-items:stretch;background:var(--tabbg);font-size:12px;line-height:1}
.tab{padding:7px 14px;color:var(--tabfg)}
.tab.on{background:var(--bg);color:var(--fg)}
.tab.plus{margin-left:auto;padding-inline:12px}
.pane{padding:12px 14px 14px;overflow-x:auto}
.pane+.pane{border-top:1px solid var(--split)}
pre{margin:0;font:inherit;white-space:pre}
.c0{color:var(--c0)}.c1{color:var(--c1)}.c2{color:var(--c2)}.c3{color:var(--c3)}.c4{color:var(--c4)}.c5{color:var(--c5)}.c6{color:var(--c6)}.c7{color:var(--c7)}
.c8{color:var(--c8)}.c9{color:var(--c9)}.c10{color:var(--c10)}.c11{color:var(--c11)}.c12{color:var(--c12)}.c13{color:var(--c13)}.c14{color:var(--c14)}.c15{color:var(--c15)}
.o{color:var(--orange)}
.b{font-weight:700}
.sel{background:var(--sel);color:var(--selfg)}
.cur{display:inline-block;width:2px;height:1.15em;background:var(--cursor);vertical-align:text-bottom;margin-left:1px;border-radius:1px}
.swatches{display:grid;grid-template-columns:repeat(8,minmax(0,1fr));gap:8px 6px;padding:12px 14px 14px;background:var(--tabbg)}
.sw{min-width:0}
.sw i{display:block;height:30px;border-radius:4px;background:var(--x)}
.sw span{display:block;margin-top:4px;font-family:'Source Code Pro',ui-monospace,Consolas,monospace;font-size:10px;letter-spacing:.01em;color:var(--c8);white-space:nowrap;overflow:hidden;text-overflow:clip;font-variant-numeric:tabular-nums}
.sw small{display:block;font-family:'Source Sans 3',system-ui,sans-serif;font-size:10.5px;color:var(--c8);opacity:.85;white-space:nowrap;overflow:hidden}
.sw.bordered i{box-shadow:inset 0 0 0 1px var(--split)}
.legend{font-size:14px;color:var(--muted);margin:0}
.notes{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr));gap:24px;border-top:1px solid var(--rule);padding-top:28px}
.notes h3{margin:0 0 8px;font-size:15px;font-weight:600;color:#e9e5dd;letter-spacing:.01em}
.notes p{margin:0 0 8px;max-width:60ch}
.strip{display:flex;flex-wrap:wrap;gap:4px;margin:8px 0 6px}
.strip i{display:block;width:22px;height:22px;border-radius:3px;box-shadow:inset 0 0 0 1px rgba(255,255,255,.06)}
code{font-family:'Source Code Pro',ui-monospace,Consolas,monospace;font-size:.92em;background:#17181c;padding:1px 5px;border-radius:4px;color:#dcd8d0}
pre.lua{font-family:'Source Code Pro',ui-monospace,Consolas,monospace;font-size:13px;background:#17181c;border-radius:8px;padding:12px 14px;color:#dcd8d0;overflow-x:auto}
@media (max-width:560px){.swatches{grid-template-columns:repeat(4,minmax(0,1fr))}}
"""

TERM = Template(r"""
<section class="variant" style="--bg:${bg};--fg:${fg};--tabbg:${bg_dim};--tabfg:${brblack};--split:${split};--sel:${sel};--selfg:${brwhite};--cursor:${cursor};--orange:${orange};--c0:${c0};--c1:${c1};--c2:${c2};--c3:${c3};--c4:${c4};--c5:${c5};--c6:${c6};--c7:${c7};--c8:${c8};--c9:${c9};--c10:${c10};--c11:${c11};--c12:${c12};--c13:${c13};--c14:${c14};--c15:${c15}">
  <div class="vhead">
    <h2>${label}</h2>
    <span class="meta">tło <b>${bg}</b> · tekst <b>${fg}</b> · kontrast <b>${ratio}:1</b></span>
  </div>
  <div class="term">
    <div class="tabs"><span class="tab on">1: pwsh</span><span class="tab">2: nvim</span><span class="tab">3: ssh baba</span><span class="tab plus">+</span></div>
    <div class="pane"><pre><span class="c2 b">❯</span> ls -la
<span class="c8">drwxr-xr-x</span>  <span class="c3">4.0K</span>  <span class="c4 b">.config/</span>
<span class="c8">drwxr-xr-x</span>  <span class="c3">4.0K</span>  <span class="c4 b">projects/</span>
<span class="c8">-rwxr-xr-x</span>  <span class="c3">1.2K</span>  <span class="c2">build.ps1</span>
<span class="c8">-rw-r--r--</span>  <span class="c3">2.5K</span>  .wezterm.lua
<span class="c8">-rw-r--r--</span>  <span class="c3">318K</span>  <span class="c5">screenshot.png</span>
<span class="c8">-rw-r--r--</span>  <span class="c3"> 12M</span>  <span class="c1">archive.tar.gz</span>
<span class="c8">lrwxrwxrwx</span>  <span class="c3">  27</span>  <span class="c6">current</span> -&gt; projects/baba

<span class="c2 b">❯</span> git status -sb
<span class="c8">##</span> <span class="c2">main</span>...<span class="c1">origin/main</span> [ahead <span class="c2">1</span>]
 <span class="c1">M</span> .wezterm.lua
<span class="c2">A</span>  colors/${file}.toml
<span class="c1">??</span> notes.md

<span class="c2 b">❯</span> git diff
<span class="b">diff --git a/.wezterm.lua b/.wezterm.lua</span>
<span class="c6">@@ -14,7 +14,8 @@</span> config.harfbuzz_features = { 'calt=1', 'liga=1', 'clig=1' }
 -- color scheme
<span class="c1">-config.color_scheme = 'Mariana'</span>
<span class="c2">+config.color_scheme_dirs = { wezterm.home_dir .. '/.config/wezterm/colors' }</span>
<span class="c2">+config.color_scheme = '${name}'</span>

<span class="c2 b">❯</span> cargo build
   <span class="c2 b">Compiling</span> baba v0.1.0 (C:\Users\marez\projects\baba)
<span class="c3 b">warning</span><span class="b">: unused variable: `keke`</span>
<span class="c1 b">error[E0308]</span><span class="b">: mismatched types</span>
  <span class="c4 b">--&gt;</span> src/main.rs:12:18
    <span class="c2 b">Finished</span> dev [unoptimized] target(s) in 0.42s</pre></div>
    <div class="pane"><pre><span class="c8">  1 </span><span class="c5">local</span> wezterm = <span class="c4">require</span> <span class="c2">'wezterm'</span>
<span class="c8">  2 </span><span class="c5">local</span> config = wezterm.<span class="c4">config_builder</span>()
<span class="c8">  3 </span>
<span class="c8">  4 </span><span class="c8">-- font: SauceCodePro, medium, lekko rozsunięte linie</span>
<span class="c8">  5 </span>config.font = wezterm.<span class="c4">font</span>(<span class="c2">'SauceCodePro Nerd Font'</span>, { weight = <span class="c2">'Medium'</span> })
<span class="c8">  6 </span>config.font_size = <span class="c3">12.0</span>
<span class="c8">  7 </span>config.line_height = <span class="c3">1.05</span>
<span class="c8">  8 </span>
<span class="c8">  9 </span><span class="sel">config.window_padding = { left = <span class="c3">10</span>, right = <span class="c3">10</span>, top = <span class="c3">8</span>, bottom = <span class="c3">6</span> }</span>
<span class="c8"> 10 </span>config.default_cursor_style = <span class="c2">'SteadyBar'</span>
<span class="c8"> 11 </span>config.color_scheme = <span class="c2">'${name}'</span><span class="cur"></span>
<span class="c8"> 12 </span>
<span class="c8"> 13 </span><span class="c5">if</span> <span class="c5">not</span> config.keys <span class="c5">then</span> config.keys = {} <span class="c5">end</span>
<span class="c8"> 14 </span><span class="c5">return</span> config</pre></div>
    <div class="swatches">
      ${swatches}
    </div>
  </div>
  <p class="legend">${desc}</p>
</section>
""")

SW = Template('<div class="sw${cls}" style="--x:${hex}"><i></i><span>${hex}</span><small>${lab}</small></div>')

def swatches(p):
    labs  = ['black','red','green','yellow','blue','magenta','cyan','white']
    items = []
    for i,(h,l) in enumerate(zip(p['ansi'], labs)):
        items.append(SW.substitute(hex=h, lab=f'{i} {l}', cls=' bordered' if i==0 else ''))
    for i,(h,l) in enumerate(zip(p['brights'], labs)):
        items.append(SW.substitute(hex=h, lab=f'{i+8} br{l}', cls=''))
    extra = [(p['bg'],'tło',' bordered'),(p['bg_dim'],'pasek kart',' bordered'),(p['sel'],'zaznaczenie',''),(p['split'],'podział paneli',''),
             (p['fg'],'tekst',''),(p['cursor'],'kursor',''),(p['orange'],'16 orange',''),(p['pink'],'17 pink','')]
    for h,l,c in extra:
        items.append(SW.substitute(hex=h, lab=l, cls=c))
    return "\n      ".join(items)

PAGE = Template(r"""<title>Baba Is Dark</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Source+Code+Pro:wght@500;700&family=Source+Sans+3:wght@400;600&family=Pixelify+Sans:wght@600&display=swap">
<style>${css}</style>
<div class="wrap">
  <header>
    <div class="eyebrow">WezTerm · color scheme</div>
    <h1>BABA IS <em>DARK</em></h1>
    <p>Dwa warianty tego samego schematu. Kolory akcentów są identyczne; różni się tylko temperatura tła, tekstu i szarości. Podgląd używa Source Code Pro (odpowiednik Twojego SauceCodePro), 13&nbsp;px, waga Medium.</p>
  </header>
  <div class="variants">
    ${cool}
    ${warm}
  </div>
  <div class="notes">
    <div>
      <h3>Skąd te kolory</h3>
      <p>Punkt wyjścia to domyślna paleta Baba Is You (29 kolorów):</p>
      <div class="strip">${baba_strip}</div>
      <p>Tło wariantu chłodnego to rozjaśnione tło plansz (#15181f). Czerwień leży między Keke (#e5533a) a różową (#d9386a), zieleń między trawą (#5d833a) a żółto-zieloną (#a4b13e), niebieski to woda (#5f9dd0), kursor to flaga. Wszystko przeliczone w OKLCH, żeby jasność i nasycenie były spójne między kolorami.</p>
    </div>
    <div>
      <h3>Jak przełączyć</h3>
      <p>Pliki leżą w <code>~/.config/wezterm/colors/</code>. W <code>.wezterm.lua</code> wystarczy zmienić nazwę, WezTerm przeładuje się sam:</p>
<pre class="lua">config.color_scheme = 'Baba Is Dark (Cool)'
-- albo
config.color_scheme = 'Baba Is Dark (Warm)'</pre>
      <p>Kontrast tekstu do tła to ok. ${ratio_cool}:1 (dla porównania Gruvbox ma ~11:1, Nord ~10:1, Solarized ~6:1). Szary komentarzy ma ${ratio_gray}:1, kolory akcentów od ${ratio_min}:1 w górę.</p>
    </div>
  </div>
</div>
""")

# ---------- iTerm2 ----------
def itermcolors(p):
    def comp(h):
        r,g,b = hex_to_rgb(h)
        return ("\t<dict>\n\t\t<key>Alpha Component</key>\n\t\t<real>1</real>\n"
                f"\t\t<key>Blue Component</key>\n\t\t<real>{b:.6f}</real>\n"
                "\t\t<key>Color Space</key>\n\t\t<string>sRGB</string>\n"
                f"\t\t<key>Green Component</key>\n\t\t<real>{g:.6f}</real>\n"
                f"\t\t<key>Red Component</key>\n\t\t<real>{r:.6f}</real>\n\t</dict>\n")
    entries = {f"Ansi {i} Color": h for i,h in enumerate(p['ansi'] + p['brights'])}
    entries.update({
        "Background Color": p['bg'], "Foreground Color": p['fg'], "Bold Color": p['brwhite'],
        "Cursor Color": p['cursor'], "Cursor Text Color": p['bg'], "Cursor Guide Color": p['black'],
        "Selection Color": p['sel'], "Selected Text Color": p['brwhite'],
        "Link Color": p['blue'], "Underline Color": p['cyan'], "Badge Color": p['red'], "Tab Color": p['bg_dim'],
    })
    body = "".join(f"\t<key>{k}</key>\n{comp(v)}" for k,v in entries.items())
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">\n'
            '<plist version="1.0">\n<dict>\n' + body + '</dict>\n</plist>\n')

# ---------- Claude Code ----------
# Nadpisania wbudowanego motywu "dark". Klucze to nazwy kolorów Claude Code; wartości tylko z palety
# albo liczone w OKLCH z jej odcieni (ciemne tła diffów i bloków, błyski animacji).
def claude_theme(v, p):
    H   = v['hue']
    rgb = lambda h: 'rgb(%d,%d,%d)' % tuple(round(c*255) for c in hex_to_rgb(h))
    def brighter(h): return ok(*bright(hex_to_oklch(h)))
    def shimmer(k):                              # jaśniejszy, mniej nasycony błysk animacji
        L,C,h = ACCENTS[k]; return ok(min(L+0.12, 0.95), C*0.7, h)
    def wash(k, L, C): return ok(L, C, ACCENTS[k][2])   # ciemne tło w odcieniu akcentu
    indigo = ok(0.68, 0.110, 290)                # między blue a magenta, tylko do tęczy
    # Claude = niebieski (spinner i jego błysk), Clawd biały; różowy zostaje dla wiadomości użytkownika
    c = {
        'claude': p['blue'], 'claudeShimmer': shimmer('blue'),
        'clawd_body': p['brwhite'], 'clawd_background': p['bg'],
        'briefLabelClaude': p['blue'], 'briefLabelYou': p['pink'],
        'text': p['fg'], 'inverseText': p['bg'],
        'inactive': ok(0.62, v['fgC'], H), 'inactiveShimmer': p['white'], 'subtle': p['split'],
        'promptBorder': p['brblack'], 'promptBorderShimmer': p['white'],
        'permission': p['brblue'], 'permissionShimmer': shimmer('blue'),
        'suggestion': p['brblue'], 'remember': p['brblue'], 'ide': p['blue'], 'professionalBlue': p['blue'],
        'claudeBlue_FOR_SYSTEM_SPINNER': p['blue'], 'claudeBlueShimmer_FOR_SYSTEM_SPINNER': p['brblue'],
        'planMode': p['cyan'], 'background': p['cyan'],
        'autoAccept': p['magenta'], 'autoAcceptShimmer': p['brmagenta'],
        'skill': p['magenta'], 'merged': p['magenta'], 'effortUltra': p['magenta'], 'bashBorder': p['brmagenta'],
        'success': p['brgreen'], 'error': p['brred'], 'warning': p['bryellow'], 'warningShimmer': shimmer('yellow'),
        'fastMode': p['orange'], 'fastModeShimmer': brighter(p['orange']), 'chromeYellow': p['yellow'],
        'diffAdded': wash('green', 0.38, 0.070), 'diffRemoved': wash('red', 0.38, 0.080),
        'diffAddedDimmed': wash('green', 0.28, 0.035), 'diffRemovedDimmed': wash('red', 0.28, 0.040),
        'diffAddedWord': wash('green', 0.47, 0.100), 'diffRemovedWord': wash('red', 0.47, 0.110),
        'userMessageBackground': ok(0.35, 0.065, 350), 'userMessageBackgroundHover': ok(0.39, 0.075, 350),
        'composerSidebarBackground': ok(0.245, v['bgC'], H), 'selectionBg': p['sel'],
        'bashMessageBackgroundColor': wash('magenta', 0.28, 0.035), 'memoryBackgroundColor': wash('cyan', 0.28, 0.030),
        'rate_limit_fill': p['brblue'], 'rate_limit_empty': p['split'],
        'red_FOR_SUBAGENTS_ONLY': p['red'], 'orange_FOR_SUBAGENTS_ONLY': p['orange'],
        'yellow_FOR_SUBAGENTS_ONLY': p['yellow'], 'green_FOR_SUBAGENTS_ONLY': p['green'],
        'cyan_FOR_SUBAGENTS_ONLY': p['cyan'], 'blue_FOR_SUBAGENTS_ONLY': p['blue'],
        'purple_FOR_SUBAGENTS_ONLY': p['magenta'], 'pink_FOR_SUBAGENTS_ONLY': p['pink'],
        'rainbow_red': p['red'], 'rainbow_orange': p['orange'], 'rainbow_yellow': p['yellow'],
        'rainbow_green': p['green'], 'rainbow_blue': p['blue'], 'rainbow_indigo': indigo, 'rainbow_violet': p['magenta'],
        'rainbow_red_shimmer': p['brred'], 'rainbow_orange_shimmer': brighter(p['orange']),
        'rainbow_yellow_shimmer': p['bryellow'], 'rainbow_green_shimmer': p['brgreen'],
        'rainbow_blue_shimmer': p['brblue'], 'rainbow_indigo_shimmer': brighter(indigo),
        'rainbow_violet_shimmer': p['brmagenta'],
    }
    return json.dumps({"name": v['file'], "base": "dark", "overrides": {k: rgb(h) for k,h in c.items()}}, indent=2) + "\n"

# ---------- README ----------
README = Template("""# Baba Is Dark

Ciemny schemat kolorów terminala w klimacie palety z gry [Baba Is You](https://lospec.com/palette-list/baba-is-you-default-color):
bardzo ciemne, niemal neutralne tło, umiarkowany kontrast tekstu (ok. ${ratio}:1) i akcenty nasycone, ale przełamane:
czerwień idzie w róż, zieleń lekko w żółć, niebieski to woda z gry, kursor to flaga.

Dwa warianty tła, akcenty w obu identyczne:

- **Warm** (domyślny): tło `${bg_warm}`, ledwie wyczuwalnie ciepłe.
- **Cool**: tło `${bg_cool}`, niebiesko-szare jak plansze w grze.

Podgląd: `preview/baba-is-dark.html` (otwórz w przeglądarce).

## Paleta

| Rola | Warm | Cool |
|---|---|---|
${rows}

## Instalacja

### WezTerm

Skopiuj `wezterm/*.toml` do `~/.config/wezterm/colors/` i w `.wezterm.lua`:

```lua
config.color_scheme_dirs = { wezterm.home_dir .. '/.config/wezterm/colors' }
config.color_scheme = 'Baba Is Dark (Warm)'   -- albo 'Baba Is Dark (Cool)'
```

### iTerm2

Settings → Profiles → Colors → Color Presets… → Import…, wskaż plik z `iterm2/`, potem wybierz preset z tej samej listy.
Żeby kolor kursora był z palety, w Colors odznacz "Smart box cursor color" (o ile jest włączone).

### Starship

Blok `[palettes.baba_warm]` (albo `baba_cool`) z `starship/baba-palette.toml` wklej do `starship.toml` i ustaw `palette = 'baba_warm'`.
Paleta zakłada, że `color_fg0` to ciemny tekst na pastelowych segmentach, a `color_fg1` to jasny tekst na szarych segmentach
(czas, pixi), więc w formacie tych dwóch segmentów trzeba użyć `color_fg1` zamiast `color_fg0`.

### Claude Code

Skopiuj `claude-code/*.json` do `~/.claude/themes/` i w `~/.claude/settings.json` ustaw:

```json
"theme": "custom:baba-is-dark-warm"
```

(albo `custom:baba-is-dark-cool`), potem uruchom Claude Code ponownie albo wybierz motyw w `/theme`.
Motyw nadpisuje wbudowany `dark`: akcent Claude (spinner i jego błysk) jest niebieski, Clawd biały, wiadomości użytkownika
mają różowe tło, tekst, szarości i zaznaczenie są z wariantu, a tła diffów i bloków to ciemne odcienie akcentów policzone w OKLCH.

## Generowanie

```
python generator.py
```

Kolory liczone są w OKLCH z parametrów w słownikach `ACCENTS` (wspólne akcenty) i `VARIANTS` (tło, temperatura, zaznaczenie)
oraz jasności w funkcji `build()`. Skrypt zapisuje wszystkie pliki w repo, drukuje tabelę kontrastów WCAG
i, jeśli istnieją `~/.config/wezterm/colors/` albo `~/.claude/themes/`, kopiuje tam TOML-e i motywy Claude Code.
""")

def readme(built):
    (vc,pc),(vw,pw) = built[0], built[1]
    names = ['black','red','green','yellow','blue','magenta','cyan','white']
    rows = [("tło", pw['bg'], pc['bg']), ("tekst", pw['fg'], pc['fg']), ("kursor", pw['cursor'], pc['cursor']),
            ("zaznaczenie", pw['sel'], pc['sel']), ("podział paneli / pasek", pw['split'], pc['split'])]
    for i,n in enumerate(names):
        rows.append((f"{i} {n}", pw['ansi'][i], pc['ansi'][i]))
    for i,n in enumerate(names):
        rows.append((f"{i+8} bright {n}", pw['brights'][i], pc['brights'][i]))
    rows += [("16 orange", pw['orange'], pc['orange']), ("17 pink", pw['pink'], pc['pink'])]
    return README.substitute(ratio=f"{contrast(pw['fg'],pw['bg']):.1f}", bg_warm=pw['bg'], bg_cool=pc['bg'],
        rows="\n".join(f"| {r} | `{a}` | `{b}` |" if a != b else f"| {r} | `{a}` | wspólny |" for r,a,b in rows))

def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f: f.write(text)

def main():
    print("Baba reference (OKLCH):")
    for h in BABA:
        L,C,H = hex_to_oklch(h); print(f"  {h}  L={L:.2f} C={C:.3f} H={H:5.0f}")
    built = []
    for v in VARIANTS:
        p = build(v); built.append((v,p))
        print(f"\n== {v['name']} ==  bg {p['bg']}  fg {p['fg']}  ratio {contrast(p['fg'],p['bg']):.2f}")
        names = ['black','red','green','yellow','blue','magenta','cyan','white']
        for i,(a,b) in enumerate(zip(p['ansi'],p['brights'])):
            La,Ca,Ha = hex_to_oklch(a)
            print(f"  {i:2d} {names[i]:8s} {a} ({contrast(a,p['bg']):4.1f}:1  L={La:.2f} C={Ca:.3f} H={Ha:3.0f})   {i+8:2d} {b} ({contrast(b,p['bg']):4.1f}:1)")
        print(f"  sel {p['sel']}  fg-on-sel {contrast(p['fg'],p['sel']):.1f}  selfg-on-sel {contrast(p['brwhite'],p['sel']):.1f}  cursor {p['cursor']}  split {p['split']}  tabbg {p['bg_dim']}")
        write(os.path.join(HERE, 'wezterm', v['file']+'.toml'), toml(v,p))
        write(os.path.join(HERE, 'iterm2', v['name']+'.itermcolors'), itermcolors(p))
        if os.path.isdir(INSTALL):
            write(os.path.join(INSTALL, v['file']+'.toml'), toml(v,p)); print(f"  installed -> {INSTALL}")
        theme = claude_theme(v,p)
        write(os.path.join(HERE, 'claude-code', v['file']+'.json'), theme)
        if os.path.isdir(CLAUDE):
            write(os.path.join(CLAUDE, v['file']+'.json'), theme); print(f"  installed -> {CLAUDE}")
    write(os.path.join(HERE, 'starship', 'baba-palette.toml'), starship(built))
    write(os.path.join(HERE, 'README.md'), readme(built))
    # preview
    sections = {}
    for v,p in built:
        d = dict(v); d.update(p)
        for i,h in enumerate(p['ansi']): d[f'c{i}'] = h
        for i,h in enumerate(p['brights']): d[f'c{i+8}'] = h
        d['ratio'] = f"{contrast(p['fg'],p['bg']):.1f}"
        d['swatches'] = swatches(p)
        sections[v['key']] = TERM.substitute(d)
    vc, pc = built[0]
    accents_min = min(contrast(pc[k], pc['bg']) for k in ACCENTS)
    html = PAGE.substitute(css=CSS, cool=sections['cool'], warm=sections['warm'],
        baba_strip="".join(f'<i style="background:{h}" title="{h}"></i>' for h in BABA),
        ratio_cool=f"{contrast(pc['fg'],pc['bg']):.1f}", ratio_gray=f"{contrast(pc['brblack'],pc['bg']):.1f}",
        ratio_min=f"{accents_min:.1f}")
    write(os.path.join(HERE, 'preview', 'baba-is-dark.html'), html)
    print("\nwritten to", HERE, "->", sorted(os.listdir(HERE)))

main()
