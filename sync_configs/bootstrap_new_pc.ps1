<#
.SYNOPSIS
    【新电脑一键全自动复刻引导脚本】
    在刚安装 Antigravity 的新 Windows 电脑上直接运行本脚本，自动完成：
    1) 检测并用 winget 补装缺失软件（Git / Python 3.11 / Node.js LTS / FFmpeg）
    2) 克隆或更新私有仓库 https://github.com/xiaoyuspace/dymeinu.git（纯 ASCII 目录名避免 Muse 400）
    3) 自动执行 setup_machine.ps1（复刻 Antigravity 全局规则、拉取全部 5 大 GitHub Skills、创建 .venv、安装 sau 发布 CLI、绑定本地 Chrome）
.EXAMPLE
    powershell -ExecutionPolicy Bypass -File .\bootstrap_new_pc.ps1
#>
[CmdletBinding()]
param(
    [string]$RepoUrl = "https://github.com/xiaoyuspace/dymeinu.git",
    [string]$InstallDir = ""
)

$ErrorActionPreference = "Stop"

function Refresh-PathEnv {
    $machinePath = [System.Environment]::GetEnvironmentVariable("Path", "Machine")
    $userPath = [System.Environment]::GetEnvironmentVariable("Path", "User")
    $env:Path = "$machinePath;$userPath"
}

Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "  xiaoyuspace/dymeinu — 新电脑一键全自动复刻脚本" -ForegroundColor Cyan
Write-Host "==========================================================" -ForegroundColor Cyan

# 1. 自动确定安装路径（优先 D:\project\my-project\dymeinu，纯 ASCII 路径更利于 Muse/FFmpeg）
if (-not $InstallDir) {
    if (Test-Path "D:\") {
        $InstallDir = "D:\project\my-project\dymeinu"
    } else {
        $InstallDir = Join-Path $env:USERPROFILE "Projects\dymeinu"
    }
}
Write-Host "`n[Step 1/4] 目标项目目录: $InstallDir" -ForegroundColor Yellow

# 2. 检查并自动补装缺失的基础工具（Git / Python / Node / FFmpeg）
Write-Host "`n[Step 2/4] 检查基础运行环境（Git / Python / Node / FFmpeg）..." -ForegroundColor Yellow
$toolMap = @(
    @{ Cmd = "git";    WingetId = "Git.Git";            Label = "Git" },
    @{ Cmd = "python"; WingetId = "Python.Python.3.11"; Label = "Python 3.11" },
    @{ Cmd = "node";   WingetId = "OpenJS.NodeJS.LTS";  Label = "Node.js LTS" },
    @{ Cmd = "ffmpeg"; WingetId = "Gyan.FFmpeg";        Label = "FFmpeg" }
)

$installedAny = $false
foreach ($item in $toolMap) {
    if (Get-Command $item.Cmd -ErrorAction SilentlyContinue) {
        Write-Host "  OK: $($item.Label) 已就绪" -ForegroundColor Green
    } else {
        Write-Host "  缺失 $($item.Label)，正在通过 winget 自动安装 ($($item.WingetId))..." -ForegroundColor Cyan
        if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
            Write-Host "  [ERROR] 未找到 winget，请先手动安装 $($item.Label) 后重新运行本脚本。" -ForegroundColor Red
            exit 1
        }
        winget install --id $item.WingetId --exact --accept-package-agreements --accept-source-agreements
        $installedAny = $true
    }
}

if ($installedAny) {
    Refresh-PathEnv
    Write-Host "  已刷新当前窗口 PATH 环境变量" -ForegroundColor Green
}

# 再次校验 git 与 python 是否在当前终端可用
foreach ($req in @("git", "python", "ffmpeg")) {
    if (-not (Get-Command $req -ErrorAction SilentlyContinue)) {
        Write-Host "  [WARN] 刚安装的 $req 尚未在新会话生效，请关闭此终端并重新打开 PowerShell 后再次运行本脚本！" -ForegroundColor Yellow
        exit 1
    }
}

# 3. 克隆或更新私有仓库 xiaoyuspace/dymeinu
Write-Host "`n[Step 3/4] 拉取 GitHub 私有仓库 ($RepoUrl)..." -ForegroundColor Yellow
Write-Host "  提示：若是首次访问私有仓库，弹出的 GitHub 登录窗口请登录账号 xiaoyuspace 完成授权。" -ForegroundColor DarkYellow

$parentDir = Split-Path -Parent $InstallDir
New-Item -ItemType Directory -Force -Path $parentDir | Out-Null

if (Test-Path (Join-Path $InstallDir ".git")) {
    Write-Host "  目录已存在 Git 仓库，执行 git pull 同步最新进度..." -ForegroundColor Cyan
    Push-Location $InstallDir
    git pull --ff-only
    Pop-Location
} else {
    git clone $RepoUrl $InstallDir
}

# 4. 执行仓库内 setup_machine.ps1 完成 Antigravity 全局规则、8 套 Skills 与 .venv 复刻
Write-Host "`n[Step 4/4] 执行仓库内 setup_machine.ps1 复刻全部配置与 Skills..." -ForegroundColor Yellow
Push-Location $InstallDir
try {
    & powershell -ExecutionPolicy Bypass -File ".\setup_machine.ps1" -ForceGlobalRules
    if ($LASTEXITCODE -ne 0) {
        throw "setup_machine.ps1 退出码非 0 ($LASTEXITCODE)"
    }
} finally {
    Pop-Location
}

Write-Host "`n==========================================================" -ForegroundColor Green
Write-Host "  新电脑全套复刻已圆满完成！" -ForegroundColor Green
Write-Host "  1) 请用 Antigravity 打开文件夹: $InstallDir" -ForegroundColor White
Write-Host "  2) 打开 Clash Verge -> 订阅 -> 全局扩展脚本，粘贴:" -ForegroundColor White
Write-Host "     $InstallDir\sync_configs\clash_verge_muse_script.js" -ForegroundColor Cyan
Write-Host "  3) 日常轮询口诀：开工前 git pull，收工前 git push" -ForegroundColor Yellow
Write-Host "==========================================================" -ForegroundColor Green
