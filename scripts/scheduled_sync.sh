#!/usr/bin/env bash
# Phase 5: 定时同步（cron 示例）
# 每天 9:00：0 9 * * * /path/to/paper/scripts/scheduled_sync.sh
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
# shellcheck disable=SC1091
source .venv/bin/activate 2>/dev/null || true
python sync_latest.py --days 7 --max 40
python -c "from database import DatabaseManager; DatabaseManager('papers.db').recompute_all_rank_scores(); print('ranks ok')"
python scripts/weekly_digest.py --suggest
echo "scheduled_sync done $(date -Iseconds)"
