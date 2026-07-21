#!/usr/bin/env python3
"""
论文管理API服务器
提供RESTful API来管理论文数据
使用SQLite数据库作为唯一数据源
"""

from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
from database import DatabaseManager
from paper_collector import PaperCollector
import os
from datetime import datetime

try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:
    pass

app = Flask(__name__)
CORS(app)

# 使用SQLite数据库作为唯一数据源
db = DatabaseManager('papers.db')


def _parse_bool(value):
    if value is None:
        return None
    if isinstance(value, bool):
        return value
    return str(value).lower() in ('1', 'true', 'yes')


def _collector() -> PaperCollector:
    """无 JSON 依赖的采集器"""
    return PaperCollector(data_file=None)


def _ingest_papers(papers):
    """写入 SQLite 并记录同步时间"""
    result = db.add_papers_batch(papers)
    db.set_meta('last_sync_at', datetime.utcnow().isoformat() + 'Z')
    db.set_meta('last_sync_collected', str(result['collected']))
    db.set_meta('last_sync_added', str(result['added']))
    return result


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
    days = request.args.get('days', type=int)
    has_github = _parse_bool(request.args.get('has_github'))
    published_after = request.args.get('published_after')
    weekly_pick = _parse_bool(request.args.get('weekly_pick'))
    week = request.args.get('week')
    feedback = request.args.get('feedback')
    order_by = request.args.get('order_by', 'score')  # score | published | rank

    offset = (page - 1) * per_page
    is_favorited = favorited == 'true'

    filter_kw = dict(
        status=status,
        category=category,
        min_score=min_score,
        favorited=is_favorited,
        search=search,
        days=days,
        has_github=has_github,
        published_after=published_after,
        weekly_pick=weekly_pick,
        week=week,
        feedback=feedback,
    )

    papers = db.get_papers(
        **filter_kw,
        limit=per_page,
        offset=offset,
        order_by=order_by,
    )

    total = db.count_papers(**filter_kw)

    return jsonify({
        'papers': papers,
        'count': len(papers),
        'total': total,
        'page': page,
        'per_page': per_page,
        'total_pages': (total + per_page - 1) // per_page if total else 0,
        'filters': {
            'min_score': min_score,
            'days': days,
            'has_github': has_github,
            'category': category,
            'order_by': order_by,
            'weekly_pick': weekly_pick,
            'week': week,
        }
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
    data = request.json or {}
    new_status = data.get('status')

    if new_status not in ['todo', 'reading', 'completed']:
        return jsonify({'error': 'Invalid status'}), 400

    if db.update_paper_status(paper_id, new_status):
        # 状态变化不改 rank，但返回最新 paper 便于前端
        paper = db.get_paper_by_id(paper_id)
        return jsonify({'success': True, 'status': new_status, 'paper': paper})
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
    data = request.json or {}
    notes = data.get('notes', '')

    if db.update_notes(paper_id, notes):
        return jsonify({'success': True})
    return jsonify({'error': 'Paper not found'}), 404


@app.route('/api/stats', methods=['GET'])
def get_statistics():
    """获取统计信息（含新鲜度）"""
    stats = db.get_statistics()
    return jsonify(stats)


@app.route('/api/freshness', methods=['GET'])
def get_freshness():
    """独立新鲜度接口，供前端雷达条使用"""
    stats = db.get_statistics()
    return jsonify(stats.get('freshness', {}))


@app.route('/api/collect', methods=['POST'])
def collect_papers():
    """手动触发论文收集（写入 SQLite）"""
    collector = _collector()
    data = request.json or {}
    categories = data.get('categories', PaperCollector.CORE_CATEGORIES)
    days_back = data.get('days_back', 7)
    max_results = data.get('max_results_per_category', 50)

    new_papers = collector.collect_papers_by_category(
        categories, days_back, max_results
    )
    result = _ingest_papers(new_papers)

    return jsonify({
        'success': True,
        'collected': result['collected'],
        'added': result['added'],
        'skipped': result['skipped'],
        'stats': db.get_statistics()
    })


@app.route('/api/collect/latest', methods=['POST'])
def collect_latest():
    """同步最新 AI 核心主题论文（默认近 30 天）"""
    collector = _collector()
    data = request.json or {}
    days_back = data.get('days_back', 30)
    max_results = data.get('max_results_per_category', 80)
    categories = data.get('categories')  # optional override

    new_papers = collector.collect_latest(
        days_back=days_back,
        max_results_per_category=max_results,
        categories=categories,
    )
    result = _ingest_papers(new_papers)

    return jsonify({
        'success': True,
        'mode': 'latest',
        'days_back': days_back,
        'categories': categories or PaperCollector.CORE_CATEGORIES,
        'collected': result['collected'],
        'added': result['added'],
        'skipped': result['skipped'],
        'stats': db.get_statistics()
    })


@app.route('/api/collect/date-range', methods=['POST'])
def collect_papers_by_date():
    """按日期范围收集论文"""
    collector = _collector()
    data = request.json or {}
    start_date = data.get('start_date', '2025-01-01')
    end_date = data.get('end_date', None)
    categories = data.get('categories', None)

    new_papers = collector.collect_papers_by_date_range(
        start_date, end_date, categories
    )
    result = _ingest_papers(new_papers)

    return jsonify({
        'success': True,
        'collected': result['collected'],
        'added': result['added'],
        'skipped': result['skipped'],
        'date_range': f"{start_date} to {end_date or 'today'}",
        'stats': db.get_statistics()
    })


@app.route('/api/categories', methods=['GET'])
def get_categories():
    """获取所有支持的类别"""
    collector = _collector()
    cats = collector.get_all_categories()
    return jsonify({
        'categories': cats,
        'core_categories': PaperCollector.CORE_CATEGORIES,
        'total': len(cats)
    })


@app.route('/api/search/arxiv', methods=['GET'])
def search_arxiv():
    """搜索arXiv论文"""
    collector = _collector()
    query = request.args.get('q', '')
    max_results = int(request.args.get('max_results', 10))

    if not query:
        return jsonify({'error': 'Query required'}), 400

    papers = collector.search_arxiv(query, max_results)
    for p in papers:
        p['score'] = collector.calculate_paper_score(p)
    return jsonify({
        'papers': papers,
        'count': len(papers)
    })


@app.route('/api/timeline', methods=['GET'])
def get_timeline():
    """获取时间线数据（默认限制条数，避免一次拉全库）"""
    days = request.args.get('days', type=int, default=180)
    min_score = request.args.get('min_score', type=int, default=0)
    limit = request.args.get('limit', type=int, default=500)
    limit = min(max(limit, 50), 2000)
    papers = db.get_papers(
        days=days, min_score=min_score, order_by='published', limit=limit
    )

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
                'date': paper['published'][:10],
                'score': paper.get('score', 0),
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
    recent_papers = db.get_papers(limit=5, offset=0, order_by='published')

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
        'recent_papers': recent_papers[:5],
        'freshness': stats.get('freshness', {}),
    }

    return jsonify(analytics)


@app.route('/api/export', methods=['GET'])
def export_data():
    """导出数据（默认带 limit，避免 OOM）"""
    fmt = request.args.get('format', 'json')
    min_score = request.args.get('min_score', type=int, default=0)
    days = request.args.get('days', type=int)
    limit = request.args.get('limit', type=int, default=1000)
    limit = min(max(limit, 1), 5000)

    if fmt == 'json':
        papers = db.get_papers(
            min_score=min_score, days=days, order_by='rank', limit=limit
        )
        stats = db.get_statistics()
        return jsonify({'papers': papers, 'stats': stats, 'exported': len(papers)})
    elif fmt == 'markdown':
        papers = db.get_papers(
            min_score=min_score, days=days, order_by='published', limit=limit
        )
        md_content = "# 论文收集清单\n\n"
        for paper in papers:
            md_content += f"## {paper['title']}\n"
            md_content += f"- Score: {paper.get('score', 0)}\n"
            md_content += f"- Rank: {paper.get('rank_score', 0)}\n"
            md_content += f"- Status: {paper.get('status', 'todo')}\n"
            md_content += f"- ArXiv: {paper.get('arxiv_url', 'N/A')}\n"
            md_content += f"- GitHub: {paper.get('github_url', 'N/A')}\n"
            md_content += f"- Date: {paper.get('published', 'N/A')}\n\n"
        return md_content, 200, {'Content-Type': 'text/markdown; charset=utf-8'}
    else:
        return jsonify({'error': 'Invalid format'}), 400


@app.route('/api/calculate-scores', methods=['POST'])
def calculate_scores():
    """计算所有论文的分数"""
    collector = _collector()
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
    collector = _collector()
    data = request.json or {}
    year_month = data.get('year_month')

    if not year_month:
        return jsonify({'error': 'year_month required (format: 2025-01)'}), 400

    try:
        if not hasattr(collector, 'collect_month_from_huggingface'):
            return jsonify({
                'success': False,
                'error': 'HuggingFace monthly collector not available'
            }), 501

        new_papers = collector.collect_month_from_huggingface(year_month)
        result = _ingest_papers(new_papers)

        return jsonify({
            'success': True,
            'year_month': year_month,
            'collected': result['collected'],
            'added': result['added'],
            'skipped': result['skipped'],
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
    """分析GitHub仓库并写入 github_info 表"""
    try:
        from paper_analyzer import PaperAnalyzer
        data = request.json or {}
        github_url = data.get('github_url')

        paper = db.get_paper_by_id(paper_id)
        if not paper:
            return jsonify({'success': False, 'message': 'Paper not found'}), 404

        if not github_url:
            github_url = paper.get('github_url')

        if not github_url:
            return jsonify({
                'success': False,
                'message': 'GitHub URL not found'
            }), 400

        analyzer = PaperAnalyzer(db=db)
        github_info = analyzer.analyze_github_repo(github_url)
        if not github_info:
            return jsonify({
                'success': False,
                'message': 'Failed to fetch GitHub repository'
            }), 502

        db.save_github_info(paper_id, github_info)
        return jsonify({
            'success': True,
            'message': 'GitHub repository analyzed successfully',
            'data': github_info
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500


# ── Phase 2: 策展 ──────────────────────────────────────────

@app.route('/api/papers/<paper_id>/weekly-pick', methods=['POST'])
def toggle_weekly_pick(paper_id):
    data = request.json or {}
    week = data.get('week')
    result = db.toggle_weekly_pick(paper_id, week)
    if result is None:
        return jsonify({'error': 'Paper not found'}), 404
    # 入选后刷新 rank
    paper = db.get_paper_by_id(paper_id)
    if paper:
        from ranking import compute_rank_score
        db.update_rank_score(paper_id, compute_rank_score(paper))
    return jsonify({
        'success': True,
        'is_weekly_pick': result,
        'week': db.current_iso_week() if result else None,
    })


@app.route('/api/papers/<paper_id>/structured-notes', methods=['PUT', 'GET'])
def structured_notes(paper_id):
    if request.method == 'GET':
        paper = db.get_paper_by_id(paper_id)
        if not paper:
            return jsonify({'error': 'Paper not found'}), 404
        return jsonify({
            'paper_id': paper_id,
            'structured_notes': paper.get('structured_notes') or {},
            'relevance': paper.get('relevance'),
        })
    data = request.json or {}
    notes = data.get('structured_notes') or data
    # 规范化字段
    payload = {
        'claim': notes.get('claim', ''),
        'methods': notes.get('methods') or [],
        'evidence': notes.get('evidence', ''),
        'relevance': notes.get('relevance', 'medium'),
        'action': notes.get('action', ''),
        'updated_at': datetime.utcnow().isoformat() + 'Z',
    }
    if not db.set_structured_notes(paper_id, payload):
        return jsonify({'error': 'Paper not found'}), 404
    return jsonify({'success': True, 'structured_notes': payload})


@app.route('/api/papers/<paper_id>/feedback', methods=['POST'])
def set_feedback(paper_id):
    data = request.json or {}
    fb = data.get('feedback')  # useful | not_useful | null
    if fb == '':
        fb = None
    if not db.set_feedback(paper_id, fb):
        return jsonify({'error': 'Invalid feedback or paper not found'}), 400
    paper = db.get_paper_by_id(paper_id)
    if paper:
        from ranking import compute_rank_score
        db.update_rank_score(paper_id, compute_rank_score(paper))
    return jsonify({'success': True, 'feedback': fb})


@app.route('/api/weekly-picks', methods=['GET'])
def weekly_picks():
    week = request.args.get('week') or db.current_iso_week()
    papers = db.get_papers(weekly_pick=True, week=week, order_by='rank', limit=100)
    # 若本周为空，回退全部入选
    if not papers:
        papers = db.get_papers(weekly_pick=True, order_by='rank', limit=100)
    return jsonify({
        'week': week,
        'papers': papers,
        'count': len(papers),
        'curation': db.get_curation_stats(),
    })


@app.route('/api/curation/stats', methods=['GET'])
def curation_stats():
    return jsonify(db.get_curation_stats())


@app.route('/api/curation/suggest', methods=['GET'])
def curation_suggest():
    limit = request.args.get('limit', type=int, default=10)
    days = request.args.get('days', type=int, default=14)
    return jsonify({
        'candidates': db.suggest_weekly_candidates(limit=limit, days=days),
        'week': db.current_iso_week(),
    })


# ── Phase 3: 分析 ──────────────────────────────────────────

@app.route('/api/llm/status', methods=['GET'])
def api_llm_status():
    from llm_analyzer import llm_status
    return jsonify(llm_status())


@app.route('/api/papers/<paper_id>/analyze', methods=['POST'])
def analyze_paper_endpoint(paper_id):
    """L1/L2 结构化分析 → 存 DB；可选 apply_to_notes"""
    from llm_analyzer import analyze_paper, llm_status
    paper = db.get_paper_by_id(paper_id)
    if not paper:
        return jsonify({'error': 'Paper not found'}), 404
    data = request.json or {}
    level = (data.get('level') or 'L1').upper()
    force_rule = bool(data.get('force_rule'))
    apply_notes = data.get('apply_to_notes', True)
    analysis = analyze_paper(paper, level=level, force_rule=force_rule)
    db.save_analysis(paper_id, level, analysis)
    if apply_notes:
        notes = {
            'claim': analysis.get('claim', ''),
            'methods': analysis.get('methods') or [],
            'evidence': '; '.join(analysis.get('evidence') or [])
            if isinstance(analysis.get('evidence'), list)
            else (analysis.get('evidence') or ''),
            'relevance': analysis.get('relevance', 'medium'),
            'action': analysis.get('action', ''),
            'from_analysis': level,
            'summary_zh': analysis.get('summary_zh', ''),
        }
        db.set_structured_notes(paper_id, notes)
    return jsonify({
        'success': True,
        'level': level,
        'analysis': analysis,
        'llm_status': llm_status(),
        'applied_to_notes': bool(apply_notes),
    })


@app.route('/api/papers/<paper_id>/analysis', methods=['GET'])
def get_paper_analysis(paper_id):
    level = request.args.get('level', 'L1').upper()
    # 论文不存在 → 404；无分析内容 → 200 + has_analysis=false（便于前端）
    if not db.get_paper_by_id(paper_id):
        return jsonify({'has_analysis': False, 'error': 'Paper not found', 'level': level}), 404
    row = db.get_analysis(paper_id, level)
    if not row:
        return jsonify({'has_analysis': False, 'level': level, 'content': None})
    return jsonify({'has_analysis': True, **row})


@app.route('/api/batch/analyze', methods=['POST'])
def batch_analyze():
    """批量分析：weekly_picks | high_score"""
    from llm_analyzer import analyze_paper, llm_status
    data = request.json or {}
    limit = int(data.get('limit', 10))
    min_score = int(data.get('min_score', 85))
    level = (data.get('level') or 'L1').upper()
    mode = data.get('mode', 'high_score')  # high_score | weekly_picks
    force_rule = bool(data.get('force_rule'))
    apply_notes = data.get('apply_to_notes', True)

    if mode == 'weekly_picks':
        week = data.get('week') or db.current_iso_week()
        papers = db.get_papers(
            weekly_pick=True, week=week, order_by='rank', limit=limit
        )
        if not papers:
            papers = db.get_papers(weekly_pick=True, order_by='rank', limit=limit)
    else:
        papers = db.get_papers(
            min_score=min_score, has_github=True, order_by='rank', limit=limit
        )

    results = []
    for p in papers:
        analysis = analyze_paper(p, level=level, force_rule=force_rule)
        db.save_analysis(p['id'], level, analysis)
        if apply_notes:
            notes = {
                'claim': analysis.get('claim', ''),
                'methods': analysis.get('methods') or [],
                'evidence': '; '.join(analysis.get('evidence') or [])
                if isinstance(analysis.get('evidence'), list)
                else (analysis.get('evidence') or ''),
                'relevance': analysis.get('relevance', 'medium'),
                'action': analysis.get('action', ''),
                'from_analysis': level,
                'summary_zh': analysis.get('summary_zh', ''),
            }
            db.set_structured_notes(p['id'], notes)
        results.append({
            'id': p['id'],
            'title': p.get('title', '')[:80],
            'source': analysis.get('source'),
            'relevance': analysis.get('relevance'),
            'action': analysis.get('action'),
        })
    return jsonify({
        'success': True,
        'mode': mode,
        'count': len(results),
        'results': results,
        'llm_status': llm_status(),
    })


# ── Phase 4: 排序 ──────────────────────────────────────────

@app.route('/api/rank/recompute', methods=['POST'])
def recompute_ranks():
    n = db.recompute_all_rank_scores()
    return jsonify({'success': True, 'updated': n})


@app.route('/api/maintenance/cleanup-github', methods=['POST'])
def maintenance_cleanup_github():
    """清洗 GitHub URL 尾随标点"""
    n = db.cleanup_github_urls()
    return jsonify({'success': True, 'updated': n})


@app.route('/api/maintenance/merge-versions', methods=['POST'])
def maintenance_merge_versions():
    """合并 arXiv 版本重复 id"""
    result = db.merge_version_duplicates()
    # 合并后重算 rank
    ranks = db.recompute_all_rank_scores()
    result['ranks_updated'] = ranks
    return jsonify({'success': True, **result})


@app.route('/api/papers/<paper_id>/related', methods=['GET'])
def related_papers(paper_id):
    limit = request.args.get('limit', type=int, default=8)
    limit = min(max(limit, 1), 20)
    items = db.find_related_papers(paper_id, limit=limit)
    return jsonify({
        'paper_id': paper_id,
        'related': items,
        'count': len(items),
    })


@app.route('/api/interest', methods=['GET', 'POST'])
def interest_profile():
    """GET 兴趣画像；POST 重建权重并可选全库重算 rank"""
    if request.method == 'GET':
        return jsonify(db.get_interest_profile())
    data = request.json or {}
    weights = db.rebuild_category_weights()
    recompute = data.get('recompute_ranks', True)
    n = db.recompute_all_rank_scores() if recompute else 0
    return jsonify({
        'success': True,
        'category_weights': weights,
        'ranks_updated': n,
        'profile': db.get_interest_profile(),
    })


# ── Phase 5: 周报 / watchlist ──────────────────────────────

@app.route('/api/digest/weekly', methods=['GET'])
def weekly_digest():
    """导出本周入选 Markdown"""
    week = request.args.get('week') or db.current_iso_week()
    fmt = request.args.get('format', 'markdown')
    papers = db.get_papers(weekly_pick=True, week=week, order_by='rank', limit=50)
    if not papers:
        papers = db.get_papers(weekly_pick=True, order_by='rank', limit=50)
    if not papers:
        # 无入选时用建议候选
        papers = db.suggest_weekly_candidates(10)

    if fmt == 'json':
        return jsonify({'week': week, 'papers': papers, 'count': len(papers)})

    lines = [
        f"# 本周 AI 论文简报 ({week})",
        "",
        f"生成时间: {datetime.utcnow().isoformat()}Z",
        f"篇数: {len(papers)}",
        "",
    ]
    for i, p in enumerate(papers, 1):
        lines.append(f"## {i}. {p.get('title', '')}")
        lines.append(f"- 分数: {p.get('score')} | Rank: {p.get('rank_score')} | 类别: {p.get('primary_category')}")
        lines.append(f"- 发布: {str(p.get('published', ''))[:10]}")
        lines.append(f"- arXiv: {p.get('arxiv_url') or 'N/A'}")
        if p.get('github_url'):
            lines.append(f"- GitHub: {p.get('github_url')}")
        sn = p.get('structured_notes') or {}
        if sn.get('claim'):
            lines.append(f"- Claim: {sn.get('claim')}")
        if sn.get('relevance'):
            lines.append(f"- 相关性: {sn.get('relevance')}")
        analysis = db.get_analysis(p['id'], 'L1')
        if analysis and isinstance(analysis.get('content'), dict):
            c = analysis['content']
            lines.append(f"- 快评: {c.get('claim', '')[:200]}")
        lines.append("")
    md = "\n".join(lines)
    return md, 200, {'Content-Type': 'text/markdown; charset=utf-8'}


@app.route('/api/watchlist', methods=['GET', 'POST'])
def watchlist_api():
    if request.method == 'GET':
        return jsonify({'items': db.list_watchlist()})
    data = request.json or {}
    kind = data.get('kind', 'keyword')
    value = data.get('value', '').strip()
    if not value:
        return jsonify({'error': 'value required'}), 400
    db.add_watchlist_item(kind, value, data.get('note', ''))
    return jsonify({'success': True, 'items': db.list_watchlist()})


@app.route('/api/watchlist/<int:item_id>', methods=['DELETE'])
def watchlist_delete(item_id):
    ok = db.delete_watchlist_item(item_id)
    return jsonify({'success': ok})


@app.route('/static/<path:filename>')
def serve_static(filename):
    """提供静态文件"""
    return send_from_directory('static', filename)


@app.route('/analysis_reports/<path:filename>')
def serve_analysis(filename):
    """提供分析报告文件"""
    return send_from_directory('analysis_reports', filename)


@app.route('/docs/guides/<path:filename>')
def serve_guides(filename):
    return send_from_directory('docs/guides', filename)


if __name__ == '__main__':
    debug_mode = os.environ.get('FLASK_DEBUG', '0') == '1'
    port = int(os.environ.get('PORT', '5002'))
    print("Starting Paper API Server...")
    print(f"Access the website at: http://localhost:{port}")
    print("API: /api/weekly-picks | /api/papers/<id>/analyze | /api/digest/weekly | /api/rank/recompute")
    app.run(host='0.0.0.0', port=port, debug=debug_mode)

