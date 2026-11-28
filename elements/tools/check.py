#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
自动体检：用无头 Chrome 打开构建产物，逐个检查每张卡片。

查什么：
  1. 预览里到底有没有渲染出东西（空 = 元素没注入成功）
  2. 元素有没有撑破预览区（横向溢出 / 纵向盖到信息条）
  3. 深浅两套主题下都查一遍
  4. 元素间类名有没有撞车（撞车会导致样式串味）

用法：
    python3 tools/check.py                     # 查 dist 里最新产物
    python3 tools/check.py path/to/file.html
"""
import glob
import json
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(ROOT, 'dist')
CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'

PROBE = r"""
<script>
(function(){
  function measure(theme){
    document.documentElement.dataset.theme = theme;
    var rep = {theme: theme, cards: 0, empty: [], overflow: [], tall: [], tiny: []};
    var cards = document.querySelectorAll('.card');
    cards.forEach(function(card){
      rep.cards++;
      var h3 = card.querySelector('.meta h3');
      var name = h3 ? h3.textContent.trim() : '?';
      var stage = card.querySelector('.stage');
      var pv = card.querySelector('.preview');
      if (!stage || !stage.children.length) { rep.empty.push(name); return; }
      var scrollable = card.dataset.scrollX || '';
      var pvr = pv.getBoundingClientRect();
      var inner = pvr.width - 48;            /* 左右各 24 padding */
      if (!scrollable && stage.scrollWidth > inner + 6) {
        rep.overflow.push(name + ' 宽 ' + Math.round(stage.scrollWidth) + ' > ' + Math.round(inner));
      }
      var need = stage.scrollHeight + 48;
      if (!scrollable && need > pvr.height + 8) {
        rep.tall.push(name + ' 高 ' + Math.round(need) + ' > ' + Math.round(pvr.height));
      }
      var fr = stage.getBoundingClientRect();
      if (fr.width < 8 || fr.height < 4) { rep.tiny.push(name); }
    });
    return rep;
  }
  window.addEventListener('load', function(){
    setTimeout(function(){
      var r1 = measure('dark');
      var r2 = measure('light');
      var rep = {dark: r1, light: r2, count: r1.cards};
      document.title = 'CHECKJSON' + JSON.stringify(rep);
      var pre = document.createElement('pre');
      pre.id = 'checkout';
      pre.textContent = JSON.stringify(rep);
      document.body.innerHTML = '';
      document.body.appendChild(pre);
    }, 700);
  });
})();
</script>
"""


def latest_dist():
    files = sorted(glob.glob(os.path.join(DIST, '*.html')), key=os.path.getmtime)
    if not files:
        sys.exit('dist 里还没有产物，先跑 ./build.sh')
    return files[-1]


def class_collisions():
    """同一类名出现在两个不同元素里 = 撞车。"""
    files = sorted(glob.glob(os.path.join(ROOT, 'src', 'elements', '*.html')))
    seen = {}
    dup = []
    for fn in files:
        text = open(fn, encoding='utf-8').read()
        for tpl in re.findall(r'<template\b.*?</template>', text, re.S):
            name = re.search(r'data-name="([^"]+)"', tpl)
            name = name.group(1) if name else fn
            for cls in set(re.findall(r'\.(el-[a-zA-Z0-9_-]+)', tpl)):
                if cls in seen and seen[cls] != name:
                    dup.append('%s 同时出现在「%s」和「%s」' % (cls, seen[cls], name))
                else:
                    seen[cls] = name
    return sorted(set(dup))


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else latest_dist()
    html = open(src, encoding='utf-8').read()
    html = html.replace('</body>', PROBE + '\n</body>')

    tmp = tempfile.NamedTemporaryFile('w', suffix='.html', delete=False, encoding='utf-8')
    tmp.write(html)
    tmp.close()

    profile = tempfile.mkdtemp(prefix='dsh-elcheck-')
    cmd = [CHROME, '--headless=new', '--no-sandbox', '--disable-gpu',
           '--disable-dev-shm-usage', '--use-mock-keychain', '--password-store=basic',
           '--no-first-run', '--hide-scrollbars', '--virtual-time-budget=4000',
           '--window-size=1440,1024', '--user-data-dir=' + profile,
           '--dump-dom', 'file://' + tmp.name]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    dom = proc.stdout

    m = re.search(r'<pre id="checkout">(.*?)</pre>', dom, re.S)
    if not m:
        print('体检失败：页面没跑起来。Chrome 输出：')
        print((proc.stderr or '')[-1200:])
        return 1
    rep = json.loads(m.group(1).replace('&quot;', '"').replace('&amp;', '&').replace('&lt;', '<').replace('&gt;', '>'))

    total = rep['count']
    print('卡片数：%d' % total)
    bad = 0
    for theme in ('dark', 'light'):
        r = rep[theme]
        print('\n[%s 主题]' % ('深色' if theme == 'dark' else '浅色'))
        for key, label in (('empty', '没渲染出内容'), ('overflow', '横向溢出'), ('tall', '盖到了信息条'), ('tiny', '尺寸异常')):
            items = r.get(key) or []
            if items:
                bad += len(items)
                print('  ✗ %s：%d' % (label, len(items)))
                for it in items:
                    print('      - ' + it)
        if not any(r.get(k) for k in ('empty', 'overflow', 'tall', 'tiny')):
            print('  ✓ 全部正常')

    dups = class_collisions()
    if dups:
        print('\n[类名撞车]')
        for d in dups:
            print('  ✗ ' + d)
    else:
        print('\n[类名] ✓ 没有撞车')

    os.unlink(tmp.name)
    return 1 if bad or dups else 0


if __name__ == '__main__':
    sys.exit(main())
