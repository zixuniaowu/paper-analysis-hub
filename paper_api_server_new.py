#!/usr/bin/env python3
"""
论文管理API服务器 - 重构版本
整合SQLite数据库、认证系统和统一日志
"""

from flask import Flask, jsonify, request, send_from_directory, send_file
from flask_cors import CORS
from database import DatabaseManager
from auth import AuthManager, require_api_key
from logger_config import setup_logging, get_logger
from paper_analyzer import PaperAnalyzer
import os
from datetime import datetime
from dotenv import load_dotenv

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

# 初始化数据库和认证
db_path = os.getenv('DATABASE_PATH', 'papers.db')
db = DatabaseManager(db_path)
auth_manager = AuthManager(db)

# 初始化分析器
analyzer = PaperAnalyzer(db)

logger.info(f"API服务器启动，数据库: {db_path}")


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
    """健康检查端点"""
    try:
        stats = db.get_statistics()
        return jsonify({
            'status': 'healthy',
            'database': 'connected',
            'total_papers': stats['total'],
            'timestamp': datetime.now().isoformat()
        })
    except Exception as e:
        logger.error(f"健康检查失败: {e}")
        return jsonify({
            'status': 'unhealthy',
            'error': str(e)
        }), 500


# ============ 论文相关API ============

@app.route('/api/papers', methods=['GET'])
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
        
        logger.info(f"获取论文列表: {len(papers)}篇 (status={status}, category={category}, min_score={min_score})")
        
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
def get_paper(paper_id):
    """获取单篇论文详情"""
    try:
        paper = db.get_paper_by_id(paper_id)
        
        if paper:
            # 同时获取GitHub信息（如果有）
            github_info = db.get_github_info(paper_id)
            if github_info:
                paper['github_info'] = github_info
            
            logger.info(f"获取论文详情: {paper_id}")
            return jsonify(paper)
        
        logger.warning(f"论文未找到: {paper_id}")
        return jsonify({'error': 'Paper not found'}), 404
    
    except Exception as e:
        logger.error(f"获取论文详情失败 {paper_id}: {e}")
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
            logger.info(f"更新论文状态: {paper_id} -> {new_status}")
            return jsonify({'success': True, 'status': new_status})
        
        logger.warning(f"更新状态失败，论文未找到: {paper_id}")
        return jsonify({'error': 'Paper not found'}), 404
    
    except Exception as e:
        logger.error(f"更新论文状态失败 {paper_id}: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/papers/<paper_id>/favorite', methods=['POST'])
@require_api_key(auth_manager)
def toggle_favorite(paper_id):
    """切换收藏状态"""
    try:
        favorited = db.toggle_favorite(paper_id)
        
        if favorited is not None:
            logger.info(f"切换收藏状态: {paper_id} -> {favorited}")
            return jsonify({'success': True, 'favorited': favorited})
        
        logger.warning(f"切换收藏失败，论文未找到: {paper_id}")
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
            logger.info(f"更新论文笔记: {paper_id}")
            return jsonify({'success': True})
        
        logger.warning(f"更新笔记失败，论文未找到: {paper_id}")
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
        
        # 检查是否已有分析
        if analyzer.has_analysis_page(paper_id):
            logger.info(f"论文已有分析报告: {paper_id}")
            return jsonify({
                'success': True,
                'exists': True,
                'url': analyzer.get_analysis_page_url(paper_id)
            })
        
        # 生成分析
        logger.info(f"开始生成分析报告: {paper_id}")
        report_path = analyzer.generate_full_analysis(paper)
        
        if report_path:
            # 记录到数据库
            db.add_analysis_report(paper_id, 'full', report_path)
            logger.info(f"分析报告生成成功: {paper_id}")
            
            return jsonify({
                'success': True,
                'exists': False,
                'url': f"/analysis_reports/{os.path.basename(report_path)}"
            })
        
        logger.error(f"分析报告生成失败: {paper_id}")
        return jsonify({'error': 'Analysis generation failed'}), 500
    
    except Exception as e:
        logger.error(f"分析论文失败 {paper_id}: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/papers/<paper_id>/github', methods=['GET'])
def get_github_info(paper_id):
    """获取GitHub仓库信息"""
    try:
        github_info = db.get_github_info(paper_id)
        
        if github_info:
            logger.info(f"获取GitHub信息: {paper_id}")
            return jsonify(github_info)
        
        # 尝试从论文中获取GitHub URL并分析
        paper = db.get_paper_by_id(paper_id)
        if paper and paper.get('github_url'):
            logger.info(f"分析GitHub仓库: {paper['github_url']}")
            github_data = analyzer.analyze_github_repo(paper['github_url'])
            
            if github_data:
                db.save_github_info(paper_id, github_data)
                return jsonify(github_data)
        
        logger.warning(f"GitHub信息未找到: {paper_id}")
        return jsonify({'error': 'GitHub info not found'}), 404
    
    except Exception as e:
        logger.error(f"获取GitHub信息失败 {paper_id}: {e}")
        return jsonify({'error': str(e)}), 500


# ============ 统计相关API ============

@app.route('/api/stats', methods=['GET'])
def get_statistics():
    """获取统计信息"""
    try:
        stats = db.get_statistics()
        logger.debug("获取统计信息")
        return jsonify(stats)
    
    except Exception as e:
        logger.error(f"获取统计信息失败: {e}")
        return jsonify({'error': str(e)}), 500


# ============ 认证相关API ============

@app.route('/api/auth/create-key', methods=['POST'])
@require_api_key(auth_manager)
def create_api_key():
    """创建新的API密钥（需要管理员权限）"""
    try:
        data = request.json or {}
        name = data.get('name', 'Unnamed Key')
        
        api_key = auth_manager.create_api_key(name)
        
        if api_key:
            logger.info(f"创建API密钥: {name}")
            return jsonify({
                'success': True,
                'api_key': api_key,
                'name': name,
                'message': 'Please save this key securely. It will not be shown again.'
            })
        
        logger.error(f"创建API密钥失败: {name}")
        return jsonify({'error': 'Failed to create API key'}), 500
    
    except Exception as e:
        logger.error(f"创建API密钥异常: {e}")
        return jsonify({'error': str(e)}), 500


# ============ 分析报告文件服务 ============

@app.route('/analysis_reports/<path:filename>')
def serve_analysis(filename):
    """提供分析报告文件"""
    try:
        return send_from_directory('analysis_reports', filename)
    except Exception as e:
        logger.error(f"分析报告文件未找到: {filename}")
        return jsonify({'error': 'File not found'}), 404


# ============ Paper2Video集成（可选）============

@app.route('/api/papers/<paper_id>/video', methods=['GET'])
def get_paper_video(paper_id):
    """获取论文视频（Paper2Video）"""
    try:
        # 检查真实Paper2Video输出
        real_video_path = f'paper2video_test_output/paper2video_demo.mp4'
        if os.path.exists(real_video_path):
            logger.info(f"提供Paper2Video视频: {paper_id}")
            return send_file(real_video_path, mimetype='video/mp4')
        
        # 检查论文特定视频
        video_path = f'paper_videos/{paper_id}/final_video.mp4'
        if os.path.exists(video_path):
            logger.info(f"提供论文视频: {paper_id}")
            return send_file(video_path, mimetype='video/mp4')
        
        logger.warning(f"视频未找到: {paper_id}")
        return jsonify({
            'error': 'Video not found',
            'message': 'Video has not been generated for this paper yet'
        }), 404
    
    except Exception as e:
        logger.error(f"获取视频失败 {paper_id}: {e}")
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    host = os.getenv('FLASK_HOST', '0.0.0.0')
    port = int(os.getenv('FLASK_PORT', 5002))
    debug = os.getenv('FLASK_DEBUG', 'false').lower() == 'true'
    
    logger.info(f"启动Flask服务器: {host}:{port} (debug={debug})")
    app.run(host=host, port=port, debug=debug)
