#!/bin/bash
cd "$(dirname "$0")" || exit 1
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
export LANG=en_US.UTF-8
if ! git --version; then
    echo 'Установите Git и повторите запуск.'
elif [ ! -f ../.git/HEAD ]; then
    echo 'Для локальной истории нужна папка .git из клона репозитория.'
    echo 'https://github.com/danilzenevich/thnvch/branches'
else
    printf '\nВетки\n\n'
    git --no-pager branch --all
    printf '\nИстория изменений в notes_forms\n\n'
    git --no-pager log --graph --oneline --decorate --all --full-history -- .
    while true; do
        printf '\nВведите код коммита, чтобы открыть изменения, или нажмите Enter для выхода. '
        IFS= read -r code || exit 0
        [ -n "$code" ] || exit 0
        if [[ "$code" =~ ^[0-9a-fA-F]{4,40}$ ]] && git rev-parse --verify --quiet "$code^{commit}" >/dev/null; then
            git --no-pager show --first-parent --stat --patch "$code" -- .
        else
            echo "Проверьте код коммита."
        fi
    done
fi
read -r -p "Нажмите Enter для выхода. " finish
