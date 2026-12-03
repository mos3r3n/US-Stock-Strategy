#!/bin/bash
# Double-click in Finder: rebuild the documentation site (results on the home page) and open it.
cd "$(dirname "$0")"
if ! python3 -c "import sphinx, myst_parser, furo, matplotlib" 2>/dev/null; then
  echo "First time: installing docs requirements..."; python3 -m pip install --user -r docs/requirements.txt || exit 1
fi
python3 tools/build_docs.py --quiet --open
