#!/usr/bin/env bash
set -euo pipefail
PYTHON=${PYTHON:-python3}
VENV_DIR=".venv"
echo "Creating virtualenv..."
$PYTHON -m venv "$VENV_DIR"
source "$VENV_DIR/bin/activate"
pip install --upgrade pip
pip install requests rapidfuzz python-dotenv tqdm sqlite-utils
echo "Virtualenv ready. Activate with: source $VENV_DIR/bin/activate"
