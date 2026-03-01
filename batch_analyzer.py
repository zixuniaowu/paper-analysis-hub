#!/usr/bin/env python3
"""
批量分析系统 - 自动分析高分论文
支持后台任务队列和进度跟踪
"""

import os
import time
import json
from datetime import datetime
from typing import List, Dict, Optional
from database import DatabaseManager
from paper_analyzer import PaperAnalyzer
from logger_config import get_logger
import threading
from queue import Queue
import requests

logger = get_logger(__name__)


class AnalysisTask:
    """分析任务"""
    
    def __init__(self, paper_id: str, paper: Dict, priority: int = 0):
        self.paper_id = paper_id
        self.paper = paper
        self.priority = priority
        self.status = 'pending'  # pending, processing, completed, failed
        self.created_at = datetime.now()
        self.started_at = None
        self.completed_at = None
        self.error = None
        self.result = None
    
    def __lt__(self, other):
        """优先级比较（分数越高优先级越高）"""
        return self.priority > other.priority


class BatchAnalyzer:
    """批量分析器"""
    
    def __init__(self, db: DatabaseManager, max_workers: int = 3):
        self.db = db
        self.analyzer = PaperAnalyzer(db)
        self.max_workers = max_workers
        self.task_queue = Queue()
        self.results = {}
        self.workers = []
        self.running = False
        
        # 统计信息
        self.stats = {
            'total_tasks': 0,
            'completed': 0,
            'failed': 0,
            'processing': 0,
            'pending': 0,
            'start_time': None,
            'end_time': None
        }
    
    def add_task(self, paper_id: str, paper: Dict, priority: int = 0):
        """添加分析任务"""
        task = AnalysisTask(paper_id, paper, priority)
        self.task_queue.put(task)
        self.results[paper_id] = task
        self.stats['total_tasks'] += 1
        self.stats['pending'] += 1
        logger.info(f"添加任务: {paper_id} (优先级: {priority})")
        return task
    
    def worker(self, worker_id: int):
        """工作线程"""
        logger.info(f"工作线程 {worker_id} 启动")
        
        while self.running or not self.task_queue.empty():
            try:
                task = self.task_queue.get(timeout=1)
            except:
                continue
            
            if task is None:
                break
            
            # 更新状态
            task.status = 'processing'
            task.started_at = datetime.now()
            self.stats['pending'] -= 1
            self.stats['processing'] += 1
            
            logger.info(f"[Worker {worker_id}] 开始分析: {task.paper_id}")
            
            try:
                # 检查是否已有分析
                if self.analyzer.has_analysis_page(task.paper_id):
                    logger.info(f"[Worker {worker_id}] 已存在分析: {task.paper_id}")
                    task.result = {
                        'exists': True,
                        'url': self.analyzer.get_analysis_page_url(task.paper_id)
                    }
                else:
                    # 执行分析
                    github_info = None
                    if task.paper.get('github_url'):
                        github_info = self.analyzer.analyze_github_repo(task.paper['github_url'])
                        if github_info:
                            self.db.save_github_info(task.paper_id, github_info)
                    
                    # 生成分析报告
                    content = self.analyzer.generate_analysis_content(task.paper, github_info)
                    report_path = self.save_analysis_report(task.paper_id, content)
                    
                    if report_path:
                        self.db.add_analysis_report(task.paper_id, 'auto', report_path)
                        task.result = {
                            'exists': False,
                            'url': f"/analysis_reports/{os.path.basename(report_path)}"
                        }
                        logger.info(f"[Worker {worker_id}] 分析完成: {task.paper_id}")
                    else:
                        raise Exception("报告生成失败")
                
                # 成功
                task.status = 'completed'
                task.completed_at = datetime.now()
                self.stats['processing'] -= 1
                self.stats['completed'] += 1
                
            except Exception as e:
                logger.error(f"[Worker {worker_id}] 分析失败 {task.paper_id}: {e}")
                task.status = 'failed'
                task.error = str(e)
                task.completed_at = datetime.now()
                self.stats['processing'] -= 1
                self.stats['failed'] += 1
            
            finally:
                self.task_queue.task_done()
                
                # 添加延迟避免API限流
                time.sleep(2)
        
        logger.info(f"工作线程 {worker_id} 结束")
    
    def save_analysis_report(self, paper_id: str, content: Dict) -> Optional[str]:
        """保存分析报告为HTML"""
        try:
            analysis_dir = 'analysis_reports'
            if not os.path.exists(analysis_dir):
                os.makedirs(analysis_dir)
            
            filename = f"{paper_id}_auto_analysis.html"
            filepath = os.path.join(analysis_dir, filename)
            
            # 生成简化HTML
            html = self.generate_html_report(content)
            
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(html)
            
            return filepath
            
        except Exception as e:
            logger.error(f"保存报告失败 {paper_id}: {e}")
            return None
    
    def generate_html_report(self, content: Dict) -> str:
        """生成HTML报告"""
        title = content.get('title', '')
        authors = ', '.join(content.get('authors', []))
        summary = content.get('summary', '')
        score = content.get('score', 0)
        github_url = content.get('github_url', '')
        arxiv_url = content.get('arxiv_url', '')
        
        html = f"""<!DOCTYPE html>
<html lang="ja">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title}</title>
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            max-width: 900px;
            margin: 40px auto;
            padding: 20px;
            line-height: 1.6;
            color: #333;
        }}
        h1 {{ color: #2c3e50; border-bottom: 3px solid #3498db; padding-bottom: 10px; }}
        h2 {{ color: #34495e; margin-top: 30px; }}
        .meta {{ background: #f8f9fa; padding: 15px; border-radius: 5px; margin: 20px 0; }}
        .score {{ color: #e74c3c; font-weight: bold; font-size: 1.2em; }}
        .links {{ margin: 20px 0; }}
        .links a {{ margin-right: 15px; padding: 8px 15px; background: #3498db; color: white; 
                    text-decoration: none; border-radius: 5px; }}
        .links a:hover {{ background: #2980b9; }}
        .summary {{ background: #ecf0f1; padding: 15px; border-left: 4px solid #3498db; }}
    </style>
</head>
<body>
    <h1>{title}</h1>
    
    <div class="meta">
        <p><strong>著者:</strong> {authors}</p>
        <p><strong>評価スコア:</strong> <span class="score">{score}点</span></p>
        <p><strong>生成日時:</strong> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
    </div>
    
    <div class="links">
        {'<a href="' + arxiv_url + '" target="_blank">arXiv論文</a>' if arxiv_url else ''}
        {'<a href="' + github_url + '" target="_blank">GitHubリポジトリ</a>' if github_url else ''}
    </div>
    
    <h2>概要</h2>
    <div class="summary">
        <p>{summary[:500]}...</p>
    </div>
    
    <h2>自動生成レポート</h2>
    <p>この論文は自動分析システムによって処理されました。</p>
    <p>詳細な分析が必要な場合は、手動で詳細レポートを生成してください。</p>
    
    <footer style="margin-top: 50px; padding-top: 20px; border-top: 1px solid #ddd; color: #7f8c8d;">
        <p>自動生成 - AI論文研究管理システム</p>
    </footer>
</body>
</html>"""
        return html
    
    def start(self):
        """启动批量分析"""
        if self.running:
            logger.warning("批量分析已在运行")
            return
        
        self.running = True
        self.stats['start_time'] = datetime.now()
        
        # 启动工作线程
        for i in range(self.max_workers):
            worker = threading.Thread(target=self.worker, args=(i,), daemon=True)
            worker.start()
            self.workers.append(worker)
        
        logger.info(f"批量分析启动 ({self.max_workers}个工作线程)")
    
    def stop(self):
        """停止批量分析"""
        logger.info("停止批量分析...")
        self.running = False
        
        # 等待所有任务完成
        self.task_queue.join()
        
        # 等待工作线程结束
        for worker in self.workers:
            worker.join(timeout=5)
        
        self.stats['end_time'] = datetime.now()
        logger.info("批量分析已停止")
    
    def wait_completion(self, timeout: Optional[int] = None):
        """等待所有任务完成"""
        try:
            self.task_queue.join()
            return True
        except:
            return False
    
    def get_progress(self) -> Dict:
        """获取进度信息"""
        total = self.stats['total_tasks']
        completed = self.stats['completed']
        failed = self.stats['failed']
        
        progress = {
            'total': total,
            'completed': completed,
            'failed': failed,
            'processing': self.stats['processing'],
            'pending': self.stats['pending'],
            'success_rate': (completed / total * 100) if total > 0 else 0,
            'start_time': self.stats['start_time'].isoformat() if self.stats['start_time'] else None,
            'end_time': self.stats['end_time'].isoformat() if self.stats['end_time'] else None
        }
        
        if self.stats['start_time']:
            elapsed = (datetime.now() - self.stats['start_time']).total_seconds()
            progress['elapsed_seconds'] = elapsed
            if completed > 0:
                avg_time = elapsed / completed
                remaining = (total - completed - failed) * avg_time
                progress['estimated_remaining_seconds'] = remaining
        
        return progress
    
    def get_task_status(self, paper_id: str) -> Optional[Dict]:
        """获取任务状态"""
        task = self.results.get(paper_id)
        if not task:
            return None
        
        return {
            'paper_id': task.paper_id,
            'status': task.status,
            'priority': task.priority,
            'created_at': task.created_at.isoformat(),
            'started_at': task.started_at.isoformat() if task.started_at else None,
            'completed_at': task.completed_at.isoformat() if task.completed_at else None,
            'error': task.error,
            'result': task.result
        }


def auto_analyze_high_score_papers(db: DatabaseManager, min_score: int = 80, 
                                   max_count: int = 100, workers: int = 3) -> Dict:
    """自动分析高分论文"""
    
    logger.info(f"开始自动分析: min_score={min_score}, max_count={max_count}")
    
    # 获取高分论文
    papers = db.get_papers(min_score=min_score, limit=max_count)
    logger.info(f"找到 {len(papers)} 篇高分论文")
    
    # 创建批量分析器
    batch_analyzer = BatchAnalyzer(db, max_workers=workers)
    
    # 添加任务（按分数优先级）
    for paper in papers:
        priority = paper.get('score', 0)
        batch_analyzer.add_task(paper['id'], paper, priority)
    
    # 启动分析
    batch_analyzer.start()
    
    # 等待完成
    logger.info("等待分析完成...")
    batch_analyzer.wait_completion()
    batch_analyzer.stop()
    
    # 返回结果
    progress = batch_analyzer.get_progress()
    logger.info(f"分析完成: {progress['completed']}成功, {progress['failed']}失败")
    
    return progress


if __name__ == '__main__':
    # 测试批量分析
    from database import DatabaseManager
    
    db = DatabaseManager('papers.db')
    
    # 分析90+分论文，最多20篇
    result = auto_analyze_high_score_papers(db, min_score=90, max_count=20, workers=2)
    
    print(json.dumps(result, indent=2, ensure_ascii=False))
