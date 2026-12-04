<#
.SYNOPSIS
    新电脑一键复刻脚本：同步 Antigravity 全局规则、拉取全部 5 大 GitHub Skills、创建 .venv、安装 social-auto-upload 并自动匹配本机 Chrome。
.EXAMPLE
    powershell -ExecutionPolicy Bypass -File .\setup_machine.ps1
#>
[CmdletBinding()]
param(
    [switch]$ForceGlobalRules,
    [switch]$SkipPipInstall
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $RepoRoot

Write-Host "==================================================" -ForegroundColor Cyan
Write-Host "  douyin美女1 — 新电脑一键环境与 Skills 复刻工具" -ForegroundColor Cyan
Write-Host "==================================================" -ForegroundColor Cyan

# 1. 基础运行环境检查
Write-Host "`n[1/6] 检查基础运行环境..." -ForegroundColor Yellow
$missing = @()
foreach ($cmd in @("python", "node", "git", "ffmpeg", "ffprobe")) {
    if (-not (Get-Command $cmd -ErrorAction SilentlyContinue)) {
        $missing += $cmd
    } else {
        Write-Host "  OK: $cmd 已安装" -ForegroundColor Green
    }
}
if ($missing.Count -gt 0) {
    Write-Host "  [WARN] 缺少以下基础软件: $($missing -join ', ')" -ForegroundColor Red
    Write-Host "  建议先用 winget 安装缺失项后重试：" -ForegroundColor Yellow
    Write-Host "    winget install Python.Python.3.11 OpenJS.NodeJS.LTS Git.Git Gyan.FFmpeg"
    exit 1
}

# 2. 创建本地运行目录
Write-Host "`n[2/6] 初始化工作区本地目录..." -ForegroundColor Yellow
$dirs = @(".agents\skills", "tools", "assets\bgm", "output\raw", "output\final", "output\logs")
foreach ($d in $dirs) {
    New-Item -ItemType Directory -Force -Path $d | Out-Null
}
if (-not (Test-Path ".env") -and (Test-Path ".env.example")) {
    Copy-Item ".env.example" ".env"
    Write-Host "  已从 .env.example 生成本地 .env（请按需填写，勿提交 Git）" -ForegroundColor Green
}

# 3. 同步 Antigravity 全局规则 (~/.gemini/config/rules/global-rules.md)
Write-Host "`n[3/6] 复刻 Antigravity 全局规则..." -ForegroundColor Yellow
$globalRulesDir = Join-Path $env:USERPROFILE ".gemini\config\rules"
$globalRulesTarget = Join-Path $globalRulesDir "global-rules.md"
New-Item -ItemType Directory -Force -Path $globalRulesDir | Out-Null
if ((Test-Path $globalRulesTarget) -and (-not $ForceGlobalRules)) {
    Write-Host "  已存在 $globalRulesTarget，跳过覆盖（如需强制覆盖请加 -ForceGlobalRules）" -ForegroundColor DarkYellow
} else {
    Copy-Item "sync_configs\global-rules.md" $globalRulesTarget -Force
    Write-Host "  已同步全局规则至 $globalRulesTarget" -ForegroundColor Green
}

# 4. 拉取全部 5 大开源 GitHub 仓库并安装对应的 7 个 Workspace Skills
Write-Host "`n[4/6] 拉取并安装 5 大 GitHub 开源 Skills..." -ForegroundColor Yellow
$repos = @(
    @{ Name = "social-auto-upload";          Url = "https://github.com/dreammis/social-auto-upload.git" },
    @{ Name = "muse-video-prompt-skill";     Url = "https://github.com/masonmosen/muse-video-prompt-skill.git" },
    @{ Name = "muse-video-skill";            Url = "https://github.com/LuoJiangYong/muse-video-skill.git" },
    @{ Name = "ffmpeg-skill";                Url = "https://github.com/kajisho5/ffmpeg-skill.git" },
    @{ Name = "duyi-douyin-video-breakdown"; Url = "https://github.com/duyi2076/duyi-douyin-video-breakdown.git" },
    @{ Name = "video-downloader";            Url = "https://github.com/zyipeng/video-downloader.git" }
)

foreach ($repo in $repos) {
    $dest = Join-Path "tools" $repo.Name
    if (Test-Path $dest) {
        Write-Host "  已存在 $dest，跳过克隆（如需更新请手动 git pull）" -ForegroundColor DarkGray
    } else {
        Write-Host "  正在克隆 $($repo.Name)..." -ForegroundColor Cyan
        git clone --depth 1 $repo.Url $dest
    }
}

# 复制安装至 .agents/skills/（移除内部 .git 避免嵌套冲突）
$skillMappings = @(
    @{ Src = "tools\social-auto-upload\skills\social-auto-upload"; Dst = ".agents\skills\social-auto-upload" },
    @{ Src = "tools\social-auto-upload\skills\douyin-upload";      Dst = ".agents\skills\douyin-upload" },
    @{ Src = "tools\social-auto-upload\skills\tencent-upload";     Dst = ".agents\skills\tencent-upload" },
    @{ Src = "tools\muse-video-prompt-skill";                      Dst = ".agents\skills\muse-video-prompt-skill" },
    @{ Src = "tools\muse-video-skill";                             Dst = ".agents\skills\muse-video-skill" },
    @{ Src = "tools\ffmpeg-skill";                                 Dst = ".agents\skills\ffmpeg-skill" },
    @{ Src = "tools\duyi-douyin-video-breakdown";                  Dst = ".agents\skills\duyi-douyin-video-breakdown" },
    @{ Src = "tools\video-downloader";                             Dst = ".agents\skills\video-downloader" }
)

$globalSkillsDir = Join-Path $env:USERPROFILE ".gemini\config\skills"
New-Item -ItemType Directory -Force -Path $globalSkillsDir | Out-Null

foreach ($m in $skillMappings) {
    if (Test-Path $m.Src) {
        if (Test-Path $m.Dst) { Remove-Item -Recurse -Force $m.Dst }
        Copy-Item -Recurse -Force $m.Src $m.Dst
        $innerGit = Join-Path $m.Dst ".git"
        if (Test-Path $innerGit) { Remove-Item -Recurse -Force $innerGit }
        # 同步部署至全局 ~/.gemini/config/skills/，后续新建类似项目无需重复下载
        $skillName = Split-Path -Leaf $m.Dst
        $globalDst = Join-Path $globalSkillsDir $skillName
        if (Test-Path $globalDst) { Remove-Item -Recurse -Force $globalDst }
        Copy-Item -Recurse -Force $m.Dst $globalDst
        Write-Host "  已安装 Skill (项目 + 全局): $skillName" -ForegroundColor Green
    }
}

# 5. 自动探测本机 Chrome 并写入 social-auto-upload/conf.py
Write-Host "`n[5/6] 配置 social-auto-upload 本地 Chrome 路径..." -ForegroundColor Yellow
$chromeCandidates = @(
    "C:\Program Files\Google\Chrome\Application\chrome.exe",
    "C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    "$env:LOCALAPPDATA\Google\Chrome\Application\chrome.exe"
)
$chromePath = ""
foreach ($c in $chromeCandidates) {
    if (Test-Path $c) {
        $chromePath = $c -replace '\\', '/'
        break
    }
}
$confContent = @"
from pathlib import Path

BASE_DIR = Path(__file__).parent.resolve()
XHS_SERVER = "http://127.0.0.1:11901"
LOCAL_CHROME_PATH = "$chromePath"
LOCAL_CHROME_HEADLESS = False
DEBUG_MODE = True
YT_PROXY = None
BROWSER_LAUNCH_ARGS = []
"@
Set-Content -Path "tools\social-auto-upload\conf.py" -Value $confContent -Encoding UTF8
if ($chromePath) {
    Write-Host "  已自动绑定本机 Chrome: $chromePath" -ForegroundColor Green
} else {
    Write-Host "  [WARN] 未自动探测到 Chrome，可手动编辑 tools\social-auto-upload\conf.py 或安装 patchright chromium" -ForegroundColor Yellow
}

# 6. 创建 Python 虚拟环境并安装 social-auto-upload CLI (sau)
Write-Host "`n[6/6] 初始化 Python .venv 与 sau 发布工具..." -ForegroundColor Yellow
if (-not (Test-Path ".venv\Scripts\python.exe")) {
    python -m venv .venv
}
if (-not $SkipPipInstall) {
    & .\.venv\Scripts\python.exe -m pip install -e tools/social-auto-upload yt-dlp
    Write-Host "  校验 sau 与 yt-dlp CLI:" -ForegroundColor Cyan
    & .\.venv\Scripts\sau.exe douyin --help | Select-Object -First 3
    & .\.venv\Scripts\sau.exe tencent --help | Select-Object -First 3
    & .\.venv\Scripts\yt-dlp.exe --version
}

Write-Host "`n==================================================" -ForegroundColor Green
Write-Host "  新电脑复刻完成！已就绪 Skills 列表：" -ForegroundColor Green
Get-ChildItem ".agents\skills" -Name | ForEach-Object { Write-Host "    - $_" }
Write-Host "  提醒：请在 Clash Verge 中导入 sync_configs\clash_verge_muse_script.js" -ForegroundColor Yellow
Write-Host "==================================================" -ForegroundColor Green
