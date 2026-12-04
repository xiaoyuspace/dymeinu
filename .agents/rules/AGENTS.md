# 自动化 AI 美女跳舞视频运营小队总规范（AGENTS.md）

本项目（`douyin美女1`）致力于打造**从爆款选题、人设换装、Meta Muse 视频生成、FFmpeg 后期卡点精修、视觉合规质检，到抖音与微信视频号双平台自动化定时发布**的端到端 AI 视频运营流水线。

---

## 一、核心账号人设与视觉锁定铁律（Character Lock）

- **主角代号**：`LUNA_DARK_SWEET`（定妆底模：**方案 A：暗黑甜酷·纯欲魅魔御姐**）
- **唯一人脸与身材基准**：`assets/character/master_front.jpg` 与三视图 `assets/character/character_sheet.jpg`
- **铁律 1（逐字复用角色锁）**：所有生成换装底图或 Muse 视频 Prompt 时，必须逐字复用 `assets/character/character_bible.md` 中的 `Character Lock Block`（22 岁亚洲冷白皮女性、瓜子脸、微上挑狐狸眼微醺凝视、**左眼下方小泪痣**、午夜黑长微卷发、九头身纤腰长腿），严禁擅自改写外貌描述词。
- **铁律 2（纯 ASCII 文件名）**：传给 Meta Muse 的所有参考图、视频片段、临时文件路径**必须为纯英文 ASCII 字符**（实测中文文件名会被上游 400 拒绝）。若项目路径含中文，传入前自动拷贝至纯 ASCII 临时目录 `C:/Temp/muse_stage/`（或使用工具脚本 staging）。
- **铁律 3（单段 10 秒分段拼接）**：Meta Muse 单条生成上限约 10 秒且不接受直接音频输入。15–20 秒跳舞成片必须拆分为 2 段（0–10 秒 + 10–20 秒）生成，再由本地 FFmpeg 无缝拼接并精准混入热门 BGM。
- **铁律 4（真实 BGM 音质红线）**：严禁使用代码合成塑料感电子 BGM 作为正式成品配乐。后期配乐仅允许使用用户确认放入 `assets/bgm/` 的真实精选 MP3，或直接导出原生音轨洁净版（`04_final_clean_orig_audio.mp4`），在抖音/视频号发布端直接套用平台曲库正版爆款原声。
- **铁律 5（动态穿搭背景 × UGC 手机实拍真实感）**：坚持“**锁脸不锁死衣柜与背景**”。只锁定 `LUNA_DARK_SWEET` 的五官、左眼下泪痣、身材与魅魔神态；每期穿搭、生活化场景与自然光线必须根据对标原视频风格、舞种与 BGM 情绪动态定制，优先追求抖音/视频号高完播的 **iPhone 实拍 UGC 真实感**，避免千篇一律的赛博紫粉棚拍感与 AI 塑料味。

---

## 二、魅魔气质 × 双平台合规红线（防限流、防封号）

1. **魅魔氛围公式**：用**微醺狐狸眼凝视、冷暖霓虹轮廓光、利落律动卡点、高级曲线剪裁穿搭（百搭 5 大爆款库轮换）**塑造“魅魔蛊惑感”，绝不靠低俗裸露或刻意擦边博眼球。
2. **禁止项清单**：禁止低俗暴露、禁止多指/崩脸/穿模/背景闪烁残次片直接入库、禁止无抽帧验证即宣称成片合格。
3. **双平台差异化发布规范**：
   - **抖音（`douyin-upload`）**：节奏明快、热梗短标题 + 3–5 个精准标签（如 `#女团舞 #纯欲 #氛围感 #AI美女 #卡点舞`），优先适配晚间 19:00–21:30 流量高峰。
   - **微信视频号（`tencent-upload`）**：强调东方美学/高级氛围感、短标题简洁克制、善用新中式旗袍与优雅礼服穿搭促发分享裂变；支持 `--draft` 先存草稿或 `--schedule` 定时发布。
   - **AI 合规声明**：发布配置默认提示开启平台“AI 生成内容”标识，确保账号长线安全。

---

## 三、6 人自动化运营小队职责与交接契约

小队成员的详细执行手册位于 `pipeline/team/`，每次生产一条视频严格按顺序交接（每步产物落盘至 `output/runs/<run_id>/`）：

| 编号 | 角色代号 | 职责边界 | 绑定 Skills | 输入 → 输出 |
| :--- | :--- | :--- | :--- | :--- |
| 01 | `trend-scout` 趋势雷达 | 拆解抖音/视频号最新爆款舞种、卡点节奏与 BGM，并通过链接提取无水印对标视频与真实 BGM | `duyi-douyin-video-breakdown`, `video-downloader` | 对标链接/热点 → `01_daily_brief.json` + 对标视频/BGM |
| 02 | `creative-director` 视觉导演 | 从 5 大百搭穿搭库选款，编写符合 Muse 六段式规范的分镜与动作节拍 | `muse-video-prompt-skill`, `muse-video-skill` | `01_daily_brief.json` + `character_bible.md` → `02_storyboard.json` |
| 03 | `muse-producer` Muse 制片 | 驱动 Meta Muse（网页自动化或 UseAPI）完成参考图 staging、多段视频生成与素材下载 | `meta-muse-producer` | `02_storyboard.json` + 穿搭参考图 → `03_raw_clips/*.mp4` |
| 04 | `ffmpeg-editor` 后期剪辑 | 去瑕疵裁剪、多段丝滑拼接、9:16 1080×1920 规范化、热门 BGM 卡点混音与 -14 LUFS 响度标准化、最佳封面抽帧 | `ffmpeg-skill` | `03_raw_clips/*.mp4` + `assets/bgm/` → `04_final.mp4` + `04_cover.jpg` |
| 05 | `qa-compliance` 视觉质检官 | 抽帧生成视觉联系表，逐帧查脸部一致性、泪痣、手指自然度、穿搭合规与安全边距；不通过打回 03 重做 | 本地抽帧脚本 + 多模态读图 | `04_final.mp4` → `05_qa_report.md`（PASS / REJECT） |
| 06 | `release-manager` 双平台发布官 | 检查抖音/视频号 Cookie，按平台生成差异化标题/简介/标签并执行发布/草稿/定时排期 | `social-auto-upload`, `douyin-upload`, `tencent-upload` | `04_final.mp4` + `05_qa_report.md` → `06_publish_receipt.json` |

---

## 四、安全与验收纪律

- **严禁硬编码任何 Cookie、API Key、Token 或账号密码**，所有凭据仅存于 `.env`（已列入 `.gitignore`）或 `social-auto-upload` 本地会话目录。
- **未人工终验动态画面与音频前，禁止自动开启无人值守定时发布**；待首条全流程跑通并经用户确认后，再启用 Antigravity 定时自动化（Scheduled Automation）。
