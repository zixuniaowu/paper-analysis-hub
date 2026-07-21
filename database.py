#!/usr/bin/env python3
"""
数据库模块 - SQLite数据库管理
提供统一的数据访问接口
"""

import sqlite3
import json
import re
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import logging
from contextlib import contextmanager

logger = logging.getLogger(__name__)


class DatabaseManager:
    """SQLite数据库管理器"""
    
    def __init__(self, db_path='papers.db'):
        self.db_path = db_path
        self.init_database()
    
    @contextmanager
    def get_connection(self):
        """获取数据库连接（上下文管理器）"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception as e:
            conn.rollback()
            logger.error(f"数据库操作错误: {e}")
            raise
        finally:
            conn.close()
    
    def init_database(self):
        """初始化数据库结构"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # 论文表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS papers (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    authors TEXT,
                    summary TEXT,
                    published TEXT,
                    updated TEXT,
                    arxiv_url TEXT,
                    pdf_url TEXT,
                    categories TEXT,
                    primary_category TEXT,
                    github_url TEXT,
                    has_github INTEGER DEFAULT 0,
                    score INTEGER DEFAULT 0,
                    status TEXT DEFAULT 'todo',
                    is_favorite INTEGER DEFAULT 0,
                    notes TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # GitHub信息表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS github_info (
                    paper_id TEXT PRIMARY KEY,
                    repo_name TEXT,
                    description TEXT,
                    language TEXT,
                    stars INTEGER DEFAULT 0,
                    forks INTEGER DEFAULT 0,
                    issues INTEGER DEFAULT 0,
                    topics TEXT,
                    license TEXT,
                    created_at TEXT,
                    updated_at TEXT,
                    last_fetched TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (paper_id) REFERENCES papers(id)
                )
            ''')
            
            # 分析报告表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS analysis_reports (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    paper_id TEXT,
                    report_type TEXT,
                    report_path TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (paper_id) REFERENCES papers(id)
                )
            ''')
            
            # API密钥表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS api_keys (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    key_hash TEXT UNIQUE NOT NULL,
                    name TEXT,
                    is_active INTEGER DEFAULT 1,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    last_used TIMESTAMP
                )
            ''')

            # 系统元数据（同步时间等）
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS system_meta (
                    key TEXT PRIMARY KEY,
                    value TEXT,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')

            # Phase 3: 结构化分析 JSON
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS paper_analyses (
                    paper_id TEXT NOT NULL,
                    level TEXT NOT NULL,
                    content TEXT NOT NULL,
                    source TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY (paper_id, level),
                    FOREIGN KEY (paper_id) REFERENCES papers(id)
                )
            ''')

            # Phase 5: 关注列表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS watchlist (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    kind TEXT NOT NULL,
                    value TEXT NOT NULL,
                    note TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(kind, value)
                )
            ''')

            # Phase 2/4: 迁移 papers 新列
            self._migrate_papers_columns(cursor)
            
            # 创建索引
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_papers_score ON papers(score)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_papers_category ON papers(primary_category)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_papers_status ON papers(status)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_papers_github ON papers(has_github)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_papers_published ON papers(published)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_papers_weekly ON papers(is_weekly_pick)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_papers_rank ON papers(rank_score)')
            
            logger.info("数据库初始化完成")

    def _migrate_papers_columns(self, cursor):
        """为已有 papers 表追加 Phase2/4 列"""
        cursor.execute("PRAGMA table_info(papers)")
        cols = {row[1] for row in cursor.fetchall()}
        alterations = [
            ("is_weekly_pick", "INTEGER DEFAULT 0"),
            ("weekly_pick_week", "TEXT"),
            ("structured_notes", "TEXT"),
            ("relevance", "TEXT"),
            ("feedback", "TEXT"),
            ("rank_score", "REAL DEFAULT 0"),
        ]
        for name, typedef in alterations:
            if name not in cols:
                cursor.execute(f"ALTER TABLE papers ADD COLUMN {name} {typedef}")
                logger.info(f"迁移列 papers.{name}")

    def set_meta(self, key: str, value: str) -> bool:
        """写入系统元数据"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT INTO system_meta (key, value, updated_at)
                    VALUES (?, ?, ?)
                    ON CONFLICT(key) DO UPDATE SET
                        value = excluded.value,
                        updated_at = excluded.updated_at
                ''', (key, value, datetime.now().isoformat()))
                return True
        except Exception as e:
            logger.error(f"写入元数据失败 {key}: {e}")
            return False

    def get_meta(self, key: str, default: Optional[str] = None) -> Optional[str]:
        """读取系统元数据"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT value FROM system_meta WHERE key = ?', (key,))
            row = cursor.fetchone()
            return row['value'] if row else default

    def paper_exists(self, paper_id: str) -> bool:
        """检查论文是否已存在"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT 1 FROM papers WHERE id = ?', (paper_id,))
            return cursor.fetchone() is not None

    @staticmethod
    def normalize_arxiv_id(paper_id: str) -> str:
        """去掉 arXiv 版本后缀 2501.01234v1 → 2501.01234"""
        if not paper_id:
            return paper_id
        return re.sub(r'v\d+$', '', str(paper_id).strip(), flags=re.I)

    def add_paper(self, paper: Dict) -> bool:
        """添加单篇论文（已存在则跳过，避免覆盖阅读状态/笔记）"""
        try:
            pid = paper.get('id') or ''
            base_id = self.normalize_arxiv_id(pid)
            gh = self.sanitize_github_url(paper.get('github_url') or '')
            try:
                from ranking import compute_rank_score
                paper_for_rank = dict(paper)
                paper_for_rank['github_url'] = gh
                paper_for_rank['has_github'] = bool(gh)
                rank_score = compute_rank_score(paper_for_rank)
            except Exception:
                rank_score = float(paper.get('score') or 0)

            with self.get_connection() as conn:
                cursor = conn.cursor()
                # 已存在精确 id、base id、或 base+v* 则跳过
                cursor.execute(
                    'SELECT id FROM papers WHERE id = ? OR id = ? OR id LIKE ? LIMIT 1',
                    (pid, base_id, f'{base_id}v%'),
                )
                if cursor.fetchone():
                    return False

                cursor.execute('''
                    INSERT INTO papers
                    (id, title, authors, summary, published, updated, arxiv_url, pdf_url,
                     categories, primary_category, github_url, has_github, score, status,
                     is_favorite, notes, rank_score, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    pid,
                    paper['title'],
                    json.dumps(paper.get('authors', [])),
                    paper.get('summary', ''),
                    paper.get('published', ''),
                    paper.get('updated', ''),
                    paper.get('arxiv_url', ''),
                    paper.get('pdf_url', ''),
                    json.dumps(paper.get('categories', [])),
                    paper.get('primary_category', ''),
                    gh,
                    1 if gh else 0,
                    paper.get('score', 0),
                    paper.get('status', 'todo'),
                    1 if paper.get('is_favorite') or paper.get('favorited') else 0,
                    paper.get('notes', ''),
                    rank_score,
                    datetime.now().isoformat()
                ))
                logger.info(f"添加论文: {paper['id']}")
                return True
        except Exception as e:
            logger.error(f"添加论文失败 {paper.get('id')}: {e}")
            return False

    def add_papers_batch(self, papers: List[Dict]) -> Dict[str, int]:
        """批量入库，返回 collected/added/skipped"""
        added = 0
        skipped = 0
        for paper in papers:
            if self.add_paper(paper):
                added += 1
            else:
                skipped += 1
        return {
            'collected': len(papers),
            'added': added,
            'skipped': skipped
        }

    def _build_filter_query(self, status: Optional[str] = None,
                            category: Optional[str] = None,
                            min_score: int = 0, favorited: bool = False,
                            search: str = '', days: Optional[int] = None,
                            has_github: Optional[bool] = None,
                            published_after: Optional[str] = None,
                            weekly_pick: Optional[bool] = None,
                            week: Optional[str] = None,
                            feedback: Optional[str] = None):
        """构建筛选条件的WHERE子句和参数"""
        where = ' WHERE 1=1'
        params = []

        if status:
            where += ' AND status = ?'
            params.append(status)

        if category:
            where += ' AND primary_category = ?'
            params.append(category)

        if min_score > 0:
            where += ' AND score >= ?'
            params.append(min_score)

        if favorited:
            where += ' AND is_favorite = 1'

        if has_github is True:
            where += ' AND has_github = 1'
        elif has_github is False:
            where += ' AND has_github = 0'

        if weekly_pick is True:
            where += ' AND is_weekly_pick = 1'
        elif weekly_pick is False:
            where += ' AND (is_weekly_pick = 0 OR is_weekly_pick IS NULL)'

        if week:
            where += ' AND weekly_pick_week = ?'
            params.append(week)

        if feedback:
            where += ' AND feedback = ?'
            params.append(feedback)

        if days is not None and days > 0:
            cutoff = (datetime.utcnow() - timedelta(days=days)).strftime('%Y-%m-%d')
            where += ' AND published >= ?'
            params.append(cutoff)

        if published_after:
            where += ' AND published >= ?'
            params.append(published_after)

        if search:
            where += ' AND (title LIKE ? OR summary LIKE ?)'
            like_term = f'%{search}%'
            params.extend([like_term, like_term])

        return where, params

    def _row_to_paper(self, row) -> Dict:
        paper = dict(row)
        paper['authors'] = json.loads(paper['authors']) if paper.get('authors') else []
        paper['categories'] = json.loads(paper['categories']) if paper.get('categories') else []
        sn = paper.get('structured_notes')
        if sn and isinstance(sn, str):
            try:
                paper['structured_notes'] = json.loads(sn)
            except Exception:
                paper['structured_notes'] = {}
        elif not sn:
            paper['structured_notes'] = {}
        paper['is_weekly_pick'] = bool(paper.get('is_weekly_pick'))
        return paper

    def get_papers(self, status: Optional[str] = None, category: Optional[str] = None,
                   min_score: int = 0, favorited: bool = False, search: str = '',
                   days: Optional[int] = None, has_github: Optional[bool] = None,
                   published_after: Optional[str] = None,
                   weekly_pick: Optional[bool] = None,
                   week: Optional[str] = None,
                   feedback: Optional[str] = None,
                   limit: Optional[int] = None, offset: int = 0,
                   order_by: str = 'score') -> List[Dict]:
        """获取论文列表（支持筛选和搜索）"""
        with self.get_connection() as conn:
            cursor = conn.cursor()

            where, params = self._build_filter_query(
                status, category, min_score, favorited, search,
                days, has_github, published_after, weekly_pick, week, feedback
            )

            if order_by == 'published':
                order_sql = ' ORDER BY published DESC, score DESC'
            elif order_by == 'rank':
                order_sql = ' ORDER BY rank_score DESC, published DESC'
            else:
                order_sql = ' ORDER BY score DESC, published DESC'

            query = 'SELECT * FROM papers' + where + order_sql

            if limit:
                query += ' LIMIT ? OFFSET ?'
                params.extend([limit, offset])

            cursor.execute(query, params)
            return [self._row_to_paper(row) for row in cursor.fetchall()]

    def count_papers(self, status: Optional[str] = None, category: Optional[str] = None,
                     min_score: int = 0, favorited: bool = False, search: str = '',
                     days: Optional[int] = None, has_github: Optional[bool] = None,
                     published_after: Optional[str] = None,
                     weekly_pick: Optional[bool] = None,
                     week: Optional[str] = None,
                     feedback: Optional[str] = None) -> int:
        """获取符合条件的论文总数"""
        with self.get_connection() as conn:
            cursor = conn.cursor()

            where, params = self._build_filter_query(
                status, category, min_score, favorited, search,
                days, has_github, published_after, weekly_pick, week, feedback
            )
            query = 'SELECT COUNT(*) as total FROM papers' + where

            cursor.execute(query, params)
            return cursor.fetchone()['total']
    
    def get_paper_by_id(self, paper_id: str) -> Optional[Dict]:
        """根据ID获取论文"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM papers WHERE id = ?', (paper_id,))
            row = cursor.fetchone()
            
            if row:
                return self._row_to_paper(row)
            return None
    
    def update_paper_status(self, paper_id: str, status: str) -> bool:
        """更新论文状态"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    'UPDATE papers SET status = ?, updated_at = ? WHERE id = ?',
                    (status, datetime.now().isoformat(), paper_id)
                )
                return cursor.rowcount > 0
        except Exception as e:
            logger.error(f"更新状态失败 {paper_id}: {e}")
            return False
    
    def toggle_favorite(self, paper_id: str) -> Optional[bool]:
        """切换收藏状态"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('SELECT is_favorite FROM papers WHERE id = ?', (paper_id,))
                row = cursor.fetchone()
                
                if row:
                    new_status = 0 if row['is_favorite'] else 1
                    cursor.execute(
                        'UPDATE papers SET is_favorite = ?, updated_at = ? WHERE id = ?',
                        (new_status, datetime.now().isoformat(), paper_id)
                    )
                    return bool(new_status)
            return None
        except Exception as e:
            logger.error(f"切换收藏失败 {paper_id}: {e}")
            return None
    
    def update_paper_score(self, paper_id: str, score: int) -> bool:
        """更新论文评分"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    'UPDATE papers SET score = ?, updated_at = ? WHERE id = ?',
                    (score, datetime.now().isoformat(), paper_id)
                )
                return cursor.rowcount > 0
        except Exception as e:
            logger.error(f"更新评分失败 {paper_id}: {e}")
            return False

    def update_notes(self, paper_id: str, notes: str) -> bool:
        """更新论文笔记"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    'UPDATE papers SET notes = ?, updated_at = ? WHERE id = ?',
                    (notes, datetime.now().isoformat(), paper_id)
                )
                return cursor.rowcount > 0
        except Exception as e:
            logger.error(f"更新笔记失败 {paper_id}: {e}")
            return False
    
    def get_statistics(self) -> Dict:
        """获取统计信息（含新鲜度）"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # 总数统计
            cursor.execute('SELECT COUNT(*) as total FROM papers')
            total = cursor.fetchone()['total']
            
            # 状态统计
            cursor.execute('SELECT status, COUNT(*) as count FROM papers GROUP BY status')
            status_stats = {row['status']: row['count'] for row in cursor.fetchall()}
            
            # GitHub统计
            cursor.execute('SELECT COUNT(*) as count FROM papers WHERE has_github = 1')
            with_github = cursor.fetchone()['count']

            # 收藏统计
            cursor.execute('SELECT COUNT(*) as count FROM papers WHERE is_favorite = 1')
            favorited = cursor.fetchone()['count']
            
            # 分类统计
            cursor.execute('SELECT primary_category, COUNT(*) as count FROM papers GROUP BY primary_category')
            category_stats = {row['primary_category']: row['count'] for row in cursor.fetchall()}
            
            # 月度统计
            cursor.execute('''
                SELECT strftime('%Y-%m', published) as month, COUNT(*) as count 
                FROM papers 
                WHERE published IS NOT NULL AND published != ''
                GROUP BY month
                ORDER BY month
            ''')
            monthly_stats = {row['month']: row['count'] for row in cursor.fetchall()}

            # 新鲜度
            cutoff_7 = (datetime.utcnow() - timedelta(days=7)).strftime('%Y-%m-%d')
            cutoff_30 = (datetime.utcnow() - timedelta(days=30)).strftime('%Y-%m-%d')
            cursor.execute('SELECT COUNT(*) as c FROM papers WHERE published >= ?', (cutoff_7,))
            recent_7d = cursor.fetchone()['c']
            cursor.execute('SELECT COUNT(*) as c FROM papers WHERE published >= ?', (cutoff_30,))
            recent_30d = cursor.fetchone()['c']
            cursor.execute(
                "SELECT COUNT(*) as c FROM papers WHERE published >= ? AND score >= 80",
                (cutoff_30,)
            )
            high_score_30d = cursor.fetchone()['c']
            cursor.execute(
                "SELECT COUNT(*) as c FROM papers WHERE published >= ? AND score >= 80 AND has_github = 1",
                (cutoff_30,)
            )
            high_score_github_30d = cursor.fetchone()['c']

            cursor.execute('SELECT MAX(published) as latest FROM papers')
            latest_published = cursor.fetchone()['latest']

            cursor.execute('SELECT COUNT(*) as c FROM papers WHERE score >= 80')
            score_80_plus = cursor.fetchone()['c']
            cursor.execute('SELECT COUNT(*) as c FROM papers WHERE score >= 90')
            score_90_plus = cursor.fetchone()['c']
            
            return {
                'total': total,
                'completed': status_stats.get('completed', 0),
                'todo': status_stats.get('todo', 0),
                'reading': status_stats.get('reading', 0),
                'with_github': with_github,
                'favorited': favorited,
                'categories': category_stats,
                'monthly_count': monthly_stats,
                'freshness': {
                    'last_sync_at': self.get_meta('last_sync_at'),
                    'latest_published': latest_published,
                    'recent_7d': recent_7d,
                    'recent_30d': recent_30d,
                    'high_score_30d': high_score_30d,
                    'high_score_github_30d': high_score_github_30d,
                },
                'score_80_plus': score_80_plus,
                'score_90_plus': score_90_plus,
                'weekly_picks': self.count_papers(weekly_pick=True),
            }
    
    def save_github_info(self, paper_id: str, github_data: Dict) -> bool:
        """保存GitHub信息"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    INSERT OR REPLACE INTO github_info
                    (paper_id, repo_name, description, language, stars, forks, issues,
                     topics, license, created_at, updated_at, last_fetched)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    paper_id,
                    github_data.get('name', ''),
                    github_data.get('description', ''),
                    github_data.get('language', ''),
                    github_data.get('stars', 0),
                    github_data.get('forks', 0),
                    github_data.get('issues', 0),
                    json.dumps(github_data.get('topics', [])),
                    github_data.get('license', ''),
                    github_data.get('created_at', ''),
                    github_data.get('updated_at', ''),
                    datetime.now().isoformat()
                ))
                
                return True
        except Exception as e:
            logger.error(f"保存GitHub信息失败 {paper_id}: {e}")
            return False
    
    def get_github_info(self, paper_id: str) -> Optional[Dict]:
        """获取GitHub信息"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM github_info WHERE paper_id = ?', (paper_id,))
            row = cursor.fetchone()
            
            if row:
                info = dict(row)
                info['topics'] = json.loads(info['topics']) if info['topics'] else []
                return info
            return None
    
    def add_analysis_report(self, paper_id: str, report_type: str, report_path: str) -> bool:
        """添加分析报告记录"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT INTO analysis_reports (paper_id, report_type, report_path)
                    VALUES (?, ?, ?)
                ''', (paper_id, report_type, report_path))
                return True
        except Exception as e:
            logger.error(f"添加分析报告记录失败: {e}")
            return False
    
    def create_api_key(self, key_hash: str, name: str = '') -> bool:
        """创建API密钥"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT INTO api_keys (key_hash, name, is_active)
                    VALUES (?, ?, 1)
                ''', (key_hash, name))
                return True
        except Exception as e:
            logger.error(f"创建API密钥失败: {e}")
            return False
    
    def validate_api_key(self, key_hash: str) -> bool:
        """验证API密钥"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT id FROM api_keys 
                WHERE key_hash = ? AND is_active = 1
            ''', (key_hash,))
            
            row = cursor.fetchone()
            if row:
                # 更新最后使用时间
                cursor.execute('''
                    UPDATE api_keys 
                    SET last_used = ? 
                    WHERE key_hash = ?
                ''', (datetime.now().isoformat(), key_hash))
                return True
            return False


    # ── Phase 2/3/4/5 helpers ─────────────────────────────────

    @staticmethod
    def current_iso_week() -> str:
        return datetime.utcnow().strftime('%G-W%V')

    def toggle_weekly_pick(self, paper_id: str, week: Optional[str] = None) -> Optional[bool]:
        """切换本周入选；返回新状态 True/False"""
        week = week or self.current_iso_week()
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    'SELECT is_weekly_pick FROM papers WHERE id = ?', (paper_id,)
                )
                row = cursor.fetchone()
                if not row:
                    return None
                new_val = 0 if row['is_weekly_pick'] else 1
                cursor.execute(
                    '''UPDATE papers SET is_weekly_pick = ?, weekly_pick_week = ?,
                       updated_at = ? WHERE id = ?''',
                    (new_val, week if new_val else None, datetime.now().isoformat(), paper_id)
                )
                return bool(new_val)
        except Exception as e:
            logger.error(f"toggle_weekly_pick failed: {e}")
            return None

    def set_structured_notes(self, paper_id: str, notes: Dict) -> bool:
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                relevance = notes.get('relevance')
                cursor.execute(
                    '''UPDATE papers SET structured_notes = ?, relevance = ?,
                       updated_at = ? WHERE id = ?''',
                    (json.dumps(notes, ensure_ascii=False), relevance,
                     datetime.now().isoformat(), paper_id)
                )
                return cursor.rowcount > 0
        except Exception as e:
            logger.error(f"set_structured_notes failed: {e}")
            return False

    def set_feedback(self, paper_id: str, feedback: Optional[str]) -> bool:
        """feedback: useful | not_useful | None；并刷新兴趣权重与该文 rank"""
        if feedback not in (None, '', 'useful', 'not_useful'):
            return False
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    'UPDATE papers SET feedback = ?, updated_at = ? WHERE id = ?',
                    (feedback or None, datetime.now().isoformat(), paper_id)
                )
                if cursor.rowcount <= 0:
                    return False
            # 学习兴趣并刷新该文 rank
            self.rebuild_category_weights()
            self.update_paper_rank(paper_id)
            return True
        except Exception as e:
            logger.error(f"set_feedback failed: {e}")
            return False

    def get_category_weights(self) -> Dict:
        raw = self.get_meta('category_weights')
        if not raw:
            return {}
        try:
            return json.loads(raw)
        except Exception:
            return {}

    def rebuild_category_weights(self) -> Dict:
        """根据 👍/👎 反馈学习类别权重并写入 meta"""
        from ranking import learn_category_weights_from_feedback
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """SELECT primary_category, feedback FROM papers
                   WHERE feedback IN ('useful', 'not_useful')"""
            )
            rows = [
                {'primary_category': r['primary_category'], 'feedback': r['feedback']}
                for r in cursor.fetchall()
            ]
        weights = learn_category_weights_from_feedback(rows)
        self.set_meta('category_weights', json.dumps(weights, ensure_ascii=False))
        self.set_meta('category_weights_updated_at', datetime.utcnow().isoformat() + 'Z')
        return weights

    def update_rank_score(self, paper_id: str, rank_score: float) -> bool:
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    'UPDATE papers SET rank_score = ?, updated_at = ? WHERE id = ?',
                    (rank_score, datetime.now().isoformat(), paper_id)
                )
                return cursor.rowcount > 0
        except Exception as e:
            logger.error(f"update_rank_score failed: {e}")
            return False

    def recompute_all_rank_scores(self) -> int:
        """单连接批量重算 rank_score（带学习兴趣权重）"""
        from ranking import compute_rank_score
        weights = self.get_category_weights()
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM papers')
            rows = cursor.fetchall()
            n = 0
            now = datetime.now().isoformat()
            for row in rows:
                paper = self._row_to_paper(row)
                rs = compute_rank_score(paper, category_weights=weights)
                cursor.execute(
                    'UPDATE papers SET rank_score = ?, updated_at = ? WHERE id = ?',
                    (rs, now, paper['id']),
                )
                n += 1
            return n

    @staticmethod
    def sanitize_github_url(url: Optional[str]) -> str:
        if not url:
            return ''
        u = str(url).strip()
        u = u.rstrip('.,);]>\'"`')
        # 去掉摘要粘连的句号等
        if u.endswith('/'):
            u = u[:-1]
        return u

    def cleanup_github_urls(self) -> int:
        """清洗库内尾随标点的 GitHub 链接，返回更新条数"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT id, github_url FROM papers WHERE github_url IS NOT NULL AND github_url != ''"
            )
            updated = 0
            now = datetime.now().isoformat()
            for row in cursor.fetchall():
                old = row['github_url'] or ''
                new = self.sanitize_github_url(old)
                if new != old:
                    cursor.execute(
                        '''UPDATE papers SET github_url = ?, has_github = ?, updated_at = ?
                           WHERE id = ?''',
                        (new, 1 if new else 0, now, row['id']),
                    )
                    updated += 1
            return updated

    def update_paper_rank(self, paper_id: str) -> Optional[float]:
        paper = self.get_paper_by_id(paper_id)
        if not paper:
            return None
        from ranking import compute_rank_score
        rs = compute_rank_score(paper, category_weights=self.get_category_weights())
        self.update_rank_score(paper_id, rs)
        return rs

    def find_related_papers(self, paper_id: str, limit: int = 8) -> List[Dict]:
        """同类别 + 标题词 Jaccard，本地相关推荐"""
        from ranking import title_tokens, jaccard
        paper = self.get_paper_by_id(paper_id)
        if not paper:
            return []
        base_tok = title_tokens(paper.get('title') or '')
        cat = paper.get('primary_category') or ''
        # 候选：同类别优先
        candidates = self.get_papers(
            category=cat if cat else None,
            min_score=0,
            order_by='rank',
            limit=80,
        )
        if len(candidates) < 15:
            extra = self.get_papers(min_score=70, order_by='rank', limit=60)
            seen = {p['id'] for p in candidates}
            for e in extra:
                if e['id'] not in seen:
                    candidates.append(e)
        scored = []
        for c in candidates:
            if c['id'] == paper_id or self.normalize_arxiv_id(c['id']) == self.normalize_arxiv_id(paper_id):
                continue
            tok = title_tokens(c.get('title') or '')
            sim = jaccard(base_tok, tok)
            if cat and c.get('primary_category') == cat:
                sim += 0.15
            if c.get('has_github'):
                sim += 0.03
            scored.append((sim, c))
        scored.sort(key=lambda x: x[0], reverse=True)
        out = []
        for sim, c in scored[:limit]:
            item = dict(c)
            item['related_score'] = round(sim, 4)
            out.append(item)
        return out

    def merge_version_duplicates(self) -> Dict:
        """
        合并 arXiv 版本重复（base + basevN）。
        保留优先：有笔记 > 本周入选 > 收藏 > 高分 > 较新 published > 更长 id(版本)
        被合并行删除；分析/github 记录尽量迁到 keep。
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM papers')
            papers = [self._row_to_paper(r) for r in cursor.fetchall()]

        groups: Dict[str, List[Dict]] = {}
        for p in papers:
            base = self.normalize_arxiv_id(p['id'])
            groups.setdefault(base, []).append(p)

        merged_groups = 0
        removed = 0

        def keep_score(p: Dict) -> tuple:
            notes = p.get('structured_notes') or {}
            has_notes = 1 if (isinstance(notes, dict) and notes.get('claim')) else 0
            return (
                has_notes,
                1 if p.get('is_weekly_pick') else 0,
                1 if p.get('is_favorite') else 0,
                int(p.get('score') or 0),
                str(p.get('published') or ''),
                len(p.get('id') or ''),
            )

        for base, items in groups.items():
            if len(items) < 2:
                continue
            items_sorted = sorted(items, key=keep_score, reverse=True)
            keep = items_sorted[0]
            drop = items_sorted[1:]
            merged_groups += 1
            with self.get_connection() as conn:
                cursor = conn.cursor()
                for d in drop:
                    # 迁移 github_info / analyses 若 keep 没有
                    cursor.execute(
                        'SELECT 1 FROM github_info WHERE paper_id = ?', (keep['id'],)
                    )
                    if not cursor.fetchone():
                        cursor.execute(
                            'UPDATE github_info SET paper_id = ? WHERE paper_id = ?',
                            (keep['id'], d['id']),
                        )
                    cursor.execute(
                        'DELETE FROM github_info WHERE paper_id = ?', (d['id'],)
                    )
                    cursor.execute(
                        '''UPDATE paper_analyses SET paper_id = ?
                           WHERE paper_id = ? AND NOT EXISTS (
                             SELECT 1 FROM paper_analyses a2
                             WHERE a2.paper_id = ? AND a2.level = paper_analyses.level
                           )''',
                        (keep['id'], d['id'], keep['id']),
                    )
                    cursor.execute(
                        'DELETE FROM paper_analyses WHERE paper_id = ?', (d['id'],)
                    )
                    # 合并简单字段
                    if not keep.get('github_url') and d.get('github_url'):
                        cursor.execute(
                            'UPDATE papers SET github_url=?, has_github=1 WHERE id=?',
                            (d['github_url'], keep['id']),
                        )
                    if (not keep.get('notes')) and d.get('notes'):
                        cursor.execute(
                            'UPDATE papers SET notes=? WHERE id=?',
                            (d['notes'], keep['id']),
                        )
                    cursor.execute('DELETE FROM papers WHERE id = ?', (d['id'],))
                    removed += 1

        return {'groups_merged': merged_groups, 'rows_removed': removed}

    def get_interest_profile(self) -> Dict:
        weights = self.get_category_weights()
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """SELECT feedback, COUNT(*) as c FROM papers
                   WHERE feedback IN ('useful','not_useful') GROUP BY feedback"""
            )
            fb = {r['feedback']: r['c'] for r in cursor.fetchall()}
        return {
            'category_weights': weights,
            'feedback_counts': fb,
            'updated_at': self.get_meta('category_weights_updated_at'),
            'hint': (
                '多点 👍/👎 后权重会更新；再点「重算排序」可全局生效'
                if not weights
                else '已根据反馈学习类别偏好'
            ),
        }

    def save_analysis(self, paper_id: str, level: str, content: Dict) -> bool:
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    '''INSERT OR REPLACE INTO paper_analyses
                       (paper_id, level, content, source, created_at)
                       VALUES (?, ?, ?, ?, ?)''',
                    (
                        paper_id,
                        level,
                        json.dumps(content, ensure_ascii=False),
                        content.get('source', 'rule'),
                        datetime.now().isoformat(),
                    )
                )
                return True
        except Exception as e:
            logger.error(f"save_analysis failed: {e}")
            return False

    def get_analysis(self, paper_id: str, level: str = 'L1') -> Optional[Dict]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                'SELECT * FROM paper_analyses WHERE paper_id = ? AND level = ?',
                (paper_id, level)
            )
            row = cursor.fetchone()
            if not row:
                return None
            data = dict(row)
            try:
                data['content'] = json.loads(data['content'])
            except Exception:
                pass
            return data

    def list_analyses(self, paper_id: str) -> List[Dict]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                'SELECT level, source, created_at FROM paper_analyses WHERE paper_id = ?',
                (paper_id,)
            )
            return [dict(r) for r in cursor.fetchall()]

    def add_watchlist_item(self, kind: str, value: str, note: str = '') -> bool:
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    '''INSERT OR IGNORE INTO watchlist (kind, value, note)
                       VALUES (?, ?, ?)''',
                    (kind, value, note)
                )
                return True
        except Exception as e:
            logger.error(f"add_watchlist_item failed: {e}")
            return False

    def list_watchlist(self) -> List[Dict]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM watchlist ORDER BY id DESC')
            return [dict(r) for r in cursor.fetchall()]

    def delete_watchlist_item(self, item_id: int) -> bool:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('DELETE FROM watchlist WHERE id = ?', (item_id,))
            return cursor.rowcount > 0

    def get_curation_stats(self) -> Dict:
        week = self.current_iso_week()
        return {
            'iso_week': week,
            'weekly_picks_total': self.count_papers(weekly_pick=True),
            'weekly_picks_this_week': self.count_papers(weekly_pick=True, week=week),
            'reading': self.count_papers(status='reading'),
            'completed': self.count_papers(status='completed'),
            'with_notes': self._count_with_structured_notes(),
            'useful_feedback': self.count_papers(feedback='useful'),
            'analyses': self._count_analyses(),
        }

    def _count_with_structured_notes(self) -> int:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """SELECT COUNT(*) as c FROM papers
                   WHERE structured_notes IS NOT NULL AND structured_notes != ''
                   AND structured_notes != '{}'"""
            )
            return cursor.fetchone()['c']

    def _count_analyses(self) -> int:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT COUNT(*) as c FROM paper_analyses')
            return cursor.fetchone()['c']

    def suggest_weekly_candidates(self, limit: int = 10, days: int = 14) -> List[Dict]:
        """Phase 6: 按 rank_score 推荐本周候选（未入选优先）"""
        papers = self.get_papers(
            days=days, min_score=70, order_by='rank', limit=limit * 3
        )
        if not papers:
            papers = self.get_papers(min_score=80, order_by='rank', limit=limit * 3)
        # 优先未入选
        unpicked = [p for p in papers if not p.get('is_weekly_pick')]
        picked = [p for p in papers if p.get('is_weekly_pick')]
        return (unpicked + picked)[:limit]
