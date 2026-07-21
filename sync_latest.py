#!/usr/bin/env python3
"""
同步最新 AI 论文到 SQLite。

用法:
  python sync_latest.py                  # 核心主题，近 30 天
  python sync_latest.py --days 60        # 近 60 天
  python sync_latest.py --days 14 --max 40
  python sync_latest.py --all-categories # 全部 11 类
"""

import argparse
from datetime import datetime

from database import DatabaseManager
from paper_collector import PaperCollector


def main():
    parser = argparse.ArgumentParser(description='Sync latest AI papers into papers.db')
    parser.add_argument('--days', type=int, default=30, help='Look back N days (default 30)')
    parser.add_argument('--max', type=int, default=80, dest='max_per_cat',
                        help='Max results per category (default 80)')
    parser.add_argument('--all-categories', action='store_true',
                        help='Use all categories instead of CORE only')
    parser.add_argument('--db', default='papers.db', help='SQLite path')
    args = parser.parse_args()

    db = DatabaseManager(args.db)
    collector = PaperCollector(data_file=None)

    if args.all_categories:
        categories = list(collector.get_all_categories().keys())
    else:
        categories = PaperCollector.CORE_CATEGORIES

    print(f"=== Sync latest AI papers ===")
    print(f"DB: {args.db}")
    print(f"Days: {args.days}")
    print(f"Categories ({len(categories)}): {', '.join(categories)}")
    print()

    papers = collector.collect_latest(
        days_back=args.days,
        max_results_per_category=args.max_per_cat,
        categories=categories,
    )

    result = db.add_papers_batch(papers)
    now = datetime.utcnow().isoformat() + 'Z'
    db.set_meta('last_sync_at', now)
    db.set_meta('last_sync_collected', str(result['collected']))
    db.set_meta('last_sync_added', str(result['added']))

    stats = db.get_statistics()
    fresh = stats.get('freshness', {})

    print()
    print("=== Result ===")
    print(f"Fetched (deduped): {result['collected']}")
    print(f"Newly added:       {result['added']}")
    print(f"Already existed:   {result['skipped']}")
    print(f"DB total:          {stats['total']}")
    print(f"Last 30d in DB:    {fresh.get('recent_30d')}")
    print(f"80+ last 30d:      {fresh.get('high_score_30d')}")
    print(f"Latest published:  {fresh.get('latest_published')}")
    print(f"last_sync_at:      {now}")


if __name__ == '__main__':
    main()
