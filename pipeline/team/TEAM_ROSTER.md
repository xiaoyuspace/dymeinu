# 6 人 AI 视频自动化运营小队协同手册（TEAM_ROSTER）

本运营小队专为 **Meta Muse Video + 本地 FFmpeg 精修 + 抖音/微信视频号双平台自动化定时发布** 设计，所有任务按 `run_id`（格式 `YYYYMMDD_HHMM_<outfit_code>`）串行流转，产物统一沉淀在 `output/runs/<run_id>/`。

---

## 小队成员编制与调用指南

### 1. 趋势与舞种雷达（`trend-scout`）
- **定位**：负责热点捕捉与对标爆款拆解，确保每天产出的舞种、卡点节奏与 BGM 处于上升期。
- **使用 Skill**：
  - `.agents/skills/duyi-douyin-video-breakdown/SKILL.md`
  - `.agents/skills/video-downloader/SKILL.md`（支持抖音、快手、小红书、B站、TikTok、YouTube 等 9+ 平台链接无水印视频下载与真实 BGM 音频抽取；Windows 下通过 Git 自带 `bash.exe` 调用）
- **标准任务**：
  - 接收用户提供的对标抖音爆款链接，或检索当周抖音/视频号热门舞蹈标签。
  - 提炼：开篇 3 秒钩子（如“回眸魅魔微笑 / 扶镜慢切高燃卡点”）、动作节拍结构（0–10s 起势副歌 + 10–18s 高潮卡点）、推荐 BGM 与双平台话题词。
- **输出产物**：`output/runs/<run_id>/01_daily_brief.json`

### 2. 视觉造型与导演（`creative-director`）
- **定位**：负责维持 `LUNA_DARK_SWEET` 颜值绝对统一、规划百搭穿搭轮换，并编写严格符合 Meta Muse 语法的六段式分镜 Prompt。
- **使用 Skill**：
  - `.agents/skills/muse-video-prompt-skill/SKILL.md`
  - `.agents/skills/muse-video-skill/SKILL.md`
  - 参考基准：`assets/character/character_bible.md`
- **标准任务**：
  - 按排期从 `assets/outfits/` 选定当期穿搭底图（纯 ASCII 文件名）。
  - 逐字植入 `Character Lock Block`，将 15–20 秒热舞拆分为 **2 段（每段 8–10 秒）** 独立六段式 Prompt，每段明确机位、景别、时间轴节拍、魅魔眼神互动与禁止项。
- **输出产物**：`output/runs/<run_id>/02_storyboard.json`

### 3. Muse 制片工程师（`muse-producer`）
- **定位**：负责调用 Meta Muse Video（网页端 `meta.ai` 或 UseAPI 等 API）生成高质量 9:16 竖屏舞蹈视频原片。
- **使用 Skill**：`.agents/skills/meta-muse-producer/SKILL.md`
- **标准任务**：
  - 调用 `pipeline/scripts/stage_ascii.py` 将中文工作区下的穿搭参考图安全中转至纯 ASCII 路径。
  - 按 `02_storyboard.json` 生成段 1 (`seg_01.mp4`)；抽尾帧或通过 `resume_from_snapshot_id` 续接生成段 2 (`seg_02.mp4`)。
  - 对原片运行 `ffprobe` 校验分辨率、帧率与时长。
- **输出产物**：`output/runs/<run_id>/03_raw_clips/seg_01.mp4`, `seg_02.mp4`, `clips_manifest.json`

### 4. 后期精修剪辑师（`ffmpeg-editor`）
- **定位**：弥补 Meta Muse 不支持直接音频输入与 10 秒单段上限的限制，本地零成本精修出 1080×1920 平台级成片。
- **使用 Skill**：`.agents/skills/ffmpeg-skill/SKILL.md`（及本机 FFmpeg 8.1.2）
- **标准任务**：
  - 运行 `pipeline/scripts/post_process.py`：裁剪片头/片尾不稳定帧、无缝拼接多段视频、统一缩放/裁切至 `1080x1920` 30fps（`yuv420p` 高兼容编码）、混入 `assets/bgm/` 热门卡点舞音乐并执行 `-14 LUFS` 响度归一化。
  - 截取高颜值最佳帧作为竖屏封面图 `04_cover.jpg`。
- **输出产物**：`output/runs/<run_id>/04_final.mp4`、`04_cover.jpg`

### 5. 视觉与合规质检官（`qa-compliance`）
- **定位**：把守质量与账号安全生命线，杜绝残次片和违规限流片流出。
- **标准任务**：
  - 运行 `pipeline/scripts/extract_qa_sheet.py` 对 `04_final.mp4` 按每秒抽帧生成 4×4 视觉联系表 `05_qa_contact_sheet.jpg`。
  - 通过多模态读图逐格核验：
    1. **颜值锁脸**：是否与 `master_front.jpg` 一致，左眼泪痣是否在位；
    2. **动态完整**：手部五指是否自然、肢体/裙摆有无穿模崩坏；
    3. **平台合规**：衣着得体高级无擦边风险、人物处于安全构图区；
    4. **人工终验提示**：明确列出动态丝滑度与音频卡点同步需人工一眼终验。
  - 给出 `PASS` 或 `REJECT`（若 `REJECT`，附精确修改意见打回 `muse-producer` 重跑）。
- **输出产物**：`output/runs/<run_id>/05_qa_report.md`、`05_qa_contact_sheet.jpg`

### 6. 双平台定时运营官（`release-manager`）
- **定位**：负责抖音与微信视频号的账号保活、差异化文案包装与定时/草稿/立即发布执行。
- **使用 Skill**：
  - `.agents/skills/social-auto-upload/SKILL.md`
  - `.agents/skills/douyin-upload/SKILL.md`
  - `.agents/skills/tencent-upload/SKILL.md`
- **标准任务**：
  - 发布前执行 `.\.venv\Scripts\sau.exe douyin check --account main_dy` 与 `.\.venv\Scripts\sau.exe tencent check --account main_wx` 检查登录态（失效时生成二维码直接展示给用户扫码）。
  - 分别输出抖音版与视频号版差异化标题/简介/标签，严格按用户意图执行 `--draft`、`--schedule "YYYY-MM-DD HH:MM"` 或立即发布。
  - 仅在 CLI 返回真实成功回执后登记发布完成。
- **输出产物**：`output/runs/<run_id>/06_publish_receipt.json`
