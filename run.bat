@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
    py -m venv .venv || python -m venv .venv
)
.venv\Scripts\python.exe -m pip install -q -r requirements.txt || goto :error
.venv\Scripts\python.exe -m streamlit run app.py
goto :eof
:error
echo Installation failed. Check your internet connection and that Python is installed.
pause
