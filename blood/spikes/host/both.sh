#!/bin/bash
set -eu
cd "$(dirname "$0")"
./floor.sh
BASE=1 ./build.sh
mv build/probe build/base
./build.sh
