@echo off
echo Starting Stock Scanner...

:: Start Backend (FastAPI with Uvicorn) in a new window
start cmd /k "cd /d C:\Work\stock-scanner && uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000"

:: Small delay to ensure backend starts before frontend
timeout /t 5 >nul

:: Start Frontend (Streamlit) in a new window
start cmd /k "cd /d C:\Work\stock-scanner && streamlit run .\frontend\Dashboard.py"

echo Both Backend and Frontend started.
pause