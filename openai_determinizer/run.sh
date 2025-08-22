#!/bin/sh
A_MODE="$1" A_PATH="$2" exec flask --app "$(dirname "$0")/server.py" run -p "$3"