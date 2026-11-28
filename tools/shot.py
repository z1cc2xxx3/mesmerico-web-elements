#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
截图工具。

解决两个坑：
  1. Chrome 无头模式窗口最窄只有 500px —— 用 iframe 按真实宽度排版
  2. 分类是 JS 动态生成的，file://#锚点 在加载时还不存在 —— 加载完再用脚本滚过去

用法：
    python3 tools/shot.py <html> <out.png> [宽] [高] [深色|浅色] [锚点id]
例：
    python3 tools/shot.py dist/x.html shots/all.png 1440 1100
    python3 tools/shot.py dist/x.html shots/charts.png 1440 1100 深色 cat-charts
    python3 tools/shot.py dist/x.html shots/m.png 390 844 浅色
"""
import os
import subprocess
import sys
import tempfile

CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
MIN_W = 500


def shoot(src, out, w, h, theme=None, anchor=None):
    src = os.path.abspath(src)
    out = os.path.abspath(out)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    win_w = max(MIN_W, w)

    if theme:
        src = src + '?theme=' + theme

    actions = []
    if anchor:
        actions.append("d.documentElement.style.scrollBehavior='auto';"
                       "var t=d.getElementById('%s');if(t)t.scrollIntoView({block:'start'})" % anchor)

    wrapper = (
        '<!DOCTYPE html><html><head><meta charset="utf-8"><style>'
        'html,body{margin:0;background:#000;overflow:hidden}'
        'iframe{display:block;border:0;width:%dpx;height:%dpx}'
        '</style></head><body><iframe id="f" src="file://%s"></iframe>'
        '<script>var f=document.getElementById("f");'
        'f.addEventListener("load",function(){setTimeout(function(){'
        'try{var d=f.contentDocument;%s}catch(e){}'
        '},700)});</script></body></html>'
    ) % (w, h, src, ';'.join(actions))

    tmp = tempfile.NamedTemporaryFile('w', suffix='.html', delete=False, encoding='utf-8')
    tmp.write(wrapper)
    tmp.close()

    profile = tempfile.mkdtemp(prefix='dsh-shot-')
    cmd = [CHROME, '--headless=new', '--no-sandbox', '--disable-gpu', '--disable-dev-shm-usage',
           '--use-mock-keychain', '--password-store=basic', '--no-first-run', '--hide-scrollbars',
           '--allow-file-access-from-files', '--force-prefers-reduced-motion',
           '--virtual-time-budget=12000',
           '--user-data-dir=' + profile, '--screenshot=' + out,
           '--window-size=%d,%d' % (win_w, h), 'file://' + tmp.name]

    r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if not os.path.exists(out):
        print('截图失败：\n' + (r.stderr or '')[-900:])
        return 1
    print('%s  %dx%d  %.0f KB' % (os.path.relpath(out), w, h, os.path.getsize(out) / 1024))
    return 0


if __name__ == '__main__':
    a = sys.argv[1:]
    if len(a) < 2:
        print(__doc__)
        sys.exit(2)
    src, out = a[0], a[1]
    w = int(a[2]) if len(a) > 2 else 1440
    h = int(a[3]) if len(a) > 3 else 1024
    theme = a[4] if len(a) > 4 and a[4] in ('深色', '浅色', 'dark', 'light') else None
    if theme in ('深色', 'dark'):
        theme = 'dark'
    if theme in ('浅色', 'light'):
        theme = 'light'
    anchor = a[5] if len(a) > 5 else (a[4] if len(a) > 4 and not theme else None)
    sys.exit(shoot(src, out, w, h, theme, anchor))
