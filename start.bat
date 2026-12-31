@echo off
rem Starts TRUSTCHAIN. The first run also installs everything it needs.
cd /d "%~dp0"

rem Already running? Then only open the website.
curl -s -m 2 http://127.0.0.1:8000/api/health | find "healthy" >nul && (
    start http://localhost:8000
    exit /b 0
)

if not exist ".venv\Scripts\python.exe" (
    echo Creating the Python environment...
    python -m venv .venv || goto :failed
)
if not exist ".venv\installed.txt" (
    echo Installing the Python packages...
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto :failed
    echo done> ".venv\installed.txt"
)
if not exist "models\text\vanguard_tokenizer.json" (
    echo Downloading the AI models, about 780 MB...
    ".venv\Scripts\python.exe" scripts\download_models.py || goto :failed
)
if not exist "frontend\dist\index.html" (
    echo Building the website...
    pushd frontend
    call npm ci || goto :failed
    call npm run build || goto :failed
    popd
)

echo.
echo TRUSTCHAIN is starting at http://localhost:8000
echo Keep this window open. Press Ctrl+C to stop.
echo.
start "" /min cmd /c "timeout /t 4 >nul & start http://localhost:8000"
".venv\Scripts\python.exe" -m uvicorn api:app --host 127.0.0.1 --port 8000
goto :eof

:failed
echo.
echo Setup stopped because of the error above.
pause
exit /b 1
