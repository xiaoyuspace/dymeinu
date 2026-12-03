# 自动化 AI 美女跳舞视频运营项目（`LUNA_DARK_SWEET`）

面向 **Meta Muse Video + 本地 FFmpeg 后期 + 抖音 & 微信视频号双平台自动化发布** 的端到端 AI 视频运营工作区，支持**两台电脑通过 GitHub 私有仓库无缝轮询协作**。

---

## 一、首次推送至你的 GitHub 私有仓库（在当前主力机执行一次）

1. 打开 [github.com/new](https://github.com/new)，新建一个 **Private（私有）** 仓库（例如 `douyin-ai-dance-luna`），不要勾选初始化 README / .gitignore。
2. 在本项目根目录打开 PowerShell，关联远程地址并推送：

```powershell
git remote add origin https://github.com/xiaoyuspace/dymeinu.git
git push -u origin main
```

---

## 二、第二台新电脑（刚装 Antigravity）一键复刻指南

### 方式 A（最省事）：直接在新电脑运行 `sync_configs/bootstrap_new_pc.ps1`
将 `bootstrap_new_pc.ps1` 放到新电脑任意位置右键“使用 PowerShell 运行”（或在终端执行），自动完成基础环境检测补装、`git clone`、`setup_machine.ps1` 全套 Skills 与全局规则复刻。

### 方式 B（手动命令行）
### 第 1 步：确认基础环境（若未安装可执行下面一行）
```powershell
winget install Python.Python.3.11 OpenJS.NodeJS.LTS Git.Git Gyan.FFmpeg
```
（并确保已安装 Google Chrome 浏览器与 Clash Verge。）

### 第 2 步：克隆你的私有仓库并执行一键复刻脚本
```powershell
git clone https://github.com/xiaoyuspace/dymeinu.git dymeinu
cd dymeinu
powershell -ExecutionPolicy Bypass -File .\setup_machine.ps1
```

脚本会自动完成以下全部工作（与本台电脑 100% 对齐）：
- 同步你的 Antigravity 全局规则至 `%USERPROFILE%\.gemini\config\rules\global-rules.md`
- 克隆全部 5 套开源 GitHub 仓库至 `tools/` 并安装全部 7 个外部 Workspace Skills 至 `.agents/skills/`（与随 Git 同步的定制 Skill `meta-muse-producer` 共同组成完整 8 套 Skills）
- 自动探测本机 Chrome 路径并写入 `tools/social-auto-upload/conf.py`
- 创建 `.venv` 虚拟环境并安装 `social-auto-upload`（`sau.exe` 抖音 & 视频号发布 CLI）
- 生成本地 `.env` 模板

### 第 3 步：配置 Clash Verge 单独分流 Muse
打开 Clash Verge → **「订阅」** → 右键 **「全局扩展脚本」** → 粘贴 [sync_configs/clash_verge_muse_script.js](sync_configs/clash_verge_muse_script.js) 并启用，在「代理」里为 **`🎬 Muse专用`** 选择美国节点。

### 第 4 步：用 Antigravity 打开目录即可无缝接力
Antigravity 会自动发现 `.agents/rules/AGENTS.md` 与 `.agents/skills/` 下的 8 套技能，直接沿用锁定版方案 A 建模（`assets/character/` 与 `assets/outfits/`）继续生产！

---

## 三、两台电脑轮询日常协作规范

- **开工前**：`git pull`（拉取最新分镜、质检报告与 `pipeline/queue.json` 进度）
- **收工前**：`git add . && git commit -m "chore: update run progress" && git push`
- **大视频与 BGM**：`.mp4` / `.mp3` / `.wav` 已由 `.gitignore` 自动忽略不进 Git，若两台机需要共享成品原片，可用 OneDrive / 阿里云盘 / NAS 同步 `output/runs/` 与 `assets/bgm/`。
- **账号风控红线**：抖音/视频号 Cookie 与 `.env` 严禁入库；**无人值守定时发布建议只固定在其中一台主机开启**，避免双机重复发布或异地登录触发风控。
