@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
git --version >nul 2>&1
if errorlevel 1 (
    echo Для просмотра истории установите Git с сайта https://git-scm.com/
    pause
    exit /b 1
)
if not exist ".git\HEAD" (
    echo Распакуйте весь архив, включая скрытую папку .git.
    pause
    exit /b 1
)
git --no-pager -c i18n.logOutputEncoding=utf-8 log --oneline --reverse
echo.
git status --short --branch
pause
