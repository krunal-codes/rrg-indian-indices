#!/bin/zsh
# :A resolves the Desktop symlink back to this checkout.
APP_DIR="${0:A:h}"
cd "$APP_DIR" || exit 1
exec /usr/bin/python3 "$APP_DIR/scripts/launch_app.py" "$@"
