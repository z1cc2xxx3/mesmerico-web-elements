# 投递目录：`site/gallery-source/`

**谁用**：Leo / lead 定稿的 Archify 图，直接放这里。

**怎么放**

1. 文件名就是站内地址：`独立站SOP-v1.2.html` → `https://kit.mesmerico.com/gallery/独立站SOP-v1.2.html`
2. 页面标题取 HTML 里的 `<title>`，构建时自动读，不用另写说明
3. 只收单文件、零外链的 Archify 产物（约 900KB/张）
4. 放进来 → 提交 PR（分支 `leo/gallery-xxx`）→ CI 绿 → 合并 → 我跑发布

**不要再手工改 `site/build.py` 的 GALLERY 列表**——那是仓库外的旧路径用的；投递目录会自动被扫到。
