@echo off
chcp 65001 >nul
echo =============================================
echo  WissenQuant 项目环境初始化 (v2.0)
echo  整合本地资源: qlib + a-stock-data
echo =============================================

echo [1/5] 检查 Node.js...
node --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [错误] 请先安装 Node.js ^>= 18.0.0
    echo 下载地址: https://nodejs.org/
    pause
    exit /b 1
)
echo Node.js 版本:
node --version

echo.
echo [2/5] 检查 Python 环境 (f:\uv)...
if not exist "f:\uv\Scripts\python.exe" (
    echo [错误] 请确认 f:\uv 环境存在
    pause
    exit /b 1
)
call f:\uv\Scripts\activate.bat
python --version
python -c "import qlib; print('Qlib version:', qlib.__version__)" 2>nul
if %errorlevel% neq 0 (
    echo [警告] Qlib 未正确安装，回测/模型训练功能将不可用
)
python -c "import mootdx; print('mootdx OK')" 2>nul
if %errorlevel% neq 0 (
    echo [警告] mootdx 未安装，行情数据获取将不可用
)

echo.
echo [3/5] 安装后端额外依赖...
cd /d "%~dp0..\backend"
pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo [错误] 后端依赖安装失败
    pause
    exit /b 1
)

echo.
echo [4/5] 安装前端依赖...
cd /d "%~dp0..\frontend"
call npm install
if %errorlevel% neq 0 (
    echo [错误] 前端依赖安装失败
    pause
    exit /b 1
)

echo.
echo [5/5] 创建必要目录...
cd /d "%~dp0.."
if not exist "data\cache" mkdir data\cache
if not exist "data\strategies" mkdir data\strategies
if not exist "data\reports" mkdir data\reports
if not exist "data\models" mkdir data\models

echo.
echo =============================================
echo  初始化完成！请运行 run_dev.bat 启动项目
echo =============================================
pause