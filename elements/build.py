#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
把 src/ 下的外壳、样式、脚本和 elements/*.html 拼成单个可离线打开的 HTML。

用法：
    python3 build.py            # 构建
    python3 build.py --check    # 只体检，不写文件
"""
import os
import re
import sys
import datetime

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ROOT, 'src')
EL_DIR = os.path.join(SRC, 'elements')
DIST = os.path.join(ROOT, 'dist')

VERSION = 'v1.2'
OUT_NAME = '网页元素库-%s个可复制组件-%s.html'

CATS = ['buttons', 'cards', 'scroll', 'charts', 'forms', 'nav', 'theme', 'mobile', 'motion', 'cursor', 'reveal']


def read(path):
    with open(path, 'r', encoding='utf-8') as f:
        return f.read()


def collect():
    files = sorted(f for f in os.listdir(EL_DIR) if f.endswith('.html'))
    blocks, stats, problems = [], {}, []
    if not files:
        problems.append('src/elements 下没有任何元素文件')
    for fn in files:
        text = read(os.path.join(EL_DIR, fn))
        # 只保留 <template> 块
        tpls = re.findall(r'<template\b.*?</template>', text, re.S)
        if not tpls:
            problems.append('%s 里没有 <template> 块' % fn)
        for t in tpls:
            m = re.search(r'data-cat="([^"]+)"', t)
            if not m:
                problems.append('%s 有一个 template 缺 data-cat' % fn)
                continue
            cat = m.group(1)
            if cat not in CATS:
                problems.append('%s 里出现未知分类：%s' % (fn, cat))
            if not re.search(r'data-name="[^"]+"', t):
                problems.append('%s 里有个 template 缺 data-name' % fn)
            if not re.search(r'data-el\b', t):
                problems.append('%s 里有个 template 缺 data-el' % fn)
            body = t[t.index('>') + 1:]
            if body.count('<style') != 1:
                problems.append('%s 里元素「%s」的 <style> 数量不是 1' % (fn, _name(t)))
            if re.search(r'https?://(?!www\.w3\.org)', body):
                for line in body.split('\n'):
                    if re.search(r'https?://', line) and 'w3.org' not in line:
                        problems.append('%s 外链：%s' % (fn, line.strip()[:80]))
                        break
            if '<img' in body:
                problems.append('%s 用了 <img>，应当改用 CSS/SVG' % fn)
            stats[cat] = stats.get(cat, 0) + 1
            blocks.append(t.strip())
    return blocks, stats, problems


def _name(t):
    m = re.search(r'data-name="([^"]+)"', t)
    return m.group(1) if m else '?'


def main():
    check_only = '--check' in sys.argv
    blocks, stats, problems = collect()
    total = len(blocks)

    css = read(os.path.join(SRC, 'app.css'))
    js = read(os.path.join(SRC, 'app.js'))
    shell = read(os.path.join(SRC, 'shell.html'))

    today = datetime.date.today().strftime('%-m 月 %-d 日') if os.uname().sysname != 'Windows' else \
        '%d 月 %d 日' % (datetime.date.today().month, datetime.date.today().day)

    # 兜底：把剩余占位符换掉
    out = (shell
           .replace('{{CSS}}', css)
           .replace('{{JS}}', js)
           .replace('{{ELEMENTS}}', '\n\n'.join(blocks))
           .replace('{{COUNT}}', str(total))
           .replace('{{VERSION}}', VERSION)
           .replace('{{DATE}}', today))

    left = re.findall(r'\{\{[A-Z_]+\}\}', out)
    if left:
        problems.append('还有没替换的占位符：%s' % ', '.join(sorted(set(left))))

    print('元素总数：%d' % total)
    for c in CATS:
        print('  %-8s %s' % (c, stats.get(c, 0)))
    print('输出大小：%.1f KB' % (len(out.encode('utf-8')) / 1024))

    if problems:
        print('\n体检问题 %d 条：' % len(problems))
        for p in problems:
            print('  ✗ ' + p)
        if check_only or problems:
            return 1

    if check_only:
        print('\n体检通过。')
        return 0

    os.makedirs(DIST, exist_ok=True)
    path = os.path.join(DIST, OUT_NAME % (total, VERSION))
    with open(path, 'w', encoding='utf-8') as f:
        f.write(out)
    print('\n已写出：' + path)
    return 0


if __name__ == '__main__':
    sys.exit(main())
