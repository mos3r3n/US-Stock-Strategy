#!/bin/bash
# Double-click in Finder: rebuild dashboard.html from dash/*.json and open it in the default browser.
cd "$(dirname "$0")"
python3 tools/build_dashboard.py --open
