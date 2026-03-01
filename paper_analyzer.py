#!/usr/bin/env python3
"""
论文分析生成器
自动生成论文的详细分析报告页面
"""

import os
import requests
import json
from datetime import datetime
from html import escape as html_escape
import logging
from jinja2 import Environment, FileSystemLoader

logger = logging.getLogger(__name__)


class PaperAnalyzer:
    def __init__(self, db=None):
        """
        初始化分析器
        Args:
            db: DatabaseManager实例
        """
        self.db = db
        self.analysis_dir = 'analysis_reports'
        if not os.path.exists(self.analysis_dir):
            os.makedirs(self.analysis_dir)

        if not db:
            from database import DatabaseManager
            self.db = DatabaseManager('papers.db')
    
    def has_analysis_page(self, paper_id):
        """检查是否已存在分析页面"""
        filename = f"{paper_id}_analysis.html"
        filepath = os.path.join(self.analysis_dir, filename)
        return os.path.exists(filepath)
    
    def get_analysis_page_url(self, paper_id):
        """获取分析页面URL"""
        return f"/analysis_reports/{paper_id}_analysis.html"
    
    def analyze_github_repo(self, github_url):
        """分析GitHub仓库信息"""
        try:
            # 从GitHub URL提取仓库信息
            parts = github_url.replace('https://github.com/', '').split('/')
            if len(parts) >= 2:
                owner, repo = parts[0], parts[1]
                
                # GitHub API调用（如果有token可以添加）
                api_url = f"https://api.github.com/repos/{owner}/{repo}"
                response = requests.get(api_url, timeout=10)
                
                if response.status_code == 200:
                    repo_data = response.json()
                    
                    # 获取README内容
                    readme_url = f"https://api.github.com/repos/{owner}/{repo}/readme"
                    readme_response = requests.get(readme_url, timeout=10)
                    readme_content = ""
                    if readme_response.status_code == 200:
                        import base64
                        readme_data = readme_response.json()
                        readme_content = base64.b64decode(readme_data['content']).decode('utf-8')
                    
                    return {
                        'name': repo_data.get('name', ''),
                        'description': repo_data.get('description', ''),
                        'language': repo_data.get('language', ''),
                        'stars': repo_data.get('stargazers_count', 0),
                        'forks': repo_data.get('forks_count', 0),
                        'issues': repo_data.get('open_issues_count', 0),
                        'created_at': repo_data.get('created_at', ''),
                        'updated_at': repo_data.get('updated_at', ''),
                        'topics': repo_data.get('topics', []),
                        'license': repo_data.get('license', {}).get('name', ''),
                        'readme': readme_content[:2000],  # 限制长度
                        'owner': owner,
                        'repo_name': repo
                    }
        except Exception as e:
            logger.error(f"GitHub分析错误: {e}")
        
        return None
    
    def generate_analysis_content(self, paper, github_info=None):
        """生成分析内容"""
        title = paper.get('title', '')
        authors = paper.get('authors', [])
        summary = paper.get('summary', '')
        categories = paper.get('categories', [])
        score = paper.get('score', 0)
        arxiv_url = paper.get('arxiv_url', '')
        github_url = paper.get('github_url', '')
        
        # 根据类别生成技术特点
        tech_features = self.generate_tech_features(categories, summary)
        
        # 生成应用场景
        applications = self.generate_applications(summary, github_info)
        
        # 生成技术优势
        advantages = self.generate_advantages(summary, github_info, score)
        
        return {
            'title': title,
            'authors': authors,
            'summary': summary,
            'categories': categories,
            'score': score,
            'arxiv_url': arxiv_url,
            'github_url': github_url,
            'github_info': github_info,
            'tech_features': tech_features,
            'applications': applications,
            'advantages': advantages,
            'generated_at': datetime.now().strftime('%Y年%m月%d日')
        }
    
    def generate_tech_features(self, categories, summary):
        """根据类别和摘要生成技术特点"""
        features = []
        
        # 基于类别的特点
        category_features = {
            'cs.AI': ['人工知能技術', 'インテリジェントシステム', '学習アルゴリズム'],
            'cs.LG': ['機械学習', 'ディープラーニング', 'データ駆動アプローチ'],
            'cs.CL': ['自然言語処理', 'テキスト解析', '言語モデル'],
            'cs.CV': ['コンピュータビジョン', '画像処理', '視覚認識'],
            'cs.IR': ['情報検索', 'ランキングアルゴリズム', '検索最適化']
        }
        
        for cat in categories:
            if cat in category_features:
                features.extend(category_features[cat])
        
        # 基于摘要的特点
        summary_lower = summary.lower()
        if 'transformer' in summary_lower:
            features.append('Transformerアーキテクチャ')
        if 'neural' in summary_lower:
            features.append('ニューラルネットワーク')
        if 'optimization' in summary_lower:
            features.append('最適化手法')
        if 'evaluation' in summary_lower:
            features.append('評価フレームワーク')
        if 'multimodal' in summary_lower:
            features.append('マルチモーダル対応')
        
        return list(set(features))[:6]  # 最多6个特点
    
    def generate_applications(self, summary, github_info):
        """生成应用场景"""
        applications = []
        
        summary_lower = summary.lower()
        
        # 基于摘要内容判断应用场景
        if any(word in summary_lower for word in ['chat', 'conversation', 'dialogue']):
            applications.append('対話システム')
        if any(word in summary_lower for word in ['generation', 'creative', 'synthesis']):
            applications.append('コンテンツ生成')
        if any(word in summary_lower for word in ['analysis', 'classification', 'detection']):
            applications.append('データ分析')
        if any(word in summary_lower for word in ['recommendation', 'ranking', 'search']):
            applications.append('推薦システム')
        if any(word in summary_lower for word in ['robot', 'autonomous', 'control']):
            applications.append('ロボティクス')
        if any(word in summary_lower for word in ['medical', 'healthcare', 'diagnosis']):
            applications.append('医療・ヘルスケア')
        
        # 如果没有识别出应用场景，添加通用场景
        if not applications:
            applications = ['研究開発', 'プロトタイプ構築', 'ベンチマーク評価']
        
        return applications[:4]  # 最多4个应用场景
    
    def generate_advantages(self, summary, github_info, score):
        """生成技术优势"""
        advantages = []
        
        # 基于评分
        if score >= 90:
            advantages.append('業界最高水準の性能')
        elif score >= 80:
            advantages.append('優秀な技術的成果')
        elif score >= 70:
            advantages.append('実用的な技術解決策')
        
        # 基于GitHub信息
        if github_info:
            if github_info.get('stars', 0) > 1000:
                advantages.append('高いコミュニティ支持')
            if github_info.get('language') == 'Python':
                advantages.append('Python実装の利便性')
            if github_info.get('license'):
                advantages.append('オープンソース対応')
        
        # 基于摘要内容
        summary_lower = summary.lower()
        if 'efficient' in summary_lower or 'fast' in summary_lower:
            advantages.append('高効率処理')
        if 'novel' in summary_lower or 'innovative' in summary_lower:
            advantages.append('革新的アプローチ')
        if 'robust' in summary_lower or 'stable' in summary_lower:
            advantages.append('高い安定性')
        if 'scalable' in summary_lower:
            advantages.append('優れた拡張性')
        
        return advantages[:5]  # 最多5个优势
    
    def generate_html_page(self, paper_id, analysis_data):
        """使用Jinja2模板生成HTML分析页面"""
        template_dir = os.path.join(os.path.dirname(__file__), 'templates')
        env = Environment(loader=FileSystemLoader(template_dir), autoescape=True)
        template = env.get_template('analysis_report.html')

        authors = analysis_data.get('authors', [])
        authors_display = ', '.join(authors[:3]) + ('等' if len(authors) > 3 else '')

        return template.render(
            title=analysis_data['title'],
            authors_display=authors_display,
            categories_display=', '.join(analysis_data.get('categories', [])),
            score=int(analysis_data.get('score', 0)),
            generated_at=analysis_data.get('generated_at', ''),
            arxiv_url=analysis_data.get('arxiv_url', ''),
            github_url=analysis_data.get('github_url', ''),
            summary=analysis_data.get('summary', ''),
            tech_features=analysis_data.get('tech_features', []),
            advantages=analysis_data.get('advantages', []),
            applications=analysis_data.get('applications', []),
            github_info=analysis_data.get('github_info'),
            score_description=self.get_score_description(analysis_data.get('score', 0)),
            feature_icons=['⚡', '🔬', '🎯', '🚀', '💎', '🔧'],
            app_icons=['🏢', '🔍', '🎨', '🤖', '📱', '🌐']
        )

    def _generate_html_page_legacy(self, paper_id, analysis_data):
        """[LEGACY] 旧版内联HTML生成 - 保留作为后备"""
        safe_title = html_escape(analysis_data['title'])
        safe_authors = [html_escape(a) for a in analysis_data['authors']]
        safe_summary = html_escape(analysis_data['summary'])
        safe_categories = [html_escape(c) for c in analysis_data['categories']]
        safe_arxiv_url = html_escape(analysis_data.get('arxiv_url', ''))
        safe_github_url = html_escape(analysis_data.get('github_url', ''))

        html_template = f"""<!DOCTYPE html>
<html lang="ja">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{safe_title} - 詳細分析</title>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        
        body {{
            font-family: 'Hiragino Sans', 'Noto Sans JP', Arial, sans-serif;
            line-height: 1.8;
            color: #333;
            background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
            min-height: 100vh;
        }}
        
        .container {{
            max-width: 1200px;
            margin: 0 auto;
            padding: 20px;
            background: white;
            box-shadow: 0 0 30px rgba(0,0,0,0.1);
            border-radius: 15px;
            margin-top: 20px;
            margin-bottom: 20px;
        }}
        
        header {{
            text-align: center;
            padding: 40px 0;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border-radius: 15px;
            margin-bottom: 40px;
        }}
        
        header h1 {{
            font-size: 2.2rem;
            margin-bottom: 15px;
            text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
        }}
        
        .paper-info {{
            background: rgba(255,255,255,0.2);
            padding: 20px;
            border-radius: 10px;
            margin-top: 20px;
        }}
        
        .paper-info p {{
            margin: 8px 0;
            font-size: 1rem;
        }}
        
        .section {{
            margin: 40px 0;
            padding: 30px;
            background: rgba(255,255,255,0.9);
            border-radius: 15px;
            box-shadow: 0 5px 15px rgba(0,0,0,0.08);
        }}
        
        .section h2 {{
            font-size: 1.8rem;
            color: #2c3e50;
            margin-bottom: 25px;
            padding-bottom: 10px;
            border-bottom: 3px solid #3498db;
        }}
        
        .section h3 {{
            font-size: 1.4rem;
            color: #34495e;
            margin: 25px 0 15px 0;
        }}
        
        .feature-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
            gap: 20px;
            margin: 25px 0;
        }}
        
        .feature-card {{
            background: white;
            padding: 25px;
            border-radius: 12px;
            border-left: 4px solid #3498db;
            box-shadow: 0 4px 12px rgba(0,0,0,0.1);
            transition: transform 0.3s ease;
        }}
        
        .feature-card:hover {{
            transform: translateY(-5px);
        }}
        
        .feature-card h4 {{
            color: #2c3e50;
            margin-bottom: 12px;
            font-size: 1.1rem;
        }}
        
        .github-info {{
            background: linear-gradient(135deg, #28a745 0%, #20c997 100%);
            color: white;
            padding: 25px;
            border-radius: 12px;
            margin: 25px 0;
        }}
        
        .github-stats {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
            gap: 15px;
            margin-top: 20px;
        }}
        
        .stat-item {{
            text-align: center;
            padding: 15px;
            background: rgba(255,255,255,0.2);
            border-radius: 8px;
        }}
        
        .stat-number {{
            font-size: 1.5rem;
            font-weight: bold;
            display: block;
        }}
        
        .stat-label {{
            font-size: 0.9rem;
            opacity: 0.9;
        }}
        
        .tag-list {{
            display: flex;
            flex-wrap: wrap;
            gap: 10px;
            margin: 20px 0;
        }}
        
        .tag {{
            background: #3498db;
            color: white;
            padding: 8px 15px;
            border-radius: 20px;
            font-size: 0.9rem;
            font-weight: 500;
        }}
        
        .summary-box {{
            background: #f8f9fa;
            padding: 25px;
            border-radius: 10px;
            border-left: 4px solid #e74c3c;
            margin: 20px 0;
            font-style: italic;
        }}
        
        .back-btn {{
            display: inline-block;
            background: #6c757d;
            color: white;
            padding: 12px 24px;
            text-decoration: none;
            border-radius: 8px;
            margin-bottom: 20px;
            transition: background 0.3s ease;
        }}
        
        .back-btn:hover {{
            background: #5a6268;
        }}
        
        .score-badge {{
            display: inline-block;
            background: linear-gradient(135deg, #f39c12 0%, #e67e22 100%);
            color: white;
            padding: 8px 16px;
            border-radius: 20px;
            font-weight: bold;
            font-size: 1.1rem;
        }}
        
        @media (max-width: 768px) {{
            .container {{
                margin: 10px;
                padding: 15px;
            }}
            
            header h1 {{
                font-size: 1.8rem;
            }}
            
            .feature-grid {{
                grid-template-columns: 1fr;
            }}
        }}
    </style>
</head>
<body>
    <div class="container">
        <a href="javascript:history.back()" class="back-btn">← 論文リストに戻る</a>
        
        <header>
            <h1>{safe_title}</h1>
            <div class="paper-info">
                <p><strong>著者:</strong> {', '.join(safe_authors[:3])}{'等' if len(safe_authors) > 3 else ''}</p>
                <p><strong>カテゴリ:</strong> {', '.join(safe_categories)}</p>
                <p><strong>品質スコア:</strong> <span class="score-badge">{int(analysis_data['score'])}点</span></p>
                <p><strong>分析日:</strong> {html_escape(analysis_data['generated_at'])}</p>
                <p><strong>論文リンク:</strong> <a href="{safe_arxiv_url}" style="color: #fff;" target="_blank">arXiv</a></p>
                {f'<p><strong>GitHub:</strong> <a href="{safe_github_url}" style="color: #fff;" target="_blank">ソースコード</a></p>' if analysis_data['github_url'] else ''}
            </div>
        </header>

        <section class="section">
            <h2>論文概要</h2>
            <div class="summary-box">
                {safe_summary}
            </div>
        </section>

        <section class="section">
            <h2>🔧 技術的特徴</h2>
            <div class="feature-grid">
                {self.generate_feature_cards(analysis_data['tech_features'])}
            </div>
        </section>

        <section class="section">
            <h2>💡 技術的優位性</h2>
            <div class="tag-list">
                {self.generate_advantage_tags(analysis_data['advantages'])}
            </div>
        </section>

        <section class="section">
            <h2>🎯 応用分野</h2>
            <div class="feature-grid">
                {self.generate_application_cards(analysis_data['applications'])}
            </div>
        </section>

        {self.generate_github_section(analysis_data['github_info']) if analysis_data['github_info'] else ''}
        
        <section class="section">
            <h2>📊 研究価値評価</h2>
            <div class="feature-card">
                <h4>総合評価</h4>
                <p>本研究は{analysis_data['score']}点の高評価を獲得しており、{self.get_score_description(analysis_data['score'])}。
                技術的革新性と実用性の両面で優れた成果を示している。</p>
            </div>
        </section>
    </div>
</body>
</html>"""
        
        return html_template
    
    def generate_feature_cards(self, features):
        """生成技术特征卡片HTML"""
        cards = []
        icons = ['⚡', '🔬', '🎯', '🚀', '💎', '🔧']
        
        for i, feature in enumerate(features):
            icon = icons[i % len(icons)]
            cards.append(f"""
                <div class="feature-card">
                    <h4>{icon} {feature}</h4>
                    <p>最新の{feature}技術を活用した高度な実装</p>
                </div>
            """)
        
        return ''.join(cards)
    
    def generate_advantage_tags(self, advantages):
        """生成优势标签HTML"""
        tags = []
        for advantage in advantages:
            tags.append(f'<span class="tag">✨ {advantage}</span>')
        return ''.join(tags)
    
    def generate_application_cards(self, applications):
        """生成应用场景卡片HTML"""
        cards = []
        icons = ['🏢', '🔍', '🎨', '🤖', '📱', '🌐']
        
        for i, app in enumerate(applications):
            icon = icons[i % len(icons)]
            cards.append(f"""
                <div class="feature-card">
                    <h4>{icon} {app}</h4>
                    <p>{app}領域での実装・応用が期待される</p>
                </div>
            """)
        
        return ''.join(cards)
    
    def generate_github_section(self, github_info):
        """生成GitHub信息部分HTML"""
        if not github_info:
            return ""
        
        return f"""
        <section class="section">
            <h2>💻 GitHub リポジトリ情報</h2>
            <div class="github-info">
                <h3>📦 {github_info.get('name', '')}</h3>
                <p>{github_info.get('description', '')}</p>
                
                <div class="github-stats">
                    <div class="stat-item">
                        <span class="stat-number">⭐ {github_info.get('stars', 0)}</span>
                        <span class="stat-label">スター数</span>
                    </div>
                    <div class="stat-item">
                        <span class="stat-number">🔀 {github_info.get('forks', 0)}</span>
                        <span class="stat-label">フォーク数</span>
                    </div>
                    <div class="stat-item">
                        <span class="stat-number">🐛 {github_info.get('issues', 0)}</span>
                        <span class="stat-label">Issue数</span>
                    </div>
                    <div class="stat-item">
                        <span class="stat-number">💻 {github_info.get('language', 'N/A')}</span>
                        <span class="stat-label">主言語</span>
                    </div>
                </div>
                
                {f'<p><strong>📜 ライセンス:</strong> {github_info.get("license", "")}</p>' if github_info.get('license') else ''}
                {f'<p><strong>🏷️ トピック:</strong> {", ".join(github_info.get("topics", []))}</p>' if github_info.get('topics') else ''}
            </div>
        </section>
        """
    
    def get_score_description(self, score):
        """根据分数获取描述"""
        if score >= 90:
            return "非常に優秀な研究成果"
        elif score >= 80:
            return "優秀な研究成果"
        elif score >= 70:
            return "良好な研究成果"
        elif score >= 60:
            return "標準的な研究成果"
        else:
            return "基礎的な研究成果"
    
    def generate_analysis_page(self, paper_id):
        """为指定论文生成分析页面"""
        paper = self.db.get_paper_by_id(paper_id)

        if not paper:
            return False, "论文未找到"

        if not paper.get('github_url'):
            return False, "论文没有GitHub链接"

        if self.has_analysis_page(paper_id):
            return True, self.get_analysis_page_url(paper_id)

        try:
            logger.info(f"正在分析论文: {paper.get('title', '')[:50]}...")

            github_info = None
            if paper.get('github_url'):
                github_info = self.analyze_github_repo(paper['github_url'])

            analysis_data = self.generate_analysis_content(paper, github_info)
            html_content = self.generate_html_page(paper_id, analysis_data)

            filename = f"{paper_id}_analysis.html"
            filepath = os.path.join(self.analysis_dir, filename)

            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(html_content)

            # 记录分析报告到数据库
            self.db.add_analysis_report(paper_id, 'detailed', filepath)

            logger.info(f"分析页面生成完成: {filepath}")
            return True, self.get_analysis_page_url(paper_id)

        except Exception as e:
            logger.error(f"生成分析页面失败: {e}")
            return False, str(e)

if __name__ == '__main__':
    from database import DatabaseManager
    db = DatabaseManager('papers.db')
    analyzer = PaperAnalyzer(db=db)

    test_paper_id = "2508.16279"  # AgentScope
    success, result = analyzer.generate_analysis_page(test_paper_id)

    if success:
        print(f"分析页面生成成功: {result}")
    else:
        print(f"分析页面生成失败: {result}")