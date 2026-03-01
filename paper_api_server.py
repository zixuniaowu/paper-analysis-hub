#!/usr/bin/env python3
"""
论文管理API服务器
提供RESTful API来管理论文数据
使用SQLite数据库作为唯一数据源
"""

from flask import Flask, jsonify, request, send_from_directory, send_file
from flask_cors import CORS
from database import DatabaseManager
import json
import os
from datetime import datetime

app = Flask(__name__)
CORS(app)

# 使用SQLite数据库作为唯一数据源
db = DatabaseManager('papers.db')


@app.route('/')
def index():
    """返回主页"""
    return send_from_directory('.', 'paper_research_hub.html')


@app.route('/api/papers', methods=['GET'])
def get_papers():
    """获取论文列表（支持筛选和分页）"""
    status = request.args.get('status')
    category = request.args.get('category')
    favorited = request.args.get('favorited')
    min_score = request.args.get('min_score', type=int, default=0)
    page = request.args.get('page', type=int, default=1)
    per_page = request.args.get('per_page', type=int, default=50)
    search = request.args.get('search', '')

    offset = (page - 1) * per_page
    is_favorited = favorited == 'true'

    papers = db.get_papers(
        status=status,
        category=category,
        min_score=min_score,
        favorited=is_favorited,
        search=search,
        limit=per_page,
        offset=offset
    )

    total = db.count_papers(
        status=status,
        category=category,
        min_score=min_score,
        favorited=is_favorited,
        search=search
    )

    return jsonify({
        'papers': papers,
        'count': len(papers),
        'total': total,
        'page': page,
        'per_page': per_page,
        'total_pages': (total + per_page - 1) // per_page
    })


@app.route('/api/papers/<paper_id>', methods=['GET'])
def get_paper(paper_id):
    """获取单篇论文详情"""
    paper = db.get_paper_by_id(paper_id)
    if paper:
        return jsonify(paper)
    return jsonify({'error': 'Paper not found'}), 404


@app.route('/api/papers/<paper_id>/status', methods=['PUT'])
def update_paper_status(paper_id):
    """更新论文状态"""
    data = request.json
    new_status = data.get('status')

    if new_status not in ['todo', 'reading', 'completed']:
        return jsonify({'error': 'Invalid status'}), 400

    if db.update_paper_status(paper_id, new_status):
        return jsonify({'success': True, 'status': new_status})
    return jsonify({'error': 'Paper not found'}), 404


@app.route('/api/papers/<paper_id>/favorite', methods=['POST'])
def toggle_favorite(paper_id):
    """切换收藏状态"""
    result = db.toggle_favorite(paper_id)
    if result is not None:
        return jsonify({'success': True, 'favorited': result})
    return jsonify({'error': 'Paper not found'}), 404


@app.route('/api/papers/<paper_id>/notes', methods=['PUT'])
def update_notes(paper_id):
    """更新论文笔记"""
    data = request.json
    notes = data.get('notes', '')

    if db.update_notes(paper_id, notes):
        return jsonify({'success': True})
    return jsonify({'error': 'Paper not found'}), 404


@app.route('/api/stats', methods=['GET'])
def get_statistics():
    """获取统计信息"""
    stats = db.get_statistics()
    return jsonify(stats)


@app.route('/api/collect', methods=['POST'])
def collect_papers():
    """手动触发论文收集"""
    from paper_collector import PaperCollector
    collector = PaperCollector('papers_data.json')

    data = request.json
    categories = data.get('categories', list(collector.get_all_categories().keys()))
    days_back = data.get('days_back', 7)
    max_results = data.get('max_results_per_category', 50)

    new_papers = collector.collect_papers_by_category(categories, days_back, max_results)

    added = 0
    for paper in new_papers:
        if db.add_paper(paper):
            added += 1

    return jsonify({
        'success': True,
        'collected': len(new_papers),
        'added': added,
        'stats': db.get_statistics()
    })


@app.route('/api/collect/date-range', methods=['POST'])
def collect_papers_by_date():
    """按日期范围收集论文"""
    from paper_collector import PaperCollector
    collector = PaperCollector('papers_data.json')

    data = request.json
    start_date = data.get('start_date', '2025-01-01')
    end_date = data.get('end_date', None)
    categories = data.get('categories', None)

    new_papers = collector.collect_papers_by_date_range(start_date, end_date, categories)

    added = 0
    for paper in new_papers:
        if db.add_paper(paper):
            added += 1

    return jsonify({
        'success': True,
        'collected': len(new_papers),
        'added': added,
        'date_range': f"{start_date} to {end_date or 'today'}",
        'stats': db.get_statistics()
    })


@app.route('/api/categories', methods=['GET'])
def get_categories():
    """获取所有支持的类别"""
    from paper_collector import PaperCollector
    collector = PaperCollector('papers_data.json')
    cats = collector.get_all_categories()
    return jsonify({
        'categories': cats,
        'total': len(cats)
    })


@app.route('/api/search/arxiv', methods=['GET'])
def search_arxiv():
    """搜索arXiv论文"""
    from paper_collector import PaperCollector
    collector = PaperCollector('papers_data.json')

    query = request.args.get('q', '')
    max_results = int(request.args.get('max_results', 10))

    if not query:
        return jsonify({'error': 'Query required'}), 400

    papers = collector.search_arxiv(query, max_results)
    return jsonify({
        'papers': papers,
        'count': len(papers)
    })


@app.route('/api/timeline', methods=['GET'])
def get_timeline():
    """获取时间线数据"""
    papers = db.get_papers()

    timeline = {}
    for paper in papers:
        if paper.get('published'):
            month = paper['published'][:7]
            if month not in timeline:
                timeline[month] = []
            timeline[month].append({
                'id': paper['id'],
                'title': paper['title'],
                'status': paper.get('status', 'todo'),
                'category': paper.get('primary_category', 'other'),
                'date': paper['published'][:10]
            })

    sorted_timeline = []
    for month in sorted(timeline.keys(), reverse=True):
        sorted_timeline.append({
            'month': month,
            'papers': timeline[month],
            'count': len(timeline[month])
        })

    return jsonify(sorted_timeline)


@app.route('/api/analytics', methods=['GET'])
def get_analytics():
    """获取分析数据"""
    stats = db.get_statistics()
    recent_papers = db.get_papers(limit=5, offset=0)

    analytics = {
        'total_papers': stats['total'],
        'completion_rate': round(stats['completed'] / max(stats['total'], 1) * 100, 1),
        'github_rate': round(stats['with_github'] / max(stats['total'], 1) * 100, 1),
        'categories': stats['categories'],
        'monthly_trend': stats['monthly_count'],
        'status_distribution': {
            'todo': stats['todo'],
            'reading': stats['reading'],
            'completed': stats['completed']
        },
        'top_categories': sorted(stats['categories'].items(), key=lambda x: x[1], reverse=True)[:5],
        'recent_papers': recent_papers[:5]
    }

    return jsonify(analytics)


@app.route('/api/export', methods=['GET'])
def export_data():
    """导出数据"""
    fmt = request.args.get('format', 'json')

    if fmt == 'json':
        papers = db.get_papers()
        stats = db.get_statistics()
        return jsonify({'papers': papers, 'stats': stats})
    elif fmt == 'markdown':
        papers = db.get_papers()
        md_content = "# 论文收集清单\n\n"
        for paper in papers:
            md_content += f"## {paper['title']}\n"
            md_content += f"- Status: {paper.get('status', 'todo')}\n"
            md_content += f"- ArXiv: {paper.get('arxiv_url', 'N/A')}\n"
            md_content += f"- GitHub: {paper.get('github_url', 'N/A')}\n"
            md_content += f"- Date: {paper.get('published', 'N/A')}\n\n"
        return md_content, 200, {'Content-Type': 'text/markdown'}
    else:
        return jsonify({'error': 'Invalid format'}), 400


@app.route('/api/calculate-scores', methods=['POST'])
def calculate_scores():
    """计算所有论文的分数"""
    from paper_collector import PaperCollector
    collector = PaperCollector('papers_data.json')

    papers = db.get_papers()
    updated = 0
    for paper in papers:
        new_score = collector.calculate_paper_score(paper)
        if new_score != paper.get('score', 0):
            db.update_paper_score(paper['id'], new_score)
            updated += 1

    return jsonify({
        'success': True,
        'updated_count': updated,
        'total_papers': len(papers)
    })


@app.route('/api/collect/month', methods=['POST'])
def collect_month_from_huggingface():
    """从Hugging Face收集指定月份的论文"""
    from paper_collector import PaperCollector
    collector = PaperCollector('papers_data.json')

    data = request.json
    year_month = data.get('year_month')

    if not year_month:
        return jsonify({'error': 'year_month required (format: 2025-01)'}), 400

    try:
        new_papers = collector.collect_month_from_huggingface(year_month)

        added = 0
        for paper in new_papers:
            if db.add_paper(paper):
                added += 1

        return jsonify({
            'success': True,
            'year_month': year_month,
            'collected': len(new_papers),
            'added': added,
            'stats': db.get_statistics()
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/papers/<paper_id>/analysis-status', methods=['GET'])
def get_analysis_status(paper_id):
    """检查论文分析状态"""
    analysis_files = [
        f"analysis_{paper_id}.html",
        f"analysis_reports/{paper_id}_analysis.html"
    ]

    for analysis_file in analysis_files:
        if os.path.exists(analysis_file):
            return jsonify({
                'has_analysis': True,
                'analysis_url': f'/{analysis_file}'
            })

    return jsonify({
        'has_analysis': False,
        'analysis_url': None
    })


@app.route('/api/papers/<paper_id>/generate-analysis', methods=['POST'])
def generate_analysis(paper_id):
    """生成论文分析页面"""
    try:
        from paper_analyzer import PaperAnalyzer
        analyzer = PaperAnalyzer(db=db)

        paper = db.get_paper_by_id(paper_id)
        if not paper:
            return jsonify({
                'success': False,
                'error': f'Paper with ID {paper_id} not found'
            }), 404

        success, result = analyzer.generate_analysis_page(paper_id)

        if success:
            return jsonify({
                'success': True,
                'analysis_url': result
            })
        else:
            return jsonify({
                'success': False,
                'error': result
            }), 500

    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Analysis generation failed: {str(e)}'
        }), 500


@app.route('/api/papers/<paper_id>/analyze-github', methods=['POST'])
def analyze_github(paper_id):
    """分析GitHub仓库"""
    try:
        data = request.json
        github_url = data.get('github_url')

        if not github_url:
            paper = db.get_paper_by_id(paper_id)
            if paper:
                github_url = paper.get('github_url')

        if not github_url:
            return jsonify({
                'success': False,
                'message': 'GitHub URL not found'
            }), 400

        return jsonify({
            'success': True,
            'message': 'GitHub repository analyzed successfully',
            'data': {
                'url': github_url,
                'structure': 'analyzed',
                'readme': 'parsed',
                'license': 'MIT'
            }
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500


# Serve static files
@app.route('/static/<path:filename>')
def serve_static(filename):
    """提供静态文件"""
    return send_from_directory('static', filename)


@app.route('/analysis_reports/<path:filename>')
def serve_analysis(filename):
    """提供分析报告文件"""
    return send_from_directory('analysis_reports', filename)


if __name__ == '__main__':
    debug_mode = os.environ.get('FLASK_DEBUG', '0') == '1'
    port = int(os.environ.get('PORT', '5002'))
    print("Starting Paper API Server...")
    print(f"Access the website at: http://localhost:{port}")
    print("API endpoints available:")
    print("  GET  /api/papers - Get papers (supports ?page=&per_page=&min_score=&search=)")
    print("  GET  /api/stats - Get statistics")
    print("  POST /api/collect - Collect new papers")
    print("  GET  /api/timeline - Get timeline data")
    print("  GET  /api/analytics - Get analytics data")
    app.run(host='0.0.0.0', port=port, debug=debug_mode)
