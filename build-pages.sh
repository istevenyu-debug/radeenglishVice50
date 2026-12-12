#!/bin/sh
set -eu
mkdir -p pages
cp trade-english-61-70.html pages/index.html
python3 build-menu.py
