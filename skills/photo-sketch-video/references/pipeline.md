# Pipeline 详细说明

## 管线架构

```
┌─────────────────────────────────────────────────────────────┐
│                    photo-sketch-video                        │
│                                                              │
│  ┌──────────┐    ┌──────────┐    ┌──────────┐    ┌───────┐ │
│  │ 原始照片  │───→│ VideoGen │───→│ 提取末帧  │───→│ImageGen│ │
│  │ (9:16)   │    │ 3s 动画   │    │ last.jpg │    │ 素描   │ │
│  └──────────┘    └──────────┘    └──────────┘    └───┬───┘ │
│                                                       │     │
│  ┌──────────────────────────────────────────────────┐ │     │
│  │  ffmpeg 过渡 + 定格 (3s)                          │←┘     │
│  │  blend: last.jpg → sketch.png (2s)               │       │
│  │  freeze: sketch.png (1s)                         │       │
│  └──────────────────────┬───────────────────────────┘       │
│                         │                                   │
│  ┌──────────────────────┴───────────────────────────┐       │
│  │  ffmpeg concat (6s)                              │       │
│  │  animation.mp4 + transition.mp4 → final.mp4     │       │
│  └──────────────────────────────────────────────────┘       │
└─────────────────────────────────────────────────────────────┘
```

## 各阶段技术细节

### Phase 1: VideoGen 动画生成

- **工具**: WorkBuddy VideoGen (image-to-video)
- **模型**: KLingMuse 或同等 AI 视频生成模型
- **输入**: 原始照片（竖屏 9:16 最佳）；若原图太小（<300px），先用 PIL 放大到 1080×1920
- **输出**: 3s MP4 视频，人物有微笑/微动效果
- **关键参数**:
  - `seconds: 3` — 动画时长
  - `resolution: "1080P"` — 高清
  - `watermark: false` — 无水印
- **封面策略**: 最终视频的高清封面从本视频帧截取，避免直接使用低分辨率原图
- **Prompt 模板**:
  - 标准: `"The person in this portrait smiles gently, eyes blink naturally, subtle lifelike head movement"`
  - 微笑强化: `"The person breaks into a warm smile, eyes crinkle happily, natural head tilt"`
  - 眨眼: `"The person blinks slowly, subtle smile appears, gentle breeze in hair"`
- **不要在 prompt 中提及** sketch, draw, transform, pencil — 这些会触发素描变换而非动画

### Phase 2: ImageGen 素描生成

- **工具**: WorkBuddy ImageGen (image-to-image)
- **输入**: Phase 1 视频的最后一帧
- **输出**: 铅笔素描图
- **关键参数**:
  - `input_fidelity: "high"` — 保持人像一致性
  - `footnote: ""` — 必须传空字符串，避免 Hunyuan 模型默认加水印
- **Prompt 模板**:
  - 标准素描: `"Transform this portrait photo into a detailed pencil sketch drawing, clean black and white lines, soft shading"`
  - 炭笔画: `"Transform into a charcoal sketch portrait, bold dark strokes, dramatic shading"`
  - 线稿: `"Convert to a minimal line art drawing, clean thin lines, no shading"`

### Phase 3: ffmpeg 过渡 + 定格

- **工具**: sketch_video_helper.py make-transition
- **输入**: 末帧照片 + 素描图
- **输出**: 3s MP4 视频
- **滤镜**: `blend=all_expr='if(lt(T,DURATION),A*(1-T/DURATION)+B*(T/DURATION),B)'`
- **时间分配**:
  - 0-DURATION: 线性交叉淡化（末帧 → 素描）
  - DURATION-TOTAL: 素描定格

### Phase 4: ffmpeg 合并

- **工具**: sketch_video_helper.py concat-videos
- **输入**: Phase 1 动画 + Phase 3 过渡
- **输出**: 6s 最终视频
- **处理**: 如两段视频分辨率不同，自动 re-encode 统一尺寸

### Phase 5: 导出最终素描截图

- **工具**: sketch_video_helper.py save-final-screenshot
- **输入**: Phase 4 最终视频
- **输出**: 一张静态素描截图（如 `final_sketch_screenshot.jpg`）
- **原理**: 最终视频结尾是定格的铅笔素描，提取最后一帧即得成品截图
- **用途**: 视频封面、社交平台配图、静态展示素材
- **优势**: 截图与视频结尾画面 100% 一致，且天然无水印（过渡段已使用清版素描）

## 时间结构配置

| 配置 | 动画 | 过渡 | 定格 | 总时长 | 适用场景 |
|------|------|------|------|--------|----------|
| 标准 | 3s | 2s | 1s | 6s | 默认，社交媒体 |
| 长动画 | 4s | 1s | 1s | 6s | 强调人物动起来 |
| 长定格 | 3s | 1s | 2s | 6s | 强调素描成品 |
| 加长版 | 5s | 2s | 2s | 9s | 更完整的叙事 |

## 与参考视频的差异

| 维度 | 参考视频 (纯 VideoGen) | 本管线 (合并) |
|------|----------------------|---------------|
| 动画 | AI 自行决定（可能不动） | 可控 prompt 指定动作 |
| 素描 | AI 自行生成 | ImageGen 生成，质量可控 |
| 过渡曲线 | S 曲线（AI 决定） | 线性（可改为 ease-in-out） |
| 人像一致性 | AI 决定 | input_fidelity=high 保证 |
| 可复现性 | 低（每次不同） | 高（参数固定） |
| 素描定格 | 无（持续渐变到底） | 有（可控时长） |

## 排错

| 问题 | 解决方案 |
|------|----------|
| VideoGen 生成的是素描变换而非动画 | 检查 prompt，删除 sketch/draw 相关词 |
| ImageGen 素描不像本人 | 确认 input_fidelity="high"，尝试加 "preserve facial features" |
| 素描图有水印 | 确认传了 `footnote: ""`；若仍带水印，可用 PIL 对四角做简单 inpaint |
| 视频封面模糊 | 原图太小时，用 PIL 放大给 VideoGen，封面从 VideoGen 帧截取 |
| 原图太小 VideoGen 报错 | VideoGen 要求 ≥300×300，先用 PIL 放大到 1080p |
| concat 后画面变形 | 检查两段视频分辨率，helper 会自动统一 |
| ffmpeg 找不到 | 运行 `pip install imageio-ffmpeg` |
| 末帧提取失败 | 尝试用 `-sseof -0.5` 替代 `-sseof -0.1` |
