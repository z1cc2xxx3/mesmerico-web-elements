# 前端零件库 · 在线站 v1.2

一句话：把「54 个可复制网页元素」和「单文件报告页技能」发布成一个静态站，**人能用浏览器看，AI 能直接抓原文，且能判断内容有没有更新**。

线上：**https://kit.mesmerico.com**（主地址）
备用：https://dsh-frontend-kit.pages.dev

## 一、站里有什么

| 路径 | 给谁 | 内容 |
|---|---|---|
| `/` | 人 | 元素库：9 类 54 个元素，能点、能演示、深浅色切换、一键复制代码 |
| `/skills/` | 人 | 技能总览：入口 + 四份参考的目录卡片 |
| `/skills/web-report/` | 人 | SKILL.md 的网页版 |
| `/skills/web-report/SKILL.md` | **AI** | 技能原文（`text/markdown`），抓这一个就能开工 |
| `/skills/web-report/references/*.md` | **AI** | 四份参考的 markdown 原文 |
| `/for-agents.md` | **AI** | 抓取顺序 + 缓存策略：先看 manifest，再抓 SKILL.md |
| `/skills/archify/` | 人 | Archify：十种结构图各回答什么问题、和报告页怎么配合 |
| `/gallery/` | 人 | 四张可交互的示例图（Archify 生成，另一个会话产出） |
| `/llms.txt` | **AI** | 全站索引（llms.txt 约定） |
| `/manifest.json` | 程序 | 版本号、生成时间、每个文件的 sha256 |

## 二、怎么更新（就一条命令）

```bash
cd 前端零件库-在线站-v1.0
./发布.sh                  # 重建 + 发布
./发布.sh --version v1.2   # 顺手升版本号
```

它会：把两个源（元素库 / 技能包）重新合成 `_site/` → 上传到 Cloudflare Pages → 打印线上地址。

改了元素库或技能包之后都要跑一次，站点才会更新。**源永远是本地那两份包，站只是产物**，不要在 `_site/` 里手改。

## 三、目录

```
前端零件库-在线站-v1.0/
├── build.py          合成器：元素库 + 技能包 → 静态站（含极简 Markdown 渲染）
├── 发布.sh           一条命令发布
├── _site/            产物（每次重建整个覆盖）
├── 截图-线上/        线上验证截图
└── README-在线站-v1.0.md
```

源目录（同级）：
- `网页元素库-54个可复制组件-v1.1/`（元素库，git tag v1.1）
- `单文件报告页技能包-v2.0/`（技能包，git tag v2.0）

## 四、为什么这么设计（给 AI 持续学习用）

1. **原文可抓**：技能内容以纯 markdown 发布，AI 不需要浏览器渲染，也不需要登录。
2. **有版本可判断**：`manifest.json` 里的 `generated_at` 与每个文件的 `sha256` 会变；AI 缓存后回来比对一次就知道该不该重抓。
3. **有抓取说明**：`/for-agents.md` 明确写了「先看 manifest → 再抓 SKILL.md → 需要细节再按需抓参考」，不需要猜。
4. **两份内容一个源**：站是构建产物，本地包才是事实来源，永远不会出现「站上一个版本、本机一个版本」。

## 四点五、域名

`kit.mesmerico.com` 已生效：Cloudflare DNS 里是 `CNAME kit → dsh-frontend-kit.pages.dev`（已代理），Pages 项目里域名状态 active，证书由 Google Trust Services 签发。

**注意本机代理**：这台机器的 FlClash 会把新域名拦掉（curl 报 TLS 握手失败、浏览器打不开）。绕过代理直连是 200。如果浏览器打不开：
1. 在 FlClash 里给 `*.mesmerico.com` 加直连规则，或重启代理让它重新拉规则；
2. 临时用备用地址 `https://dsh-frontend-kit.pages.dev`。

想让我以后自动维护 DNS，可给一个只含 `Zone.DNS:Edit` 权限的 API Token。

## 五、限制

- 站是纯静态：没有搜索后端、没有登录、没有数据收集。
- Cloudflare Pages 项目名 `dsh-frontend-kit`，账号与 wrangler 登录状态见记忆索引。
- 中文文件名在 URL 里会被编码（如 `%E8%AE%BE%E8%AE%A1`），能正常访问，但不适合手动敲；对外分享请用 `/skills/` 入口页。

---

作者：晨曦 + DSH · 版本 v1.2 · 2026-11-29
