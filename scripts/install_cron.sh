#!/bin/bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
LINE="0 6 * * 1 ${ROOT}/scripts/run_pipeline.sh >> ${ROOT}/logs/cron.log 2>&1"
mkdir -p "${ROOT}/logs"
(crontab -l 2>/dev/null | grep -v "${ROOT}/scripts/run_pipeline.sh" || true
 echo "${LINE}") | crontab -
echo "installed: ${LINE}"
