# 网页阅读版

直接打开 [docs/index.html](../docs/index.html) 即可离线阅读。构建时使用 Node.js 22.12+ 和 marked 17.0.5。页面没有运行时依赖，全文、样式和交互均内嵌在 HTML 中，字号和上次阅读的章节仅存在本机浏览器里。

在仓库根目录安装并重建。

```bash
npm install --ignore-scripts
npm run build
npm test
python3 -m unittest discover -s tests -v
```

开卷原稿在 [chapters/00.md](../chapters/00.md)。分类目录按各节的二级标题排列，词表固定为术语、意思与例子、相关章节三列。阅读器从这些表格生成查词结果，支持中文、英文、缩写与起手牌写法。正文选词后点页顶“查词”，关闭弹窗会保留当前阅读位置。

请修改 chapters 与 appendices 中的 Markdown 原稿。第 1 章至第 21 章各章以一级标题开头，正文之后依次使用二级标题“练习”和“题解”，题号用粗体数字和英文句点。网页按相同的题号把答案折叠到题目下。第 17 章前四个二级标题各对应一手牌，第一张表是牌谱，表后至下一小节是可展开的分析。Markdown 末尾 navigation 注释以下是 GitHub 阅读导航，网页另行生成前后篇链接。

构建时检查目录和引用的本地文件、章号、题号、习题与解答的配对和阅读版文件是否与源稿一致。Python 测试另行核对牌型、组合和数值。GitHub Pages 的发布目录为 main 分支下的 docs。改稿后须将更新的 docs/index.html 与原稿一起提交。

排版使用设备本地的 Times New Roman 和宋体，macOS 对应 Songti SC，Windows 对应 SimSun。设备缺少指定字体时由浏览器回退。多行公式由 equations.cjs 和 equations.css 对齐。GitHub 直接显示 Markdown 时沿用平台字体。
