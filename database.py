#!/usr/bin/env python3
"""
数据库模块 - SQLite数据库管理
提供统一的数据访问接口
"""

import sqlite3
import json
from datetime import datetime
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
            
            # 创建索引
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_papers_score ON papers(score)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_papers_category ON papers(primary_category)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_papers_status ON papers(status)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_papers_github ON papers(has_github)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_papers_published ON papers(published)')
            
            logger.info("数据库初始化完成")
    
    def add_paper(self, paper: Dict) -> bool:
        """添加单篇论文"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    INSERT OR REPLACE INTO papers 
                    (id, title, authors, summary, published, updated, arxiv_url, pdf_url,
                     categories, primary_category, github_url, has_github, score, status,
                     is_favorite, notes, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    paper['id'],
                    paper['title'],
                    json.dumps(paper.get('authors', [])),
                    paper.get('summary', ''),
                    paper.get('published', ''),
                    paper.get('updated', ''),
                    paper.get('arxiv_url', ''),
                    paper.get('pdf_url', ''),
                    json.dumps(paper.get('categories', [])),
                    paper.get('primary_category', ''),
                    paper.get('github_url', ''),
                    1 if paper.get('github_url') else 0,
                    paper.get('score', 0),
                    paper.get('status', 'todo'),
                    1 if paper.get('is_favorite') or paper.get('favorited') else 0,
                    paper.get('notes', ''),
                    datetime.now().isoformat()
                ))
                
                logger.info(f"添加论文: {paper['id']}")
                return True
        except Exception as e:
            logger.error(f"添加论文失败 {paper.get('id')}: {e}")
            return False
    
    def _build_filter_query(self, status: Optional[str] = None,
                            category: Optional[str] = None,
                            min_score: int = 0, favorited: bool = False,
                            search: str = ''):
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

        if search:
            where += ' AND (title LIKE ? OR summary LIKE ?)'
            like_term = f'%{search}%'
            params.extend([like_term, like_term])

        return where, params

    def get_papers(self, status: Optional[str] = None, category: Optional[str] = None,
                   min_score: int = 0, favorited: bool = False, search: str = '',
                   limit: Optional[int] = None, offset: int = 0) -> List[Dict]:
        """获取论文列表（支持筛选和搜索）"""
        with self.get_connection() as conn:
            cursor = conn.cursor()

            where, params = self._build_filter_query(status, category, min_score, favorited, search)
            query = 'SELECT * FROM papers' + where + ' ORDER BY score DESC, published DESC'

            if limit:
                query += ' LIMIT ? OFFSET ?'
                params.extend([limit, offset])

            cursor.execute(query, params)
            rows = cursor.fetchall()

            papers = []
            for row in rows:
                paper = dict(row)
                paper['authors'] = json.loads(paper['authors']) if paper['authors'] else []
                paper['categories'] = json.loads(paper['categories']) if paper['categories'] else []
                papers.append(paper)

            return papers

    def count_papers(self, status: Optional[str] = None, category: Optional[str] = None,
                     min_score: int = 0, favorited: bool = False, search: str = '') -> int:
        """获取符合条件的论文总数"""
        with self.get_connection() as conn:
            cursor = conn.cursor()

            where, params = self._build_filter_query(status, category, min_score, favorited, search)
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
                paper = dict(row)
                paper['authors'] = json.loads(paper['authors']) if paper['authors'] else []
                paper['categories'] = json.loads(paper['categories']) if paper['categories'] else []
                return paper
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
        """获取统计信息"""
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
            
            return {
                'total': total,
                'completed': status_stats.get('completed', 0),
                'todo': status_stats.get('todo', 0),
                'reading': status_stats.get('reading', 0),
                'with_github': with_github,
                'categories': category_stats,
                'monthly_count': monthly_stats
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
