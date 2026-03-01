#!/usr/bin/env python3
"""
数据迁移脚本 - 从JSON迁移到SQLite
"""

import json
import sys
from database import DatabaseManager
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def migrate_json_to_sqlite(json_file='papers_data.json', db_file='papers.db'):
    """将JSON数据迁移到SQLite"""
    
    logger.info("开始数据迁移...")
    
    # 读取JSON数据
    try:
        with open(json_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        logger.info(f"成功读取 {len(data['papers'])} 篇论文")
    except Exception as e:
        logger.error(f"读取JSON文件失败: {e}")
        return False
    
    # 初始化数据库
    db = DatabaseManager(db_file)
    
    # 迁移论文数据
    success_count = 0
    failed_count = 0
    
    for paper in data['papers']:
        if db.add_paper(paper):
            success_count += 1
            if success_count % 100 == 0:
                logger.info(f"已迁移 {success_count} 篇论文...")
        else:
            failed_count += 1
            logger.warning(f"迁移失败: {paper.get('id')}")
    
    logger.info(f"迁移完成！成功: {success_count}, 失败: {failed_count}")
    
    # 验证数据
    stats = db.get_statistics()
    logger.info(f"数据库统计: {stats['total']} 篇论文")
    logger.info(f"有GitHub: {stats['with_github']} 篇")
    logger.info(f"分类数: {len(stats['categories'])}")
    
    return True


def export_sqlite_to_json(db_file='papers.db', json_file='papers_data_backup.json'):
    """将SQLite数据导出为JSON（备份）"""
    
    logger.info("开始导出数据...")
    
    db = DatabaseManager(db_file)
    papers = db.get_papers()
    stats = db.get_statistics()
    
    data = {
        'papers': papers,
        'stats': stats,
        'last_updated': None
    }
    
    with open(json_file, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    
    logger.info(f"成功导出 {len(papers)} 篇论文到 {json_file}")
    return True


if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='数据迁移工具')
    parser.add_argument('action', choices=['migrate', 'export'], 
                       help='migrate: JSON->SQLite, export: SQLite->JSON')
    parser.add_argument('--json', default='papers_data.json', 
                       help='JSON文件路径')
    parser.add_argument('--db', default='papers.db', 
                       help='SQLite数据库路径')
    
    args = parser.parse_args()
    
    if args.action == 'migrate':
        success = migrate_json_to_sqlite(args.json, args.db)
        sys.exit(0 if success else 1)
    elif args.action == 'export':
        success = export_sqlite_to_json(args.db, 'papers_data_backup.json')
        sys.exit(0 if success else 1)
