@echo off
cd /d "%~dp0"
if not exist server.py goto missing
if not exist .venv\Scripts\python.exe goto missing
".venv\Scripts\python.exe" setup_gui.py
if errorlevel 1 goto end
echo Open http://127.0.0.1:8091 in your browser once startup completes.
".venv\Scripts\python.exe" -m uvicorn server:app --host 127.0.0.1 --port 8091
goto end
:missing
echo Place both setup files beside server.py in your ANPR project folder.
:end
pause
