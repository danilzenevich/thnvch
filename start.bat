@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
set "VENV_PY=.venv\Scripts\python.exe"
if exist "%VENV_PY%" goto dependencies

py -3 -c "import sys; sys.exit(sys.version_info < (3, 10))" >nul 2>&1
if not errorlevel 1 (
    py -3 -m venv .venv
    goto dependencies
)
python -c "import sys; sys.exit(sys.version_info < (3, 10))" >nul 2>&1
if errorlevel 1 (
    echo Установите Python 3.10 или новее с сайта https://www.python.org/downloads/
    echo При установке выберите Add Python to PATH и повторите запуск.
    goto failed
)
python -m venv .venv

:dependencies
if not exist "%VENV_PY%" (
    echo Не удалось создать окружение Python в папке проекта.
    goto failed
)
"%VENV_PY%" -c "from PyQt5 import QtWidgets, QtSvg" >nul 2>&1
if errorlevel 1 (
    echo При первом запуске для установки PyQt5 нужен интернет.
    "%VENV_PY%" -m pip install -r requirements.txt
    if errorlevel 1 goto failed
)
"%VENV_PY%" main.py
if errorlevel 1 goto failed
exit /b 0

:failed
echo Запуск не удался. Проверьте сообщения выше и инструкцию в README.md.
pause
exit /b 1
