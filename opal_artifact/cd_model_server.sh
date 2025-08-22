#!/bin/sh
exec flask --app "$(dirname "$0")/cd_model_server.py" run -p "$1" # --without-threads