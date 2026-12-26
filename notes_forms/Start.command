#!/bin/bash
umask 077
cd "$(dirname "$0")" || exit 1
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
unset PYTHONHOME PYTHONPATH QT_PLUGIN_PATH QT_QPA_PLATFORM_PLUGIN_PATH QT_STYLE_OVERRIDE
unset QT_QPA_PLATFORMTHEME DYLD_LIBRARY_PATH DYLD_FRAMEWORK_PATH
log="$PWD/Start.log"
os=$(uname -s)
if [ "$os" = Darwin ]; then
    export QT_QPA_PLATFORM=cocoa
    buffer=-l
else
    buffer=-u
fi

# Находим каталог именно в используемой установке PyQt5.
plugin_dir() {
    "$py" -I - <<'PY'
from pathlib import Path
import sys
import PyQt5
from PyQt5 import QtCore, QtSvg, QtWidgets
from PyQt5.QtCore import QLibraryInfo
root = Path(PyQt5.__file__).resolve().parent
folders = [root / "Qt5" / "plugins", root / "Qt" / "plugins",
           Path(QLibraryInfo.location(QLibraryInfo.PluginsPath))]
platform = "cocoa" if sys.platform == "darwin" else "offscreen"
name = "libq" + platform + (".dylib" if sys.platform == "darwin" else ".so")
for folder in folders:
    plugin = folder / "platforms" / name
    if plugin.is_file():
        print(folder.resolve())
        break
else:
    sys.exit(1)
PY
}

launch() {
    [ -f main.py ] || { echo "Распакуйте архив целиком. Не найден main.py."; return 1; }
    echo 'Заметки с категориями'
    uname -smr
    if [ "$os" = Darwin ]; then sw_vers -productVersion; fi
    selected=""
    for cmd in python3.12 python3.13 python3.11 python3.10 python3.14 python3; do
        if command -v "$cmd" >/dev/null && "$cmd" -I -c 'import sys,sqlite3,venv; sys.exit(sys.version_info < (3,10))' >/dev/null 2>&1; then
            selected="$cmd"
            break
        fi
    done
    if [ -z "$selected" ]; then
        echo "Установите Python 3.10 или новее с python.org."
        return 1
    fi
    "$selected" -V
    tag=$("$selected" -I -c 'import sys,platform;print(sys.implementation.cache_tag+"-"+platform.machine())') || return 1
    # Виртуальное окружение не зависит от имени и расположения папки проекта.
    venv="$HOME/Library/Caches/NotesForms/qt5-5.15.11-$tag"
    py="$venv/bin/python"
    if [ ! -x "$py" ]; then
        echo 'Подготовка Python…'
        "$selected" -I -m venv "$venv" || return 1
    fi
    if ! plugins=$(plugin_dir 2>/dev/null); then
        echo 'Установка PyQt5 и компонентов Qt. Нужен интернет.'
        "$py" -I -m pip --disable-pip-version-check install --only-binary=:all: --force-reinstall --no-cache-dir -r requirements.txt || return 1
        plugins=$(plugin_dir) || { echo "Не найден совместимый модуль окна Qt после установки."; return 1; }
    fi
    export QT_PLUGIN_PATH="$plugins"
    export QT_QPA_PLATFORM_PLUGIN_PATH="$plugins/platforms"
    echo "Каталог Qt: $QT_QPA_PLATFORM_PLUGIN_PATH"
    if [ "$os" = Darwin ]; then
        echo 'Модуль libqcocoa.dylib найден.'
    fi
    echo "Открываю окно…"
    "$py" -X faulthandler -u main.py -platformpluginpath "$QT_QPA_PLATFORM_PLUGIN_PATH"
}
if ! : > "$log"; then
    echo 'Распакуйте архив в доступную для записи папку.'
    read -r finish
    exit 1
fi
set -o pipefail
launch 2>&1 | sed "$buffer" -E -e 's@/Users/[^/]+/@/Users/USER/@g' -e 's@https?://[^ ]+@<URL>@g' | tee "$log"
rc=$?
if [ "$rc" -ne 0 ]; then
    echo "Код завершения: $rc" | tee -a "$log"
    echo 'Подробности в файле Start.log рядом с Start.command.'
    read -r -p "Нажмите Enter для выхода. " finish
    exit 1
fi
