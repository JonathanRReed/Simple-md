#!/bin/bash
set -eu
cd "$(dirname "$0")"
mkdir -p build
clang -O3 app/native/launch.c -framework QuartzCore -o build/launch
clang -O3 -fobjc-arc -Wall -Wextra -Werror app/native/{floor,probe}.m -framework AppKit -framework CoreText -framework Metal -framework QuartzCore -o build/floor
clang -O3 -fobjc-arc -Wall -Wextra -Werror app/native/cost.m -framework Foundation -framework Metal -o build/cost
