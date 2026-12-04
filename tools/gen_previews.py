#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""渣宝屏保助手 · 多设备预览生成器（v2 分设备定制主题）

一屏一主题（对齐 AI_LAYOUT_GUIDE.md）：
  · door（中式暗夜）—— 海棠内凹委角双线金框、炭黑+暖金光晕  → 门禁屏 / 手机
  · light（现代浅色白板）—— 柔白渐变、纯白圆角卡、科技蓝/翡翠绿/琥珀金 → 平板
  · oled（纯黑防烧屏）—— #000 底 + 极简深炭黑卡、远距 1.45× 大字 → 电视
本机 Chrome 无头渲染，逐设备真实比例出图，最后拼合集海报。
演示数据已脱敏（云栖雅苑 / 本地 98# 汽油 / 次卧·儿童房·主卧）。
"""

import subprocess
import tempfile
from pathlib import Path
from shutil import which

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "previews"
OUT.mkdir(parents=True, exist_ok=True)
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

# ------------------------------------------------------------------ 基础（结构 + door）
BASE_CSS = r"""
*{box-sizing:border-box;margin:0;padding:0}
html,body{overflow:hidden}
body{background:
    radial-gradient(1100px 620px at 6% -16%, rgba(158,139,99,.16), rgba(0,0,0,0) 62%),#0b0c0e;
  color:var(--txt);font-family:"PingFang SC","Hiragino Sans GB","STHeiti","Microsoft YaHei",sans-serif;
  -webkit-font-smoothing:antialiased}
.board{display:flex;height:100%;width:100%;padding:var(--pad);gap:var(--gap)}
.col{display:flex;flex-direction:column;gap:var(--gap);min-width:0;min-height:0}
.card{position:relative;min-width:0;min-height:0;padding:var(--cpad);display:flex;flex-direction:column}
.card>.frame{position:absolute;inset:0;z-index:0;pointer-events:none;overflow:visible}
.card>.inner{position:relative;z-index:1;display:flex;flex-direction:column;height:100%;min-height:0}

.hd{display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:calc(var(--fs-sub)*.55)}
.ht{display:flex;align-items:center;gap:7px;font-weight:600;font-size:var(--fs-title);color:var(--txt);letter-spacing:.3px;white-space:nowrap}
.dm{width:7px;height:7px;background:var(--gold-txt);transform:rotate(45deg);flex:0 0 auto;box-shadow:0 0 6px rgba(212,184,122,.6)}
.hs{font-size:var(--fs-sub);color:var(--sub);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.hs.gold{color:var(--gold-txt)} .hs.crit{color:var(--crit-txt)} .hs.ok{color:var(--ok)}

.row{display:flex;align-items:center;justify-content:space-between;gap:10px}
.stack{display:flex;flex-direction:column;justify-content:space-around;height:100%;gap:2px}
.lbl{font-size:var(--fs-label);color:var(--dim);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.val{font-size:var(--fs-val);font-weight:700;font-variant-numeric:tabular-nums}
.val.ok{color:var(--ok)} .val.warn{color:var(--warn)} .val.crit{color:var(--crit-txt)} .val.muted{color:var(--sub)}
.note{font-size:var(--fs-note);color:var(--sub);margin-top:2px}
.note.crit{color:var(--crit-txt)} .note.warn{color:var(--warn)} .note.ok{color:var(--ok)}

.pill{display:inline-flex;align-items:center;justify-content:center;border-radius:4px;border:1px solid;line-height:1;
      padding:calc(var(--fs-pill)*.34) calc(var(--fs-pill)*.72);font-size:var(--fs-pill);font-weight:600;white-space:nowrap}
.pill.ok{color:#7dc2a2;background:rgba(30,58,46,.72);border-color:#487d64}
.pill.warn{color:#e8b254;background:rgba(68,48,18,.78);border-color:#a6752b}
.pill.crit{color:#fff5f0;background:#ac3026;border-color:#7d1e17}
.pill.off{color:#9a9486;background:#1e2126;border-color:#4e5258}
.pill.ghost{color:var(--gold-txt);background:rgba(158,139,99,.10);border-color:rgba(184,162,118,.45)}

.bar{height:6px;border-radius:3px;background:#111316;border:1px solid rgba(184,162,118,.18);overflow:hidden;margin-top:calc(var(--fs-note)*.7)}
.bar>i{display:block;height:100%;border-radius:3px}
.bar>i.ok{background:linear-gradient(90deg,#3d7359,#7dc2a2)}
.bar>i.warn{background:linear-gradient(90deg,#b8741d,#ecc06b)}
.bar>i.crit{background:linear-gradient(90deg,#9c261e,#d95548)}
.bar>i.off{background:linear-gradient(90deg,#464a4e,#606468)}

.subrow{border:1px solid rgba(184,162,118,.16);background:rgba(20,22,25,.72);border-radius:6px;
        padding:calc(var(--fs-label)*.55) calc(var(--fs-label)*.8);display:flex;align-items:center;justify-content:space-between;gap:10px}
.subrow.crit{border-color:var(--alert-bd);background:var(--alert-bg)}

.clock{font-weight:700;font-size:var(--fs-clock);line-height:.96;letter-spacing:1px;color:var(--txt);font-variant-numeric:tabular-nums}
.cdate{font-size:var(--fs-date);color:var(--sub);margin-top:calc(var(--fs-date)*.5);letter-spacing:.5px}

.alert{border:1.6px solid var(--alert-bd);background:linear-gradient(180deg,rgba(43,20,19,.96),rgba(30,15,15,.96));
       border-radius:8px;padding:calc(var(--fs-label)*.7) calc(var(--fs-label)*.9);display:flex;flex-direction:column;gap:calc(var(--fs-label)*.6)}
.alert .ah{display:flex;align-items:center;justify-content:space-between}
.alert .at{display:flex;align-items:center;gap:7px;color:var(--alert-title);font-weight:600;font-size:var(--fs-title)}
.dot{width:8px;height:8px;border-radius:50%;background:var(--crit);box-shadow:0 0 8px rgba(217,85,72,.8)}
.tag{align-self:flex-start;border:1px solid rgba(217,85,72,.42);background:rgba(172,48,38,.42);color:#ffece6;
     border-radius:4px;padding:calc(var(--fs-pill)*.36) calc(var(--fs-pill)*.72);font-size:var(--fs-pill);font-weight:600}
.clockfoot{display:flex;flex-direction:column;gap:3px;font-size:var(--fs-note);color:var(--sub)}
.clockfoot .ln{display:flex;align-items:center;gap:8px;flex-wrap:wrap}
.net{display:inline-flex;align-items:center;gap:5px;color:var(--sub);font-size:var(--fs-note)}
.net i{width:6px;height:6px;border-radius:50%;background:var(--ok);display:inline-block}

.mkt{flex:1;display:flex;flex-direction:column;gap:calc(var(--gap)*.6);min-height:0}
.mkt .m{flex:1;min-height:0;border:1px solid rgba(184,162,118,.16);border-radius:7px;
        background:rgba(16,18,22,.55);padding:calc(var(--fs-note)*.7) calc(var(--fs-note)*.9);
        display:flex;align-items:center;justify-content:space-between;gap:8px}
.mkt .ml{display:flex;flex-direction:column;justify-content:center;gap:2px;min-width:0}
.mkt .k{font-size:var(--fs-note);color:var(--sub);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.mkt .v{font-size:var(--fs-val);font-weight:700;color:var(--gold-txt);line-height:1.05;white-space:nowrap}
.mkt .d{font-size:var(--fs-note);color:var(--sub);white-space:nowrap}
.spark{position:relative;width:var(--spark-w);flex:0 0 var(--spark-w);height:84px;max-height:84px;align-self:center;
       border:1px solid rgba(184,162,118,.14);border-radius:5px;background:#0e1013;overflow:hidden}
.spark svg{position:absolute;inset:0;width:100%;height:100%}
.spark .hi,.spark .lo{position:absolute;left:3px;font-size:calc(var(--fs-note)*.72);color:rgba(154,148,134,.85);z-index:2}
.spark .hi{top:2px} .spark .lo{bottom:2px}
.spark .dotp{position:absolute;width:6px;height:6px;margin:-3px 0 0 -3px;border-radius:50%;background:var(--txt);z-index:2}

.tiles{display:flex;gap:calc(var(--gap)*.7);height:100%;min-height:0}
.tile{flex:1;border:1px solid rgba(184,162,118,.16);background:rgba(20,22,25,.6);border-radius:7px;
      padding:calc(var(--fs-note)*.6);display:flex;flex-direction:column;justify-content:space-between;min-width:0}
.tile .tk{font-size:var(--fs-note);color:var(--sub)}
.tile .tv{font-size:var(--fs-val);font-weight:700;color:var(--gold-txt)}
.tile .tv small{font-size:calc(var(--fs-note));color:var(--sub);font-weight:400}
.pills3{display:flex;gap:calc(var(--gap)*.55)}
.pills3 .pbox{flex:1;border:1px solid rgba(184,162,118,.16);background:rgba(20,22,25,.6);border-radius:6px;
              padding:calc(var(--fs-note)*.55);display:flex;flex-direction:column;align-items:center;gap:calc(var(--fs-note)*.5)}
.pills3 .pbox .pk{font-size:var(--fs-note);color:var(--sub)}
.offbar{border:1px solid rgba(184,162,118,.14);background:rgba(15,17,20,.6);border-radius:6px;
        padding:calc(var(--fs-note)*.55) calc(var(--fs-note)*.8);display:flex;align-items:center;justify-content:space-between;gap:8px}
.offbar .ol{font-size:var(--fs-note);color:var(--sub)}
.offbar .or{font-size:var(--fs-note);color:var(--ok)}
"""

# ------------------------------------------------------------------ light 主题覆盖
LIGHT_CSS = r"""
body.light{background:linear-gradient(180deg,#f3f6fb 0%,#e6edf7 100%)}
.light .card{background:#ffffff;border:1px solid #e3eaf3;border-radius:22px;box-shadow:0 14px 34px rgba(27,54,102,.09)}
.light .dm{width:11px;height:11px;border-radius:3px;background:var(--gold-txt);transform:none;box-shadow:none}
.light .ht{color:#0f172a}
.light .lbl{color:#334155}
.light .note{color:#64748b}
.light .pill.ok{color:#0d8a5c;background:rgba(16,163,102,.10);border-color:rgba(16,163,102,.38)}
.light .pill.warn{color:#b26a00;background:rgba(217,119,6,.10);border-color:rgba(217,119,6,.38)}
.light .pill.crit{color:#ffffff;background:#dc2626;border-color:#b91c1c}
.light .pill.off{color:#64748b;background:#eef2f7;border-color:#dbe3ee}
.light .pill.ghost{color:#2563eb;background:rgba(37,99,235,.08);border-color:rgba(37,99,235,.30)}
.light .bar{background:#e9eff8;border-color:#dbe4f0}
.light .bar>i.ok{background:linear-gradient(90deg,#34c08a,#10a366)}
.light .bar>i.warn{background:linear-gradient(90deg,#f2b24a,#d97706)}
.light .bar>i.crit{background:linear-gradient(90deg,#f26d6d,#dc2626)}
.light .bar>i.off{background:linear-gradient(90deg,#c3ccd9,#94a3b8)}
.light .subrow{background:#f6f9fe;border-color:#e6edf6}
.light .alert{border:1.6px solid #f3c0ba;background:linear-gradient(180deg,#fff6f5,#fdeceb);border-radius:16px}
.light .alert .at{color:#c0392b}
.light .tag{background:rgba(220,38,38,.10);border-color:rgba(220,38,38,.34);color:#b91c1c}
.light .mkt .m{background:#f7faff;border-color:#e6edf6}
.light .mkt .v{color:#0f172a}
.light .mkt .k,.light .mkt .d{color:#64748b}
.light .spark{background:#eef4fc;border-color:#dfe8f6}
.light .spark .hi,.light .spark .lo{color:#7c8aa0}
.light .tile,.light .pills3 .pbox,.light .offbar{background:#f6f9fe;border-color:#e6edf6}
.light .tile .tv{color:#2563eb}
.light .tile .tk,.light .pills3 .pbox .pk,.light .offbar .ol{color:#64748b}
.light .offbar .or{color:#0d8a5c}
.light .clockfoot{color:#64748b}
.light .net{color:#64748b}

.lt-wrap{height:100%;padding:var(--pad);display:flex;flex-direction:column;gap:16px}
.topbar{display:flex;align-items:center;justify-content:space-between}
.topbar .tl{display:flex;align-items:baseline;gap:16px}
.bt{font-size:var(--fs-clock);font-weight:800;color:#0f172a;letter-spacing:1px;line-height:1}
.bm{font-size:var(--fs-date);color:#64748b}
.chip{border:1px solid #dbe6f3;background:#fff;color:#334155;border-radius:999px;
      padding:10px 18px;font-size:var(--fs-sub);box-shadow:0 6px 16px rgba(27,54,102,.06);font-weight:600}
.bento{flex:1;min-height:0;display:grid;grid-template-columns:repeat(12,1fr);grid-template-rows:repeat(6,1fr);gap:16px}
.bento>.card{height:100%}
"""

# ------------------------------------------------------------------ oled 主题覆盖
OLED_CSS = r"""
body.oled{background:#000000}
.oled .card{background:#0d0f13;border:1px solid rgba(255,255,255,.06);border-radius:18px;box-shadow:none}
.oled .dm{background:#f5c85a;box-shadow:0 0 8px rgba(245,200,90,.5)}
.oled .ht{color:#f4f6fa}
.oled .lbl{color:#cbd3df}
.oled .note{color:#9aa4b4}
.oled .pill.ok{color:#34d399;background:rgba(52,211,153,.12);border-color:rgba(52,211,153,.32)}
.oled .pill.warn{color:#fbbf24;background:rgba(251,191,36,.12);border-color:rgba(251,191,36,.32)}
.oled .pill.crit{color:#ffffff;background:#e11d2f;border-color:#b3121f}
.oled .pill.off{color:#8b95a4;background:#171b22;border-color:#2a313c}
.oled .bar{background:#1a1e26;border-color:rgba(255,255,255,.06)}
.oled .bar>i.ok{background:linear-gradient(90deg,#1f9e73,#34d399)}
.oled .bar>i.warn{background:linear-gradient(90deg,#c98a1f,#fbbf24)}
.oled .bar>i.crit{background:linear-gradient(90deg,#b3121f,#f1705f)}
.oled .bar>i.off{background:linear-gradient(90deg,#3a4048,#5a626e)}
.oled .subrow{background:#11141a;border-color:rgba(255,255,255,.07)}
.oled .mkt .m{background:#11141a;border-color:rgba(255,255,255,.07)}
.oled .mkt .v{color:#f5c85a}
.oled .spark{background:#0a0c10;border-color:rgba(255,255,255,.08)}
.oled .spark .hi,.oled .spark .lo{color:#6b7688}
.oled .tile,.oled .pills3 .pbox,.oled .offbar{background:#11141a;border-color:rgba(255,255,255,.07)}
.oled .tile .tv{color:#f5c85a}
.oled .clockfoot{color:#9aa4b4}
.oled .ogrid{height:100%;padding:var(--pad);display:grid;
  grid-template-columns:1.1fr 1fr;grid-template-rows:1fr 1fr;gap:var(--gap)}
.oled .mkt-sm .mkt .v{font-size:42px;line-height:1.0}
.oled .mkt-sm .mkt{gap:10px}
.oled .mkt-sm .spark{height:64px;max-height:64px}
.oled .ogrid>.card{height:100%}
.oled .alert{border:1.6px solid #5a2320;background:linear-gradient(180deg,#191114,#120d0f);border-radius:14px}
.oled .alert .at{color:#f19a8c}
"""

FRAME_JS = r"""
function notched(w,h,p,r){
  const A=(cx,cy,a0,a1,st=12)=>{const o=[];for(let i=0;i<=st;i++){const a=a0+(a1-a0)*i/st;o.push([cx+r*Math.cos(a),cy+r*Math.sin(a)]);}return o;};
  let q=[];
  q.push([p+r,p]); q.push([w-p-r,p]);
  q=q.concat(A(w-p,p,Math.PI,Math.PI/2).slice(1));
  q.push([w-p,h-p-r]);
  q=q.concat(A(w-p,h-p,-Math.PI/2,-Math.PI).slice(1));
  q.push([p+r,h-p]);
  q=q.concat(A(p,h-p,0,-Math.PI/2).slice(1));
  q.push([p,p+r]);
  q=q.concat(A(p,p,Math.PI/2,0).slice(1));
  return "M"+q.map(pt=>pt[0].toFixed(2)+" "+pt[1].toFixed(2)).join(" L")+" Z";
}
function frameCards(){
  document.querySelectorAll('.card.haitang').forEach(card=>{
    const w=card.clientWidth, h=card.clientHeight;
    if(w<4||h<4) return;
    let svg=card.querySelector('svg.frame');
    if(!svg){svg=document.createElementNS('http://www.w3.org/2000/svg','svg');svg.setAttribute('class','frame');card.prepend(svg);}
    svg.setAttribute('width',w);svg.setAttribute('height',h);
    svg.setAttribute('viewBox','0 0 '+w+' '+h);
    svg.setAttribute('preserveAspectRatio','none');
    const outer=notched(w,h,1,11), inner=notched(w,h,5.5,8);
    svg.innerHTML =
      '<path d="'+outer+'" fill="url(#cardgrad)" stroke="rgba(184,162,118,0.66)" stroke-width="1.35" stroke-linejoin="round"/>'
      +'<path d="'+inner+'" fill="none" stroke="rgba(184,162,118,0.24)" stroke-width="0.9" stroke-linejoin="round"/>';
  });
}
function boot(){frameCards();requestAnimationFrame(()=>{frameCards();requestAnimationFrame(frameCards);});}
window.addEventListener('load',boot);
window.addEventListener('resize',boot);
"""

GRAD_DEF = ('<svg width="0" height="0" style="position:absolute" aria-hidden="true">'
            '<defs><linearGradient id="cardgrad" x1="0" y1="0" x2="0" y2="1">'
            '<stop offset="0" stop-color="#212327"/><stop offset="1" stop-color="#181a1e"/>'
            '</linearGradient></defs></svg>')


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def hd(title, sub="", kind="muted"):
    t = f'<div class="ht"><span class="dm"></span><span>{esc(title)}</span></div>' if title else '<div class="ht"></div>'
    return f'<div class="hd">{t}<div class="hs {kind}">{sub}</div></div>'


def pill(text, kind="ok"):
    return f'<span class="pill {kind}">{esc(text)}</span>'


def bar(ratio, kind="ok"):
    r = max(0, min(100, int(round(ratio * 100))))
    return f'<div class="bar"><i class="{kind}" style="width:{r}%"></i></div>'


def spark(series, color="#d4b87a", step=False, ref=None, fmt="%.2f", hi=None, lo=None, sid="s0"):
    vals = [float(v) for v in series]
    vmin, vmax = min(vals), max(vals)
    if ref is not None:
        vmin = min(vmin, ref - 8); vmax = max(vmax, ref + 8)
    span = vmax - vmin
    if span < 1e-6:
        vmin -= 1; vmax += 1; span = 2.0
    else:
        pad = span * 0.12; vmin -= pad; vmax += pad; span = vmax - vmin
    n = len(vals)
    pts = [(0.0 if n == 1 else 100.0 * i / (n - 1), 100.0 * (1.0 - (v - vmin) / span)) for i, v in enumerate(vals)]
    if step:
        sp = [pts[0]]
        for i in range(1, len(pts)):
            sp.append((pts[i][0], pts[i - 1][1])); sp.append(pts[i])
        pts = sp
    poly = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    area = poly + " 100,100 0,100"
    lx, ly = pts[-1]
    gid = "g" + sid
    ref_line = ""
    if ref is not None and vmin < ref < vmax:
        ry = 100.0 * (1.0 - (ref - vmin) / span)
        ref_line = f'<line x1="0" y1="{ry:.1f}" x2="100" y2="{ry:.1f}" stroke="rgba(150,150,150,.5)" stroke-width="0.8" stroke-dasharray="3 3" vector-effect="non-scaling-stroke"/>'
    hi_s = hi if hi is not None else (fmt % max(vals))
    lo_s = lo if lo is not None else (fmt % min(vals))
    return f'''<div class="spark">
  <svg viewBox="0 0 100 100" preserveAspectRatio="none">
    <defs><linearGradient id="{gid}" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="{color}" stop-opacity="0.30"/>
      <stop offset="1" stop-color="{color}" stop-opacity="0.02"/></linearGradient></defs>
    <polygon points="{area}" fill="url(#{gid})"/>
    {ref_line}
    <polyline points="{poly}" fill="none" stroke="{color}" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round" vector-effect="non-scaling-stroke"/>
  </svg>
  <span class="hi">{hi_s}</span><span class="lo">{lo_s}</span>
  <span class="dotp" style="left:{lx:.1f}%;top:{ly:.1f}%;box-shadow:0 0 6px {color};border:1px solid {color}"></span>
</div>'''


def page(canvas_w, canvas_h, css_vars, body, extra_css="", body_class=""):
    return f'''<!doctype html><html><head><meta charset="utf-8">
<style>
{BASE_CSS}
{extra_css}
:root{{{css_vars}}}
html,body{{width:{canvas_w}px;height:{canvas_h}px}}
</style></head><body class="{body_class}">
{GRAD_DEF}
{body}
<script>{FRAME_JS}</script>
</body></html>'''


def render_html(path: Path, html: str, w: int, h: int):
    with tempfile.NamedTemporaryFile("w", suffix=".html", encoding="utf-8", delete=False) as tf:
        tf.write(html); tmp = Path(tf.name)
    try:
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                        "--force-device-scale-factor=1", "--force-color-profile=srgb",
                        "--run-all-compositor-stages-before-draw", "--virtual-time-budget=5000",
                        f"--window-size={w},{h}", f"--screenshot={path}", tmp.as_uri()],
                       check=True, capture_output=True)
    finally:
        tmp.unlink(missing_ok=True)
    print("WROTE", path.name, w, h)


# ================================================================= 数据（演示/脱敏）
CLOCK = "01:48"; DATE = "12月4日 周五"; PLACE = "云栖雅苑 · 客厅"
OIL = [9.30, 9.30, 9.45, 9.45, 9.20, 9.20, 9.55, 9.55, 9.40, 9.40, 9.67, 9.67]
GOLD = [812, 806, 790, 796, 770, 760, 768, 745, 752, 770, 758, 801]
BTC = [61.0, 60.2, 58.9, 59.4, 57.1, 56.0, 56.8, 54.5, 55.2, 53.9, 53.2, 53.2]
FED = [46, 48, 47, 49.5, 48.8, 51.0, 50.2, 53, 54, 56, 58, 61]


def card(title, sub, body, kind="muted", extra="", cls=""):
    return f'<div class="card {cls}" style="{extra}"><div class="inner">{hd(title, sub, kind)}{body}</div></div>'


# ---- door 组件
def util_rows():
    rows = [("电费", "¥150.18", "本月 312 kWh · ¥37.04", "约 16.2 天", 0.82, "ok"),
            ("燃气费", "¥52.50", "本月 11.1 m³ · ¥29.41", "约 7.1 天", 0.30, "warn"),
            ("水费", "¥195.33", "上月 18.0 吨 · ¥58.86", "读数过期", 0.0, "off")]
    h = ""
    for t, v, note, days, ratio, kind in rows:
        vcls = {"ok": "ok", "warn": "warn", "off": "muted"}[kind]
        pk = "warn" if kind == "warn" else ("off" if kind == "off" else "ok")
        h += (f'<div style="display:flex;flex-direction:column;gap:2px">'
              f'<div class="row"><span class="lbl" style="color:var(--txt);font-weight:600">{t}</span>'
              f'<span class="val {vcls}">{v}</span></div>'
              f'<div class="row"><span class="note">{note}</span>{pill(days, pk)}</div>{bar(ratio,kind)}</div>')
    return f'<div class="stack" style="gap:calc(var(--gap)*.55)">{h}</div>'


def card_clock(extra=""):
    body = f'''<div class="clock">{CLOCK}</div>
    <div class="cdate">{DATE}</div>
    <div style="margin-top:calc(var(--fs-note)*1.0)">{pill("中式暗夜模式","ghost")}</div>
    <div class="alert" style="margin-top:calc(var(--gap)*.9)">
      <div class="ah"><div class="at"><span class="dot"></span>待处理提醒</div>{pill("1 项","crit")}</div>
      <div class="tag">饮水机缺水</div>
    </div>
    <div class="clockfoot" style="margin-top:auto">
      <div class="ln">天气 --</div>
      <div class="ln">室内空气 · PM2.5 83 · <span class="val crit" style="font-size:var(--fs-note)">差</span></div>
      <div class="ln"><span class="net"><i></i>NAS</span><span class="net"><i></i>网关</span><span class="net"><i></i>代理</span><span class="net"><i></i>外网</span></div>
    </div>'''
    return f'<div class="card haitang" style="{extra}"><div class="inner">{body}</div></div>'


def card_dish(extra=""):
    rows = "".join(f'<div class="subrow"><span class="lbl" style="color:var(--txt)">{n}</span>{pill("正常","ok")}</div>'
                   for n in ("漂洗剂余量", "软化盐余量"))
    return card("博西洗碗机", "程序完成", f'<div class="stack" style="gap:calc(var(--gap)*.7)">{rows}</div>', "muted", extra, "haitang")


def card_robo(extra=""):
    rows = [("传感器维护", "剩 21h（70%）", 0.70, "ok"), ("边刷剩余", "剩 191h（95%）", 0.95, "ok"),
            ("滤网剩余", "剩 148h（99%）", 0.99, "ok"), ("主刷剩余", "剩 298h（99%）", 0.99, "ok")]
    h = "".join(f'<div style="display:flex;flex-direction:column;gap:2px"><div class="row"><span class="lbl" style="color:var(--txt)">{a}</span>'
                f'<span class="val {k}" style="font-size:var(--fs-label)">{b}</span></div>{bar(r,k)}</div>' for a, b, r, k in rows)
    return card("石头扫地机器人", "充电中 100% · 水箱正常", f'<div class="stack" style="gap:calc(var(--gap)*.55)">{h}</div>', "muted", extra, "haitang")


def card_washer(extra=""):
    pills = "".join(f'<div class="pbox"><span class="pk">{n}</span>{pill("正常","ok")}</div>' for n in ("清洁剂", "柔顺剂", "专用剂"))
    tiles = "".join(f'<div class="tile"><div class="tk">{lab}</div><div class="tv">{n}<small> /40 次</small></div>{bar(rt,"ok")}</div>'
                    for lab, n, rt in (("下筒", 34, 34/40), ("左筒", 38, 38/40), ("右筒", 38, 38/40)))
    body = f'<div class="pills3" style="margin-bottom:calc(var(--gap)*.7)">{pills}</div><div class="tiles">{tiles}</div>'
    return card("三筒洗衣机", "待机 · 自动投放正常", body, "muted", extra, "haitang")


def card_util(extra=""):
    return card("水电燃气", "云栖雅苑 · 电水自动充", util_rows(), "muted", extra, "haitang")


def card_battery(extra=""):
    rows = [("厨房窗户传感器", "34%", 0.34, "warn"), ("次卧窗户传感器", "34%", 0.34, "warn"),
            ("智能门锁 电池", "50%", 0.50, "ok"), ("书房窗户传感器", "51%", 0.51, "ok")]
    h = "".join(f'<div style="display:flex;flex-direction:column;gap:2px"><div class="row"><span class="lbl" style="color:var(--txt)">{a}</span>'
                f'<span class="val {k}" style="font-size:var(--fs-label)">{b}</span></div>{bar(r,k)}</div>' for a, b, r, k in rows)
    off = '<div class="offbar" style="margin-top:auto"><span class="ol">离线待检查（1 台）· 玄关 湿度传感器</span><span class="or">余 11 台 51%–100%</span></div>'
    return card("设备电量雷达", "低电置顶", f'<div class="stack" style="gap:calc(var(--gap)*.5)">{h}</div>{off}', "muted", extra, "haitang")


def card_filters(extra=""):
    rows = [("客厅空气净化器", "18%", 0.18, "warn", "建议备货"), ("儿童房空气净化器", "71%", 0.71, "ok", ""), ("主卧空气净化器", "71%", 0.71, "ok", "")]
    h = ""
    for a, b, r, k, note in rows:
        n = f'<div class="note" style="color:var(--warn)">{note}</div>' if note else ""
        h += f'<div style="display:flex;flex-direction:column;gap:2px"><div class="row"><span class="lbl" style="color:var(--txt)">{a}</span><span class="val {k}" style="font-size:var(--fs-label)">{b}</span></div>{n}{bar(r,k)}</div>'
    return card("空气净化器滤芯", "共 3 台", f'<div class="stack" style="gap:calc(var(--gap)*.55)">{h}</div>', "muted", extra, "haitang")


def market_body(items, spark_w):
    blocks = "".join(
        f'<div class="m"><div class="ml"><span class="k">{k}</span><span class="v">{v}</span><span class="d">{d}</span></div>{sp}</div>'
        for k, v, d, sp in items)
    return f'<div class="mkt" style="--spark-w:{spark_w}">{blocks}</div>'


def card_market(items, spark_w, extra="", cls="haitang", title="行情与利率雷达", sub="01:44 更新", kind="gold"):
    return card(title, sub, market_body(items, spark_w), kind, extra, cls)


# ---- light 内容组件
def light_alert_body():
    return ('<div class="stack" style="gap:12px">'
            '<div class="subrow"><div><div class="lbl" style="color:var(--txt);font-weight:600">饮水机缺水</div>'
            '<div class="note">厨房 · 需加水</div></div>' + pill("待处理", "crit") + '</div>'
            '<div class="subrow"><div><div class="lbl" style="color:var(--txt);font-weight:600">客厅空净滤芯 18%</div>'
            '<div class="note">建议备货</div></div>' + pill("提醒", "warn") + '</div>'
            '<div class="subrow"><div><div class="lbl" style="color:var(--txt);font-weight:600">燃气余额偏低</div>'
            '<div class="note">约 7.1 天 · 可提前充值</div></div>' + pill("提醒", "warn") + '</div></div>')


def light_weather_body():
    return ('<div class="stack" style="justify-content:space-around">'
            '<div><div class="note">室外</div><div style="font-size:calc(var(--fs-val)*1.25);font-weight:800;color:#2563eb;line-height:1.1">16°C</div>'
            '<div class="note">多云转晴 · 体感 15°C</div></div>'
            '<div class="row"><span class="lbl">相对湿度</span><span class="val ok" style="font-size:var(--fs-label)">58%</span></div>'
            '<div class="row"><span class="lbl">PM2.5</span><span class="val warn" style="font-size:var(--fs-label)">83 · 差</span></div></div>')


def light_appliance_body():
    rows = [("博西洗碗机", "正常", "ok"), ("三筒洗衣机", "待机 · 自动投放", "ok"),
            ("石头扫地机", "充电中 100%", "ok"), ("客厅空净滤芯", "建议备货", "warn")]
    return '<div class="stack" style="gap:10px">' + "".join(
        f'<div class="subrow"><span class="lbl" style="color:var(--txt)">{a}</span>{pill(b,k)}</div>' for a, b, k in rows) + '</div>'


def light_util_body():
    rows = [("电费", "¥150.18", "本月 312 kWh · ¥37.04", "约 16.2 天", 0.82, "ok"),
            ("燃气费", "¥52.50", "本月 11.1 m³ · ¥29.41", "约 7.1 天", 0.30, "warn"),
            ("水费", "¥195.33", "上月 18.0 吨 · ¥58.86", "读数过期", 0.0, "off")]
    h = ""
    for t, v, note, days, ratio, kind in rows:
        vcls = {"ok": "ok", "warn": "warn", "off": "muted"}[kind]
        pk = "warn" if kind == "warn" else ("off" if kind == "off" else "ok")
        h += (f'<div style="display:flex;flex-direction:column;gap:2px">'
              f'<div class="row"><span class="lbl" style="color:var(--txt);font-weight:600">{t}</span>'
              f'<span class="val {vcls}">{v}</span></div>'
              f'<div class="row"><span class="note">{note}</span>{pill(days, pk)}</div>{bar(ratio,kind)}</div>')
    footer = ('<div class="row" style="border-top:1px solid #eef2f8;padding-top:12px">'
              '<span class="note" style="font-weight:700;color:#0f172a">本月合计 ¥398.01</span>'
              + pill("自动代扣已开启", "ok") + '</div>')
    return (f'<div style="display:flex;flex-direction:column;justify-content:space-between;height:100%;gap:12px">'
            f'<div style="display:flex;flex-direction:column;gap:16px">{h}</div>{footer}</div>')


# ================================================================= 01 门禁屏（door）
def build_01():
    vars_ = ("--pad:10px;--gap:12px;--cpad:12px 14px;"
             "--fs-title:15px;--fs-sub:11px;--fs-label:13px;--fs-val:21px;--fs-note:10.5px;--fs-pill:10.5px;--fs-clock:78px;--fs-date:15px;"
             "--txt:#f8f6f0;--sub:#9a9486;--dim:#c8c2b4;--gold-txt:#d4b87a;--alert-bg:#2b1413;--alert-bd:#853028;--alert-title:#f29c8e;"
             "--crit:#d95548;--crit-txt:#f29c8e;--warn:#e8b254;--ok:#7dc2a2;")
    mk = [("本地 98# 汽油", "¥9.67 <small style='font-size:var(--fs-note);color:var(--sub)'>/L</small>", "12/10 预计 ↑¥0.04/L", spark(OIL, "#d9b877", step=True, sid="oil")),
          ("上海金价 AU9999", "¥801.15 <small style='font-size:var(--fs-note);color:var(--sub)'>/g</small>", "今年 -17.8% · 近1月 -7.2%", spark(GOLD, "#7dc2a2", fmt="%.0f", sid="gold")),
          ("比特币 BTC / USD", "$53,204", "今年 -39.5% · 近1月 -33.7%", spark(BTC, "#7dc2a2", fmt="%.1fk", sid="btc")),
          ("美联储利率 1月议息", "加息 <span style='color:var(--crit-txt)'>61%</span>", "12月已锁加息 · 3日 +6.1pp", spark(FED, "#e58a7d", ref=50, fmt="%.0f%%", sid="fed"))]
    body = f'''<div class="board">
  <div class="col" style="flex:0 0 262px">{card_clock("flex:1")}</div>
  <div class="col" style="flex:1">{card_dish("flex:0.36")}{card_robo("flex:0.64")}</div>
  <div class="col" style="flex:1">{card_washer("flex:0.40")}{card_util("flex:0.60")}</div>
  <div class="col" style="flex:1">{card_battery("flex:0.58")}{card_filters("flex:0.42")}</div>
  <div class="col" style="flex:1.02">{card_market(mk,"120px","flex:1")}</div>
</div>'''
    render_html(OUT / "01_door_ultrawide.png", page(1920, 515, vars_, body), 1920, 515)


# ================================================================= 02 平板（light）
def build_02():
    vars_ = ("--pad:26px;--gap:16px;--cpad:24px 26px;"
             "--fs-title:21px;--fs-sub:14px;--fs-label:17px;--fs-val:30px;--fs-note:13px;--fs-pill:13px;--fs-clock:64px;--fs-date:18px;"
             "--txt:#0f172a;--sub:#64748b;--dim:#334155;--gold-txt:#2563eb;--alert-bg:#fff6f5;--alert-bd:#f3c0ba;--alert-title:#c0392b;"
             "--crit:#dc2626;--crit-txt:#dc2626;--warn:#d97706;--ok:#10a366;")
    mk = [("本地 98# 汽油", "¥9.67 <small style='font-size:var(--fs-note);color:#64748b'>/L</small>", "12/10 预计 ↑¥0.04/L", spark(OIL, "#2563eb", step=True, sid="oil")),
          ("上海金价 AU9999", "¥801.15 <small style='font-size:var(--fs-note);color:#64748b'>/g</small>", "今年 -17.8% · 近1月 -7.2%", spark(GOLD, "#10a366", fmt="%.0f", sid="gold")),
          ("比特币 BTC / USD", "$53,204", "今年 -39.5% · 近1月 -33.7%", spark(BTC, "#d97706", fmt="%.1fk", sid="btc"))]
    body = f'''<div class="lt-wrap">
  <div class="topbar">
    <div class="tl"><span class="bt">{CLOCK}</span><span class="bm">{DATE} · {PLACE}</span></div>
    <div class="chip">16°C · 多云转晴 · 空气 优</div>
  </div>
  <div class="bento">
    {card("水电燃气","云栖雅苑 · 自动充", light_util_body(), extra="grid-column:1/span 6;grid-row:1/span 3")}
    {card("待处理提醒","3 项待办", light_alert_body(), extra="grid-column:1/span 6;grid-row:4/span 3")}
    {card_market(mk,"150px",extra="grid-column:7/span 6;grid-row:1/span 3",cls="")}
    {card("天气 · 室内空气","云栖雅苑", light_weather_body(), extra="grid-column:7/span 3;grid-row:4/span 3")}
    {card("全屋家电 · 滤芯","4 项在线", light_appliance_body(), extra="grid-column:10/span 3;grid-row:4/span 3", kind="ok")}
  </div>
</div>'''
    render_html(OUT / "02_tablet_bento.png", page(1600, 1000, vars_, body, LIGHT_CSS, "light"), 1600, 1000)


# ================================================================= 03 电视（oled）
def build_03():
    vars_ = ("--pad:34px;--gap:26px;--cpad:30px 34px;"
             "--fs-title:32px;--fs-sub:20px;--fs-label:28px;--fs-val:56px;--fs-note:19px;--fs-pill:20px;--fs-clock:190px;--fs-date:26px;"
             "--txt:#f4f6fa;--sub:#9aa4b4;--dim:#cbd3df;--gold-txt:#f5c85a;--alert-bg:#140f11;--alert-bd:#5a2320;--alert-title:#f19a8c;"
             "--crit:#e11d2f;--crit-txt:#f1705f;--warn:#fbbf24;--ok:#34d399;")
    mk = [("本地 98# 汽油", "¥9.67 <small style='font-size:var(--fs-note);color:var(--sub)'>/L</small>", "12/10 预计 ↑¥0.04/L", spark(OIL, "#f5c85a", step=True, sid="oil")),
          ("上海金价 AU9999", "¥801.15 <small style='font-size:var(--fs-note);color:var(--sub)'>/g</small>", "今年 -17.8% · 近1月 -7.2%", spark(GOLD, "#34d399", fmt="%.0f", sid="gold")),
          ("比特币 BTC / USD", "$53,204", "今年 -39.5% · 近1月 -33.7%", spark(BTC, "#34d399", fmt="%.1fk", sid="btc"))]
    air = ('<div class="stack" style="gap:calc(var(--gap)*.8)">'
           '<div><div class="lbl" style="color:var(--txt);font-size:var(--fs-label)">室内空气 PM2.5</div>'
           '<div class="val warn" style="font-size:calc(var(--fs-val)*1.05);line-height:1.05">83 · 差</div>'
           '<div class="note">建议开窗通风</div></div>'
           '<div class="row"><span class="lbl" style="font-size:var(--fs-label)">客厅空净滤芯</span><span class="val warn" style="font-size:var(--fs-label)">18% · 备货</span></div>'
           '<div class="row"><span class="lbl" style="font-size:var(--fs-label)">石头扫地机</span><span class="val ok" style="font-size:var(--fs-label)">充电中 100%</span></div></div>')
    body = f'''<div class="ogrid">
  <div class="card" style="grid-column:1;grid-row:1"><div class="inner">
    <div class="clock" style="font-size:var(--fs-clock)">{CLOCK}</div>
    <div class="cdate" style="font-size:var(--fs-date)">{DATE} · {PLACE}</div>
    <div style="margin-top:auto"><span class="pill crit" style="font-size:var(--fs-label)">1 项提醒 · 饮水机缺水</span></div>
  </div></div>
  {card("水电燃气","云栖雅苑 · 自动充", util_rows(), extra="grid-column:1;grid-row:2")}
  {card_market(mk,"200px",extra="grid-column:2;grid-row:1",cls="mkt-sm")}
  {card("室内空气 · 家电","核心提醒（3 条）", air, extra="grid-column:2;grid-row:2")}
</div>'''
    render_html(OUT / "03_tv_oled.png", page(1920, 1080, vars_, body, OLED_CSS, "oled"), 1920, 1080)


# ================================================================= 04 手机（door, 9:19.5）
def build_04():
    vars_ = ("--pad:26px;--gap:16px;--cpad:18px 20px;"
             "--fs-title:23px;--fs-sub:16px;--fs-label:20px;--fs-val:30px;--fs-note:15px;--fs-pill:15px;--fs-clock:150px;--fs-date:22px;"
             "--txt:#f8f6f0;--sub:#9a9486;--dim:#c8c2b4;--gold-txt:#d4b87a;--alert-bg:#2b1413;--alert-bd:#853028;--alert-title:#f29c8e;"
             "--crit:#d95548;--crit-txt:#f29c8e;--warn:#e8b254;--ok:#7dc2a2;")
    mk = [("本地 98# 汽油", "¥9.67 <small style='font-size:var(--fs-note);color:var(--sub)'>/L</small>", "12/10 预计 ↑¥0.04/L", spark(OIL, "#d9b877", step=True, sid="oil")),
          ("上海金价 AU9999", "¥801.15 <small style='font-size:var(--fs-note);color:var(--sub)'>/g</small>", "今年 -17.8% · 近1月 -7.2%", spark(GOLD, "#7dc2a2", fmt="%.0f", sid="gold")),
          ("比特币 BTC / USD", "$53,204", "今年 -39.5% · 近1月 -33.7%", spark(BTC, "#7dc2a2", fmt="%.1fk", sid="btc")),
          ("美联储利率 1月议息", "加息 <span style='color:var(--crit-txt)'>61%</span>", "12月已锁加息 · 3日 +6.1pp", spark(FED, "#e58a7d", ref=50, fmt="%.0f%%", sid="fed"))]
    body = f'''<div class="board" style="flex-direction:column">
  {card_clock("flex:0 0 auto")}
  {card_util("flex:0 0 auto")}
  {card_battery("flex:0 0 auto")}
  {card_market(mk,"165px","flex:1 1 auto")}
</div>'''
    render_html(OUT / "04_phone_portrait.png", page(1080, 2340, vars_, body), 1080, 2340)


# ================================================================= 00 合集海报
def build_00():
    p1 = (OUT / "01_door_ultrawide.png").as_uri()
    p2 = (OUT / "02_tablet_bento.png").as_uri()
    p3 = (OUT / "03_tv_oled.png").as_uri()
    p4 = (OUT / "04_phone_portrait.png").as_uri()
    html = f'''<!doctype html><html><head><meta charset="utf-8"><style>
*{{box-sizing:border-box;margin:0;padding:0}}
html,body{{width:1920px;height:1200px;overflow:hidden}}
body{{background:
    radial-gradient(1200px 700px at 10% -10%, rgba(158,139,99,.18), rgba(0,0,0,0) 60%),
    radial-gradient(900px 600px at 100% 120%, rgba(120,90,50,.12), rgba(0,0,0,0) 60%),#0a0b0d;
  color:#f4f6fa;font-family:"PingFang SC","Hiragino Sans GB","STHeiti",sans-serif;
  padding:44px 54px;display:flex;flex-direction:column;gap:22px}}
.top{{display:flex;justify-content:space-between;align-items:flex-end}}
.top h1{{font-size:42px;letter-spacing:1px;color:#e6cd8f;font-weight:700}}
.top h1 b{{color:#f4f6fa}}
.top p{{font-size:18px;color:#9aa6b8;margin-top:10px;letter-spacing:.4px}}
.badge{{border:1px solid #b09e76;background:linear-gradient(180deg,rgba(158,139,99,.16),rgba(158,139,99,.06));
  color:#e6cd8f;padding:12px 22px;border-radius:99px;font-size:17px;font-weight:600;box-shadow:0 0 22px rgba(212,184,122,.15)}}
.stage{{flex:1;display:grid;grid-template-columns:1.5fr 0.9fr 0.66fr;grid-template-rows:1fr 1fr;gap:20px;min-height:0}}
.box{{display:flex;flex-direction:column;gap:9px;min-height:0}}
.cap{{font-size:15px;color:#d7dee8;font-weight:600;display:flex;justify-content:space-between;align-items:baseline;gap:10px}}
.cap .tt{{display:inline-flex;align-items:center;gap:8px}}
.cap span{{color:#8f9bad;font-weight:400;font-size:12px}}
.themeTag{{font-size:11px;font-weight:700;letter-spacing:.4px;padding:2px 8px;border-radius:99px}}
.tagDoor{{color:#e6cd8f;border:1px solid rgba(184,162,118,.5);background:rgba(158,139,99,.12)}}
.tagOled{{color:#f5c85a;border:1px solid rgba(245,200,90,.4);background:rgba(245,200,90,.08)}}
.tagLight{{color:#2563eb;border:1px solid rgba(37,99,235,.4);background:rgba(37,99,235,.10)}}
.bezel{{position:relative;flex:1;min-height:0;background:linear-gradient(180deg,#0a0c10,#060708);
  border:3px solid #3a4354;border-radius:16px;padding:9px;box-shadow:0 22px 50px rgba(0,0,0,.6),inset 0 0 0 1px rgba(184,162,118,.12);
  display:flex;align-items:center;justify-content:center;overflow:hidden}}
.bezel img{{max-width:100%;max-height:100%;width:auto;height:auto;display:block;border-radius:8px}}
.bezel.lightbox{{background:linear-gradient(180deg,#eef3fa,#dfe7f2);border-color:#c7d5e8}}
.phone-bezel{{border-radius:30px;border-color:#4b5568;padding:12px}}
.phone-bezel img{{border-radius:20px}}
.colphon{{grid-column:3;grid-row:1 / span 2}}
</style></head><body>
  <div class="top">
    <div>
      <h1>渣宝屏保助手 · <b>一屏一主题 · 全 Android 自适应</b></h1>
      <p>中式暗夜门禁 / OLED 远距电视 / 现代浅色平板 / 9:19.5 暗夜手机 —— 同一套引擎，按屏幕与观看距离量身换肤</p>
    </div>
    <div class="badge">Android 7.0+ · 40 KB 纯原生 · 0 WebView</div>
  </div>
  <div class="stage">
    <div class="box" style="grid-column:1 / span 2;grid-row:1">
      <div class="cap"><span class="tt">超宽带鱼门禁屏<span class="themeTag tagDoor">中式暗夜 DOOR</span></span><span>1920×515 · 5 列 · 海棠双线金框</span></div>
      <div class="bezel"><img src="{p1}"></div>
    </div>
    <div class="box colphon">
      <div class="cap"><span class="tt">手机竖屏<span class="themeTag tagDoor">暗夜 DOOR</span></span><span>9:19.5</span></div>
      <div class="bezel phone-bezel"><img src="{p4}"></div>
    </div>
    <div class="box">
      <div class="cap"><span class="tt">客厅大电视<span class="themeTag tagOled">纯黑 OLED</span></span><span>1920×1080 · 16:9</span></div>
      <div class="bezel"><img src="{p3}"></div>
    </div>
    <div class="box">
      <div class="cap"><span class="tt">横屏平板<span class="themeTag tagLight">现代浅色 LIGHT</span></span><span>1600×1000 · Bento</span></div>
      <div class="bezel lightbox"><img src="{p2}"></div>
    </div>
  </div>
</body></html>'''
    render_html(OUT / "00_showcase_all.png", html, 1920, 1200)


def main():
    if not (Path(CHROME).exists() or which("google-chrome")):
        raise SystemExit("Chrome not found at " + CHROME)
    build_01(); build_02(); build_03(); build_04(); build_00()
    print("ALL_PREVIEWS_GENERATED")


if __name__ == "__main__":
    main()
