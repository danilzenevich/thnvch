#!/bin/bash
set -eu
base="$HOME/.notes-ansible/server"
if [ -x "$base/venv/bin/python" ] && [ -f "$base/app/service.py" ]; then
    "$base/venv/bin/python" "$base/app/service.py" stop 8765
fi
echo 'Сервер остановлен. Сохранённые заметки доступны при следующем запуске.'
