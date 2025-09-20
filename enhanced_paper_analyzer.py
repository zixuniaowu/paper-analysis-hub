#!/usr/bin/env python3
"""
Enhanced Paper Analyzer with GitHub code management and example running
"""

import os
import requests
import json
import subprocess
import shutil
from datetime import datetime
from paper_collector import PaperCollector
import base64
import re

class EnhancedPaperAnalyzer:
    def __init__(self):
        self.collector = PaperCollector('papers_data.json')
        self.analysis_dir = 'analysis_reports'
        self.repos_dir = 'downloaded_repos'
        
        # Create necessary directories
        for dir_path in [self.analysis_dir, self.repos_dir]:
            if not os.path.exists(dir_path):
                os.makedirs(dir_path)
    
    def has_analysis_page(self, paper_id):
        """Check if analysis page exists"""
        filename = f"{paper_id}_enhanced.html"
        filepath = os.path.join(self.analysis_dir, filename)
        return os.path.exists(filepath)
    
    def get_analysis_page_url(self, paper_id):
        """Get analysis page URL"""
        return f"/analysis_reports/{paper_id}_enhanced.html"
    
    def download_github_repo(self, github_url, paper_id):
        """Download GitHub repository"""
        try:
            repo_path = os.path.join(self.repos_dir, paper_id)
            
            # Remove existing directory if exists
            if os.path.exists(repo_path):
                shutil.rmtree(repo_path)
            
            # Clone repository
            result = subprocess.run(
                ['git', 'clone', github_url, repo_path],
                capture_output=True,
                text=True,
                timeout=60
            )
            
            if result.returncode == 0:
                return {
                    'success': True,
                    'path': repo_path,
                    'message': 'Repository downloaded successfully'
                }
            else:
                return {
                    'success': False,
                    'message': f'Clone failed: {result.stderr}'
                }
                
        except Exception as e:
            return {
                'success': False,
                'message': f'Download error: {str(e)}'
            }
    
    def analyze_github_repo(self, github_url):
        """Analyze GitHub repository information"""
        try:
            parts = github_url.replace('https://github.com/', '').split('/')
            if len(parts) >= 2:
                owner, repo = parts[0], parts[1]
                
                # GitHub API call
                api_url = f"https://api.github.com/repos/{owner}/{repo}"
                headers = {
                    'Accept': 'application/vnd.github.v3+json',
                    'User-Agent': 'Paper-Analyzer'
                }
                
                response = requests.get(api_url, headers=headers, timeout=10)
                
                if response.status_code == 200:
                    repo_data = response.json()
                    
                    # Get README content
                    readme_url = f"https://api.github.com/repos/{owner}/{repo}/readme"
                    readme_response = requests.get(readme_url, headers=headers, timeout=10)
                    readme_content = ""
                    if readme_response.status_code == 200:
                        readme_data = readme_response.json()
                        readme_content = base64.b64decode(readme_data['content']).decode('utf-8')
                    
                    # Get repository structure
                    contents_url = f"https://api.github.com/repos/{owner}/{repo}/contents"
                    contents_response = requests.get(contents_url, headers=headers, timeout=10)
                    repo_structure = []
                    if contents_response.status_code == 200:
                        contents = contents_response.json()
                        repo_structure = [item['name'] for item in contents[:20]]
                    
                    # Extract example scripts and requirements
                    examples = self.extract_examples(readme_content, repo_structure)
                    requirements = self.extract_requirements(repo_structure)
                    
                    return {
                        'name': repo_data.get('name', ''),
                        'full_name': repo_data.get('full_name', ''),
                        'description': repo_data.get('description', ''),
                        'language': repo_data.get('language', ''),
                        'stars': repo_data.get('stargazers_count', 0),
                        'forks': repo_data.get('forks_count', 0),
                        'issues': repo_data.get('open_issues_count', 0),
                        'created_at': repo_data.get('created_at', ''),
                        'updated_at': repo_data.get('updated_at', ''),
                        'topics': repo_data.get('topics', []),
                        'license': repo_data.get('license', {}).get('name', '') if repo_data.get('license') else '',
                        'readme': readme_content[:3000],
                        'owner': owner,
                        'repo_name': repo,
                        'clone_url': repo_data.get('clone_url', ''),
                        'repo_structure': repo_structure,
                        'examples': examples,
                        'requirements': requirements
                    }
                    
        except Exception as e:
            print(f"GitHub analysis error: {e}")
        
        return None
    
    def extract_examples(self, readme_content, repo_structure):
        """Extract example scripts from README and repo structure"""
        examples = []
        
        # Search for example files in repo structure
        for file in repo_structure:
            if any(keyword in file.lower() for keyword in ['example', 'demo', 'test', 'sample']):
                if file.endswith(('.py', '.sh', '.ipynb')):
                    examples.append({
                        'name': file,
                        'type': 'script',
                        'command': f'python {file}' if file.endswith('.py') else f'./{file}'
                    })
        
        # Extract commands from README
        if readme_content:
            # Look for code blocks with run commands
            code_blocks = re.findall(r'```(?:bash|sh|shell|python)?\n(.*?)```', readme_content, re.DOTALL)
            for block in code_blocks[:5]:  # Limit to first 5 examples
                lines = block.strip().split('\n')
                for line in lines:
                    if any(cmd in line for cmd in ['python', 'pip install', 'npm', './run']):
                        examples.append({
                            'name': f'Command from README',
                            'type': 'command',
                            'command': line.strip()
                        })
                        break
        
        return examples[:10]  # Return max 10 examples
    
    def extract_requirements(self, repo_structure):
        """Extract requirement files from repository"""
        requirements = []
        
        requirement_files = ['requirements.txt', 'setup.py', 'package.json', 
                           'Pipfile', 'environment.yml', 'conda.yaml']
        
        for file in repo_structure:
            if file in requirement_files:
                requirements.append(file)
        
        return requirements
    
    def generate_tech_analysis(self, paper, github_info):
        """Generate technical analysis similar to AgentScope report"""
        
        # Extract key technical components
        tech_components = self.extract_tech_components(paper.get('summary', ''), github_info)
        
        # Generate architecture analysis
        architecture = self.analyze_architecture(paper.get('summary', ''), github_info)
        
        # Generate implementation details
        implementation = self.analyze_implementation(github_info)
        
        # Generate performance metrics
        performance = self.extract_performance_metrics(paper.get('summary', ''))
        
        return {
            'components': tech_components,
            'architecture': architecture,
            'implementation': implementation,
            'performance': performance
        }
    
    def extract_tech_components(self, summary, github_info):
        """Extract technical components from paper"""
        components = []
        
        summary_lower = summary.lower()
        
        # Common AI/ML components
        component_keywords = {
            'transformer': 'Transformerアーキテクチャ',
            'attention': 'アテンション機構',
            'encoder': 'エンコーダモジュール',
            'decoder': 'デコーダモジュール',
            'embedding': '埋め込み層',
            'lstm': 'LSTM層',
            'gru': 'GRU層',
            'cnn': '畳み込みニューラルネットワーク',
            'gan': '敵対的生成ネットワーク',
            'vae': '変分オートエンコーダ',
            'bert': 'BERTモデル',
            'gpt': 'GPTモデル',
            'resnet': 'ResNetアーキテクチャ',
            'optimizer': '最適化器',
            'scheduler': 'スケジューラー'
        }
        
        for keyword, component_name in component_keywords.items():
            if keyword in summary_lower:
                components.append({
                    'name': component_name,
                    'description': f'{component_name}を使用した実装'
                })
        
        # Add components from GitHub structure if available
        if github_info and github_info.get('repo_structure'):
            for file in github_info['repo_structure'][:10]:
                if file.endswith('.py') and not file.startswith('test'):
                    module_name = file.replace('.py', '')
                    components.append({
                        'name': f'{module_name}モジュール',
                        'description': f'コア実装モジュール: {file}'
                    })
        
        return components[:8]  # Return max 8 components
    
    def analyze_architecture(self, summary, github_info):
        """Analyze system architecture"""
        architecture = {
            'type': '',
            'layers': [],
            'flow': ''
        }
        
        summary_lower = summary.lower()
        
        # Determine architecture type
        if 'distributed' in summary_lower:
            architecture['type'] = '分散システムアーキテクチャ'
        elif 'microservice' in summary_lower:
            architecture['type'] = 'マイクロサービスアーキテクチャ'
        elif 'pipeline' in summary_lower:
            architecture['type'] = 'パイプラインアーキテクチャ'
        elif 'modular' in summary_lower:
            architecture['type'] = 'モジュール型アーキテクチャ'
        else:
            architecture['type'] = 'モノリシックアーキテクチャ'
        
        # Define layers
        if 'layer' in summary_lower or 'neural' in summary_lower:
            architecture['layers'] = [
                '入力層',
                '特徴抽出層',
                '処理層',
                '出力層'
            ]
        
        # Define data flow
        architecture['flow'] = 'データ入力 → 前処理 → モデル推論 → 後処理 → 結果出力'
        
        return architecture
    
    def analyze_implementation(self, github_info):
        """Analyze implementation details"""
        implementation = {
            'language': '',
            'frameworks': [],
            'dependencies': []
        }
        
        if github_info:
            implementation['language'] = github_info.get('language', 'Unknown')
            
            # Detect frameworks from topics and files
            topics = github_info.get('topics', [])
            for topic in topics:
                if topic in ['pytorch', 'tensorflow', 'jax', 'keras', 'scikit-learn']:
                    implementation['frameworks'].append(topic.title())
            
            # Add dependencies from requirements
            requirements = github_info.get('requirements', [])
            implementation['dependencies'] = requirements
        
        return implementation
    
    def extract_performance_metrics(self, summary):
        """Extract performance metrics from paper summary"""
        metrics = []
        
        # Look for common metric patterns
        metric_patterns = [
            (r'(\d+\.?\d*)\s*%\s*accuracy', 'Accuracy'),
            (r'(\d+\.?\d*)\s*%\s*precision', 'Precision'),
            (r'(\d+\.?\d*)\s*%\s*recall', 'Recall'),
            (r'f1[\s-]*score[\s:]*(\d+\.?\d*)', 'F1 Score'),
            (r'bleu[\s-]*score[\s:]*(\d+\.?\d*)', 'BLEU Score'),
            (r'perplexity[\s:]*(\d+\.?\d*)', 'Perplexity'),
        ]
        
        summary_lower = summary.lower()
        for pattern, metric_name in metric_patterns:
            matches = re.findall(pattern, summary_lower)
            if matches:
                for match in matches[:1]:  # Take first match only
                    metrics.append({
                        'name': metric_name,
                        'value': match
                    })
        
        # If no metrics found, add placeholder
        if not metrics:
            metrics = [
                {'name': '評価指標', 'value': '論文内で詳細報告'}
            ]
        
        return metrics
    
    def generate_enhanced_html(self, paper_id, paper, github_info, tech_analysis):
        """Generate enhanced HTML analysis page"""
        
        title = paper.get('title', '')
        authors = ', '.join(paper.get('authors', []))
        summary = paper.get('summary', '')
        categories = paper.get('categories', [])
        score = paper.get('score', 0)
        arxiv_url = paper.get('arxiv_url', '')
        github_url = paper.get('github_url', '')
        
        # Generate GitHub section HTML
        github_section = ''
        if github_info:
            examples_html = ''
            if github_info.get('examples'):
                example_items = []
                for ex in github_info['examples']:
                    example_items.append(f'''
                        <div class="example-item">
                            <span class="example-name">{ex['name']}</span>
                            <code class="example-command">{ex['command']}</code>
                            <button class="run-btn" onclick="runExample('{paper_id}', '{ex['command']}')">実行</button>
                        </div>
                    ''')
                examples_html = ''.join(example_items)
            
            github_section = f'''
            <div class="github-section">
                <h2>🔧 GitHub Repository</h2>
                <div class="github-info">
                    <h3>{github_info['full_name']}</h3>
                    <p>{github_info.get('description', '')}</p>
                    <div class="github-stats">
                        <div class="stat-item">
                            <span class="stat-number">⭐ {github_info['stars']}</span>
                            <span class="stat-label">Stars</span>
                        </div>
                        <div class="stat-item">
                            <span class="stat-number">🍴 {github_info['forks']}</span>
                            <span class="stat-label">Forks</span>
                        </div>
                        <div class="stat-item">
                            <span class="stat-number">📝 {github_info['language']}</span>
                            <span class="stat-label">Language</span>
                        </div>
                    </div>
                    
                    <div class="action-buttons">
                        <button class="action-btn download-btn" onclick="downloadRepo('{paper_id}', '{github_url}')">
                            📥 コードをダウンロード
                        </button>
                        <a href="{github_url}" target="_blank" class="action-btn github-link">
                            🔗 GitHubで見る
                        </a>
                    </div>
                    
                    <div id="download-status" class="status-message"></div>
                    
                    {f'''
                    <div class="examples-section">
                        <h3>📚 実行可能な例</h3>
                        <div class="examples-list">
                            {examples_html}
                        </div>
                        <div id="run-output" class="run-output"></div>
                    </div>
                    ''' if examples_html else ''}
                </div>
            </div>
            '''
        
        # Generate technical analysis section
        tech_section = ''
        if tech_analysis:
            components_html = ''
            if tech_analysis['components']:
                comp_items = []
                for comp in tech_analysis['components']:
                    comp_items.append(f'''
                        <div class="component-card">
                            <h4>{comp['name']}</h4>
                            <p>{comp['description']}</p>
                        </div>
                    ''')
                components_html = ''.join(comp_items)
            
            metrics_html = ''
            if tech_analysis['performance']:
                metric_items = []
                for metric in tech_analysis['performance']:
                    metric_items.append(f'''
                        <div class="metric-item">
                            <span class="metric-name">{metric['name']}</span>
                            <span class="metric-value">{metric['value']}</span>
                        </div>
                    ''')
                metrics_html = ''.join(metric_items)
            
            tech_section = f'''
            <div class="section tech-analysis">
                <h2>🔬 技術詳細分析</h2>
                
                <div class="subsection">
                    <h3>アーキテクチャ</h3>
                    <div class="architecture-info">
                        <p><strong>タイプ:</strong> {tech_analysis['architecture']['type']}</p>
                        <p><strong>データフロー:</strong> {tech_analysis['architecture']['flow']}</p>
                    </div>
                </div>
                
                {f'''
                <div class="subsection">
                    <h3>主要コンポーネント</h3>
                    <div class="components-grid">
                        {components_html}
                    </div>
                </div>
                ''' if components_html else ''}
                
                {f'''
                <div class="subsection">
                    <h3>パフォーマンス指標</h3>
                    <div class="metrics-list">
                        {metrics_html}
                    </div>
                </div>
                ''' if metrics_html else ''}
                
                <div class="subsection">
                    <h3>実装詳細</h3>
                    <div class="implementation-info">
                        <p><strong>プログラミング言語:</strong> {tech_analysis['implementation']['language']}</p>
                        <p><strong>フレームワーク:</strong> {', '.join(tech_analysis['implementation']['frameworks']) if tech_analysis['implementation']['frameworks'] else 'N/A'}</p>
                    </div>
                </div>
            </div>
            '''
        
        # Generate full HTML
        html = f'''<!DOCTYPE html>
<html lang="ja">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title} - 詳細技術分析</title>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        
        body {{
            font-family: 'Hiragino Sans', 'Noto Sans JP', -apple-system, BlinkMacSystemFont, sans-serif;
            line-height: 1.8;
            color: #2c3e50;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }}
        
        .container {{
            max-width: 1400px;
            margin: 0 auto;
            background: white;
            border-radius: 20px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
            overflow: hidden;
        }}
        
        header {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 60px 40px;
            text-align: center;
        }}
        
        header h1 {{
            font-size: 2.5rem;
            margin-bottom: 20px;
            text-shadow: 2px 2px 4px rgba(0,0,0,0.2);
        }}
        
        .paper-meta {{
            background: rgba(255,255,255,0.1);
            padding: 20px;
            border-radius: 10px;
            margin-top: 30px;
        }}
        
        .paper-meta p {{
            margin: 10px 0;
            font-size: 1.1rem;
        }}
        
        .score-badge {{
            display: inline-block;
            background: {'#4caf50' if score >= 80 else '#ff9800' if score >= 60 else '#f44336'};
            color: white;
            padding: 8px 20px;
            border-radius: 25px;
            font-weight: bold;
            font-size: 1.2rem;
            margin-left: 10px;
        }}
        
        .main-content {{
            padding: 40px;
        }}
        
        .section {{
            margin: 40px 0;
            padding: 30px;
            background: #f8f9fa;
            border-radius: 15px;
            box-shadow: 0 5px 15px rgba(0,0,0,0.08);
        }}
        
        .section h2 {{
            font-size: 2rem;
            color: #2c3e50;
            margin-bottom: 25px;
            padding-bottom: 15px;
            border-bottom: 3px solid #667eea;
        }}
        
        .section h3 {{
            font-size: 1.5rem;
            color: #34495e;
            margin: 25px 0 15px 0;
        }}
        
        .github-section {{
            background: linear-gradient(135deg, #f8f9fa 0%, #e9ecef 100%);
            border-radius: 15px;
            padding: 30px;
            margin: 40px 0;
        }}
        
        .github-info {{
            background: white;
            padding: 25px;
            border-radius: 10px;
            margin-top: 20px;
        }}
        
        .github-stats {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(120px, 1fr));
            gap: 20px;
            margin: 25px 0;
        }}
        
        .stat-item {{
            text-align: center;
            padding: 15px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border-radius: 10px;
        }}
        
        .stat-number {{
            font-size: 1.8rem;
            font-weight: bold;
            display: block;
        }}
        
        .action-buttons {{
            display: flex;
            gap: 15px;
            margin: 25px 0;
            flex-wrap: wrap;
        }}
        
        .action-btn {{
            padding: 12px 30px;
            border-radius: 8px;
            font-size: 1.1rem;
            font-weight: 500;
            border: none;
            cursor: pointer;
            transition: all 0.3s ease;
            text-decoration: none;
            display: inline-block;
        }}
        
        .download-btn {{
            background: linear-gradient(135deg, #28a745 0%, #20c997 100%);
            color: white;
        }}
        
        .download-btn:hover {{
            transform: translateY(-2px);
            box-shadow: 0 5px 15px rgba(40, 167, 69, 0.3);
        }}
        
        .github-link {{
            background: linear-gradient(135deg, #343a40 0%, #495057 100%);
            color: white;
        }}
        
        .examples-section {{
            margin-top: 30px;
            padding: 25px;
            background: #f1f3f5;
            border-radius: 10px;
        }}
        
        .example-item {{
            display: flex;
            align-items: center;
            gap: 15px;
            padding: 15px;
            background: white;
            border-radius: 8px;
            margin: 10px 0;
        }}
        
        .example-name {{
            font-weight: 600;
            color: #495057;
            min-width: 150px;
        }}
        
        .example-command {{
            flex: 1;
            padding: 8px 15px;
            background: #f8f9fa;
            border-radius: 5px;
            font-family: 'Courier New', monospace;
            color: #e83e8c;
        }}
        
        .run-btn {{
            padding: 8px 20px;
            background: linear-gradient(135deg, #007bff 0%, #0056b3 100%);
            color: white;
            border: none;
            border-radius: 5px;
            cursor: pointer;
            font-weight: 500;
            transition: all 0.3s ease;
        }}
        
        .run-btn:hover {{
            transform: scale(1.05);
        }}
        
        .run-output {{
            margin-top: 20px;
            padding: 20px;
            background: #2d2d2d;
            color: #f8f8f2;
            border-radius: 8px;
            font-family: 'Courier New', monospace;
            font-size: 0.9rem;
            white-space: pre-wrap;
            max-height: 400px;
            overflow-y: auto;
            display: none;
        }}
        
        .run-output.active {{
            display: block;
        }}
        
        .tech-analysis {{
            background: linear-gradient(135deg, #fff5f5 0%, #ffe0e0 100%);
        }}
        
        .subsection {{
            margin: 30px 0;
            padding: 25px;
            background: white;
            border-radius: 10px;
        }}
        
        .components-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
            margin-top: 20px;
        }}
        
        .component-card {{
            padding: 20px;
            background: linear-gradient(135deg, #e3f2fd 0%, #bbdefb 100%);
            border-radius: 10px;
            border-left: 4px solid #2196f3;
        }}
        
        .component-card h4 {{
            color: #1565c0;
            margin-bottom: 10px;
        }}
        
        .metrics-list {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 15px;
            margin-top: 20px;
        }}
        
        .metric-item {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 15px;
            background: white;
            border-radius: 8px;
            border: 2px solid #e0e0e0;
        }}
        
        .metric-name {{
            font-weight: 600;
            color: #616161;
        }}
        
        .metric-value {{
            font-size: 1.2rem;
            font-weight: bold;
            color: #4caf50;
        }}
        
        .status-message {{
            padding: 15px;
            border-radius: 8px;
            margin: 20px 0;
            display: none;
        }}
        
        .status-message.success {{
            background: #d4edda;
            color: #155724;
            border: 1px solid #c3e6cb;
            display: block;
        }}
        
        .status-message.error {{
            background: #f8d7da;
            color: #721c24;
            border: 1px solid #f5c6cb;
            display: block;
        }}
        
        .status-message.loading {{
            background: #d1ecf1;
            color: #0c5460;
            border: 1px solid #bee5eb;
            display: block;
        }}
        
        .back-nav {{
            padding: 20px 40px;
            background: #f8f9fa;
        }}
        
        .back-btn {{
            display: inline-block;
            padding: 10px 25px;
            background: #6c757d;
            color: white;
            text-decoration: none;
            border-radius: 5px;
            transition: background 0.3s ease;
        }}
        
        .back-btn:hover {{
            background: #5a6268;
        }}
        
        .summary-section {{
            background: linear-gradient(135deg, #fff9c4 0%, #ffeb3b 100%);
            padding: 25px;
            border-radius: 10px;
            margin: 20px 0;
            border-left: 5px solid #fbc02d;
        }}
        
        .summary-text {{
            font-style: italic;
            color: #37474f;
            line-height: 1.8;
        }}
        
        @media (max-width: 768px) {{
            .container {{
                margin: 10px;
                border-radius: 15px;
            }}
            
            header h1 {{
                font-size: 1.8rem;
            }}
            
            .main-content {{
                padding: 20px;
            }}
            
            .action-buttons {{
                flex-direction: column;
            }}
            
            .action-btn {{
                width: 100%;
                text-align: center;
            }}
        }}
        
        .generate-report-btn {{
            background: linear-gradient(135deg, #ff6b6b 0%, #ff8787 100%);
            color: white;
            padding: 15px 40px;
            font-size: 1.2rem;
            border: none;
            border-radius: 10px;
            cursor: pointer;
            margin: 30px 0;
            transition: all 0.3s ease;
            box-shadow: 0 4px 15px rgba(255, 107, 107, 0.3);
        }}
        
        .generate-report-btn:hover {{
            transform: translateY(-3px);
            box-shadow: 0 6px 20px rgba(255, 107, 107, 0.4);
        }}
        
        @keyframes pulse {{
            0% {{ transform: scale(1); }}
            50% {{ transform: scale(1.05); }}
            100% {{ transform: scale(1); }}
        }}
        
        .loading {{
            animation: pulse 2s infinite;
        }}
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>{title}</h1>
            <div class="paper-meta">
                <p>👥 <strong>著者:</strong> {authors}</p>
                <p>📊 <strong>スコア:</strong> <span class="score-badge">{score}点</span></p>
                <p>🏷️ <strong>カテゴリ:</strong> {', '.join(categories)}</p>
                <p>📄 <strong>ArXiv:</strong> <a href="{arxiv_url}" target="_blank" style="color: white;">{arxiv_url}</a></p>
                {f'<p>💻 <strong>GitHub:</strong> <a href="{github_url}" target="_blank" style="color: white;">{github_url}</a></p>' if github_url else ''}
            </div>
        </header>
        
        <div class="back-nav">
            <a href="/paper_research_hub.html" class="back-btn">← 論文リストに戻る</a>
        </div>
        
        <div class="main-content">
            <div class="summary-section">
                <h2>📝 論文概要</h2>
                <p class="summary-text">{summary}</p>
            </div>
            
            {github_section}
            
            {tech_section}
            
            <div class="section">
                <h2>🎯 完全な技術レポート生成</h2>
                <p>この論文の完全な技術分析レポート（AgentScopeスタイル）を生成します。</p>
                <button class="generate-report-btn" onclick="generateFullReport('{paper_id}')">
                    📊 完全レポートを生成
                </button>
                <div id="report-status" class="status-message"></div>
            </div>
        </div>
    </div>
    
    <script>
        async function downloadRepo(paperId, githubUrl) {{
            const statusDiv = document.getElementById('download-status');
            statusDiv.className = 'status-message loading';
            statusDiv.textContent = 'リポジトリをダウンロード中...';
            
            try {{
                const response = await fetch(`/api/papers/${{paperId}}/download-repo`, {{
                    method: 'POST',
                    headers: {{
                        'Content-Type': 'application/json'
                    }},
                    body: JSON.stringify({{ github_url: githubUrl }})
                }});
                
                const result = await response.json();
                
                if (result.success) {{
                    statusDiv.className = 'status-message success';
                    statusDiv.textContent = `✅ ${{result.message}}`;
                }} else {{
                    statusDiv.className = 'status-message error';
                    statusDiv.textContent = `❌ ${{result.message}}`;
                }}
            }} catch (error) {{
                statusDiv.className = 'status-message error';
                statusDiv.textContent = `❌ エラー: ${{error.message}}`;
            }}
        }}
        
        async function runExample(paperId, command) {{
            const outputDiv = document.getElementById('run-output');
            outputDiv.className = 'run-output active';
            outputDiv.textContent = `実行中: ${{command}}\\n\\n`;
            
            try {{
                const response = await fetch(`/api/papers/${{paperId}}/run-example`, {{
                    method: 'POST',
                    headers: {{
                        'Content-Type': 'application/json'
                    }},
                    body: JSON.stringify({{ command: command }})
                }});
                
                const result = await response.json();
                
                if (result.success) {{
                    outputDiv.textContent += result.output;
                }} else {{
                    outputDiv.textContent += `エラー: ${{result.message}}`;
                }}
            }} catch (error) {{
                outputDiv.textContent += `エラー: ${{error.message}}`;
            }}
        }}
        
        async function generateFullReport(paperId) {{
            const statusDiv = document.getElementById('report-status');
            const button = event.target;
            
            button.disabled = true;
            button.classList.add('loading');
            statusDiv.className = 'status-message loading';
            statusDiv.textContent = '完全な技術レポートを生成中... (これには数分かかる場合があります)';
            
            try {{
                const response = await fetch(`/api/papers/${{paperId}}/generate-full-report`, {{
                    method: 'POST',
                    headers: {{
                        'Content-Type': 'application/json'
                    }}
                }});
                
                const result = await response.json();
                
                if (result.success) {{
                    statusDiv.className = 'status-message success';
                    statusDiv.innerHTML = `✅ レポートが生成されました！ <a href="${{result.report_url}}" target="_blank">レポートを表示</a>`;
                    
                    // Open report in new tab after 2 seconds
                    setTimeout(() => {{
                        window.open(result.report_url, '_blank');
                    }}, 2000);
                }} else {{
                    statusDiv.className = 'status-message error';
                    statusDiv.textContent = `❌ ${{result.message}}`;
                }}
            }} catch (error) {{
                statusDiv.className = 'status-message error';
                statusDiv.textContent = `❌ エラー: ${{error.message}}`;
            }} finally {{
                button.disabled = false;
                button.classList.remove('loading');
            }}
        }}
    </script>
</body>
</html>
'''
        
        return html
    
    def save_analysis_page(self, paper_id, html_content):
        """Save analysis page to file"""
        filename = f"{paper_id}_enhanced.html"
        filepath = os.path.join(self.analysis_dir, filename)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        return filepath
    
    def generate_analysis(self, paper_id):
        """Generate complete analysis for a paper"""
        try:
            # Load paper data
            self.collector.load_papers()
            paper = None
            
            # Access papers correctly from the data structure
            papers_list = self.collector.papers.get('papers', []) if isinstance(self.collector.papers, dict) else self.collector.papers
            
            for p in papers_list:
                if p.get('id') == paper_id:
                    paper = p
                    break
            
            if not paper:
                return {
                    'success': False,
                    'message': 'Paper not found'
                }
            
            # Analyze GitHub repo if available
            github_info = None
            if paper.get('github_url'):
                print(f"Analyzing GitHub repository: {paper['github_url']}")
                github_info = self.analyze_github_repo(paper['github_url'])
            
            # Generate technical analysis
            tech_analysis = self.generate_tech_analysis(paper, github_info)
            
            # Generate HTML page
            html_content = self.generate_enhanced_html(paper_id, paper, github_info, tech_analysis)
            
            # Save page
            filepath = self.save_analysis_page(paper_id, html_content)
            
            return {
                'success': True,
                'message': 'Analysis generated successfully',
                'page_url': self.get_analysis_page_url(paper_id),
                'filepath': filepath
            }
            
        except Exception as e:
            return {
                'success': False,
                'message': f'Error generating analysis: {str(e)}'
            }


if __name__ == "__main__":
    analyzer = EnhancedPaperAnalyzer()
    
    # Test with a paper ID
    test_paper_id = "2412.20993"
    result = analyzer.generate_analysis(test_paper_id)
    print(result)