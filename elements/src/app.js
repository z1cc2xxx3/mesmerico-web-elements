/* ===== 网页元素库 · 页面逻辑 v1.0 ===== */
(function () {
  'use strict';

  var CATS = [
    { key: 'buttons', no: '01', name: '按钮与点击反馈', desc: '让人一眼知道「这里能点」，点下去还得有回应。' },
    { key: 'cards',   no: '02', name: '卡片与布局网格', desc: '把信息装进有边界的盒子，靠描边和留白分层。' },
    { key: 'scroll',  no: '03', name: '滚动动画与过渡', desc: '内容不该凭空出现，跟着滚动节奏进场。' },
    { key: 'charts',  no: '04', name: '数据图表与数字展示', desc: '纯 CSS 与 SVG 手写，不依赖任何图表库。' },
    { key: 'forms',   no: '05', name: '表单输入与开关', desc: '输入、开关、滑块，反馈要即时且明确。' },
    { key: 'nav',     no: '06', name: '导航 · 页头 · 标签页', desc: '告诉人「你在哪、还能去哪」。' },
    { key: 'theme',   no: '07', name: '深色 / 浅色主题', desc: '一套代码两套皮肤，切换要记住选择。' },
    { key: 'mobile',  no: '08', name: '手机端适配细节', desc: '窄屏不是等比缩小，是重新排一遍。' },
    { key: 'motion',  no: '09', name: '页面动效', desc: '进场、滚动、悬停——页面的节奏感就在这几下。' },
    { key: 'cursor',  no: '10', name: '光标与鼠标反馈', desc: '把鼠标本身变成设计的一部分：跟随、拖尾、聚光、推开背景。' },
    { key: 'reveal',  no: '11', name: '卡片揭示与浮层', desc: '鼠标经过时卡片怎么「让开」，点开时怎么「飞出去」。' }
  ];
  var LEVEL = { easy: '易', medium: '中', hard: '难' };

  function shortName0(it) {
    return it.name.indexOf('·') > -1 ? it.name.split('·').slice(1).join('·').trim() : it.name;
  }

  var tpls = [].slice.call(document.querySelectorAll('template[data-el]'));
  var items = tpls.map(function (t, i) {
    var d = t.dataset;
    return {
      i: i,
      cat: d.cat || 'misc',
      name: d.name || '未命名元素',
      desc: d.desc || '',
      tags: (d.tags || '').split(',').map(function (s) { return s.trim(); }).filter(Boolean),
      level: d.level || '',
      h: parseInt(d.height, 10) || 160,
      html: t.innerHTML.trim(),
      tpl: t
    };
  });

  /* ---------- 工具 ---------- */
  function el(tag, cls, txt) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (txt != null) n.textContent = txt;
    return n;
  }
  function dedent(str) {
    var lines = str.replace(/\t/g, '  ').split('\n');
    while (lines.length && !lines[0].trim()) lines.shift();
    while (lines.length && !lines[lines.length - 1].trim()) lines.pop();
    var pad = Infinity;
    lines.forEach(function (l) {
      if (!l.trim()) return;
      pad = Math.min(pad, l.match(/^ */)[0].length);
    });
    if (!isFinite(pad)) pad = 0;
    return lines.map(function (l) { return l.slice(pad); }).join('\n');
  }
  function esc(s) {
    return s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
  }
  var toastEl = document.getElementById('toast');
  var toastTimer;
  function toast(msg) {
    toastEl.textContent = msg;
    toastEl.classList.add('on');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { toastEl.classList.remove('on'); }, 1700);
  }
  /* 复制：clipboard API 在某些浏览器/环境里会一直不回调，所以加 1.2 秒兜底 */
  function copyText(text) {
    return new Promise(function (resolve, reject) {
      var settled = false;
      function finish(ok) {
        if (settled) return;
        settled = true;
        ok ? resolve() : reject(new Error('copy failed'));
      }
      function fallback() {
        try { legacyCopy(text); finish(true); } catch (e) { finish(false); }
      }
      var timer = setTimeout(fallback, 1200);
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(function () {
          clearTimeout(timer);
          finish(true);
        }, function () {
          clearTimeout(timer);
          fallback();
        });
      } else {
        clearTimeout(timer);
        fallback();
      }
    });
  }
  function legacyCopy(text) {
    var ta = document.createElement('textarea');
    ta.value = text;
    ta.setAttribute('readonly', '');
    ta.style.cssText = 'position:fixed;top:-1000px;left:-1000px;opacity:0';
    document.body.appendChild(ta);
    ta.select();
    try { document.execCommand('copy'); } catch (e) {}
    document.body.removeChild(ta);
  }

  /* innerHTML 注入的 <script> 不会执行，这里换一个真的再插一遍 */
  function activate(root) {
    [].slice.call(root.querySelectorAll('script')).forEach(function (old) {
      var s = document.createElement('script');
      for (var i = 0; i < old.attributes.length; i++) {
        s.setAttribute(old.attributes[i].name, old.attributes[i].value);
      }
      s.text = old.textContent;
      if (old.parentNode) old.parentNode.replaceChild(s, old);
    });
  }

  /* ---------- 分类计数 ---------- */
  var counts = {};
  items.forEach(function (it) { counts[it.cat] = (counts[it.cat] || 0) + 1; });
  var liveCats = CATS.filter(function (c) { return counts[c.key]; });

  /* ---------- 侧栏 ---------- */
  var rail = document.getElementById('rail');
  var CN = ['零', '一', '二', '三', '四', '五', '六', '七', '八', '九', '十', '十一', '十二'];
  var railTitle = el('p', 'rail-title', (CN[liveCats.length] || liveCats.length) + '类元素');
  rail.appendChild(railTitle);
  var chips = document.getElementById('chips');

  liveCats.forEach(function (c) {
    var a = el('a', 'rail-link');
    a.href = '#cat-' + c.key;
    a.dataset.cat = c.key;
    a.appendChild(el('span', 'n', c.no));
    a.appendChild(el('span', null, c.name));
    a.appendChild(el('span', 'c', counts[c.key]));
    rail.appendChild(a);

    var b = el('a');
    b.href = '#cat-' + c.key;
    b.dataset.cat = c.key;
    b.textContent = c.name;
    chips.appendChild(b);
  });

  /* ---------- 分类段与卡片 ---------- */
  var content = document.getElementById('content');
  var emptyEl = document.getElementById('empty');
  var cards = [];

  liveCats.forEach(function (c) {
    var sec = el('section', 'cat');
    sec.id = 'cat-' + c.key;
    sec.dataset.cat = c.key;

    var head = el('div', 'cat-head');
    head.appendChild(el('div', 'cat-no', c.no));
    var ht = el('div');
    ht.appendChild(el('h2', null, c.name));
    ht.appendChild(el('p', null, c.desc));
    head.appendChild(ht);
    head.appendChild(el('div', 'cat-count', counts[c.key] + ' 个'));
    sec.appendChild(head);

    var grid = el('div', 'grid');
    items.filter(function (it) { return it.cat === c.key; }).forEach(function (it) {
      var card = el('article', 'card');
      if (it.tpl.dataset.scrollX) card.dataset.scrollX = it.tpl.dataset.scrollX;
      card.dataset.q = (it.name + ' ' + shortName0(it) + ' ' + it.desc + ' ' + it.tags.join(' ')).toLowerCase();

      var pv = el('div', 'preview');
      pv.style.setProperty('--ph', it.h + 'px');
      var stage = el('div', 'stage');
      pv.appendChild(stage);
      card.appendChild(pv);

      var meta = el('div', 'meta');
      var txt = el('div', 'meta-txt');
      var shortName = it.name.indexOf('·') > -1
        ? it.name.split('·').slice(1).join('·').trim()
        : it.name;
      txt.appendChild(el('h3', null, shortName));
      if (it.desc) txt.appendChild(el('p', null, it.desc));
      var tags = el('div', 'tags');
      if (it.level) tags.appendChild(el('span', 'tag lv-' + it.level, LEVEL[it.level] || ''));
      it.tags.forEach(function (t) { tags.appendChild(el('span', 'tag', t)); });
      if (it.tags.length || it.level) txt.appendChild(tags);
      meta.appendChild(txt);

      var acts = el('div', 'acts');
      var copyBtn = el('button', 'btn-copy');
      copyBtn.type = 'button';
      copyBtn.textContent = '复制代码';
      var codeBtn = el('button', 'btn-code');
      codeBtn.type = 'button';
      codeBtn.textContent = '看代码';
      codeBtn.setAttribute('aria-expanded', 'false');
      acts.appendChild(copyBtn);
      acts.appendChild(codeBtn);
      meta.appendChild(acts);
      card.appendChild(meta);

      var codeBox = el('div', 'code');
      var pre = el('pre');
      var code = document.createElement('code');
      code.textContent = dedent(it.html);
      pre.appendChild(code);
      codeBox.appendChild(pre);
      card.appendChild(codeBox);

      /* 注入预览 */
      stage.innerHTML = it.html;
      activate(stage);

      copyBtn.addEventListener('click', function () {
        copyText(dedent(it.html)).then(function () {
          copyBtn.textContent = '已复制 ✓';
          copyBtn.classList.add('done');
          toast('已复制：' + it.name);
          setTimeout(function () {
            copyBtn.textContent = '复制代码';
            copyBtn.classList.remove('done');
          }, 1600);
        }).catch(function () {
          copyBtn.textContent = '复制失败';
          setTimeout(function () { copyBtn.textContent = '复制代码'; }, 1600);
        });
      });

      codeBtn.addEventListener('click', function () {
        var open = codeBox.classList.toggle('open');
        codeBtn.textContent = open ? '收起代码' : '看代码';
        codeBtn.setAttribute('aria-expanded', String(open));
      });

      grid.appendChild(card);
      cards.push(card);
    });
    sec.appendChild(grid);
    content.appendChild(sec);
  });

  /* ---------- 搜索过滤 ---------- */
  var input = document.getElementById('search');
  function filter(q) {
    q = q.trim().toLowerCase();
    var shown = 0;
    cards.forEach(function (card) {
      var hit = !q || card.dataset.q.indexOf(q) > -1;
      card.style.display = hit ? '' : 'none';
      if (hit) shown++;
    });
    [].slice.call(document.querySelectorAll('.cat')).forEach(function (sec) {
      var any = [].slice.call(sec.querySelectorAll('.card')).some(function (c) {
        return c.style.display !== 'none';
      });
      sec.style.display = any ? '' : 'none';
    });
    emptyEl.classList.toggle('on', shown === 0);
  }
  input.addEventListener('input', function () { filter(input.value); });
  document.addEventListener('keydown', function (e) {
    if ((e.key === '/' || (e.key.toLowerCase() === 'k' && (e.metaKey || e.ctrlKey))) &&
        document.activeElement !== input) {
      e.preventDefault();
      input.focus();
      input.select();
    }
    if (e.key === 'Escape' && document.activeElement === input) {
      input.value = '';
      filter('');
      input.blur();
    }
  });

  /* ---------- 主题 ---------- */
  var themeBtn = document.getElementById('themeBtn');
  themeBtn.addEventListener('click', function () {
    var next = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
    document.documentElement.dataset.theme = next;
    try { localStorage.setItem('el-lib-theme', next); } catch (e) {}
  });

  /* ---------- 阅读进度 ---------- */
  var bar = document.querySelector('.progress i');
  var toTop = document.getElementById('toTop');
  var ticking = false;
  function onScroll() {
    if (ticking) return;
    ticking = true;
    requestAnimationFrame(function () {
      var h = document.documentElement.scrollHeight - window.innerHeight;
      var p = h > 0 ? window.scrollY / h : 0;
      bar.style.width = Math.min(100, Math.max(0, p * 100)) + '%';
      toTop.classList.toggle('on', window.scrollY > 400);
      ticking = false;
    });
  }
  window.addEventListener('scroll', onScroll, { passive: true });
  onScroll();

  toTop.addEventListener('click', function () {
    window.scrollTo({ top: 0, behavior: 'smooth' });
  });

  /* ---------- 当前分类高亮 ---------- */
  var links = [].slice.call(document.querySelectorAll('.rail-link, .chips a'));
  if ('IntersectionObserver' in window) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (!en.isIntersecting) return;
        var key = en.target.dataset.cat;
        links.forEach(function (a) { a.classList.toggle('on', a.dataset.cat === key); });
      });
    }, { rootMargin: '-80px 0px -70% 0px', threshold: 0 });
    [].slice.call(document.querySelectorAll('.cat')).forEach(function (s) { io.observe(s); });
  }

  /* ---------- 首屏数字 ---------- */
  var statCount = document.getElementById('statCount');
  if (statCount) statCount.textContent = items.length;
  var statCat = document.getElementById('statCat');
  if (statCat) statCat.textContent = liveCats.length;
})();
