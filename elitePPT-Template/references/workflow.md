# 流水线细节与 officecli 陷阱

## 步骤细节

### 1. 备份
- 重排前 `Copy-Item 原稿.pptx 原稿-原稿备份.pptx`，之后所有写操作只针对副本。
- 成品直接覆盖副本路径或另存新名，原稿备份保留给用户。

### 2. analyze_template.py
- 从模板的 master / layout / slide 引用中找**面积最大的图片媒体**当作整页背景，
  导出为 `template-bg.<ext>`；页面尺寸读自 `ppt/presentation.xml`。
- 用 Pillow 对背景图做"非白墨水"包围盒检测，得出：
  - `logo`：左上区域图形包围盒（含 0.15cm 余量）；
  - `ornament`：右上区域图形包围盒（含 0.15cm 余量）；
  - `wave_top`：底部波浪最高点（上收 0.2cm）。
- 自动检测只是初值。**必须渲染 `template-preview.png` 并看图核对**，误差大时手改
  `zones.json`。模板背景不是"白底+图形"（如深色底、照片底）时自动检测会失效，
  此时全部手工量取（可借助 `officecli view 模板.pptx screenshot` 加网格）。

### 3. relayout.py
- 输入文稿默认按设计空间排版（见 authoring.md）。映射规则：
  - 纵向分段线性压缩：标题带压进 logo 下方，正文区压进安全区下界；
  - 标题带内延伸到右上装饰下方的形状：高形状截宽度到装饰左缘，矮形状下移到装饰下方；
  - 文本框最小高度守护 `字号pt x 0.045` cm，防止压缩后截字；
  - 图片页：自动识别大图框与图注，统一缩放系数右对齐，左侧文字区仿射伸展到图框左缘；
  - 每页 `background=image:<绝对路径>`。
- `--out batch.json` 先产批处理与 `_report.txt`（每个形状新旧坐标对照），可人工抽查。
- `--apply` 执行后自带落盘校验：save → get 探测形状 y → 不符则整批重跑一次。

### 4. fix_overflows.py
- 解析 `officecli view … issues --json` 中 `suggest.height=Xcm`，批量加高，循环复查。
- 退出码非 0 表示还有残留问题：逐条读 message，手工改（缩字号、减行数、拆框）。

### 5. 验收清单（全部满足才交付）
- [ ] `officecli validate` 无错误
- [ ] `view issues` 计数为 0
- [ ] 截图网格逐页看图：logo / 右上装饰无遮挡；文字无截断；图片比例正常；
      底部波浪按用户要求覆盖或避让；页脚可读
- [ ] `officecli close` 已执行
- [ ] 中间产物已清理，成品与备份链接已交付

## officecli 陷阱（本 skill 的脚本已内置规避，手工操作时注意）

1. **驻留落盘竞态**：`batch` 返回 succeeded 不等于已写入磁盘。必须 `save` 后再 `get`
   探测关键属性确认；不符就整批重跑一次。收尾必须 `close`，否则文件被驻留进程占用。
2. **单位混杂**：坐标可能是 `cm` / `emu`（÷360000）/ `pt`（÷28.3464567）/ 裸 EMU 数字。
   比较前先统一换算成 cm。
3. **Windows 编码**：subprocess 必须 `encoding="utf-8", errors="replace"`，否则中文
   输出触发 GBK 崩溃；PowerShell 控制台打印中文会乱码，改为写文件后
   `Get-Content -Encoding UTF8` 查看。避免在 `python -c` 里嵌套转义引号，写临时 .py 更稳。
4. **batch 默认原子**：一条失败整批回滚。路径含 `[N]` 时注意引号；
   `--commands` 传 JSON 字符串，`--input` 传文件。
5. **清理**：删除目录前先解析绝对路径并断言前缀在目标目录内，再 `Remove-Item`。
