---
name: meta-muse-producer
description: 驱动 Meta Muse Video（支持 meta.ai 网页端 Browser 自动化与第三方 UseAPI 两种接入模式）完成 AI 美女跳舞视频的单段或分段生成、ASCII 路径中转、素材下载与任务归档。Use when 运营小队的 muse-producer 需要将分镜脚本和人物定妆参考图提交给 Meta Muse 生成视频时。
---

# Meta Muse Video 制片接入 Skill

本 Skill 封装了将分镜脚本（`storyboard.json`）与锁定人物定妆参考图提交给 **Meta Muse Video** 的标准操作流程，兼容**网页端 (`meta.ai`) 浏览器自动化**与**第三方 API（如 UseAPI）**两种模式。

## 一、运行前强制检查（踩坑红线）

1. **纯 ASCII 路径中转**：
   - 本工作区路径包含中文（`douyin美女1`），而 Meta Muse 上游接口对中文文件名/路径常返回 400 错误。
   - **上传参考图前**，必须先调用 `pipeline/scripts/stage_ascii.py` 将目标参考图复制为纯 ASCII 文件名（如 `C:/Temp/muse_stage/outfit_01_front.jpg`），并确认文件存在。
2. **分段生成纪律**：
   - Meta Muse 单段时长约 5–10 秒，且不接受直接音频输入。
   - 生成 15–20 秒热舞视频时，必须拆为 **Segment 1（0–10s）** 与 **Segment 2（10–20s）** 两段生成：
     - Segment 1：传入 `assets/outfits/<outfit>.jpg`（经 ASCII staging）+ 段 1 六段式 Prompt。
     - Segment 2：提取 Segment 1 尾帧（或复用同套穿搭图 + 上一段 `resume_from_snapshot_id`）+ 段 2 六段式 Prompt，保证服装、场景、光影无缝衔接。
3. **凭证安全**：
   - API Key 仅从项目根目录 `.env` 读取（如 `MUSE_API_PROVIDER`, `USEAPI_TOKEN`），严禁写入代码或日志。

---

## 二、模式 A：Meta AI 网页端模式（`https://www.meta.ai`）

当未配置第三方 API Key 时，默认走网页端交互模式（由 `browser` subagent 执行，或用户手动登录后接管）：

1. **准备素材**：将需要上传的穿搭底图通过 ASCII staging 拷贝至 `<Artifact Directory Path>/browser_sandbox/uploads/<ascii_name>.jpg`。
2. **打开并校验登录态**：
   - 委派 `browser` subagent 访问 `https://www.meta.ai`。
   - 若页面提示登录或地区访问受限，**立即暂停并通知用户在可见浏览器窗格中完成登录/代理确认**，登录完成后再 `send_message` 恢复同一标签页，绝不尝试绕过登录或验证码。
3. **提交图生视频任务**：
   - 上传纯 ASCII 命名参考图（图在前、文在后）。
   - 原样粘贴 `02_storyboard.json` 中已定稿的英文/中英混合六段式 Prompt（含 `9:16 vertical portrait` 声明与 `Character Lock Block`）。
   - 等待渲染完成，下载高清 MP4 至本地 `output/runs/<run_id>/03_raw_clips/seg_01.mp4`。
4. **续接第二段**：
   - 若需 15–20 秒成片，先运行 `pipeline/scripts/extract_last_frame.py` 截取 `seg_01.mp4` 倒数第 5 帧作为 `seg_02_ref.jpg`，重复步骤 3 生成 `seg_02.mp4`。

---

## 三、模式 B：第三方 API 自动模式（如 UseAPI / 聚合接口）

当 `.env` 中配置了 `MUSE_API_BASE_URL` 与 `MUSE_API_KEY` 时，运行脚本全自动提交并轮询下载：

```powershell
.\.venv\Scripts\python.exe pipeline\scripts\run_muse_api.py --storyboard output\runs\<run_id>\02_storyboard.json --out-dir output\runs\<run_id>\03_raw_clips
```

- 脚本自动完成：ASCII 文件名中转 → 提交段 1 → 轮询下载 → 抽尾帧/传 `resume_from_snapshot_id` → 提交段 2 → 输出 `clips_manifest.json`。
- 失败时自动指数退避重试（最多 2 次），仍失败则写入错误详情并暂停流转，不向后期交付空文件。

---

## 四、交付与验收标准

完成后必须向 `ffmpeg-editor` 与 `qa-compliance` 交付：
- `output/runs/<run_id>/03_raw_clips/seg_01.mp4`（及 `seg_02.mp4`）
- `output/runs/<run_id>/03_raw_clips/clips_manifest.json`（含 Prompt 原文、参考图哈希、分辨率/时长 `ffprobe` 校验数据）
- 若存在脸部明显漂移或动作断裂，标注需返工并在 `muse-video-prompt-skill` 案例库记录教训。
