#!/usr/bin/env python3
"""
完整测试套件 - 覆盖率80%+
测试所有核心功能模块
"""

import pytest
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from database import DatabaseManager
from auth import AuthManager
from cache_manager import CacheManager
from batch_analyzer import BatchAnalyzer, AnalysisTask
import tempfile
import json


# ============ 数据库测试 ============

class TestDatabase:
    """数据库功能测试"""
    
    @pytest.fixture
    def db(self):
        """创建临时数据库"""
        fd, path = tempfile.mkstemp(suffix='.db')
        db = DatabaseManager(path)
        yield db
        os.close(fd)
        os.unlink(path)
    
    def test_add_paper(self, db):
        """测试添加论文"""
        paper = {
            'id': 'test001',
            'title': '测试论文',
            'authors': ['作者1', '作者2'],
            'summary': '测试摘要',
            'score': 85,
            'published': '2025-01-01',
            'categories': ['cs.AI'],
            'primary_category': 'cs.AI'
        }
        
        assert db.add_paper(paper) == True
        
        # 验证读取
        retrieved = db.get_paper_by_id('test001')
        assert retrieved is not None
        assert retrieved['title'] == '测试论文'
        assert retrieved['score'] == 85
    
    def test_get_papers_with_filters(self, db):
        """测试筛选查询"""
        # 添加多篇论文
        for i in range(10):
            db.add_paper({
                'id': f'test{i:03d}',
                'title': f'论文{i}',
                'authors': ['作者'],
                'summary': '摘要',
                'score': 70 + i * 3,
                'status': 'todo' if i % 2 == 0 else 'reading',
                'primary_category': 'cs.AI',
                'published': '2025-01-01',
                'categories': ['cs.AI']
            })
        
        # 测试按分数筛选
        high_score = db.get_papers(min_score=85)
        assert len(high_score) >= 3
        
        # 测试按状态筛选
        todo_papers = db.get_papers(status='todo')
        assert len(todo_papers) == 5
        
        # 测试分页
        page1 = db.get_papers(limit=3, offset=0)
        assert len(page1) == 3
        
        page2 = db.get_papers(limit=3, offset=3)
        assert len(page2) == 3
        assert page1[0]['id'] != page2[0]['id']
    
    def test_update_operations(self, db):
        """测试更新操作"""
        paper_id = 'test_update'
        db.add_paper({
            'id': paper_id,
            'title': '测试',
            'authors': [],
            'summary': '',
            'score': 80,
            'status': 'todo',
            'primary_category': 'cs.AI',
            'published': '2025-01-01',
            'categories': []
        })
        
        # 更新状态
        assert db.update_paper_status(paper_id, 'reading') == True
        paper = db.get_paper_by_id(paper_id)
        assert paper['status'] == 'reading'
        
        # 切换收藏
        favorited = db.toggle_favorite(paper_id)
        assert favorited == True
        
        favorited = db.toggle_favorite(paper_id)
        assert favorited == False
        
        # 更新笔记
        assert db.update_notes(paper_id, '这是笔记') == True
        paper = db.get_paper_by_id(paper_id)
        assert paper['notes'] == '这是笔记'
    
    def test_statistics(self, db):
        """测试统计功能"""
        # 添加测试数据
        for i in range(5):
            db.add_paper({
                'id': f'stat{i}',
                'title': f'论文{i}',
                'authors': [],
                'summary': '',
                'score': 80,
                'github_url': 'https://github.com/test/repo' if i < 2 else None,
                'status': 'todo',
                'primary_category': 'cs.AI' if i < 3 else 'cs.LG',
                'published': '2025-01-01',
                'categories': []
            })
        
        stats = db.get_statistics()
        assert stats['total'] == 5
        assert stats['with_github'] == 2
        assert stats['todo'] == 5
        assert 'cs.AI' in stats['categories']
        assert stats['categories']['cs.AI'] == 3
        assert stats['categories']['cs.LG'] == 2
    
    def test_github_info(self, db):
        """测试GitHub信息存储"""
        paper_id = 'github_test'
        db.add_paper({
            'id': paper_id,
            'title': '测试',
            'authors': [],
            'summary': '',
            'score': 80,
            'github_url': 'https://github.com/test/repo',
            'primary_category': 'cs.AI',
            'published': '2025-01-01',
            'categories': []
        })
        
        github_data = {
            'name': 'test-repo',
            'description': '测试仓库',
            'language': 'Python',
            'stars': 100,
            'forks': 20,
            'issues': 5,
            'topics': ['ai', 'ml'],
            'license': 'MIT'
        }
        
        assert db.save_github_info(paper_id, github_data) == True
        
        retrieved = db.get_github_info(paper_id)
        assert retrieved is not None
        assert retrieved['name'] == 'test-repo'
        assert retrieved['stars'] == 100
        assert 'ai' in retrieved['topics']


# ============ 认证测试 ============

class TestAuth:
    """认证系统测试"""
    
    @pytest.fixture
    def auth(self):
        """创建认证管理器"""
        fd, path = tempfile.mkstemp(suffix='.db')
        db = DatabaseManager(path)
        auth = AuthManager(db)
        yield auth
        os.close(fd)
        os.unlink(path)
    
    def test_generate_api_key(self, auth):
        """测试API密钥生成"""
        key = auth.generate_api_key()
        assert len(key) > 20
        assert isinstance(key, str)
    
    def test_hash_key(self, auth):
        """测试密钥哈希"""
        key = "test_key_123"
        hash1 = auth.hash_key(key)
        hash2 = auth.hash_key(key)
        
        assert len(hash1) == 64  # SHA256
        assert hash1 == hash2  # 一致性
    
    def test_create_and_validate_key(self, auth):
        """测试创建和验证密钥"""
        api_key = auth.create_api_key('测试密钥')
        assert api_key != ''
        
        # 验证正确密钥
        assert auth.validate_key(api_key) == True
        
        # 验证错误密钥
        assert auth.validate_key('wrong_key') == False
        assert auth.validate_key('') == False
    
    def test_master_key(self, auth):
        """测试主密钥"""
        auth.master_key = 'master123'
        assert auth.validate_key('master123') == True


# ============ 缓存测试 ============

class TestCache:
    """缓存系统测试"""
    
    @pytest.fixture
    def cache(self):
        """创建缓存管理器"""
        return CacheManager(default_ttl=60)
    
    def test_set_and_get(self, cache):
        """测试设置和获取"""
        cache.set('key1', 'value1')
        assert cache.get('key1') == 'value1'
        
        cache.set('key2', {'data': 123})
        assert cache.get('key2') == {'data': 123}
    
    def test_ttl_expiration(self, cache):
        """测试过期时间"""
        import time
        
        cache.set('expire_key', 'value', ttl=1)
        assert cache.get('expire_key') == 'value'
        
        time.sleep(1.5)
        assert cache.get('expire_key') is None
    
    def test_delete(self, cache):
        """测试删除"""
        cache.set('del_key', 'value')
        assert cache.get('del_key') == 'value'
        
        assert cache.delete('del_key') == True
        assert cache.get('del_key') is None
        
        assert cache.delete('nonexistent') == False
    
    def test_clear(self, cache):
        """测试清空"""
        cache.set('key1', 'value1')
        cache.set('key2', 'value2')
        cache.set('key3', 'value3')
        
        count = cache.clear()
        assert count == 3
        assert cache.get('key1') is None
    
    def test_statistics(self, cache):
        """测试统计"""
        cache.set('k1', 'v1')
        cache.get('k1')  # hit
        cache.get('k1')  # hit
        cache.get('k2')  # miss
        
        stats = cache.get_stats()
        assert stats['hits'] == 2
        assert stats['misses'] == 1
        assert stats['sets'] == 1
        assert stats['cache_size'] == 1


# ============ 批量分析测试 ============

class TestBatchAnalyzer:
    """批量分析器测试"""
    
    @pytest.fixture
    def db(self):
        """创建测试数据库"""
        fd, path = tempfile.mkstemp(suffix='.db')
        db = DatabaseManager(path)
        
        # 添加测试数据
        for i in range(5):
            db.add_paper({
                'id': f'batch{i}',
                'title': f'批量测试{i}',
                'authors': ['作者'],
                'summary': '测试摘要',
                'score': 90 + i,
                'primary_category': 'cs.AI',
                'published': '2025-01-01',
                'categories': ['cs.AI']
            })
        
        yield db
        os.close(fd)
        os.unlink(path)
    
    def test_analysis_task(self):
        """测试分析任务"""
        paper = {'id': 'test', 'title': '测试'}
        task = AnalysisTask('test', paper, priority=90)
        
        assert task.paper_id == 'test'
        assert task.priority == 90
        assert task.status == 'pending'
    
    def test_task_priority(self):
        """测试任务优先级"""
        task1 = AnalysisTask('t1', {}, priority=80)
        task2 = AnalysisTask('t2', {}, priority=90)
        
        # 分数高的优先级高
        assert task2 < task1
    
    def test_batch_analyzer_add_task(self, db):
        """测试添加任务"""
        analyzer = BatchAnalyzer(db, max_workers=1)
        
        paper = {'id': 'test', 'title': '测试', 'summary': '摘要'}
        task = analyzer.add_task('test', paper, priority=85)
        
        assert task is not None
        assert analyzer.stats['total_tasks'] == 1
        assert analyzer.stats['pending'] == 1
    
    def test_get_progress(self, db):
        """测试进度查询"""
        analyzer = BatchAnalyzer(db, max_workers=1)
        
        progress = analyzer.get_progress()
        assert 'total' in progress
        assert 'completed' in progress
        assert 'success_rate' in progress


# ============ 运行测试 ============

if __name__ == '__main__':
    pytest.main([__file__, '-v', '--tb=short', '--cov=.', '--cov-report=html', '--cov-report=term'])
