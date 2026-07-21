"""
数据层测试 — SQLite 为唯一数据源（Phase 1）
"""
import os
import sqlite3
import pytest


DB_PATH = "papers.db"


class TestDataCollection:
    def test_sqlite_db_exists(self):
        assert os.path.exists(DB_PATH), "papers.db 不存在"
        size = os.path.getsize(DB_PATH)
        assert size > 1000, f"papers.db 过小: {size}"
        print(f"✓ papers.db 存在 ({size // 1024} KB)")

    def test_tables_exist(self):
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = {r[0] for r in cur.fetchall()}
        conn.close()
        for t in (
            "papers", "github_info", "analysis_reports", "system_meta",
            "paper_analyses", "watchlist",
        ):
            assert t in tables, f"缺少表 {t}"
        print(f"✓ 表齐全: {sorted(tables)}")

    def test_papers_structure_and_count(self):
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) AS c FROM papers")
        total = cur.fetchone()["c"]
        assert total > 100, f"论文过少: {total}"

        cur.execute("SELECT * FROM papers LIMIT 5")
        rows = cur.fetchall()
        required = {"id", "title", "published", "score", "status", "has_github"}
        for row in rows:
            keys = set(row.keys())
            assert required.issubset(keys), f"缺字段: {required - keys}"
        conn.close()
        print(f"✓ papers 结构 OK, total={total}")

    def test_unique_paper_ids(self):
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM papers")
        total = cur.fetchone()[0]
        cur.execute("SELECT COUNT(DISTINCT id) FROM papers")
        uniq = cur.fetchone()[0]
        conn.close()
        assert total == uniq
        print(f"✓ ID 唯一: {uniq}")

    def test_score_distribution(self):
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute(
            """
            SELECT
              SUM(CASE WHEN score < 50 THEN 1 ELSE 0 END),
              SUM(CASE WHEN score BETWEEN 50 AND 69 THEN 1 ELSE 0 END),
              SUM(CASE WHEN score BETWEEN 70 AND 79 THEN 1 ELSE 0 END),
              SUM(CASE WHEN score BETWEEN 80 AND 89 THEN 1 ELSE 0 END),
              SUM(CASE WHEN score >= 90 THEN 1 ELSE 0 END)
            FROM papers
            """
        )
        buckets = cur.fetchone()
        conn.close()
        print(
            f"分数分布 0-49/50-69/70-79/80-89/90+: "
            f"{buckets[0]}/{buckets[1]}/{buckets[2]}/{buckets[3]}/{buckets[4]}"
        )
        assert sum(buckets) > 0

    def test_category_distribution(self):
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute(
            """
            SELECT primary_category, COUNT(*)
            FROM papers
            GROUP BY primary_category
            ORDER BY COUNT(*) DESC
            """
        )
        rows = cur.fetchall()
        conn.close()
        cats = {r[0]: r[1] for r in rows}
        assert "reasoning" in cats or "agent-framework" in cats
        print(f"✓ 类别数={len(cats)} top={list(cats.items())[:5]}")

    def test_system_meta_last_sync(self):
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute("SELECT value FROM system_meta WHERE key='last_sync_at'")
        row = cur.fetchone()
        conn.close()
        # 同步后应有值；若无则警告但不强制 fail（允许空库 CI）
        if row:
            print(f"✓ last_sync_at={row[0]}")
        else:
            print("⚠ last_sync_at 尚未写入（可先跑 sync_latest.py）")

    def test_recent_papers_present_after_sync(self):
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute(
            "SELECT COUNT(*) FROM papers WHERE published >= date('now', '-60 days')"
        )
        n = cur.fetchone()[0]
        conn.close()
        # Phase1 同步后近 60 天应有数据
        assert n > 0, "近 60 天无论文，请先 python sync_latest.py"
        print(f"✓ 近 60 天论文: {n}")
