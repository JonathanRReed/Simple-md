#!/bin/sh
exec uv run --no-project --python "$HOME/.local/bin/python3.12" --with resvg-py --with pillow python gallery.py "$@"
