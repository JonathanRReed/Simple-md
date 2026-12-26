#!/bin/bash
set -eu
cd "$(dirname "$0")"
python3 stage.py
cd build/work
../../../../bloodw pkg lock
../../../../bloodw build hostprobe.main --release -o ../probe
