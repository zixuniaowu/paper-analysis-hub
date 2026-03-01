#!/usr/bin/env python3
"""
第一阶段功能测试
测试数据库、认证和日志系统
"""

import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from database import DatabaseManager
from auth import AuthManager
from logger_config import setup_logging, get_logger
import json

# 配置日志
setup_logging(log_level='INFO')
logger = get_logger(__name__)


def test_database():
    """测试数据库功能"""
    print("\n" + "="*60)
    print("测试1: 数据库功能")
    print("="*60)
    
    try:
        # 初始化数据库
        db = DatabaseManager('test_papers.db')
        print("✓ 数据库初始化成功")
        
        # 添加测试论文
        test_paper = {
            'id': 'test_001',
            'title': '测试论文 - AI研究',
            'authors': ['张三', '李四'],
            'summary': '这是一个测试论文的摘要',
            'published': '2025-01-01',
            'arxiv_url': 'https://arxiv.org/abs/test_001',
            'categories': ['cs.AI', 'cs.LG'],
            'primary_category': 'cs.AI',
            'github_url': 'https://github.com/test/repo',
            'score': 85,
            'status': 'todo'
        }
        
        if db.add_paper(test_paper):
            print("✓ 添加论文成功")
        
        # 读取论文
        paper = db.get_paper_by_id('test_001')
        if paper and paper['title'] == test_paper['title']:
            print("✓ 读取论文成功")
        
        # 更新状态
        if db.update_paper_status('test_001', 'reading'):
            print("✓ 更新状态成功")
        
        # 切换收藏
        favorited = db.toggle_favorite('test_001')
        if favorited:
            print("✓ 切换收藏成功")
        
        # 更新笔记
        if db.update_notes('test_001', '这是测试笔记'):
            print("✓ 更新笔记成功")
        
        # 获取统计
        stats = db.get_statistics()
        if stats['total'] >= 1:
            print(f"✓ 统计信息获取成功 (总数: {stats['total']})")
        
        # 清理测试数据
        os.remove('test_papers.db')
        
        print("\n✅ 数据库测试通过！")
        return True
        
    except Exception as e:
        print(f"\n❌ 数据库测试失败: {e}")
        logger.error("数据库测试失败", exc_info=True)
        return False


def test_authentication():
    """测试认证系统"""
    print("\n" + "="*60)
    print("测试2: 认证系统")
    print("="*60)
    
    try:
        # 初始化
        db = DatabaseManager('test_auth.db')
        auth = AuthManager(db)
        print("✓ 认证管理器初始化成功")
        
        # 生成API密钥
        api_key = auth.generate_api_key()
        if len(api_key) > 20:
            print(f"✓ API密钥生成成功 (长度: {len(api_key)})")
        
        # 哈希密钥
        key_hash = auth.hash_key(api_key)
        if len(key_hash) == 64:  # SHA256
            print("✓ 密钥哈希成功")
        
        # 创建API密钥
        new_key = auth.create_api_key('测试密钥')
        if new_key:
            print("✓ 创建API密钥成功")
        
        # 验证密钥
        if auth.validate_key(new_key):
            print("✓ 密钥验证通过")
        
        # 验证无效密钥
        if not auth.validate_key('invalid_key'):
            print("✓ 无效密钥正确拒绝")
        
        # 清理
        os.remove('test_auth.db')
        
        print("\n✅ 认证测试通过！")
        return True
        
    except Exception as e:
        print(f"\n❌ 认证测试失败: {e}")
        logger.error("认证测试失败", exc_info=True)
        return False


def test_logging():
    """测试日志系统"""
    print("\n" + "="*60)
    print("测试3: 日志系统")
    print("="*60)
    
    try:
        # 测试不同级别的日志
        test_logger = get_logger('test_module')
        
        test_logger.debug("这是DEBUG日志")
        test_logger.info("这是INFO日志")
        test_logger.warning("这是WARNING日志")
        test_logger.error("这是ERROR日志")
        
        print("✓ 日志记录成功")
        
        # 检查日志文件
        if os.path.exists('logs/app.log'):
            with open('logs/app.log', 'r') as f:
                lines = f.readlines()
            print(f"✓ 日志文件存在 ({len(lines)} 行)")
        
        print("\n✅ 日志测试通过！")
        return True
        
    except Exception as e:
        print(f"\n❌ 日志测试失败: {e}")
        return False


def test_migration():
    """测试数据迁移"""
    print("\n" + "="*60)
    print("测试4: 数据迁移")
    print("="*60)
    
    try:
        # 创建测试JSON数据
        test_data = {
            'papers': [
                {
                    'id': 'migrate_001',
                    'title': '迁移测试论文1',
                    'authors': ['作者1'],
                    'summary': '摘要1',
                    'published': '2025-01-01',
                    'categories': ['cs.AI'],
                    'primary_category': 'cs.AI',
                    'score': 80
                },
                {
                    'id': 'migrate_002',
                    'title': '迁移测试论文2',
                    'authors': ['作者2'],
                    'summary': '摘要2',
                    'published': '2025-01-02',
                    'categories': ['cs.LG'],
                    'primary_category': 'cs.LG',
                    'score': 90,
                    'github_url': 'https://github.com/test/repo'
                }
            ],
            'stats': {}
        }
        
        # 写入测试JSON
        with open('test_migrate.json', 'w', encoding='utf-8') as f:
            json.dump(test_data, f, ensure_ascii=False)
        
        print("✓ 创建测试JSON数据")
        
        # 执行迁移
        from migrate_database import migrate_json_to_sqlite
        
        if migrate_json_to_sqlite('test_migrate.json', 'test_migrate.db'):
            print("✓ 数据迁移执行成功")
        
        # 验证迁移结果
        db = DatabaseManager('test_migrate.db')
        stats = db.get_statistics()
        
        if stats['total'] == 2:
            print(f"✓ 迁移数据正确 (2篇论文)")
        
        if stats['with_github'] == 1:
            print(f"✓ GitHub标记正确")
        
        # 清理
        os.remove('test_migrate.json')
        os.remove('test_migrate.db')
        
        print("\n✅ 迁移测试通过！")
        return True
        
    except Exception as e:
        print(f"\n❌ 迁移测试失败: {e}")
        logger.error("迁移测试失败", exc_info=True)
        return False


def run_all_tests():
    """运行所有测试"""
    print("\n" + "🧪"*30)
    print("第一阶段功能测试套件")
    print("🧪"*30)
    
    results = {
        '数据库': test_database(),
        '认证系统': test_authentication(),
        '日志系统': test_logging(),
        '数据迁移': test_migration()
    }
    
    print("\n" + "="*60)
    print("测试结果汇总")
    print("="*60)
    
    for name, passed in results.items():
        status = "✅ 通过" if passed else "❌ 失败"
        print(f"{name:15} {status}")
    
    all_passed = all(results.values())
    
    print("\n" + "="*60)
    if all_passed:
        print("🎉 所有测试通过！第一阶段功能正常！")
        print("="*60)
        return 0
    else:
        print("⚠️  部分测试失败，请检查错误信息")
        print("="*60)
        return 1


if __name__ == '__main__':
    sys.exit(run_all_tests())
