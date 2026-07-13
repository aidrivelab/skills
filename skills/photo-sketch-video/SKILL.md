---
name: photo-sketch-video
description: "Turn a portrait photo into a 6-second vertical video that first animates the person (smile, subtle movement) via VideoGen, then transitions to a pencil sketch with a freeze frame. Use when user wants to create a photo-to-sketch transformation video, portrait animation video, or artistic style transfer video for social media."
agent_created: true
---

# Photo Sketch Video（照片→动画→素描视频）

把一张人像照片变成 **6 秒竖屏视频**：前 3 秒人物「活过来」（微笑、微动），
后 3 秒渐变成铅笔素描并定格。

## 何时使用

- 用户说「把照片做成视频」「照片变素描视频」「人像动画视频」
- 用户想生成社交媒体用的竖屏短视频（视频号/抖音/小红书）
- 用户提供一张人像照片，想要艺术化变换效果

## 管线概览

```
照片 ──→ VideoGen(3s动画) ──→ 提取末帧 ──→ ImageGen(素描) ──→ ffmpeg(2s过渡+1s定格) ──→ 合并6s视频
```

| 阶段 | 工具 | 时长 | 说明 |
|------|------|------|------|
| Phase 1 | VideoGen (image-to-video) | 3s | 照片动起来，人物微笑、自然微动 |
| Phase 2 | ImageGen (image-to-image) | 静态 | 从动画末帧生成铅笔素描 |
| Phase 3 | ffmpeg (blend + freeze) | 3s | 末帧→素描渐变 2s + 素描定格 1s |
| 合并 | ffmpeg concat | 6s | Phase 1 + Phase 3 拼接 |
| 导出 | save-final-screenshot | 静态 | 从最终视频末帧提取素描截图 |

## 执行步骤

### Step 0: 准备

确认输入照片路径。如果是横图，需裁剪为竖图（9:16）。
运行 helper 确认 ffmpeg 可用：

```bash
python {SKILL_DIR}/scripts/sketch_video_helper.py doctor
```

### Step 1: 准备输入图

- 如果原图 ≥300×300 且是竖图，直接使用。
- **如果原图很小（如 <300px 或只有 152×305）**：不要先用 ImageGen 增强（会带水印），应先用 PIL 放大到 1080×1920：

```bash
python {SKILL_DIR}/scripts/sketch_video_helper.py resize-image \
  <input.png> <input_1080p.jpg> --width 1080 --height 1920
```

VideoGen 会比静态插值更好地重建细节，且输出帧通常无水印。最终视频的高清封面就从 VideoGen 输出帧中截取。

### Step 2: VideoGen 生成动画（3s）

调用 **VideoGen** 工具（非命令行），参数：

- `image`: 原始照片路径（或 PIL 放大后的 1080p 图）
- `prompt`: `"The person in this portrait smiles gently, eyes blink naturally, subtle lifelike head movement, warm natural lighting"`
- `seconds`: 3
- `resolution`: "1080P"
- `watermark`: false
- `output_dir`: 指定输出目录

> **Prompt 要点**：强调「微笑」「自然」「微动」，不要提 sketch/draw/transform——这一步只负责让照片活起来。
> **封面来源**：最终视频的高清封面从本视频帧截取，不要直接用低分辨率原图。

### Step 3: 提取动画末帧（兼高清封面）

```bash
python {SKILL_DIR}/scripts/sketch_video_helper.py extract-frame <animation.mp4> <last_frame.jpg>
```

> 这帧通常比原始小图清晰得多，可直接作为视频封面图使用。

### Step 4: ImageGen 生成素描

调用 **ImageGen** 工具（非命令行），参数：

- `image`: 上一步提取的末帧路径
- `prompt`: `"Transform this portrait photo into a detailed pencil sketch drawing, clean black and white lines, soft shading, artistic hand-drawn style"`
- `input_fidelity`: "high"
- `footnote`: ""  ← **必须传空字符串，否则 ImageGen 会默认加水印**
- `size`: 与末帧同比例（如 "1024x1536"）
- `output_dir`: 同输出目录

> **关键**：`input_fidelity: "high"` 确保素描保留人像特征；`footnote: ""` 避免默认水印。

### Step 5: 生成过渡+定格视频（3s）

```bash
python {SKILL_DIR}/scripts/sketch_video_helper.py make-transition \
  <last_frame.jpg> <sketch.png> <transition.mp4> \
  --duration 2 --freeze 1 --fps 30
```

这会生成：2s 末帧→素描渐变 + 1s 素描定格 = 3s 视频。

### Step 6: 合并最终视频（6s）

```bash
python {SKILL_DIR}/scripts/sketch_video_helper.py concat-videos \
  <animation.mp4> <transition.mp4> <final_output.mp4>
```

### Step 7: 生成最终素描截图

视频最后定格的就是铅笔素描成品。单独导出一张高清截图，可作为视频封面、缩略图或社交平台配图：

```bash
python {SKILL_DIR}/scripts/sketch_video_helper.py save-final-screenshot \
  <final_output.mp4> <final_sketch_screenshot.jpg>
```

> 该截图从最终视频的最后一帧提取，保证与视频结尾画面完全一致，且无水印（过渡段已使用清版素描）。

### Step 8: 交付

用 `present_files` 同时呈现最终视频与素描截图给用户（视频为主，截图作为配套素材）。

## Helper 脚本命令

| 命令 | 作用 |
|------|------|
| `doctor` | 检查 ffmpeg 是否可用 |
| `extract-frame <video> <output.jpg>` | 提取视频最后一帧 |
| `save-final-screenshot <video> <output.jpg>` | 从最终视频末帧导出素描截图（交付素材） |
| `make-transition <photo> <sketch> <output.mp4> [--duration 2] [--freeze 1] [--fps 30]` | 生成过渡+定格视频 |
| `concat-videos <v1> <v2> <output.mp4>` | 拼接两个视频 |
| `resize-image <input> <output> --width 1080 --height 1920` | 裁剪/缩放图片到目标尺寸 |

`{SKILL_DIR}` 为本 Skill 目录：`~/.workbuddy/skills/photo-sketch-video/`。

## 参数调优

| 需求 | 调整 |
|------|------|
| 动画更长 | Step 1 `seconds: 4`，过渡 `--duration 1 --freeze 1` |
| 素描定格更久 | Step 4 `--freeze 2 --duration 1` |
| 不同动画风格 | 改 Step 1 prompt（如 "wink" "turn head slightly"） |
| 更强素描风格 | 改 Step 3 prompt（如 "charcoal drawing" "ink sketch"） |
| 横屏视频 | `aspect_ratio: "16:9"`，resize 用 `--width 1920 --height 1080` |

## 注意事项

- VideoGen 和 ImageGen 是 WorkBuddy 内置工具，由 AI agent 直接调用，不在命令行执行。
- ffmpeg 通过 `imageio-ffmpeg` 自带，无需系统安装。
- VideoGen 生成需要 1-3 分钟，ImageGen 需要 10-30 秒。
- 最终视频规格：1080×1920（或按输入比例），30fps，H.264，无音频。
- 如 VideoGen 生成的视频分辨率与过渡视频不一致，concat 前会自动统一尺寸。
- **小图处理**：不要用 ImageGen 做 AI 超分（可能带水印），用 PIL 放大后交给 VideoGen，VideoGen 输出帧通常无水印，可作为高清封面。
