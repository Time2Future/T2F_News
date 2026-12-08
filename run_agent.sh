#!/bin/bash
set -euo pipefail

start_time=$(date +%s)
cd "$(dirname "$0")"
python main.py

duration=$(($(date +%s) - start_time))
printf 'Script finished in %s seconds\n' "$duration"
