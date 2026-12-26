#!/bin/bash
set -eu
umask 077
cd "$(dirname "$0")"
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
export PIP_DISABLE_PIP_VERSION_CHECK=1
export ANSIBLE_NOCOWS=1
if [ "$(uname -s)" = Darwin ]; then
    export LANG=en_US.UTF-8 LC_ALL=en_US.UTF-8
fi
export no_proxy="localhost,127.0.0.1"
export NO_PROXY="$no_proxy"
unset PYTHONHOME PYTHONPATH
trap 'rc=$?; if [ "$rc" -ne 0 ]; then echo "Запуск не завершён. Посмотрите сообщение выше."; if [ -t 0 ]; then read -r -p "Нажмите Enter для выхода. " answer; fi; fi' EXIT
selected=""
for py in python3.13 python3.12 python3.14 python3.11 python3; do
    if command -v "$py" >/dev/null && "$py" -c 'import sys,venv,sqlite3,ensurepip; sys.exit(not (3,11) <= sys.version_info[:2] <= (3,14))' >/dev/null 2>&1; then
        selected="$py"
        break
    fi
done
if [ -z "$selected" ]; then
    echo 'Установите Python версии от 3.11 до 3.14 с https://www.python.org/downloads/macos/'
    exit 1
fi
version=$("$selected" -c 'import sys; print(sys.implementation.cache_tag)')
controller="$HOME/.notes-ansible/controller-$version"
if [ ! -x "$controller/bin/python" ] || ! "$controller/bin/python" -m pip --version >/dev/null 2>&1; then
    echo 'Подготовка окружения Ansible…'
    "$selected" -m venv "$controller"
fi
if [ ! -x "$controller/bin/ansible-playbook" ]; then
    echo 'Установка Ansible. Для первого запуска нужен интернет.'
    "$controller/bin/python" -m pip install -q -r controller.txt
fi
"$controller/bin/ansible-playbook" -i inventory.ini playbook.yml
if [ "$(uname -s)" = Darwin ]; then
    open http://127.0.0.1:8765/
fi
echo 'Сервер запущен. Для остановки откройте Stop.command.'
if [ -t 0 ]; then read -r -p "Нажмите Enter, чтобы закрыть это окно. " answer; fi
