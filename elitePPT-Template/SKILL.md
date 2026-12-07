---
name: eliteppt-template
description: "依利特 Elite 品牌模板 PPT 排版：内置模板背景与安全区（logo、右上装饰、底部波浪），可直接按模板重排现有文稿或新建幻灯片；也支持用户提供其他模板 PPTX 自动提取背景与安全区。Elite brand template PPTX layout: bundled background and safe zones, relayout an existing deck or author a new template-conformant deck; also extracts zones from any user-supplied template. Use when the user asks to 按模板排版 / 套用依利特模板 / elitePPT / 避开logo / 模板化输出 PPT, or provides a template .pptx for layout."
---

# elitePPT-Template（依利特模板 PPT 排版）

把一个品牌模板 `.pptx` 变成可复用的排版约束：提取整页背景图、量出必须避开的安全区
（默认：左上 logo + 右上装饰；底部波浪允许被内容覆盖），然后把现有演示文稿或新建内容
映射进安全区，输出符合模板要求的成品 PPTX。

依赖：`officecli`（PATH 中可用）、Python 3.9+、Pillow（`pip install pillow`）。
所有脚本用 `subprocess` 调 officecli，已内置 UTF-8 解码与"批处理成功但未落盘"的重试守护。

## 内置模板（默认，免分析直接用）

`assets/` 已内置依利特模板及量好的安全区，用户未提供其他模板时直接使用，**跳过步骤 2**：

- `assets/单一模板.pptx`：原始模板文件
- `assets/template-bg.jpeg`：整页背景图（relayout 的 `--background` 直接用它）
- `assets/zones.json`：已核对的安全区（logo [1.36,0.84,5.75,2.0]、
  右上装饰 [28.31,0,33.88,3.27]、波浪顶 15.67，33.88x19.05cm，波浪可覆盖）
- `assets/template-preview.png`：模板预览，供看图核对

**换背景 / 改模板**：直接替换 `assets/template-bg.jpeg` 即可换背景图；若新背景的
logo / 装饰位置变了，对 `assets/单一模板.pptx`（或新模板）重跑 `analyze_template.py`
覆盖 `assets/zones.json`，或手改 zones 后看图核对。引用时一律用 assets 内文件的绝对路径。

## 两种模式

1. **重排现有文稿**：用户给出内容稿 + 模板。内容稿若已按下述设计空间排版可直接映射；
   否则先用 officecli 把内容稿整理到设计空间（见 `references/authoring.md`）。
2. **按模板新建文稿**：先用 officecli 在设计空间内创建全部页面（标题带、正文区、页脚
   均按约定坐标），再走同一条映射流水线。写法与配色见 `references/authoring.md`。

设计空间约定（16:9，33.87 x 19.05 cm，其他尺寸线性缩放）：
标题带 y 0.7–2.5；正文 y 2.5–18.95；左右边距 1.2；页脚线 y 18.35、页脚文字 y 18.45。

## 流水线（顺序执行，每步是下一步的门槛）

工作目录建议 `<workspace>/_tplwork/`，结束后清理。

1. **备份**：重排模式先复制原稿为 `<原名>-原稿备份.pptx`，只改副本。
2. **分析模板**（用内置模板时跳过，直接用 `assets/zones.json` + `assets/template-bg.jpeg`）：
   ```powershell
   python scripts/analyze_template.py 模板.pptx --out _tplwork
   ```
   产出 `_tplwork/template-bg.<ext>`、`zones.json`、`template-preview.png`。
   **必须用看图工具核对 preview 与 zones**：logo/装饰框是否贴合实际图形；
   自动识别失败时手改 `zones.json`（格式见 `references/example-zones.json`）。
   用户若要求底部波浪也不许覆盖，加 `--no-wave-cover`。
3. **映射并应用**：
   ```powershell
   python scripts/relayout.py 内容稿.pptx --zones <skill>/assets/zones.json --background <skill>/assets/template-bg.jpeg --out _tplwork/batch.json --apply
   ```
   `<skill>` 为本 skill 安装目录；外部模板则用 `_tplwork/` 下产物。
   不加 `--apply` 只产 batch 供审查。脚本对每页设置整页背景图，缩放/平移所有顶层形状，
   图片页自动识别图框+图注并统一缩放右对齐，左侧文字区随之伸展。
4. **修溢出**：
   ```powershell
   python scripts/fix_overflows.py 内容稿.pptx --rounds 3
   ```
   按 officecli 建议高度加高溢出文本框，直至退出码为 0。仍有非高度类问题时手工处理。
5. **验收**：`officecli validate` 通过 + `officecli view … issues --json` 为 0 +
   `officecli view … screenshot --grid 4 --out grid.png` 后**必须看图**确认：
   内容避开 logo 与右上装饰、无文字截断、图片不压装饰、背景完整。
6. **收尾**：`officecli close <文件>` 释放驻留进程；删除 `_tplwork/` 中间产物；
   交付成品与备份的文件链接。

## 必读参考

- `references/workflow.md`：各步骤细节、officecli 陷阱（驻留落盘竞态、单位换算、
  Windows 编码、batch 原子性）与验收清单。执行流水线前读。
- `references/authoring.md`：设计空间坐标表、officecli 新建页面/形状的写法、
  浅色背景配色方案。新建文稿模式时读。
- `references/example-zones.json`：zones.json 字段说明与手工示例。
