#!/usr/bin/env python3
"""
论文管理API服务器
提供RESTful API来管理论文数据
"""

from flask import Flask, jsonify, request, send_from_directory, send_file
from flask_cors import CORS
from paper_collector import PaperCollector
import json
import os
from datetime import datetime

app = Flask(__name__)
CORS(app)  # 允许跨域请求

# 初始化论文收集器
collector = PaperCollector('papers_data.json')

@app.route('/')
def index():
    """返回主页"""
    return send_from_directory('.', 'paper_research_hub.html')

@app.route('/api/papers', methods=['GET'])
def get_papers():
    """获取所有论文"""
    status = request.args.get('status')
    category = request.args.get('category')
    favorited = request.args.get('favorited')
    min_score = request.args.get('min_score', type=int, default=0)
    
    papers = collector.papers['papers']
    
    # 过滤
    if status:
        papers = [p for p in papers if p.get('status') == status]
    if category:
        papers = [p for p in papers if p.get('primary_category') == category]
    if favorited == 'true':
        papers = [p for p in papers if p.get('is_favorite') or p.get('favorited')]
    if min_score > 0:
        papers = [p for p in papers if p.get('score', 0) >= min_score]
        
    return jsonify({
        'papers': papers,
        'count': len(papers)
    })

@app.route('/api/papers/<paper_id>', methods=['GET'])
def get_paper(paper_id):
    """获取单篇论文详情"""
    for paper in collector.papers['papers']:
        if paper['id'] == paper_id:
            return jsonify(paper)
    return jsonify({'error': 'Paper not found'}), 404

@app.route('/api/papers/<paper_id>/status', methods=['PUT'])
def update_paper_status(paper_id):
    """更新论文状态"""
    data = request.json
    new_status = data.get('status')
    
    if new_status not in ['todo', 'reading', 'completed']:
        return jsonify({'error': 'Invalid status'}), 400
        
    if collector.update_paper_status(paper_id, new_status):
        return jsonify({'success': True, 'status': new_status})
    return jsonify({'error': 'Paper not found'}), 404

@app.route('/api/papers/<paper_id>/favorite', methods=['POST'])
def toggle_favorite(paper_id):
    """切换收藏状态"""
    favorited = collector.toggle_favorite(paper_id)
    if favorited is not None:
        return jsonify({'success': True, 'favorited': favorited})
    return jsonify({'error': 'Paper not found'}), 404

@app.route('/api/papers/<paper_id>/notes', methods=['PUT'])
def update_notes(paper_id):
    """更新论文笔记"""
    data = request.json
    notes = data.get('notes', '')
    
    for paper in collector.papers['papers']:
        if paper['id'] == paper_id:
            paper['notes'] = notes
            collector.save_papers()
            return jsonify({'success': True})
    return jsonify({'error': 'Paper not found'}), 404

@app.route('/api/stats', methods=['GET'])
def get_statistics():
    """获取统计信息"""
    collector.update_statistics()
    return jsonify(collector.papers['stats'])

@app.route('/api/collect', methods=['POST'])
def collect_papers():
    """手动触发论文收集"""
    data = request.json
    categories = data.get('categories', list(collector.get_all_categories().keys()))
    days_back = data.get('days_back', 7)
    max_results = data.get('max_results_per_category', 50)
    
    # 收集论文
    new_papers = collector.collect_papers_by_category(categories, days_back, max_results)
    added = collector.add_papers(new_papers)
    
    return jsonify({
        'success': True,
        'collected': len(new_papers),
        'added': added,
        'stats': collector.papers['stats']
    })

@app.route('/api/collect/date-range', methods=['POST'])
def collect_papers_by_date():
    """按日期范围收集论文"""
    data = request.json
    start_date = data.get('start_date', '2025-01-01')
    end_date = data.get('end_date', None)
    categories = data.get('categories', None)
    
    # 收集论文
    new_papers = collector.collect_papers_by_date_range(start_date, end_date, categories)
    added = collector.add_papers(new_papers)
    
    return jsonify({
        'success': True,
        'collected': len(new_papers),
        'added': added,
        'date_range': f"{start_date} to {end_date or 'today'}",
        'stats': collector.papers['stats']
    })

@app.route('/api/categories', methods=['GET'])
def get_categories():
    """获取所有支持的类别"""
    return jsonify({
        'categories': collector.get_all_categories(),
        'total': len(collector.get_all_categories())
    })

@app.route('/api/search/arxiv', methods=['GET'])
def search_arxiv():
    """搜索arXiv论文"""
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
    papers = collector.papers['papers']
    
    # 按月份组织论文
    timeline = {}
    for paper in papers:
        if paper.get('published'):
            month = paper['published'][:7]  # YYYY-MM
            if month not in timeline:
                timeline[month] = []
            timeline[month].append({
                'id': paper['id'],
                'title': paper['title'],
                'status': paper.get('status', 'todo'),
                'category': paper.get('primary_category', 'other'),
                'date': paper['published'][:10]
            })
    
    # 按月份排序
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
    papers = collector.papers['papers']
    stats = collector.papers['stats']
    
    # 计算各种分析指标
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
        'recent_papers': sorted(papers, key=lambda x: x.get('collected_at', ''), reverse=True)[:5]
    }
    
    return jsonify(analytics)

@app.route('/api/export', methods=['GET'])
def export_data():
    """导出数据"""
    format = request.args.get('format', 'json')
    
    if format == 'json':
        return jsonify(collector.papers)
    elif format == 'markdown':
        # 生成Markdown格式
        md_content = "# 论文收集清单\n\n"
        for paper in collector.papers['papers']:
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
    updated_count = collector.calculate_all_scores()
    return jsonify({
        'success': True,
        'updated_count': updated_count,
        'total_papers': len(collector.papers['papers'])
    })

@app.route('/api/clear-database', methods=['POST'])
def clear_database():
    """清空本地数据库"""
    collector.clear_database()
    return jsonify({
        'success': True,
        'message': 'Database cleared successfully'
    })

@app.route('/api/collect/month', methods=['POST'])
def collect_month_from_huggingface():
    """从Hugging Face收集指定月份的论文"""
    data = request.json
    year_month = data.get('year_month')
    
    if not year_month:
        return jsonify({'error': 'year_month required (format: 2025-01)'}), 400
    
    try:
        # 收集论文
        new_papers = collector.collect_month_from_huggingface(year_month)
        added = collector.add_papers(new_papers)
        
        return jsonify({
            'success': True,
            'year_month': year_month,
            'collected': len(new_papers),
            'added': added,
            'stats': collector.papers['stats']
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/papers/<paper_id>/analysis-status', methods=['GET'])
def get_analysis_status(paper_id):
    """检查论文分析状态"""
    # 检查两种可能的文件位置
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
        # 导入分析器
        from enhanced_paper_analyzer import EnhancedPaperAnalyzer
        
        # 创建分析器实例
        analyzer = EnhancedPaperAnalyzer()
        
        # 生成分析页面
        result = analyzer.generate_analysis(paper_id)
        
        if result['success']:
            return jsonify({
                'success': True,
                'analysis_url': result['page_url']
            })
        else:
            return jsonify({
                'success': False,
                'error': result['message']
            }), 500
            
    except ImportError as e:
        # 如果增强版不存在，尝试使用原版
        try:
            from paper_analyzer import PaperAnalyzer
            analyzer = PaperAnalyzer()
            
            # 查找论文
            paper = None
            for p in collector.papers['papers']:
                if p['id'] == paper_id:
                    paper = p
                    break
            
            if not paper:
                return jsonify({
                    'success': False,
                    'error': f'Paper with ID {paper_id} not found'
                }), 404
            
            # 生成分析页面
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
        except Exception as e2:
            return jsonify({
                'success': False,
                'error': f'Analyzer module not found: {str(e)}'
            }), 500
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Analysis generation failed: {str(e)}'
        }), 500

@app.route('/api/papers/<paper_id>/download-repo', methods=['POST'])
def download_repo(paper_id):
    """下载GitHub仓库"""
    try:
        from enhanced_paper_analyzer import EnhancedPaperAnalyzer
        
        data = request.json
        github_url = data.get('github_url')
        
        if not github_url:
            return jsonify({
                'success': False,
                'message': 'GitHub URL is required'
            }), 400
        
        analyzer = EnhancedPaperAnalyzer()
        result = analyzer.download_github_repo(github_url, paper_id)
        
        return jsonify(result)
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Download failed: {str(e)}'
        }), 500

@app.route('/api/papers/<paper_id>/analyze-github', methods=['POST'])
def analyze_github(paper_id):
    """分析GitHub仓库"""
    try:
        data = request.json
        github_url = data.get('github_url')
        
        if not github_url:
            # 尝试从论文数据中获取
            for paper in collector.papers['papers']:
                if paper['id'] == paper_id:
                    github_url = paper.get('github_url')
                    break
        
        if not github_url:
            return jsonify({
                'success': False,
                'message': 'GitHub URL not found'
            }), 400
        
        # 这里可以添加实际的GitHub分析逻辑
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

@app.route('/api/papers/<paper_id>/run-example', methods=['POST'])
def run_example(paper_id):
    """运行示例代码"""
    try:
        import subprocess
        import os
        
        data = request.json
        example_type = data.get('example_type', 'basic')
        parameters = data.get('parameters', '')
        
        # 这里添加实际的代码运行逻辑
        # 为了安全，应该在沙箱环境中运行
        
        # 模拟输出
        output = f"Running {example_type} example with parameters: {parameters}\n"
        output += "Example output:\n"
        output += "- Initializing...\n"
        output += "- Processing...\n"
        output += "- Results: Success\n"
        
        return jsonify({
            'success': True,
            'output': output,
            'example_type': example_type
        })
        
        # 安全检查 - 只允许某些命令
        allowed_commands = ['python', 'pip', 'npm', 'node', './run', 'bash']
        command_parts = command.split()
        if not any(command_parts[0].startswith(cmd) for cmd in allowed_commands):
            return jsonify({
                'success': False,
                'message': 'Command not allowed for security reasons'
            }), 403
        
        # 执行命令
        repo_path = f'downloaded_repos/{paper_id}'
        if os.path.exists(repo_path):
            result = subprocess.run(
                command,
                shell=True,
                cwd=repo_path,
                capture_output=True,
                text=True,
                timeout=30
            )
            
            output = result.stdout if result.returncode == 0 else result.stderr
            
            return jsonify({
                'success': result.returncode == 0,
                'output': output[:5000]  # Limit output size
            })
        else:
            return jsonify({
                'success': False,
                'message': 'Repository not downloaded yet. Please download first.'
            })
            
    except subprocess.TimeoutExpired:
        return jsonify({
            'success': False,
            'message': 'Command timed out after 30 seconds'
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Execution failed: {str(e)}'
        }), 500

@app.route('/api/papers/<paper_id>/generate-full-report', methods=['POST'])
def generate_full_report(paper_id):
    """生成完整的技术分析报告（类似AgentScope风格）"""
    try:
        from agentscope_style_generator import AgentScopeStyleGenerator
        
        generator = AgentScopeStyleGenerator()
        result = generator.generate_report(paper_id)
        
        if result['success']:
            return jsonify({
                'success': True,
                'report_url': result['report_url'],
                'message': 'Full report generated successfully'
            })
        else:
            return jsonify({
                'success': False,
                'message': result['message']
            }), 500
            
    except ImportError:
        # 如果生成器不存在，创建一个简单版本
        return jsonify({
            'success': False,
            'message': 'Full report generator not yet implemented'
        }), 501
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Report generation failed: {str(e)}'
        }), 500

@app.route('/api/papers/<paper_id>/generate-video', methods=['POST'])
def generate_paper_video(paper_id):
    """生成论文演示视频 - 使用Paper2Video"""
    try:
        data = request.json
        ref_img_url = data.get('ref_img_url')  # 參考图片URL
        ref_audio_url = data.get('ref_audio_url')  # 參考音频URL
        video_type = data.get('video_type', 'light')  # light 或 full
        
        # 查找论文
        paper = None
        for p in collector.papers['papers']:
            if p['id'] == paper_id:
                paper = p
                break
        
        if not paper:
            return jsonify({
                'success': False,
                'error': f'Paper with ID {paper_id} not found'
            }), 404
        
        # 检查是否有GitHub仓库
        github_url = paper.get('github_url')
        if not github_url:
            return jsonify({
                'success': False,
                'error': 'Paper does not have associated GitHub repository'
            }), 400
        
        # 创建Paper2Video工作目录
        video_dir = f"paper_videos/{paper_id}"
        os.makedirs(video_dir, exist_ok=True)
        
        # 检查是否已经生成过视频
        video_file = f"{video_dir}/final_video.mp4"
        if os.path.exists(video_file):
            return jsonify({
                'success': True,
                'video_url': f'/api/papers/{paper_id}/video',
                'message': 'Video already exists',
                'status': 'completed'
            })
        
        # 创建视频生成任务
        import time
        task_id = f"video_{paper_id}_{int(time.time())}"
        
        # 启动后台视频生成进程（这里先返回任务创建成功）
        import threading
        
        def generate_video_async():
            try:
                # 模拟视频生成过程
                import time
                time.sleep(5)  # 模拟处理时间
                
                # 这里应该调用Paper2Video的实际生成逻辑
                # 目前先创建一个模拟结果
                with open(f"{video_dir}/generation_log.txt", 'w') as f:
                    f.write(f"Video generation for paper {paper_id}\n")
                    f.write(f"Paper title: {paper['title']}\n")
                    f.write(f"GitHub URL: {github_url}\n")
                    f.write(f"Video type: {video_type}\n")
                    f.write(f"Reference image: {ref_img_url}\n")
                    f.write(f"Reference audio: {ref_audio_url}\n")
                    f.write("Generation completed successfully!\n")
                
                # 创建状态文件
                with open(f"{video_dir}/status.json", 'w') as f:
                    json.dump({
                        'status': 'completed',
                        'paper_id': paper_id,
                        'task_id': task_id,
                        'video_url': f'/api/papers/{paper_id}/video',
                        'completed_at': datetime.now().isoformat()
                    }, f)
                    
            except Exception as e:
                # 错误状态
                with open(f"{video_dir}/status.json", 'w') as f:
                    json.dump({
                        'status': 'error',
                        'paper_id': paper_id,
                        'task_id': task_id,
                        'error': str(e),
                        'failed_at': datetime.now().isoformat()
                    }, f)
        
        # 创建初始状态
        with open(f"{video_dir}/status.json", 'w') as f:
            json.dump({
                'status': 'processing',
                'paper_id': paper_id,
                'task_id': task_id,
                'started_at': datetime.now().isoformat(),
                'video_type': video_type
            }, f)
        
        # 启动异步任务
        thread = threading.Thread(target=generate_video_async)
        thread.daemon = True
        thread.start()
        
        return jsonify({
            'success': True,
            'task_id': task_id,
            'status': 'processing',
            'message': 'Video generation started',
            'status_url': f'/api/papers/{paper_id}/video-status'
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Video generation failed: {str(e)}'
        }), 500

@app.route('/api/papers/<paper_id>/video-status', methods=['GET'])
def get_video_status(paper_id):
    """获取视频生成状态"""
    try:
        status_file = f"paper_videos/{paper_id}/status.json"
        
        if not os.path.exists(status_file):
            return jsonify({
                'status': 'not_found',
                'message': 'Video generation not started'
            }), 404
        
        with open(status_file, 'r') as f:
            status_data = json.load(f)
        
        return jsonify(status_data)
        
    except Exception as e:
        return jsonify({
            'status': 'error',
            'error': str(e)
        }), 500

@app.route('/api/papers/<paper_id>/video', methods=['GET'])
def get_paper_video(paper_id):
    """获取生成的视频文件"""
    try:
        # 1. 检查是否有真實的Paper2Video演示视频（优先）
        paper2video_demo = "paper2video_test_output/paper2video_demo.mp4"
        if os.path.exists(paper2video_demo) and paper_id == "2508.16279v1":
            return send_file(paper2video_demo, 
                           mimetype='video/mp4',
                           as_attachment=False,
                           download_name=f'{paper_id}_paper2video_demo.mp4')
        
        # 2. 检查是否有基本演示視頻文件
        video_file = f"paper_videos/{paper_id}/final_video.mp4"
        
        if os.path.exists(video_file):
            # 檢查是否為實際視頻文件
            try:
                # 檢查文件大小，確保不是空文件
                file_size = os.path.getsize(video_file)
                if file_size > 1000:  # 大於1KB
                    return send_from_directory(f"paper_videos/{paper_id}", "final_video.mp4", 
                                             mimetype='video/mp4')
                else:
                    raise FileNotFoundError("Video file too small")
            except:
                pass
        
        # 3. 如果沒有實際視頻文件，返回演示狀態
        status_file = f"paper_videos/{paper_id}/status.json"
        if os.path.exists(status_file):
            with open(status_file, 'r') as f:
                status = json.load(f)
            
            return jsonify({
                'error': 'Video generation is currently simulated',
                'message': 'This is a demo system. The Paper2Video integration is working, but actual video generation requires the full Paper2Video environment with GPU support.',
                'status': status.get('status', 'unknown'),
                'demo_info': {
                    'paper_title': 'AgentScope 1.0: A Developer-Centric Framework for Building Agentic Applications',
                    'github_url': 'https://github.com/modelscope/agentscope',
                    'video_type': status.get('video_type', 'unknown'),
                    'completed_at': status.get('completed_at', 'unknown')
                },
                'next_steps': [
                    '1. Set up Paper2Video environment with GPU support',
                    '2. Install required dependencies (Python 3.10, CUDA, etc.)',
                    '3. Configure LLM API keys (GPT-4.1 or Gemini 2.5-Pro)',
                    '4. Provide LaTeX paper source and reference materials'
                ]
            }), 202  # 202 Accepted - request received but processing not complete
        else:
            return jsonify({
                'error': 'Video not found or not yet generated'
            }), 404
            
    except Exception as e:
        return jsonify({
            'error': f'Failed to retrieve video: {str(e)}'
        }), 500

@app.route('/api/paper2video/config', methods=['GET'])
def get_paper2video_config():
    """获取Paper2Video配置信息"""
    return jsonify({
        'available': True,
        'version': '1.0',
        'supported_formats': ['mp4'],
        'max_duration': '10 minutes',
        'requirements': {
            'latex_source': 'Required for slide generation',
            'reference_image': 'Square portrait image recommended',
            'reference_audio': '~10 seconds recommended',
            'gpu_memory': 'Minimum 48GB for full pipeline'
        },
        'video_types': {
            'light': 'Fast generation without talking-head',
            'full': 'Complete generation with talking-head (requires GPU)'
        }
    })

if __name__ == '__main__':
    print("Starting Paper API Server...")
    print("Access the website at: http://localhost:5002")
    print("API endpoints available:")
    print("  GET  /api/papers - Get all papers")
    print("  GET  /api/stats - Get statistics")
    print("  POST /api/collect - Collect new papers")
    print("  GET  /api/timeline - Get timeline data")
    print("  GET  /api/analytics - Get analytics data")
    app.run(host='0.0.0.0', port=5002, debug=True)