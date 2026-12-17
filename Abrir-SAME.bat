@echo off
setlocal
pushd "%~dp0" || exit /b 1
if not exist ".venv\Scripts\pythonw.exe" (
    echo Ambiente virtual ausente. Consulte o README para preparar o SAME.
    pause
    popd
    exit /b 1
)
start "" ".venv\Scripts\pythonw.exe" "interface.py"
popd
