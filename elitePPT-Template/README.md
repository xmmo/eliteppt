# elitePPT-Template

一个 Codex skill：内置依利特（Elite）品牌模板的背景图与安全区（左上 logo、右上装饰、
底部波浪），可直接按模板重排现有演示文稿、或新建文稿，输出**内容避开模板图形、无溢出、
可直接交付**的 PPTX。也支持用户提供其他模板 `.pptx`，自动提取背景与安全区。

## 功能

- **内置模板**：`assets/` 内含原始模板、整页背景图、已核对的安全区数据和预览图，
  不指定模板时直接套用；替换 `assets/template-bg.jpeg` 即可换背景。
- `scripts/analyze_template.py`：从模板提取最大背景图，Pillow 墨水包围盒自动量取
  logo / 右上装饰 / 底部波浪安全区，产出 `zones.json` 与预览图供人工核对。
- `scripts/relayout.py`：把按设计空间排版的文稿映射进安全区——纵向分段压缩、
  装饰避让、文本最小高度守护、图片页统一缩放右对齐，每页套用模板背景；
  `--apply` 自带落盘校验与整批重试。
- `scripts/fix_overflows.py`：按 officecli 建议高度批量修复文本溢出，循环复查直至清零。
- 默认规则：只避开 logo 与右上装饰，底部波浪允许被内容覆盖（`--no-wave-cover` 可改为避让）。

## 依赖

- [officecli](https://github.com/iOfficeAI/OfficeCLI)（PATH 中可用）
- Python 3.9+，`pip install pillow`

## 安装

把本目录放进 Codex 的 skills 目录即可：

```powershell
# Windows
git clone https://github.com/<you>/elitePPT-Template "$env:USERPROFILE\.codex\skills\elitePPT-Template"
```

```bash
# macOS / Linux
git clone https://github.com/<you>/elitePPT-Template ~/.codex/skills/elitePPT-Template
```

## 使用

安装后在 Codex 里直接说，例如：

- 「按依利特模板重新排版 `汇报.pptx`，所有元素避开 logo 和右上装饰」（用内置模板）
- 「用 elitePPT 模板做一份 12 页的项目汇报 PPT，内容如下：……」
- 「按 `其他模板.pptx` 排版 `汇报.pptx`」（外部模板，自动分析）

Skill 会引导执行：备份 → 分析模板并核对安全区 → 映射排版 → 修溢出 →
validate / issues 清零 → 截图逐页目检 → 交付。

## 目录结构

```text
elitePPT-Template/
├── SKILL.md                  # skill 入口：模式、流水线、门槛
├── agents/openai.yaml        # 界面元数据
├── assets/
│   ├── 单一模板.pptx          # 内置依利特原始模板
│   ├── template-bg.jpeg      # 整页背景图（可直接替换换背景）
│   ├── zones.json            # 已核对的安全区数据
│   └── template-preview.png  # 模板预览
├── scripts/
│   ├── analyze_template.py   # 模板 → 背景图 + zones.json + 预览
│   ├── relayout.py           # 设计空间 → 安全区映射（officecli batch）
│   └── fix_overflows.py      # 溢出修复循环
└── references/
    ├── workflow.md           # 步骤细节、officecli 陷阱、验收清单
    ├── authoring.md          # 设计空间坐标表、新建文稿写法、配色
    └── example-zones.json    # zones.json 字段说明与手工示例
```

## 发布到 GitHub

```powershell
cd elitePPT-Template
git init
git add .
git commit -m "elitePPT-Template skill: Elite-brand template-driven PPTX layout"
git remote add origin https://github.com/<you>/elitePPT-Template.git
git push -u origin main
```

## License

MIT
