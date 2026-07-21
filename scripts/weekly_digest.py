#!/usr/bin/env python3
"""Phase 5: 生成本周论文 Markdown 简报"""
import argparse
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from database import DatabaseManager


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--db', default='papers.db')
    ap.add_argument('--week', default=None)
    ap.add_argument('-o', '--output', default=None)
    ap.add_argument('--suggest', action='store_true', help='无入选时用候选填充')
    args = ap.parse_args()

    db = DatabaseManager(args.db)
    week = args.week or db.current_iso_week()
    papers = db.get_papers(weekly_pick=True, week=week, order_by='rank', limit=50)
    if not papers and args.suggest:
        papers = db.suggest_weekly_candidates(10)

    out_dir = Path('digests')
    out_dir.mkdir(exist_ok=True)
    path = Path(args.output) if args.output else out_dir / f"weekly_{week}.md"

    lines = [
        f"# 本周 AI 论文简报 ({week})",
        "",
        f"生成: {datetime.utcnow().isoformat()}Z · 篇数 {len(papers)}",
        "",
    ]
    for i, p in enumerate(papers, 1):
        lines += [
            f"## {i}. {p['title']}",
            f"- score={p.get('score')} rank={p.get('rank_score')} cat={p.get('primary_category')}",
            f"- {p.get('arxiv_url')}",
            f"- github: {p.get('github_url') or '—'}",
            "",
        ]
    path.write_text("\n".join(lines), encoding='utf-8')
    print(f"Wrote {path} ({len(papers)} papers)")


if __name__ == '__main__':
    main()
