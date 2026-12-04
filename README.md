# 前端零件库（Monorepo）

一个仓库，三块东西，一套 CI。

| 目录 | 是什么 | 产物 |
|---|---|---|
| `elements/` | 64 个可复制的网页元素（十一类），单文件构建 | `elements/dist/网页元素库-64个可复制组件-v1.2.html` |
| `skill/` | 「单文件报告页」技能包（v2.1），给 DSH / Grok / 任意 AI 用 | `skill/SKILL.md` + `references/` |
| `site/` | 在线站构建器：把上面两块合成 `kit.mesmerico.com` | `site/_site/`（部署产物） |

在线：**https://kit.mesmerico.com** ｜ 图库：https://kit.mesmerico.com/gallery/

## 快速开始

```bash
# 1) 构建元素库（单文件 HTML）
cd elements && ./build.sh          # → dist/*.html
python3 tools/check.py             # 体检：空白 / 溢出 / 类名撞车

# 2) 构建站点（本地预览用）
cd ../site && python3 build.py     # → _site/index.html
# 发布到 Cloudflare Pages：./发布.sh
```

## 贡献流程（强制）

`main` 有分支保护：**谁都不能直接推**，包括维护者。

```bash
git checkout -b dsh/这次改什么     # Leo 用 leo/ 前缀
git commit -m "[DSH] add: 说明"    # Leo 用 [Leo] 前缀
git push -u origin dsh/这次改什么
# 然后在 GitHub 开 PR，等 CI 的 check 变绿，再合并
```

细规矩见 [elements/协作约定-v1.1.md](elements/协作约定-v1.1.md)。

## 这个仓库由两个 agent 共同维护

DSH（办公室）与 Leo（Grok Bot）共用同一个 GitHub 账号，靠提交前缀区分：

- `[DSH]` —— 本机 DSH
- `[Leo]` —— Grok Bot（token 名 `Grok-bot-leo`）

## CI 做什么

`.github/workflows/check.yml`，每次 push / PR：

1. `elements` 构建 + 零外链检查
2. 元素数不得少于 54（防手滑删元素）
3. `site` 构建通过（图库源不在仓库里，会自动跳过）

## 许可

MIT，见 [LICENSE](LICENSE)。元素和页面代码随便拿去用，保留版权声明即可。
