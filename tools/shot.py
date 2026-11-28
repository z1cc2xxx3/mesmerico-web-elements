#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
截图工具（解决 Chrome 无头模式窗口最小 500px 的问题）。

Chrome headless 的窗口最窄只能到 500px，想按 390px 排版就得套一层 iframe。

用法：
    python3 tools/shot.py <html> <out.png> [宽] [高] [深色|浅色] [是否整页]
例：
    python3 tools/shot.py dist/xxx.html shots/a.png 1440 1024
    python3 tools/shot.py dist/xxx.html shots/m.png 390 844 深色
"""
import os
import subprocess
import sys
import tempfile

CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
MIN_W = 500


def shoot(src, out, w, h, theme=None, full=False):
    src = os.path.abspath(src)
    out = os.path.abspath(out)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    use_iframe = w < MIN_W
    win_w = max(MIN_W, w)

    body = 'file://' + src
    if use_iframe:
        theme_js = ''
        if theme:
            theme_js = "var d=f.contentDocument&&f.contentDocument.documentElement;if(d)d.dataset.theme='%s';" % theme
        wrapper = (
            '<!DOCTYPE html><html><head><meta charset="utf-8"><style>'
            'html,body{margin:0;background:#000;overflow:hidden}'
            'iframe{display:block;border:0;width:%dpx;height:%dpx}'
            '</style></head><body><iframe id="f" src="%s"></iframe>'
            '<script>var f=document.getElementById("f");'
            'f.addEventListener("load",function(){setTimeout(function(){%s},350)});'
            '</script></body></html>'
        ) % (w, h, body, theme_js)
        tmp = tempfile.NamedTemporaryFile('w', suffix='.html', delete=False, encoding='utf-8')
        tmp.write(wrapper)
        tmp.close()
        url = 'file://' + tmp.name
    else:
        url = body

    profile = tempfile.mkdtemp(prefix='dsh-shot-')
    cmd = [CHROME, '--headless=new', '--no-sandbox', '--disable-gpu', '--disable-dev-shm-usage',
           '--use-mock-keychain', '--password-store=basic', '--no-first-run', '--hide-scrollbars',
           '--allow-file-access-from-files',
           '--virtual-time-budget=3500',
           '--user-data-dir=' + profile,
           '--screenshot=' + out,
           '--window-size=%d,%d' % (win_w, h)]
    if full and not use_iframe:
        cmd.append('--hide-scrollbars')
    cmd.append(url)

    r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if not os.path.exists(out):
        print('截图失败：\n' + (r.stderr or '')[-900:])
        return 1
    print('%s  %dx%d  %.0f KB' % (out, w, h, os.path.getsize(out) / 1024))
    return 0


if __name__ == '__main__':
    a = sys.argv[1:]
    if len(a) < 2:
        print(__doc__)
        sys.exit(2)
    src, out = a[0], a[1]
    w = int(a[2]) if len(a) > 2 else 1440
    h = int(a[3]) if len(a) > 3 else 1024
    theme = a[4] if len(a) > 4 else None
    full = len(a) > 5 and a[5] in ('full', '整页')
    sys.exit(shoot(src, out, w, h, theme, full))
