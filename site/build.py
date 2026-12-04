#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
把「网页元素库」和「单文件报告页技能包」合成为一个可部署的静态站。

产出 _site/：
  index.html                     元素库（交互版，64 个元素）
  skills/index.html              技能总览
  skills/web-report/index.html   SKILL.md 渲染页
  skills/web-report/SKILL.md     原始 markdown（给 AI 直接抓）
  skills/web-report/references/  四份参考，md 原文 + html 渲染
  llms.txt                       给 LLM 的抓取索引
  manifest.json                  版本 + 每个文件的 sha256（用来判断有没有更新）
  robots.txt / sitemap.xml

用法：python3 build.py [--version v1.0]
"""
import hashlib
import json
import os
import re
import shutil
import sys
import datetime
import html as H

ROOT = os.path.dirname(os.path.abspath(__file__))
WS = os.path.dirname(ROOT)
LIB = os.path.join(WS, 'elements')
SKILL = os.path.join(WS, 'skill')
# 图库源在仓库外（另一个会话的产出），CI 里不存在时会自动跳过
ARCH = os.environ.get('ARCHIFY_DIR') or os.path.join(os.path.dirname(WS), 'Archify-研究-v1.0')

# 投递目录：Leo / lead 把定稿的图直接放这里，构建时自动进图库，不需要改代码
GALLERY_SOURCE = os.path.join(WS, 'site', 'gallery-source')

# 图库：源文件 → 站内路径 + 说明
GALLERY = [
    ('十种图-示例画廊-v1.0/00-overview-ten-types.html', 'ten-types.html',
     '十种图全图型对照', '一张图看全 Archify 能画的十种结构图，点开任意一种都能进去看细节'),
    ('样例-archify自带示例/Archify示例-Web应用架构-v1.0.html', 'web-arch.html',
     'Web 应用架构样例', '官方示例：谁和谁连着、边界在哪，点方块可逐级查看'),
    ('十种图-示例画廊-v1.0/04-dataflow-orders-to-reconciliation.html', 'dataflow-orders.html',
     '数据流：订单到对账', '钱和单据从下单、支付、发货到对账，每一步落到哪个系统'),
    ('十种图-示例画廊-v1.0/05-lifecycle-order-states.html', 'lifecycle-order.html',
     '状态机：订单走到哪一步', '下单／已付／已发／已收／退款，哪些能退、从哪退回'),
    ('十种图-示例画廊-v1.0/06-erd-order-schema.html', 'erd-order.html',
     '表关系：订单库结构', '订单、支付、退款几张表怎么用外键连起来'),
]
OUT = os.path.join(ROOT, '_site')

SITE_VERSION = 'v1.3'
SITE_URL = 'https://kit.mesmerico.com'
SITE_NAME = '前端零件库'
SITE_TAG = '元素库 + 报告页技能，给人和给 AI 各一份'


# ---------------- 极简 Markdown 渲染（够用即可） ----------------
def md_inline(s):
    s = H.escape(s)
    s = re.sub(r'`([^`]+)`', r'<code>\1</code>', s)
    s = re.sub(r'\*\*([^*]+)\*\*', r'<strong>\1</strong>', s)
    s = re.sub(r'(?<!\*)\*([^*]+)\*(?!\*)', r'<em>\1</em>', s)
    s = re.sub(r'\[([^\]]+)\]\((https?://[^)]+)\)', r'<a href="\2" rel="noopener">\1</a>', s)
    return s


def md_to_html(md, title_shift=0):
    lines = md.split('\n')
    out, i = [], 0
    list_open = None

    def close_list():
        nonlocal list_open
        if list_open:
            out.append('</%s>' % list_open)
            list_open = None

    while i < len(lines):
        ln = lines[i]

        # 代码块
        if ln.strip().startswith('```'):
            close_list()
            lang = ln.strip()[3:].strip()
            i += 1
            buf = []
            while i < len(lines) and not lines[i].strip().startswith('```'):
                buf.append(lines[i])
                i += 1
            i += 1
            body = H.escape('\n'.join(buf))
            out.append('<pre class="code"><code%s>%s</code></pre>'
                       % (' data-lang="%s"' % H.escape(lang) if lang else '', body))
            continue

        # 表格
        if ln.strip().startswith('|') and i + 1 < len(lines) and re.match(r'^\s*\|[\s:\-|]+\|\s*$', lines[i + 1]):
            close_list()
            head = [c.strip() for c in ln.strip().strip('|').split('|')]
            i += 2
            rows = []
            while i < len(lines) and lines[i].strip().startswith('|'):
                rows.append([c.strip() for c in lines[i].strip().strip('|').split('|')])
                i += 1
            t = ['<div class="table-wrap"><table><thead><tr>']
            t += ['<th>%s</th>' % md_inline(c) for c in head]
            t.append('</tr></thead><tbody>')
            for r in rows:
                t.append('<tr>' + ''.join('<td>%s</td>' % md_inline(c) for c in r) + '</tr>')
            t.append('</tbody></table></div>')
            out.append(''.join(t))
            continue

        # 标题
        m = re.match(r'^(#{1,6})\s+(.*)$', ln)
        if m:
            close_list()
            lv = min(6, len(m.group(1)) + title_shift)
            out.append('<h%d>%s</h%d>' % (lv, md_inline(m.group(2)), lv))
            i += 1
            continue

        # 分隔线
        if re.match(r'^\s*---+\s*$', ln):
            close_list()
            out.append('<hr>')
            i += 1
            continue

        # 引用
        if ln.strip().startswith('>'):
            close_list()
            buf = []
            while i < len(lines) and lines[i].strip().startswith('>'):
                buf.append(lines[i].strip().lstrip('>').strip())
                i += 1
            out.append('<blockquote>%s</blockquote>' % md_inline(' '.join(buf)))
            continue

        # 列表
        mu = re.match(r'^(\s*)[-*]\s+(.*)$', ln)
        mo = re.match(r'^(\s*)\d+\.\s+(.*)$', ln)
        if mu or mo:
            want = 'ul' if mu else 'ol'
            if list_open != want:
                close_list()
                out.append('<%s>' % want)
                list_open = want
            out.append('<li>%s</li>' % md_inline((mu or mo).group(2)))
            i += 1
            continue

        # 空行
        if not ln.strip():
            close_list()
            i += 1
            continue

        # 段落
        close_list()
        out.append('<p>%s</p>' % md_inline(ln))
        i += 1

    close_list()
    return '\n'.join(out)


def strip_frontmatter(md):
    m = re.match(r'^---\n(.*?)\n---\n?', md, re.S)
    meta = {}
    if m:
        for line in m.group(1).split('\n'):
            if ':' in line and not line.startswith(' '):
                k, v = line.split(':', 1)
                meta[k.strip()] = v.strip()
        return md[m.end():], meta
    return md, meta



def render_doc(md_text):
    """返回 (标题, 正文HTML)：用文首一级标题当页面标题，正文从二级开始。"""
    m = re.search(r'^#\s+(.+)$', md_text, re.M)
    title = m.group(1).strip() if m else '未命名'
    body_md = re.sub(r'^#\s+.+\n', '', md_text, count=1, flags=re.M)
    return title, md_to_html(body_md, title_shift=1)

# ---------------- 页面模板 ----------------
PAGE = """<!DOCTYPE html>
<html lang="zh-CN" data-theme="dark">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} · {site}</title>
<meta name="description" content="{desc}">
<style>{css}</style>
<script>
(function(){{try{{
  var q=new URLSearchParams(location.search).get('theme');
  if(q==='light'||q==='dark'){{document.documentElement.dataset.theme=q;return;}}
  var t=localStorage.getItem('kit-theme');
  if(t==='light'||t==='dark')document.documentElement.dataset.theme=t;
}}catch(e){{}}}})();
</script>
</head>
<body>
<div class="bg-glow"></div><div class="bg-grid"></div>
<header class="top">
  <a class="brand" href="{root}index.html"><span class="dot"></span>{site}<small>{ver}</small></a>
  <nav>
    <a href="{root}index.html">元素库</a>
    <a href="{root}skills/index.html" class="on">技能</a>
    <a href="{root}gallery/index.html">图库</a>
    <a href="{root}llms.txt">llms.txt</a>
  </nav>
  <button class="tw" id="tw" type="button" aria-label="切换深浅色">◐</button>
</header>
<main class="doc">
{body}
</main>
<footer class="foot">
  <span>{site} {ver} · 更新 {date}</span>
  <span>给人看的页面 · 给 AI 的原文在 <code>/skills/web-report/SKILL.md</code> 与 <code>/llms.txt</code></span>
</footer>
<div class="toast" id="toast"></div>
<script>
(function(){{
  var b=document.getElementById('tw');
  b&&b.addEventListener('click',function(){{
    var d=document.documentElement, n=d.dataset.theme==='dark'?'light':'dark';
    d.dataset.theme=n; try{{localStorage.setItem('kit-theme',n)}}catch(e){{}}
  }});
  document.querySelectorAll('pre.code').forEach(function(pre){{
    var btn=document.createElement('button');
    btn.className='cp'; btn.type='button'; btn.textContent='复制';
    btn.addEventListener('click',function(){{
      var txt=pre.innerText, done=function(){{btn.textContent='已复制 ✓';setTimeout(function(){{btn.textContent='复制'}},1600)}};
      var fallback=function(){{try{{var ta=document.createElement('textarea');ta.value=txt;ta.style.cssText='position:fixed;opacity:0';document.body.appendChild(ta);ta.select();document.execCommand('copy');document.body.removeChild(ta);done();}}catch(e){{}}}};
      var timer=setTimeout(fallback,1200);
      if(navigator.clipboard&&navigator.clipboard.writeText){{
        navigator.clipboard.writeText(txt).then(function(){{clearTimeout(timer);done()}},function(){{clearTimeout(timer);fallback()}});
      }} else {{clearTimeout(timer);fallback();}}
    }});
    pre.appendChild(btn);
  }});
}})();
</script>
</body>
</html>
"""

CSS = """
:root{--bg:#080b12;--bg2:#0d1220;--card:rgba(255,255,255,.045);--brd:rgba(255,255,255,.09);
--text:#e8ecf4;--text2:#a8b2c6;--text3:#6f7c93;--accent:#5eead4;--accent2:#7c9dff;
--code:rgba(0,0,0,.38);--nav:rgba(8,11,18,.78);
--font:-apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",system-ui,sans-serif;
--mono:ui-monospace,SFMono-Regular,"SF Mono",Menlo,Consolas,monospace;}
html[data-theme=light]{--bg:#f4f6fb;--bg2:#eaeef7;--card:#fff;--brd:rgba(16,24,40,.09);
--text:#131a28;--text2:#3f4a5f;--text3:#72809a;--accent:#0d9488;--accent2:#3b5bdb;
--code:rgba(16,24,40,.055);--nav:rgba(244,246,251,.82);}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--text);font:400 15px/1.75 var(--font);
-webkit-font-smoothing:antialiased}
.bg-glow,.bg-grid{position:fixed;inset:0;pointer-events:none;z-index:0}
.bg-glow{background:radial-gradient(680px 420px at 12% -6%,color-mix(in srgb,var(--accent) 14%,transparent),transparent 70%),
radial-gradient(560px 380px at 88% 0%,color-mix(in srgb,var(--accent2) 13%,transparent),transparent 70%)}
.bg-grid{background-image:linear-gradient(to right,color-mix(in srgb,var(--text) 6%,transparent) 1px,transparent 1px),
linear-gradient(to bottom,color-mix(in srgb,var(--text) 6%,transparent) 1px,transparent 1px);
background-size:64px 64px;-webkit-mask-image:radial-gradient(ellipse 80% 50% at 50% 0%,#000 10%,transparent 78%);
mask-image:radial-gradient(ellipse 80% 50% at 50% 0%,#000 10%,transparent 78%)}
.top{position:sticky;top:0;z-index:9;display:flex;align-items:center;gap:18px;height:56px;padding:0 24px;
background:var(--nav);backdrop-filter:blur(16px) saturate(1.4);border-bottom:1px solid var(--brd)}
.brand{display:flex;align-items:center;gap:9px;font-weight:600;color:var(--text);text-decoration:none}
.brand .dot{width:8px;height:8px;border-radius:50%;background:linear-gradient(135deg,var(--accent),var(--accent2))}
.brand small{font-weight:400;font-size:11px;color:var(--text3);font-family:var(--mono)}
.top nav{display:flex;gap:4px;margin-left:auto}
.top nav a{padding:6px 11px;border-radius:8px;font-size:13px;color:var(--text2);text-decoration:none}
.top nav a:hover{background:color-mix(in srgb,var(--text) 7%,transparent);color:var(--text)}
.top nav a.on{background:color-mix(in srgb,var(--accent) 14%,transparent);color:var(--text)}
.tw{width:32px;height:32px;border-radius:9px;border:1px solid var(--brd);background:var(--card);
color:var(--text2);cursor:pointer;font-size:14px}
.doc{position:relative;z-index:1;max-width:820px;margin:0 auto;padding:56px 24px 80px}
.doc h1{font-size:clamp(26px,4vw,38px);line-height:1.25;letter-spacing:-.02em;margin:0 0 8px;font-weight:650}
.doc .meta{color:var(--text3);font-size:12.5px;font-family:var(--mono);margin:0 0 32px}
.doc h2{font-size:clamp(19px,2.4vw,24px);margin:44px 0 10px;font-weight:640;letter-spacing:-.01em}
.doc h3{font-size:16.5px;margin:28px 0 8px;font-weight:640}
.doc p{margin:12px 0;color:var(--text2)}
.doc strong{color:var(--text)}
.doc ul,.doc ol{margin:12px 0;padding-left:22px;color:var(--text2)}
.doc li{margin:5px 0}
.doc code{font-family:var(--mono);font-size:.88em;padding:1px 5px;border-radius:5px;
background:color-mix(in srgb,var(--text) 8%,transparent);color:var(--text)}
.doc pre.code{position:relative;margin:16px 0;padding:14px 16px;border-radius:12px;overflow-x:auto;
background:var(--code);border:1px solid var(--brd);font:400 12.5px/1.65 var(--mono);color:var(--text2)}
.doc pre.code code{padding:0;background:none}
.cp{position:absolute;top:8px;right:8px;padding:3px 9px;border-radius:7px;cursor:pointer;font-size:11.5px;
border:1px solid var(--brd);background:color-mix(in srgb,var(--bg) 70%,var(--text) 10%);color:var(--text2)}
.cp:hover{color:var(--text);border-color:color-mix(in srgb,var(--accent) 40%,transparent)}
.table-wrap{overflow-x:auto;margin:16px 0}
.doc table{border-collapse:collapse;width:100%;font-size:13.5px}
.doc th,.doc td{border-bottom:1px solid var(--brd);padding:9px 11px;text-align:left;vertical-align:top}
.doc th{color:var(--text3);font-weight:600;font-size:12px;letter-spacing:.03em}
.doc td{color:var(--text2)}
.doc blockquote{margin:16px 0;padding:10px 16px;border-left:2px solid var(--accent);
background:color-mix(in srgb,var(--accent) 7%,transparent);border-radius:0 10px 10px 0;color:var(--text2)}
.doc hr{border:0;border-top:1px solid var(--brd);margin:36px 0}
.doc a{color:var(--accent);text-decoration:none;border-bottom:1px solid color-mix(in srgb,var(--accent) 40%,transparent)}
.foot{position:relative;z-index:1;max-width:820px;margin:0 auto;padding:24px;border-top:1px solid var(--brd);
color:var(--text3);font-size:12px;display:flex;flex-wrap:wrap;gap:10px;justify-content:space-between}
.foot code{font-family:var(--mono)}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:14px;margin:24px 0}
.card{display:block;padding:18px;border-radius:14px;border:1px solid var(--brd);background:var(--card);
text-decoration:none;border-bottom:1px solid var(--brd)}
.card:hover{border-color:color-mix(in srgb,var(--accent) 40%,transparent)}
.card h3{margin:0 0 6px;color:var(--text);font-size:15px}
.card p{margin:0;font-size:13px;color:var(--text3)}
.card .tag{display:inline-block;margin-top:10px;font:500 10.5px/1.6 var(--mono);padding:0 6px;border-radius:4px;
background:color-mix(in srgb,var(--accent) 14%,transparent);color:var(--accent)}
"""


def page(title, desc, body, root='', ver=SITE_VERSION, date=''):
    return PAGE.format(title=title, desc=H.escape(desc), site=SITE_NAME, ver=ver,
                       css=CSS, body=body, root=root, date=date)


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(65536), b''):
            h.update(chunk)
    return h.hexdigest()


def main():
    ver = SITE_VERSION
    for i, a in enumerate(sys.argv):
        if a == '--version' and i + 1 < len(sys.argv):
            ver = sys.argv[i + 1]
    today = datetime.date.today().isoformat()

    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)

    # ---------- 1. 元素库 ----------
    lib_files = [f for f in os.listdir(os.path.join(LIB, 'dist')) if f.endswith('.html')]
    lib_src = os.path.join(LIB, 'dist', lib_files[0])
    shutil.copyfile(lib_src, os.path.join(OUT, 'index.html'))
    # 在元素库页顶栏插一个「图库」入口（只影响线上这份，离线单文件保持不变）
    _p = os.path.join(OUT, 'index.html')
    _h = open(_p, encoding='utf-8').read()
    _link = ('<a class="site-nav-link" href="/gallery/">图库</a>'
             '<a class="site-nav-link" href="/skills/">技能</a>')
    if '<label class="search">' in _h:
        _h = _h.replace('<label class="search">', _link + '<label class="search">', 1)
        _css = ('<style>.site-nav-link{display:inline-flex;align-items:center;height:32px;padding:0 11px;'
                'border-radius:9px;font-size:13px;color:var(--text2);text-decoration:none;'
                'border:1px solid var(--card-brd);background:var(--preview-bg);margin-left:2px}'
                '.site-nav-link:hover{color:var(--text);background:color-mix(in srgb,var(--text) 7%,transparent)}'
                '@media(max-width:600px){.site-nav-link{display:none}}</style>')
        _h = _h.replace('</head>', _css + '</head>', 1)
        open(_p, 'w', encoding='utf-8').write(_h)
    lib_ver = re.search(r'v(\d+\.\d+)', lib_files[0]).group(0)
    lib_count = len(re.findall(r'<template data-el', open(lib_src, encoding='utf-8').read()))

    # ---------- 2. 技能页 ----------
    sk_dir = os.path.join(OUT, 'skills', 'web-report')
    os.makedirs(os.path.join(sk_dir, 'references'), exist_ok=True)

    skill_md = open(os.path.join(SKILL, 'SKILL.md'), encoding='utf-8').read()
    body_md, meta = strip_frontmatter(skill_md)
    r = re.search(r'VERSION|v2\.\d', skill_md)
    skill_ver = 'v2.1'

    sk_title, rendered = render_doc(body_md)
    rendered = rendered.replace('references/', '')
    rendered = re.sub(r'href="([^"]+?)\.md"', r'href="\1.html"', rendered)
    body = ('<h1>%s</h1><p class="meta">技能入口 %s · %s · 更新 %s · 原始文件 <a href="SKILL.md">SKILL.md</a></p>%s'
            % (sk_title, meta.get('name', 'dsh-web-report'), skill_ver, today, rendered))
    open(os.path.join(sk_dir, 'index.html'), 'w', encoding='utf-8').write(
        page(sk_title, '报告页技能的完整说明', body, root='../../', date=today))
    shutil.copyfile(os.path.join(SKILL, 'SKILL.md'), os.path.join(sk_dir, 'SKILL.md'))

    refs = []
    for fn in sorted(os.listdir(os.path.join(SKILL, 'references'))):
        if not fn.endswith('.md'):
            continue
        raw = open(os.path.join(SKILL, 'references', fn), encoding='utf-8').read()
        stem = fn[:-3]
        title, html_body = render_doc(raw)
        html_body = re.sub(r'href="([^"]+?)\.md"', r'href="\1.html"', html_body)
        b = ('<h1>%s</h1><p class="meta">%s · 更新 %s · 原始文件 <a href="%s.md">%s.md</a></p>%s'
             % (title, fn, today, stem, stem, html_body))
        open(os.path.join(sk_dir, 'references', stem + '.html'), 'w', encoding='utf-8').write(
            page(title, title, b, root='../../../', date=today))
        shutil.copyfile(os.path.join(SKILL, 'references', fn), os.path.join(sk_dir, 'references', fn))
        refs.append({'name': fn, 'title': title, 'bytes': os.path.getsize(os.path.join(SKILL, 'references', fn))})

    # 技能总览
    cards = ['<h1>技能包</h1><p class="meta">单文件报告页 %s · 更新 %s</p>' % (skill_ver, today)]
    cards.append('<p>这套技能让 AI 把一堆材料做成「一页能直接发给人看」的报告网页：单文件、断网能用、深色高级感、手机也好看。'
                 '下面是给人读的版本；给 AI 的原文在各页右上角的原始文件链接，或者直接抓 <code>/skills/web-report/SKILL.md</code>。</p>')
    cards.append('<h2>两个技能，配着用</h2><div class="cards">')
    cards.append('<a class="card" href="web-report/index.html"><h3>SKILL.md（入口）</h3>'
                 '<p>五条硬规则、配色表、页面结构、工作流</p><span class="tag">必读</span></a>')
    for rf in refs:
        cards.append('<a class="card" href="web-report/references/%s.html"><h3>%s</h3><p>%s</p><span class="tag">%.0f KB</span></a>'
                     % (rf['name'][:-3], rf['title'], rf['name'], rf['bytes'] / 1024))
    cards.append('</div>')
    cards.append('<h2>图：交给 Archify</h2>')
    cards.append('<p>凡是「谁连着谁 / 先做什么 / 数据怎么流 / 停在哪一步」，交给 <a href="archify/index.html">Archify</a> 出一张可交互的图，'
                 '再把链接挂进报告页。图是独立单文件，别内联进报告页。</p>')
    cards.append('<div class="cards"><a class="card" href="archify/index.html"><h3>Archify 图形技能</h3>'
                 '<p>十种结构图 + 四种整页玩法，可交互、可导出</p><span class="tag">配图用</span></a>'
                 '<a class="card" href="../gallery/index.html"><h3>图库（可点开）</h3>'
                 '<p>十种图对照、独立站 SOP、AI 组织分工、Web 架构样例</p><span class="tag">示例</span></a></div>')
    cards.append('<h2>给机器用的入口</h2>')
    cards.append('<ul><li><code>/skills/web-report/SKILL.md</code> —— 技能原文，AI 直接抓这个就能用</li>'
                 '<li><code>/llms.txt</code> —— 全站可抓取内容索引（含用途说明）</li>'
                 '<li><code>/manifest.json</code> —— 版本号与每个文件的 sha256，用来判断有没有更新</li></ul>')
    open(os.path.join(OUT, 'skills', 'index.html'), 'w', encoding='utf-8').write(
        page('技能包', '单文件报告页技能', ''.join(cards), root='../', date=today))

    # ---------- 2.5 Archify：技能页 + 图库 ----------
    gdir = os.path.join(OUT, 'gallery')
    os.makedirs(gdir, exist_ok=True)
    published = []

    # 1) 先发布投递目录里的图（文件名即站内地址，标题取 <title>）
    if os.path.isdir(GALLERY_SOURCE):
        for fn in sorted(os.listdir(GALLERY_SOURCE)):
            if not fn.endswith('.html'):
                continue
            src = os.path.join(GALLERY_SOURCE, fn)
            dst_name = fn
            raw = open(src, encoding='utf-8', errors='ignore').read()
            m = re.search(r'<title>([^<]+)</title>', raw)
            title = (m.group(1).strip() if m else fn[:-5])
            # 可选：同名 .desc 文件写一句人话说明；没有就用中性文案
            desc_path = src + '.desc'
            if os.path.exists(desc_path):
                desc = open(desc_path, encoding='utf-8').read().strip().split('\n')[0]
            else:
                desc = '由 Archify 生成的可交互图，点开可逐级查看'
            shutil.copyfile(src, os.path.join(gdir, dst_name))
            published.append((dst_name, title, desc, os.path.getsize(src)))

    # 2) 再发布仓库外的固定示例（Archify 研究目录，CI 里通常不存在）
    for src_rel, dst_name, title, desc in GALLERY:
        src = os.path.join(ARCH, src_rel)
        if not os.path.exists(src):
            continue
        shutil.copyfile(src, os.path.join(gdir, dst_name))
        published.append((dst_name, title, desc, os.path.getsize(src)))

    arch_body = [
        '<h1>Archify：把系统画成图</h1>',
        '<p class="meta">技能 archify · 版本 3.3 · 由本地插件 @tt-a1i/archify-dsh 提供 · 示例由另一会话产出</p>',
        '<p>Archify 出的是<strong>可交互的网页图</strong>：点方块能看它负责什么、连着谁；深浅两套配色；能导出图片、PDF、视频。'
        '它和报告页技能是搭档——报告页负责「讲清楚」，图负责「看一眼就懂」。</p>',
        '<h2>十种图，各回答一个问题</h2>',
        '<div class="table-wrap"><table><thead><tr><th>图型</th><th>一句话</th><th>什么时候用</th></tr></thead><tbody>',
        ''.join('<tr><td>%s</td><td>%s</td><td>%s</td></tr>' % (a, b, c) for a, b, c in [
            ('架构图', '谁和谁连着，边界在哪', '讲清一个系统由哪些部分组成'),
            ('流程图', '先做什么，哪里会分叉', '写 SOP、审批、上线步骤'),
            ('时序图', '谁先开口，谁后回话', '讲一次接口调用或登录过程'),
            ('数据流图', '数据从哪来、到哪去', '讲报表口径、隐私数据流向'),
            ('状态图', '现在停在哪，怎么退回', '订单状态、发布流程、失败重试'),
            ('表关系图', '有哪些表，键怎么连', '设计数据库、交接数据结构'),
            ('类图', '有哪些类型，谁实现谁', '讲清代码结构和接口约定'),
            ('树状图', '从大到小怎么拆', '目录结构、能力拆解、岗位分工'),
            ('时间线', '几点几分发生了什么', '故障复盘、版本发布历史'),
            ('瀑布图', '一次请求的时间花在哪', '排查慢在哪一段'),
        ]),
        '</tbody></table></div>',
        '<h2>最容易搞混的五对</h2>',
        '<div class="table-wrap"><table><thead><tr><th>对照</th><th>一句话区别</th></tr></thead><tbody>',
        ''.join('<tr><td>%s</td><td>%s</td></tr>' % (a, b) for a, b in [
            ('架构图 / 流程图', '前者看谁连谁，后者看先做哪一步'),
            ('时序图 / 流程图', '前者看一来一回的先后，后者看步骤和分叉'),
            ('状态图 / 流程图', '前者看停在哪、怎么退回，后者看怎么走完'),
            ('时间线 / 瀑布图', '前者看几点发生，后者看每段花了多久'),
            ('树状图 / 架构图', '树只有唯一上级，架构可以有多条连接'),
        ]),
        '</tbody></table></div>',
        '<h2>图以外还有四种玩法</h2>',
        '<ul><li><strong>一页式解答</strong>：结论先行的一整页，配表格、步骤和嵌入的图</li>'
        '<li><strong>演示与视频</strong>：给图配旁白，逐段点亮，可导出 1080p 视频</li>'
        '<li><strong>改前改后对比</strong>：三种状态并排，标出新增、删除和移动</li>'
        '<li><strong>仓库体检</strong>：读代码找耦合、循环依赖和过大文件</li></ul>',
        '<h2>和报告页怎么配合</h2>',
        '<ol><li>先用报告页技能把结论、对比、边界写清楚；</li>'
        '<li>凡是「谁连着谁 / 先做什么 / 数据怎么流 / 停在哪一步」，就交给 Archify 出一张图；</li>'
        '<li>图是独立单文件，用链接或卡片挂进报告页，别把 900KB 的图内联进报告页；</li>'
        '<li>一张报告页最多两张图：一张讲结构，一张讲流程，再多读者就不看了。</li></ol>',
    ]
    if published:
        arch_body.append(('<h2>可直接点开的示例（%d 张）</h2><div class="cards">') % len(published))
        for dst, t, d, size in published:
            arch_body.append('<a class="card" href="../gallery/%s"><h3>%s</h3><p>%s</p>'
                             '<span class="tag">%.0f KB</span></a>' % (dst, t, d, size / 1024))
        arch_body.append('</div>')

    os.makedirs(os.path.join(OUT, 'skills', 'archify'), exist_ok=True)
    open(os.path.join(OUT, 'skills', 'archify', 'index.html'), 'w', encoding='utf-8').write(
        page('Archify 图形技能', '把系统画成可交互的架构图、流程图、时序图', ''.join(arch_body), root='../../', date=today))

    # 图库索引
    gl = ['<h1>图库</h1><p class="meta">由 Archify 生成 · 点开任意一张都能交互</p>',
          '<p>这些不是截图，是可交互的单文件网页：点方块看详情、切换深浅色、缩放平移都不联网。</p>',
          '<div class="cards">']
    for dst, t, d, size in published:
        gl.append('<a class="card" href="%s"><h3>%s</h3><p>%s</p><span class="tag">%.0f KB</span></a>'
                  % (dst, t, d, size / 1024))
    gl.append('</div><p><a href="../skills/archify/index.html">← 看 Archify 技能说明</a>'
              ' ｜ <a href="../index.html">← 回元素库</a></p>')
    open(os.path.join(gdir, 'index.html'), 'w', encoding='utf-8').write(
        page('图库', 'Archify 生成的示例图', ''.join(gl), root='../', date=today))

    # ---------- 3. llms.txt ----------
    llms = """# {site}

> {tag}

这个站点同时服务两类读者：人用浏览器看元素库与文档；AI 直接抓原始 markdown。

## 元素库

- [元素库页面](/index.html)：11 类 {count} 个可复制的网页元素，含动效演示、深色/浅色切换。给人看。
- 版本：{libver}

## 报告页技能（单文件报告页）

- [SKILL.md](/skills/web-report/SKILL.md)：技能入口。五条硬规则、配色表、页面结构、工作流。**AI 用这个文件就够开工。**
- [设计规范](/skills/web-report/references/设计规范-v2.1.md)：变量、背景、卡片、表格、断点，可直接抄的 CSS
- [页面结构](/skills/web-report/references/页面结构-v2.1.md)：骨架顺序、每节怎么写、九种动效的取舍
- [组件清单](/skills/web-report/references/组件清单-v2.1.md)：54 个元素索引 + 8 段可直接粘的完整代码（索引停留在 v1.1 快照）
- [自检清单](/skills/web-report/references/自检清单-v2.1.md)：19 条交付前自检 + 9 个翻车点
- 版本：{skillver}

## 图形（Archify）

- [Archify 技能说明](/skills/archify/index.html)：十种结构图各回答什么问题、五对易混图、和报告页怎么配合
- [图库](/gallery/index.html)：{gcount} 张可交互的示例图（十种图对照 / 独立站 SOP / AI 组织分工 / Web 架构 / 数据流 / 状态机 / ERD）
- 图是独立单文件 HTML，AI 只需要知道「要图时用 Archify 生成，再挂链接」，不需要抓图本身。

## 机器可读

- [for-agents.md](/for-agents.md)：给 AI 的抓取顺序与更新策略（建议先读这个）
- [manifest.json](/manifest.json)：版本、文件清单、sha256、生成时间。轮询这个文件即可判断内容是否更新。
- 更新方式：作者改本地包 → 重新构建 → 部署，manifest 的 generated_at 与 sha256 会变。

## 使用许可

内部与客户交付可用；转载套用请保留页脚署名。
""".format(site=SITE_NAME, tag=SITE_TAG, count=lib_count, libver=lib_ver, skillver=skill_ver, gcount=len(published))
    open(os.path.join(OUT, 'llms.txt'), 'w', encoding='utf-8').write(llms)

    # ---------- 3.5 给 AI 的抓取说明 ----------
    agents = """# 给 AI 的说明（frontend kit）

本文件写给会自动来抓的 AI 助手。人类不用读。

## 这个站是什么

一个静态站，两样东西：
1. `/index.html` —— 64 个可复制的网页元素（含动效演示）
2. `/skills/web-report/` —— 「单文件报告页」技能：把材料做成一页能直接发给人看的报告网页

## 做页面之前，按这个顺序抓

1. 先抓 `/manifest.json`，记下 `generated_at`。**如果这个时间没变，说明内容没更新，可以跳过后续抓取。**
2. 再抓 `/skills/web-report/SKILL.md` —— 这是技能入口，含硬规则、配色、结构、工作流。**只抓这一个也能开工。**
3. 需要细节时按需抓：
   - `/skills/web-report/references/设计规范-v2.1.md` —— 变量、背景、卡片、表格、断点的可抄 CSS
   - `/skills/web-report/references/页面结构-v2.1.md` —— 骨架顺序、每节写法、九种动效的取舍
   - `/skills/web-report/references/组件清单-v2.1.md` —— 54 个元素索引 + 8 段可直接粘的完整代码
   - `/skills/web-report/references/自检清单-v2.1.md` —— 19 条交付自检 + 9 个翻车点
4. 以上都是纯 markdown，`Content-Type: text/markdown`，直接读即可，不需要浏览器渲染。

## 更新策略

- 作者改本地包 → 重新构建 → 部署，`manifest.json` 的 `generated_at` 与各文件 `sha256` 随之改变。
- 建议缓存 1 小时后重新校验 `generated_at`；发现变化就重抓 SKILL.md。
- 全站无跟踪、无登录、无 Cookie。

## 引用与署名

内部与客户交付可用。对外转载页脚保留「前端零件库」署名即可。
"""
    open(os.path.join(OUT, 'for-agents.md'), 'w', encoding='utf-8').write(agents)

    # ---------- 3.8 旧地址跳转 + 404 页 ----------
    redirects = """/gallery/ai-org.html        /gallery/ai-org-v1.1.html     301
/gallery/order-sop.html     /gallery/order-sop-v1.1.html  301
/gallery/ai-org             /gallery/ai-org-v1.1.html     301
/gallery/order-sop          /gallery/order-sop-v1.1.html  301
"""
    open(os.path.join(OUT, '_redirects'), 'w', encoding='utf-8').write(redirects)

    nf = """<!DOCTYPE html><html lang="zh-CN" data-theme="dark"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>页面不在了 · %s</title>
<style>body{margin:0;min-height:100vh;display:grid;place-items:center;background:#080b12;color:#e8ecf4;
font:400 15px/1.75 -apple-system,BlinkMacSystemFont,"PingFang SC",system-ui,sans-serif;text-align:center;padding:24px}
a{color:#5eead4;text-decoration:none;border-bottom:1px solid rgba(94,234,212,.4)}
h1{font-size:28px;margin:0 0 10px;font-weight:650}p{color:#a8b2c6;margin:0 0 22px}
.box{max-width:460px;padding:32px 28px;border:1px solid rgba(255,255,255,.09);border-radius:16px;
background:rgba(255,255,255,.045)}</style></head><body><div class="box">
<h1>这个地址没有页面</h1><p>可能链接旧了，或者名字打错了。</p>
<p><a href="/">回元素库</a> ｜ <a href="/gallery/">看图库</a> ｜ <a href="/skills/">看技能</a></p>
</div></body></html>""" % SITE_NAME
    open(os.path.join(OUT, '404.html'), 'w', encoding='utf-8').write(nf)

    # ---------- 4. manifest ----------
    files = []
    for dirpath, _, names in os.walk(OUT):
        for n in names:
            p = os.path.join(dirpath, n)
            rel = os.path.relpath(p, OUT).replace(os.sep, '/')
            if rel == 'manifest.json':
                continue
            files.append({'path': rel, 'bytes': os.path.getsize(p), 'sha256': sha(p)})
    files.sort(key=lambda x: x['path'])
    manifest = {
        'site': SITE_NAME,
        'site_version': ver,
        'generated_at': datetime.datetime.now().astimezone().isoformat(timespec='seconds'),
        'library': {'version': lib_ver, 'elements': lib_count, 'page': 'index.html'},
        'skill': {'name': 'dsh-web-report', 'version': skill_ver,
                  'entry': 'skills/web-report/SKILL.md',
                  'references': ['skills/web-report/references/' + rf['name'] for rf in refs]},
        'files': files,
    }
    open(os.path.join(OUT, 'manifest.json'), 'w', encoding='utf-8').write(
        json.dumps(manifest, ensure_ascii=False, indent=2))

    # ---------- 5. robots / sitemap ----------
    open(os.path.join(OUT, 'robots.txt'), 'w', encoding='utf-8').write(
        'User-agent: *\nAllow: /\n\n# AI 请优先读 /llms.txt\n')
    urls = ['/', '/skills/', '/skills/web-report/'] + \
           ['/skills/web-report/references/%s.html' % rf['name'][:-3] for rf in refs]
    sm = ['<?xml version="1.0" encoding="UTF-8"?>',
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u in urls:
        sm.append('  <url><loc>%s%s</loc><lastmod>%s</lastmod></url>' % (SITE_URL, u, today))
    sm.append('</urlset>')
    open(os.path.join(OUT, 'sitemap.xml'), 'w', encoding='utf-8').write('\n'.join(sm))

    print('站点版本 %s，元素 %d 个，技能参考 %d 份，文件 %d 个'
          % (ver, lib_count, len(refs), len(files) + 1))
    print('输出目录：' + OUT)


if __name__ == '__main__':
    main()
