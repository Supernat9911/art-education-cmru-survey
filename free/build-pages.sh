#!/bin/sh
set -eu
cd "$(dirname "$0")"
python3 -m venv .venv
.venv/bin/python -m pip install --disable-pip-version-check 'Jinja2>=3.1.6,<4' 'qrcode==8.2' 'pillow>=11,<14'
npm ci --no-audit --no-fund
.venv/bin/python build.py
npm test
