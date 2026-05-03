@echo off
setlocal

cd /d "%~dp0"

echo.
echo ========================================
echo  JobFit AI - 一键启动
echo ========================================
echo.

set "PYTHON_CMD="

py -3 --version >nul 2>nul
if not errorlevel 1 (
  set "PYTHON_CMD=py -3"
)

if not defined PYTHON_CMD (
  python --version >nul 2>nul
  if not errorlevel 1 (
    set "PYTHON_CMD=python"
  )
)

if not defined PYTHON_CMD (
  echo 未检测到可用的 Python 3。
  echo 请先安装 Python 3.10+，安装时勾选 "Add python.exe to PATH"：
  echo https://www.python.org/downloads/
  echo.
  echo 安装完成后，关闭这个窗口，重新双击 start.bat。
  pause
  exit /b 1
)

echo 使用 Python：%PYTHON_CMD%

if not exist "backend\.env" (
  echo 正在创建 backend\.env ...
  copy "backend\.env.example" "backend\.env" >nul
)

if not exist "backend\.venv\Scripts\python.exe" (
  echo 正在创建虚拟环境 ...
  %PYTHON_CMD% -m venv "backend\.venv"
  if errorlevel 1 (
    echo 创建虚拟环境失败。
    pause
    exit /b 1
  )
)

call "backend\.venv\Scripts\activate.bat"

echo 正在安装依赖 ...
python -m pip install --upgrade pip
python -m pip install -r "backend\requirements.txt"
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
