#!/usr/bin/env bash
# Pravi Linux program DomskiKviz (jedan fajl) u folderu dist/. Pokrenuti iz korena projekta:
#     pokretac/build.sh
# Za prozor pokretača potreban je tkinter (Debian/Ubuntu: sudo apt install python3-tk).
set -euo pipefail
cd "$(dirname "$0")/.."

if [ ! -d build-venv ]; then
    python3 -m venv build-venv
fi
# shellcheck disable=SC1091
source build-venv/bin/activate
python -m pip install --upgrade pip >/dev/null
pip install -r requirements.txt "pyinstaller>=6.11,<7"

pyinstaller --noconfirm --clean --onefile --windowed --name DomskiKviz \
    --paths . \
    --add-data "templates:templates" \
    --add-data "static:static" \
    --hidden-import app \
    --hidden-import engineio.async_drivers.threading \
    pokretac/pokretac.py

echo
echo "Gotovo: dist/DomskiKviz"
