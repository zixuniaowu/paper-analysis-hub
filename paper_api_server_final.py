#!/usr/bin/env python3
"""
论文管理API服务器 - 最终完整版
整合: SQLite + 认证 + 日志 + 缓存 + 批量分析 + Swagger文档
"""

from flask import Flask, jsonify, request, send_from_directory, send_file
from flask_cors import CORS
from database import DatabaseManager
from auth import AuthManager, require_api_key
from logger_config import setup_logging, get_logger
from paper_analyzer import PaperAnalyzer
from batch_analyzer import BatchAnalyzer, auto_analyze_high_score_papers
from cache_manager import get_cache_manager, cached
from api_docs import get_swagger_spec
import os
from datetime import datetime
from dotenv import load_dotenv
import threading
from typing import Dict

# 加载环境变量
load_dotenv()

# 配置日志
setup_logging(
    log_level=os.getenv('LOG_LEVEL', 'INFO'),
    log_file=os.getenv('LOG_FILE', 'logs/app.log')
)
logger = get_logger(__name__)

app = Flask(__name__)
CORS(app)

# 初始化组件
db_path = os.getenv('DATABASE_PATH', 'papers.db')
db = DatabaseManager(db_path)
auth_manager = AuthManager(db)
analyzer = PaperAnalyzer(db)
cache = get_cache_manager()

# 全局批量分析器
batch_analyzer = None
batch_lock = threading.Lock()

logger.info(f"🚀 API服务器启动，数据库: {db_path}")


# ============ 错误处理 ============

@app.errorhandler(Exception)
def handle_exception(e):
    """全局异常处理"""
    logger.error(f"未处理的异常: {e}", exc_info=True)
    return jsonify({
        'error': 'Internal server error',
        'message': str(e)
    }), 500


@app.errorhandler(404)
def not_found(e):
    """404错误处理"""
    return jsonify({'error': 'Not found'}), 404


# ============ 系统端点 ============

@app.route('/')
def index():
    """返回主页"""
    try:
        return send_from_directory('.', 'paper_research_hub.html')
    except Exception as e:
        logger.error(f"主页加载失败: {e}")
        return jsonify({'error': 'Page not found'}), 404


@app.route('/health')
def health_check():
    """健康检查"""
    try:
        stats = db.get_statistics()
        cache_stats = cache.get_stats()
        
        return jsonify({
            'status': 'healthy',
            'database': 'connected',
            'total_papers': stats['total'],
            'cache': cache_stats,
            'timestamp': datetime.now().isoformat()
        })
    except Exception as e:
        logger.error(f"健康检查失败: {e}")
        return jsonify({
            'status': 'unhealthy',
            'error': str(e)
        }), 500


# ============ API文档 ============

@app.route('/api/swagger.json')
def swagger_spec():
    """Swagger规范"""
    return jsonify(get_swagger_spec())


@app.route('/api/docs')
def api_docs():
    """API文档页面"""
    html = """<!DOCTYPE html>
<html>
<head>
    <title>API文档</title>
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui.css">
</head>
<body>
    <div id="swagger-ui"></div>
    <script src="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui-bundle.js"></script>
    <script>
        window.onload = () => {
            window.ui = SwaggerUIBundle({
                url: '/api/swagger.json',
                dom_id: '#swagger-ui',
            });
        };
    </script>
</body>
</html>"""
    return html


# ============ 论文管理API ============

@app.route('/api/papers', methods=['GET'])
@cached(ttl=300, key_prefix='papers_list')
def get_papers():
    """获取论文列表（支持筛选和分页）"""
    try:
        status = request.args.get('status')
        category = request.args.get('category')
        favorited = request.args.get('favorited') == 'true'
        min_score = request.args.get('min_score', type=int, default=0)
        limit = request.args.get('limit', type=int)
        offset = request.args.get('offset', type=int, default=0)
        
        papers = db.get_papers(
            status=status,
            category=category,
            min_score=min_score,
            favorited=favorited,
            limit=limit,
            offset=offset
        )
        
        logger.info(f"📄 获取论文: {len(papers)}篇 (min_score={min_score})")
        
        return jsonify({
            'papers': papers,
            'count': len(papers),
            'offset': offset,
            'limit': limit
        })
    
    except Exception as e:
        logger.error(f"获取论文列表失败: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/papers/<paper_id>', methods=['GET'])
@cached(ttl=600, key_prefix='paper')
def get_paper(paper_id):
    """获取单篇论文详情"""
    try:
        paper = db.get_paper_by_id(paper_id)
        
        if paper:
            github_info = db.get_github_info(paper_id)
            if github_info:
                paper['github_info'] = github_info
            
            logger.info(f"📖 获取论文: {paper_id}")
            return jsonify(paper)
        
        logger.warning(f"⚠️ 论文未找到: {paper_id}")
        return jsonify({'error': 'Paper not found'}), 404
    
    except Exception as e:
        logger.error(f"获取论文失败 {paper_id}: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/papers/<paper_id>/status', methods=['PUT'])
@require_api_key(auth_manager)
def update_paper_status(paper_id):
    """更新论文状态"""
    try:
        data = request.json
        new_status = data.get('status')
        
        if new_status not in ['todo', 'reading', 'completed']:
            return jsonify({'error': 'Invalid status'}), 400
        
        if db.update_paper_status(paper_id, new_status):
            # 清除缓存
            cache.delete(f"paper:{paper_id}")
            logger.info(f"✏️ 更新状态: {paper_id} -> {new_status}")
            return jsonify({'success': True, 'status': new_status})
        
        return jsonify({'error': 'Paper not found'}), 404
    
    except Exception as e:
        logger.error(f"更新状态失败 {paper_id}: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/papers/<paper_id>/favorite', methods=['POST'])
@require_api_key(auth_manager)
def toggle_favorite(paper_id):
    """切换收藏状态"""
    try:
        favorited = db.toggle_favorite(paper_id)
        
        if favorited is not None:
            cache.delete(f"paper:{paper_id}")
            logger.info(f"⭐ 收藏: {paper_id} -> {favorited}")
            return jsonify({'success': True, 'favorited': favorited})
        
        return jsonify({'error': 'Paper not found'}), 404
    
    except Exception as e:
        logger.error(f"切换收藏失败 {paper_id}: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/papers/<paper_id>/notes', methods=['PUT'])
@require_api_key(auth_manager)
def update_notes(paper_id):
    """更新论文笔记"""
    try:
        data = request.json
        notes = data.get('notes', '')
        
        if db.update_notes(paper_id, notes):
            cache.delete(f"paper:{paper_id}")
            logger.info(f"📝 更新笔记: {paper_id}")
            return jsonify({'success': True})
        
        return jsonify({'error': 'Paper not found'}), 404
    
    except Exception as e:
        logger.error(f"更新笔记失败 {paper_id}: {e}")
        return jsonify({'error': str(e)}), 500


# ============ 分析相关API ============

@app.route('/api/papers/<paper_id>/analyze', methods=['POST'])
@require_api_key(auth_manager)
def analyze_paper(paper_id):
    """生成论文分析报告"""
    try:
        paper = db.get_paper_by_id(paper_id)
        
        if not paper:
            return jsonify({'error': 'Paper not found'}), 404
        
        if analyzer.has_analysis_page(paper_id):
            logger.info(f"📊 已有分析: {paper_id}")
            return jsonify({
                'success': True,
                'exists': True,
                'url': analyzer.get_analysis_page_url(paper_id)
            })
        
        logger.info(f"🔍 开始分析: {paper_id}")
        
        # 分析GitHub（如果有）
        github_info = None
        if paper.get('github_url'):
            github_info = analyzer.analyze_github_repo(paper['github_url'])
            if github_info:
                db.save_github_info(paper_id, github_info)
        
        # 生成报告
        content = analyzer.generate_analysis_content(paper, github_info)
        report_path = save_simple_report(paper_id, content)
        
        if report_path:
            db.add_analysis_report(paper_id, 'manual', report_path)
            logger.info(f"✅ 分析完成: {paper_id}")
            
            return jsonify({
                'success': True,
                'exists': False,
                'url': f"/analysis_reports/{os.path.basename(report_path)}"
            })
        
        return jsonify({'error': 'Analysis failed'}), 500
    
    except Exception as e:
        logger.error(f"分析失败 {paper_id}: {e}")
        return jsonify({'error': str(e)}), 500


def save_simple_report(paper_id: str, content: Dict) -> str:
    """保存简化分析报告"""
    try:
        analysis_dir = 'analysis_reports'
        os.makedirs(analysis_dir, exist_ok=True)
        
        filename = f"{paper_id}_quick.html"
        filepath = os.path.join(analysis_dir, filename)
        
        html = f"""<!DOCTYPE html>
<html lang="ja">
<head>
    <meta charset="UTF-8">
    <title>{content.get('title', '')}</title>
    <style>
        body {{ font-family: sans-serif; max-width: 900px; margin: 40px auto; padding: 20px; }}
        h1 {{ color: #2c3e50; }}
        .score {{ color: #e74c3c; font-size: 1.5em; font-weight: bold; }}
    </style>
</head>
<body>
    <h1>{content.get('title', '')}</h1>
    <p class="score">スコア: {content.get('score', 0)}点</p>
    <h2>概要</h2>
    <p>{content.get('summary', '')[:500]}...</p>
</body>
</html>"""
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(html)
        
        return filepath
    except Exception as e:
        logger.error(f"保存报告失败: {e}")
        return None


# ============ 批量分析API ============

@app.route('/api/batch/analyze', methods=['POST'])
@require_api_key(auth_manager)
def start_batch_analysis():
    """启动批量分析"""
    global batch_analyzer
    
    try:
        data = request.json or {}
        min_score = data.get('min_score', 80)
        max_count = data.get('max_count', 100)
        workers = data.get('workers', 3)
        
        with batch_lock:
            if batch_analyzer and batch_analyzer.running:
                return jsonify({'error': 'Batch analysis already running'}), 400
            
            # 创建新的批量分析器
            batch_analyzer = BatchAnalyzer(db, max_workers=workers)
            
            # 获取待分析论文
            papers = db.get_papers(min_score=min_score, limit=max_count)
            logger.info(f"🚀 启动批量分析: {len(papers)}篇论文")
            
            # 添加任务
            for paper in papers:
                priority = paper.get('score', 0)
                batch_analyzer.add_task(paper['id'], paper, priority)
            
            # 启动
            batch_analyzer.start()
        
        return jsonify({
            'success': True,
            'message': f'Batch analysis started',
            'total_tasks': len(papers)
        })
    
    except Exception as e:
        logger.error(f"启动批量分析失败: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/batch/progress', methods=['GET'])
def get_batch_progress():
    """获取批量分析进度"""
    global batch_analyzer
    
    if not batch_analyzer:
        return jsonify({
            'status': 'idle',
            'message': 'No batch analysis running'
        })
    
    progress = batch_analyzer.get_progress()
    progress['status'] = 'running' if batch_analyzer.running else 'completed'
    
    return jsonify(progress)


@app.route('/api/batch/stop', methods=['POST'])
@require_api_key(auth_manager)
def stop_batch_analysis():
    """停止批量分析"""
    global batch_analyzer
    
    if not batch_analyzer:
        return jsonify({'error': 'No analysis running'}), 400
    
    logger.info("⏹️ 停止批量分析")
    batch_analyzer.stop()
    
    return jsonify({'success': True, 'message': 'Batch analysis stopped'})


# ============ 统计API ============

@app.route('/api/stats', methods=['GET'])
@cached(ttl=60, key_prefix='stats')
def get_statistics():
    """获取统计信息"""
    try:
        stats = db.get_statistics()
        logger.debug("📊 获取统计")
        return jsonify(stats)
    
    except Exception as e:
        logger.error(f"获取统计失败: {e}")
        return jsonify({'error': str(e)}), 500


# ============ 缓存管理API ============

@app.route('/api/cache/stats', methods=['GET'])
def get_cache_stats():
    """获取缓存统计"""
    return jsonify(cache.get_stats())


@app.route('/api/cache/clear', methods=['POST'])
@require_api_key(auth_manager)
def clear_cache():
    """清空缓存"""
    count = cache.clear()
    logger.info(f"🗑️ 清空缓存: {count}个键")
    return jsonify({'success': True, 'cleared': count})


# ============ 认证API ============

@app.route('/api/auth/create-key', methods=['POST'])
@require_api_key(auth_manager)
def create_api_key():
    """创建新的API密钥"""
    try:
        data = request.json or {}
        name = data.get('name', 'Unnamed Key')
        
        api_key = auth_manager.create_api_key(name)
        
        if api_key:
            logger.info(f"🔑 创建API密钥: {name}")
            return jsonify({
                'success': True,
                'api_key': api_key,
                'name': name,
                'message': 'Please save this key securely'
            })
        
        return jsonify({'error': 'Failed to create key'}), 500
    
    except Exception as e:
        logger.error(f"创建API密钥失败: {e}")
        return jsonify({'error': str(e)}), 500


# ============ 文件服务 ============

@app.route('/analysis_reports/<path:filename>')
def serve_analysis(filename):
    """提供分析报告文件"""
    try:
        return send_from_directory('analysis_reports', filename)
    except Exception as e:
        logger.error(f"文件未找到: {filename}")
        return jsonify({'error': 'File not found'}), 404


if __name__ == '__main__':
    host = os.getenv('FLASK_HOST', '0.0.0.0')
    port = int(os.getenv('FLASK_PORT', 5002))
    debug = os.getenv('FLASK_DEBUG', 'false').lower() == 'true'
    
    logger.info(f"🎯 启动完整版API服务器: {host}:{port}")
    logger.info(f"📚 数据库: {db_path}")
    logger.info(f"🔐 认证: {'禁用' if os.getenv('DISABLE_AUTH') == 'true' else '启用'}")
    logger.info(f"📖 API文档: http://{host}:{port}/api/docs")
    
    app.run(host=host, port=port, debug=debug)
