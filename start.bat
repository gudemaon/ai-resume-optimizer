@echo off
setlocal

cd /d "%~dp0"

echo.
echo ========================================
echo  JobFit AI - 一键启动
echo ========================================
echo.

where python >nul 2>nul
if errorlevel 1 (
  echo 未检测到 Python。请先安装 Python 3.10+：
  echo https://www.python.org/downloads/
  pause
  exit /b 1
)

if not exist "backend\.env" (
  echo 正在创建 backend\.env ...
  copy "backend\.env.example" "backend\.env" >nul
)

if not exist "backend\.venv\Scripts\python.exe" (
  echo 正在创建虚拟环境 ...
  python -m venv "backend\.venv"
  if errorlevel 1 (
    echo 创建虚拟环境失败。
    pause
    exit /b 1
  )
)

call "backend\.venv\Scripts\activate.bat"

echo 正在安装依赖 ...
python -m pip install --upgrade pip
pip install -r "backend\requirements.txt"
if errorlevel 1 (
  echo 依赖安装失败，请检查网络或 Python 环境。
  pause
  exit /b 1
)

echo.
echo 服务启动中，请稍候...
echo 打开浏览器：http://127.0.0.1:8000
echo 按 Ctrl+C 可以停止服务。
echo.

start "" "http://127.0.0.1:8000"
cd backend
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

pause
