# MySQL 配置脚本 - 需要以管理员身份运行
# 功能：配置环境变量、安装服务、设置开机自启动

$MySQLRoot = "D:\Software\DataBase\MYSQL\mysql-26.10.0.1"
$MySQLBin = "$MySQLRoot\bin"
$ServiceName = "mysql"

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  MySQL 配置脚本" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# 检查管理员权限
$isAdmin = ([Security.Principal.WindowsPrincipal] [Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $isAdmin) {
    Write-Host "[错误] 请以管理员身份运行此脚本！" -ForegroundColor Red
    Write-Host "右键点击 PowerShell -> 以管理员身份运行" -ForegroundColor Yellow
    pause
    exit 1
}

# 1. 添加到系统 PATH 环境变量
Write-Host "[1/3] 配置系统 PATH 环境变量..." -ForegroundColor Green
$currentPath = [Environment]::GetEnvironmentVariable("Path", [EnvironmentVariableTarget]::Machine)
if ($currentPath -notlike "*$MySQLBin*") {
    $newPath = $currentPath + ";$MySQLBin"
    [Environment]::SetEnvironmentVariable("Path", $newPath, [EnvironmentVariableTarget]::Machine)
    Write-Host "  ✓ 已添加 $MySQLBin 到系统 PATH" -ForegroundColor Green
} else {
    Write-Host "  ✓ PATH 中已存在 MySQL 路径，跳过" -ForegroundColor Yellow
}

# 2. 安装 MySQL 服务
Write-Host ""
Write-Host "[2/3] 安装 MySQL 服务 (服务名: $ServiceName)..." -ForegroundColor Green
$mysqld = "$MySQLBin\mysqld.exe"

if (-not (Test-Path $mysqld)) {
    Write-Host "[错误] 找不到 mysqld.exe: $mysqld" -ForegroundColor Red
    pause
    exit 1
}

# 检查服务是否已存在
$serviceExists = Get-Service -Name $ServiceName -ErrorAction SilentlyContinue
if ($serviceExists) {
    Write-Host "  ✓ 服务 '$ServiceName' 已存在，跳过安装" -ForegroundColor Yellow
} else {
    # 安装服务
    $installResult = & $mysqld --install $ServiceName 2>&1
    if ($LASTEXITCODE -eq 0) {
        Write-Host "  ✓ MySQL 服务安装成功" -ForegroundColor Green
    } else {
        Write-Host "  [错误] 服务安装失败: $installResult" -ForegroundColor Red
        pause
        exit 1
    }
}

# 3. 设置服务为自动启动
Write-Host ""
Write-Host "[3/3] 设置服务开机自启动..." -ForegroundColor Green
try {
    Set-Service -Name $ServiceName -StartupType Automatic
    Write-Host "  ✓ 服务已设置为开机自动启动" -ForegroundColor Green
} catch {
    Write-Host "  [错误] 设置自启动失败: $_" -ForegroundColor Red
}

# 启动服务（可选）
Write-Host ""
$service = Get-Service -Name $ServiceName
if ($service.Status -ne "Running") {
    Write-Host "正在启动 MySQL 服务..." -ForegroundColor Yellow
    try {
        Start-Service -Name $ServiceName
        Write-Host "  ✓ MySQL 服务已启动" -ForegroundColor Green
    } catch {
        Write-Host "  [警告] 服务启动失败，请检查 $MySQLRoot\my.ini 配置和 data 目录" -ForegroundColor Yellow
        Write-Host "  可能需要先初始化数据目录: mysqld --initialize-insecure" -ForegroundColor Yellow
    }
} else {
    Write-Host "  ✓ MySQL 服务正在运行" -ForegroundColor Green
}

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  配置完成！" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "验证命令:" -ForegroundColor White
Write-Host "  mysql --version" -ForegroundColor Gray
Write-Host "  Get-Service mysql" -ForegroundColor Gray
Write-Host "  sc.exe qc mysql" -ForegroundColor Gray
Write-Host ""
pause
