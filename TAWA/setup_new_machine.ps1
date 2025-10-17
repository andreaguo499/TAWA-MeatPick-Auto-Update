# TAWA 项目新机器快速设置脚本
# PowerShell 脚本 - 在新电脑上运行此脚本进行自动化设置

Write-Host "════════════════════════════════════════════════════════════════" -ForegroundColor Cyan
Write-Host "           TAWA 项目自动化部署脚本" -ForegroundColor Cyan
Write-Host "════════════════════════════════════════════════════════════════" -ForegroundColor Cyan
Write-Host ""

# 检查 Python 是否已安装
Write-Host "[1/6] 检查 Python 环境..." -ForegroundColor Yellow
try {
    $pythonVersion = python --version 2>&1
    Write-Host "✓ Python 已安装: $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "✗ 未找到 Python！" -ForegroundColor Red
    Write-Host "  请先安装 Python 3.8+ 并添加到 PATH" -ForegroundColor Red
    Write-Host "  下载地址: https://www.python.org/downloads/" -ForegroundColor Yellow
    exit 1
}

# 检查 pip
try {
    $pipVersion = pip --version 2>&1
    Write-Host "✓ pip 已安装: $pipVersion" -ForegroundColor Green
} catch {
    Write-Host "✗ 未找到 pip！" -ForegroundColor Red
    exit 1
}

Write-Host ""

# 创建虚拟环境
Write-Host "[2/6] 创建虚拟环境..." -ForegroundColor Yellow
if (Test-Path ".venv") {
    Write-Host "! .venv 已存在，跳过创建" -ForegroundColor Yellow
} else {
    python -m venv .venv
    if ($?) {
        Write-Host "✓ 虚拟环境创建成功" -ForegroundColor Green
    } else {
        Write-Host "✗ 虚拟环境创建失败" -ForegroundColor Red
        exit 1
    }
}

Write-Host ""

# 激活虚拟环境
Write-Host "[3/6] 激活虚拟环境..." -ForegroundColor Yellow
try {
    & .\.venv\Scripts\Activate.ps1
    Write-Host "✓ 虚拟环境已激活" -ForegroundColor Green
} catch {
    Write-Host "! 执行策略错误，正在修复..." -ForegroundColor Yellow
    Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser -Force
    & .\.venv\Scripts\Activate.ps1
    Write-Host "✓ 虚拟环境已激活" -ForegroundColor Green
}

Write-Host ""

# 升级 pip
Write-Host "[4/6] 升级 pip..." -ForegroundColor Yellow
python -m pip install --upgrade pip --quiet
Write-Host "✓ pip 已升级到最新版本" -ForegroundColor Green

Write-Host ""

# 安装依赖
Write-Host "[5/6] 安装项目依赖（可能需要几分钟）..." -ForegroundColor Yellow
if (Test-Path "requirements.txt") {
    pip install -r requirements.txt --quiet
    if ($?) {
        Write-Host "✓ 依赖安装成功" -ForegroundColor Green
    } else {
        Write-Host "✗ 依赖安装失败" -ForegroundColor Red
        exit 1
    }
} else {
    Write-Host "✗ 未找到 requirements.txt" -ForegroundColor Red
    exit 1
}

Write-Host ""

# 配置 pywin32
Write-Host "[6/6] 配置 pywin32..." -ForegroundColor Yellow
python .\.venv\Scripts\pywin32_postinstall.py -install
if ($?) {
    Write-Host "✓ pywin32 配置成功" -ForegroundColor Green
} else {
    Write-Host "! pywin32 配置可能有问题，但可以继续" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "════════════════════════════════════════════════════════════════" -ForegroundColor Cyan
Write-Host "              基础环境设置完成！" -ForegroundColor Green
Write-Host "════════════════════════════════════════════════════════════════" -ForegroundColor Cyan
Write-Host ""

# 创建必要的目录
Write-Host "创建必要的目录..." -ForegroundColor Yellow
$directories = @("data\inbox", "data\processed", "logs", "reports", "temp", "state", "backups")
foreach ($dir in $directories) {
    if (-not (Test-Path $dir)) {
        New-Item -ItemType Directory -Path $dir -Force | Out-Null
        Write-Host "✓ 创建目录: $dir" -ForegroundColor Green
    } else {
        Write-Host "! 目录已存在: $dir" -ForegroundColor Yellow
    }
}

Write-Host ""

# 检查关键文件
Write-Host "════════════════════════════════════════════════════════════════" -ForegroundColor Cyan
Write-Host "              关键文件检查" -ForegroundColor Cyan
Write-Host "════════════════════════════════════════════════════════════════" -ForegroundColor Cyan

$hasIssues = $false

# 检查 credentials.json
if (Test-Path "credentials.json") {
    Write-Host "✓ credentials.json 存在" -ForegroundColor Green
} else {
    Write-Host "✗ credentials.json 不存在" -ForegroundColor Red
    Write-Host "  → 需要从原电脑复制，或重新创建 OAuth 凭证" -ForegroundColor Yellow
    $hasIssues = $true
}

# 检查 config.yml
if (Test-Path "config\config.yml") {
    Write-Host "✓ config.yml 存在" -ForegroundColor Green
    Write-Host "  → 请手动检查并更新路径配置" -ForegroundColor Yellow
} else {
    Write-Host "✗ config.yml 不存在" -ForegroundColor Red
    $hasIssues = $true
}

# 检查 main.py
if (Test-Path "main.py") {
    Write-Host "✓ main.py 存在" -ForegroundColor Green
} else {
    Write-Host "✗ main.py 不存在" -ForegroundColor Red
    $hasIssues = $true
}

Write-Host ""
Write-Host "════════════════════════════════════════════════════════════════" -ForegroundColor Cyan
Write-Host "              下一步操作" -ForegroundColor Cyan
Write-Host "════════════════════════════════════════════════════════════════" -ForegroundColor Cyan
Write-Host ""

if ($hasIssues) {
    Write-Host "⚠  发现一些问题需要手动处理（见上文）" -ForegroundColor Yellow
    Write-Host ""
}

Write-Host "1. 修改配置文件:" -ForegroundColor White
Write-Host "   编辑 config\config.yml，更新所有绝对路径" -ForegroundColor Gray
Write-Host ""

Write-Host "2. Gmail OAuth 认证:" -ForegroundColor White
Write-Host "   python test_gmail_integration.py --to 你的邮箱@example.com" -ForegroundColor Gray
Write-Host ""

Write-Host "3. 测试运行:" -ForegroundColor White
Write-Host "   python main.py --dry-run" -ForegroundColor Gray
Write-Host ""

Write-Host "4. 查看完整文档:" -ForegroundColor White
Write-Host "   docs\DEPLOYMENT_GUIDE.md" -ForegroundColor Gray
Write-Host "   DEPLOYMENT_CHECKLIST.txt" -ForegroundColor Gray
Write-Host ""

Write-Host "════════════════════════════════════════════════════════════════" -ForegroundColor Cyan
Write-Host "提示: 每次使用前请激活虚拟环境:" -ForegroundColor Yellow
Write-Host "      .\.venv\Scripts\Activate.ps1" -ForegroundColor White
Write-Host "════════════════════════════════════════════════════════════════" -ForegroundColor Cyan


