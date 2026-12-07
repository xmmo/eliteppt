# 在设计空间内新建 / 整理文稿

relayout.py 假设输入文稿按下面的"设计空间"排版。新建文稿时直接按这些坐标写；
外来稿件先用 officecli set 把形状挪进对应区域再映射。

## 设计空间坐标（16:9，33.87 x 19.05 cm）

| 元素 | x | y | 宽 | 高 / 说明 |
|---|---|---|---|---|
| 页面 | - | - | 33.87cm (960pt) | 19.05cm (540pt) |
| 左边距 | 1.2 | - | - | 右边距对称，右缘 32.65 |
| 标题带 | 1.2 | 0.7 | ≤31.45 | 底缘 2.5；映射后自动避开 logo/装饰 |
| 正文区 | 1.2 | 2.5 | ≤31.45 | 底缘 18.95（含页脚） |
| 页脚分隔线 | 1.2 | 18.35 | 31.45 | 细线，高约 0.03 |
| 页脚文字 | 1.2 | 18.45 | 31.45 | 8–9pt |
| 图片页图框 | 右侧 | ≥2.5 | 约 10–13 | 图注紧贴图框下方，左侧留文字区 |

其他页面尺寸按 `kx = W/33.87`、`ky = H/19.05` 线性缩放。

## officecli 常用写法

```powershell
# 新建（中文文稿加 --locale zh-CN 设定默认字体）
officecli create deck.pptx --locale zh-CN

# 页面尺寸（在 presentation 根上设置）
officecli set deck.pptx / --prop slideWidth=960pt --prop slideHeight=540pt

# 加页 / 加形状（pptx 的 slide 挂在根 "/"，形状挂在 /slide[N]）
officecli add deck.pptx / --type slide
officecli add deck.pptx '/slide[1]' --type shape --prop text="标题" --prop x=1.2cm --prop y=0.7cm --prop width=31.45cm --prop height=1.5cm --prop size=28pt --prop bold=true --prop color=#1F4E79
officecli add deck.pptx '/slide[1]' --type picture --prop src=图.png --prop x=20cm --prop y=3cm --prop width=12cm

# 演讲备注
officecli set deck.pptx '/slide[1]' --prop notes="讲稿……"

# 批量：写 JSON 数组 [{"command":"set","path":"...","props":{...}}, ...]
officecli batch deck.pptx --input batch.json
officecli save deck.pptx
```

注意：路径含 `[N]` 必须加引号；batch 原子执行；save 后 get 验证落盘；结束 close。

## 浅色模板背景上的配色

模板背景为浅色（白/浅灰/浅蓝波浪）时，文字与色块建议：

- 标题 / 强调：深蓝 `#1F4E79`（或取模板 logo 主色）
- 正文：深灰 `#404040`
- 次要说明 / 页脚：中灰 `#7F7F7F`
- 强调条 / 警示框：模板主色的浅色调底 + 主色文字；避免大面积深色实底压住背景纹理
- 封面若原稿是深底白字，映射到浅背景前必须整体改色，否则文字不可见

## 内容组织建议

- 每页一个论点：标题带动词式短句，正文 3–6 个要点块；
- 图框页：左文字右图，图注小字号灰色；
- 底部结论条：正文区最下方一条浅底色横条；默认允许覆盖底部波浪（allow_wave_cover=true），
  仅当用户明确要求避让波浪时才收至 wave_top 上方。
