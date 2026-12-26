#!/bin/bash
set -eu
cd "$(dirname "$0")"
python3 stage.py
cd build/work
../../../../bloodw pkg lock
../../../../bloodw build probe.main --release -o ../probe
