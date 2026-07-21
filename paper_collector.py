#!/usr/bin/env python3
"""
论文收集和管理系统
自动从arXiv等源收集论文，并更新网站数据
"""

import json
import os
import re
import requests
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import feedparser
import time

class PaperCollector:
    """论文收集器（采集+评分；持久化由 DatabaseManager / API 负责）"""

    # 最新 AI 情报主航道
    CORE_CATEGORIES = [
        'agent-framework',
        'reasoning',
        'multimodal',
        'reinforcement-learning',
        'speech-audio',
        'nlp',
        'retrieval',
    ]

    def __init__(self, data_file: Optional[str] = None):
        """
        Args:
            data_file: 可选的遗留 JSON 路径。默认 None，不再读写 JSON。
        """
        self.data_file = data_file
        self.papers = self.load_papers() if data_file else {
            'papers': [],
            'stats': {},
            'last_updated': None
        }

    def load_papers(self) -> Dict:
        """加载遗留 JSON（仅兼容旧脚本）"""
        if self.data_file and os.path.exists(self.data_file):
            with open(self.data_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {
            'papers': [],
            'stats': {
                'total': 0,
                'completed': 0,
                'todo': 0,
                'reading': 0,
                'with_github': 0,
                'categories': {},
                'monthly_count': {}
            },
            'last_updated': None
        }

    def save_papers(self):
        """保存遗留 JSON（仅当显式指定 data_file 时）"""
        if not self.data_file:
            return
        self.papers['last_updated'] = datetime.now().isoformat()
        with open(self.data_file, 'w', encoding='utf-8') as f:
            json.dump(self.papers, f, ensure_ascii=False, indent=2)

    def search_arxiv(self, query: str, max_results: int = 10) -> List[Dict]:
        """从arXiv搜索论文，并即时打分"""
        base_url = 'http://export.arxiv.org/api/query?'
        params = {
            'search_query': query,
            'start': 0,
            'max_results': max_results,
            'sortBy': 'submittedDate',
            'sortOrder': 'descending'
        }

        url = base_url + '&'.join([f'{k}={v}' for k, v in params.items()])
        try:
            response = requests.get(url, timeout=30)
        except requests.RequestException as e:
            print(f"Error fetching from arXiv: {e}")
            return []

        if response.status_code != 200:
            print(f"Error fetching from arXiv: {response.status_code}")
            return []

        feed = feedparser.parse(response.text)
        papers = []

        for entry in feed.entries:
            paper = {
                'id': entry.id.split('/')[-1],
                'title': entry.title.replace('\n', ' ').strip(),
                'authors': [author.name for author in entry.authors],
                'summary': entry.summary.replace('\n', ' ').strip(),
                'published': entry.published,
                'updated': entry.updated,
                'arxiv_url': entry.id,
                'pdf_url': entry.id.replace('abs', 'pdf') + '.pdf',
                'categories': [tag.term for tag in entry.tags],
                'status': 'todo',
                'github_url': None,
                'has_github': False,
                'notes': '',
                'collected_at': datetime.now().isoformat(),
                'favorited': False,
                'score': 0,
            }

            github_pattern = r'https?://github\.com/[\w.-]+/[\w.-]+'
            github_matches = re.findall(github_pattern, entry.summary)
            if github_matches:
                # 去掉摘要里常见的尾随标点（.,);] 等）
                paper['github_url'] = github_matches[0].rstrip('.,);]>\'"`')
                paper['has_github'] = True

            papers.append(paper)

        return papers
    
    def search_papers_with_code(self, query: str) -> List[Dict]:
        """搜索Papers With Code上的论文"""
        # Papers With Code API
        base_url = 'https://paperswithcode.com/api/v1/papers/'
        params = {'q': query}
        
        try:
            response = requests.get(base_url, params=params, timeout=10)
            if response.status_code == 200:
                data = response.json()
                papers = []
                
                for item in data.get('results', []):
                    paper = {
                        'id': item.get('id', ''),
                        'title': item.get('title', ''),
                        'arxiv_id': item.get('arxiv_id', ''),
                        'arxiv_url': f"https://arxiv.org/abs/{item.get('arxiv_id', '')}" if item.get('arxiv_id') else None,
                        'github_url': item.get('official_code_url', None),
                        'abstract': item.get('abstract', ''),
                        'published': item.get('published', ''),
                        'status': 'todo',
                        'collected_at': datetime.now().isoformat(),
                        'favorited': False
                    }
                    papers.append(paper)
                    
                return papers
        except Exception as e:
            print(f"Error fetching from Papers With Code: {e}")
            return []
    
    def _dedupe_papers(self, papers: List[Dict]) -> List[Dict]:
        """按 arXiv id 去重，保留先出现的（通常更新）"""
        seen = set()
        unique = []
        for paper in papers:
            pid = paper.get('id')
            if not pid or pid in seen:
                continue
            seen.add(pid)
            unique.append(paper)
        return unique

    def _score_and_tag(self, papers: List[Dict], category: str) -> List[Dict]:
        for paper in papers:
            paper['primary_category'] = category
            paper['score'] = self.calculate_paper_score(paper)
        return papers

    def collect_papers_by_category(self, categories: List[str], days_back: int = 7,
                                   max_results_per_category: int = 50):
        """按类别收集最近 N 天的论文（带日期过滤 + 即时打分）"""
        collected_papers = []
        category_queries = self.get_category_queries()
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=days_back)
        start_s = start_date.strftime('%Y%m%d')
        end_s = end_date.strftime('%Y%m%d')

        for category in categories:
            if category not in category_queries:
                print(f"Unknown category: {category}, skip")
                continue

            print(f"Collecting {category} (last {days_back}d, max {max_results_per_category})")
            date_query = f"submittedDate:[{start_s}0000 TO {end_s}2359]"
            full_query = f"{category_queries[category]} AND {date_query}"
            papers = self.search_arxiv(full_query, max_results=max_results_per_category)
            papers = self._score_and_tag(papers, category)
            collected_papers.extend(papers)
            print(f"  -> Found {len(papers)} papers for {category}")
            time.sleep(3)

        return self._dedupe_papers(collected_papers)

    def collect_latest(self, days_back: int = 30, max_results_per_category: int = 80,
                       categories: Optional[List[str]] = None) -> List[Dict]:
        """收集核心 AI 主题的最新论文（默认近 30 天）"""
        cats = categories or self.CORE_CATEGORIES
        return self.collect_papers_by_category(
            cats, days_back=days_back, max_results_per_category=max_results_per_category
        )

    def collect_papers_by_date_range(self, start_date: str, end_date: str = None,
                                     categories: List[str] = None,
                                     max_results_per_category: int = 100):
        """按日期范围收集论文"""
        if end_date is None:
            end_date = datetime.now().strftime('%Y-%m-%d')

        if categories is None:
            categories = self.CORE_CATEGORIES

        print(f"Collecting papers from {start_date} to {end_date}")
        collected_papers = []
        category_queries = self.get_category_queries()
        start_s = start_date.replace('-', '')
        end_s = end_date.replace('-', '')

        for category in categories:
            if category not in category_queries:
                continue
            date_query = f"submittedDate:[{start_s}0000 TO {end_s}2359]"
            full_query = f"{category_queries[category]} AND {date_query}"
            print(f"Searching {category}: {full_query[:100]}...")
            papers = self.search_arxiv(full_query, max_results=max_results_per_category)
            papers = self._score_and_tag(papers, category)
            collected_papers.extend(papers)
            print(f"  -> Found {len(papers)} papers for {category}")
            time.sleep(3)

        return self._dedupe_papers(collected_papers)
    
    def get_all_categories(self):
        """获取所有支持的类别"""
        return {
            'agent-framework': 'AI Agent & Multi-Agent Systems',
            'speech-audio': 'Speech & Audio Processing', 
            'reasoning': 'Reasoning & Logic',
            'multimodal': 'Multimodal AI',
            'reinforcement-learning': 'Reinforcement Learning',
            'nlp': 'Natural Language Processing',
            'computer-vision': 'Computer Vision',
            'machine-learning': 'Machine Learning',
            'robotics': 'Robotics',
            'graph-ml': 'Graph Machine Learning',
            'retrieval': 'Information Retrieval & RAG'
        }
    
    def get_category_queries(self):
        """获取类别查询字典"""
        return {
            'agent-framework': 'cat:cs.AI AND (agent OR "multi-agent" OR "agent framework" OR "autonomous agent" OR "llm agent")',
            'speech-audio': 'cat:cs.SD AND (TTS OR "speech synthesis" OR "voice cloning" OR ASR OR "speech recognition" OR "audio processing")',
            'reasoning': 'cat:cs.AI AND (reasoning OR "chain of thought" OR CoT OR "logical reasoning" OR "causal reasoning")',
            'multimodal': 'cat:cs.CV AND (multimodal OR "vision language" OR VLM OR "cross-modal" OR "multi-modal")',
            'reinforcement-learning': 'cat:cs.LG AND ("reinforcement learning" OR RL OR PPO OR DQN OR TRPO OR SAC)',
            'nlp': 'cat:cs.CL AND ("natural language processing" OR NLP OR "language model" OR LLM)',
            'computer-vision': 'cat:cs.CV AND ("computer vision" OR "image processing" OR "object detection" OR "image generation")',
            'machine-learning': 'cat:cs.LG AND ("machine learning" OR "deep learning" OR "neural network" OR "transformer")',
            'robotics': 'cat:cs.RO AND (robotics OR "robotic manipulation" OR "mobile robot" OR "robot learning")',
            'graph-ml': 'cat:cs.LG AND ("graph neural network" OR GNN OR "graph learning" OR "knowledge graph")',
            'retrieval': 'cat:cs.IR AND (RAG OR "retrieval augmented" OR "information retrieval" OR "search")'
        }
    
    def add_papers(self, new_papers: List[Dict]):
        """添加新论文到数据库"""
        # 创建现有论文的唯一标识符集合 (ID + 标题)
        existing_keys = set()
        for p in self.papers['papers']:
            key = (p.get('id', ''), p.get('title', '').strip())
            existing_keys.add(key)
        
        added_count = 0
        skipped_duplicates = 0
        
        for paper in new_papers:
            # 创建新论文的唯一标识符
            key = (paper.get('id', ''), paper.get('title', '').strip())
            
            if key not in existing_keys:
                self.papers['papers'].append(paper)
                existing_keys.add(key)  # 添加到集合中，防止本批次内重复
                added_count += 1
            else:
                skipped_duplicates += 1
                
        if added_count > 0:
            self.update_statistics()
            self.save_papers()
            print(f"Added {added_count} new papers")
            
        if skipped_duplicates > 0:
            print(f"Skipped {skipped_duplicates} duplicate papers")
            
        return added_count
    
    def update_statistics(self):
        """更新统计信息"""
        stats = {
            'total': len(self.papers['papers']),
            'completed': 0,
            'todo': 0,
            'reading': 0,
            'with_github': 0,
            'favorited': 0,
            'categories': {},
            'monthly_count': {}
        }
        
        for paper in self.papers['papers']:
            # 状态统计
            status = paper.get('status', 'todo')
            if status == 'completed':
                stats['completed'] += 1
            elif status == 'todo':
                stats['todo'] += 1
            elif status == 'reading':
                stats['reading'] += 1
                
            # GitHub统计
            if paper.get('github_url'):
                stats['with_github'] += 1
                
            # 收藏统计
            if paper.get('favorited'):
                stats['favorited'] += 1
                
            # 类别统计
            category = paper.get('primary_category', 'other')
            stats['categories'][category] = stats['categories'].get(category, 0) + 1
            
            # 月份统计
            if paper.get('published'):
                month = paper['published'][:7]  # YYYY-MM
                stats['monthly_count'][month] = stats['monthly_count'].get(month, 0) + 1
                
        self.papers['stats'] = stats
    
    def update_paper_status(self, paper_id: str, status: str):
        """更新论文状态"""
        for paper in self.papers['papers']:
            if paper['id'] == paper_id:
                paper['status'] = status
                self.update_statistics()
                self.save_papers()
                return True
        return False
    
    def toggle_favorite(self, paper_id: str):
        """切换收藏状态"""
        for paper in self.papers['papers']:
            if paper['id'] == paper_id:
                paper['favorited'] = not paper.get('favorited', False)
                self.update_statistics()
                self.save_papers()
                return paper['favorited']
        return False
    
    def get_papers_by_status(self, status: str) -> List[Dict]:
        """按状态获取论文"""
        return [p for p in self.papers['papers'] if p.get('status') == status]
    
    def get_favorited_papers(self) -> List[Dict]:
        """获取收藏的论文"""
        return [p for p in self.papers['papers'] if p.get('favorited')]
    
    def get_papers_by_month(self, year_month: str) -> List[Dict]:
        """按月份获取论文"""
        return [p for p in self.papers['papers'] 
                if p.get('published', '').startswith(year_month)]
    
    def calculate_paper_score(self, paper: Dict) -> int:
        """根据评分标准计算论文分数 (0-100分)"""
        score = 0
        
        # 1. 影响力评估 (30分)
        score += self._score_impact(paper)
        
        # 2. 技术创新性 (25分) 
        score += self._score_innovation(paper)
        
        # 3. 实用价值 (20分)
        score += self._score_utility(paper)
        
        # 4. 学术质量 (15分)
        score += self._score_academic_quality(paper)
        
        # 5. 研究热度 (10分)
        score += self._score_research_heat(paper)
        
        return min(100, max(0, score))
    
    def _score_impact(self, paper: Dict) -> int:
        """影响力评估 (30分)"""
        score = 0
        authors = paper.get('authors', [])
        
        # 作者团队 (15分)
        if len(authors) >= 10:
            score += 15  # 顶级团队
        elif len(authors) >= 5:
            score += 10  # 大型团队
        elif len(authors) >= 2:
            score += 8   # 小型精英
        else:
            score += 3   # 个人/未知
            
        # 机构声誉 (15分) - 根据作者信息和GitHub URL推断
        title = paper.get('title', '').lower()
        summary = paper.get('summary', '').lower()
        
        # 顶级机构关键词
        top_institutions = ['microsoft', 'google', 'meta', 'openai', 'anthropic']
        tech_companies = ['alibaba', 'bytedance', 'tencent', 'baidu', 'deepmind']
        universities = ['mit', 'stanford', 'cmu', 'berkeley', 'cambridge', 'oxford']
        
        if any(inst in summary or inst in title for inst in top_institutions):
            score += 15
        elif any(comp in summary or comp in title for comp in tech_companies):
            score += 12
        elif any(uni in summary or uni in title for uni in universities):
            score += 10
        else:
            score += 5
            
        return score
    
    def _score_innovation(self, paper: Dict) -> int:
        """技术创新性 (25分)"""
        score = 0
        title = paper.get('title', '').lower()
        summary = paper.get('summary', '').lower()
        
        # 突破性创新关键词 (15分)
        paradigm_change = ['new framework', 'novel architecture', 'breakthrough', 'first', 'paradigm']
        major_improvement = ['significantly', 'substantially', 'dramatically', 'outperform']
        
        if any(keyword in title or keyword in summary for keyword in paradigm_change):
            score += 15
        elif any(keyword in summary for keyword in major_improvement):
            score += 12
        elif 'improve' in summary or 'enhance' in summary:
            score += 8
        else:
            score += 5
            
        # 技术复杂度 (10分)
        complex_keywords = ['multi-modal', 'end-to-end', 'framework', 'architecture', 'system']
        if len([k for k in complex_keywords if k in title or k in summary]) >= 2:
            score += 10
        elif any(k in title or k in summary for k in complex_keywords):
            score += 7
        else:
            score += 3
            
        return score
    
    def _score_utility(self, paper: Dict) -> int:
        """实用价值 (20分)"""
        score = 0
        
        # 开源程度 (10分)
        if paper.get('github_url'):
            score += 10  # 有GitHub链接，假设是开源的
        else:
            score += 5   # 仅论文公开
            
        # 可复现性 (10分) - 根据摘要内容判断
        summary = paper.get('summary', '').lower()
        if 'code' in summary or 'implementation' in summary or 'reproduce' in summary:
            score += 10
        elif 'experiment' in summary or 'evaluation' in summary:
            score += 7
        else:
            score += 3
            
        return score
    
    def _score_academic_quality(self, paper: Dict) -> int:
        """学术质量 (15分)"""
        score = 0
        summary = paper.get('summary', '').lower()
        
        # 实验验证 (8分)
        experiment_keywords = ['dataset', 'benchmark', 'evaluation', 'experiment', 'results']
        experiment_count = len([k for k in experiment_keywords if k in summary])
        
        if experiment_count >= 3:
            score += 8
        elif experiment_count >= 2:
            score += 5
        elif experiment_count >= 1:
            score += 3
        else:
            score += 0
            
        # 写作质量 (7分) - 根据摘要长度和结构推断
        if len(summary) > 200 and len(summary.split('.')) > 3:
            score += 7  # 详细摘要
        elif len(summary) > 100:
            score += 5  # 中等摘要
        else:
            score += 3  # 简短摘要
            
        return score
    
    def _score_research_heat(self, paper: Dict) -> int:
        """研究热度 (10分)"""
        score = 0
        category = paper.get('primary_category', '')
        title = paper.get('title', '').lower()
        summary = paper.get('summary', '').lower()
        
        # 领域热度 (5分)
        super_hot = ['agent', 'llm', 'multimodal', 'reasoning']
        hot = ['computer-vision', 'reinforcement-learning', 'robotics']
        
        if any(keyword in title or keyword in summary for keyword in super_hot):
            score += 5
        elif category in hot or any(keyword in title for keyword in ['video', 'generation']):
            score += 4
        else:
            score += 3
            
        # 时效性 (5分) - 根据发布时间判断（相对当前年）
        published = paper.get('published', '')
        if published:
            try:
                pub_year = int(published[:4])
                current_year = datetime.utcnow().year
                if pub_year >= current_year:
                    score += 5  # 当年/更新
                elif pub_year >= current_year - 1:
                    score += 4  # 上一年
                elif pub_year >= current_year - 2:
                    score += 3
                else:
                    score += 2
            except Exception:
                score += 3
        else:
            score += 3

        return score
    
    def calculate_all_scores(self):
        """为所有论文计算分数"""
        updated_count = 0
        for paper in self.papers['papers']:
            if 'score' not in paper:
                paper['score'] = self.calculate_paper_score(paper)
                updated_count += 1
        
        if updated_count > 0:
            self.save_papers()
            print(f"Calculated scores for {updated_count} papers")
        
        return updated_count
    
    def get_papers_by_score(self, min_score: int = 0) -> List[Dict]:
        """根据分数筛选论文"""
        return [p for p in self.papers['papers'] if p.get('score', 0) >= min_score]
    
    def clear_database(self):
        """清空本地数据库"""
        print("Clearing local database...")
        self.papers = {
            'papers': [],
            'stats': {
                'total': 0,
                'completed': 0,
                'todo': 0,
                'reading': 0,
                'with_github': 0,
                'categories': {},
                'monthly_count': {}
            },
            'last_updated': None
        }
        self.save_papers()
        print("Database cleared successfully")
    
    def collect_from_huggingface_date(self, date_str: str) -> List[Dict]:
        """从Hugging Face Papers API收集指定日期的论文"""
        url = f"https://huggingface.co/papers/date/{date_str}"
        print(f"Fetching papers from {url}")
        
        try:
            response = requests.get(url, timeout=30)
            if response.status_code != 200:
                print(f"Failed to fetch {url}: {response.status_code}")
                return []
            
            # 解析HTML页面提取论文信息
            import re
            import json
            html_content = response.text
            
            # 查找 SVELTE_HYDRATER 数据
            svelte_pattern = r'<div class="SVELTE_HYDRATER contents" data-target="DailyPapers" data-props="([^"]*)"'
            svelte_match = re.search(svelte_pattern, html_content)
            
            if not svelte_match:
                print(f"No SVELTE_HYDRATER data found for {date_str}")
                return []
            
            try:
                # 解码HTML实体
                props_data = svelte_match.group(1)
                props_data = props_data.replace('&quot;', '"').replace('&amp;', '&')
                data = json.loads(props_data)
                
                if 'dailyPapers' not in data:
                    print(f"No dailyPapers in props data for {date_str}")
                    return []
                
                papers = []
                for item in data['dailyPapers']:
                    paper_data = item['paper']
                    arxiv_id = paper_data['id']
                    
                    # 从arXiv API获取详细信息
                    paper_info = self.get_arxiv_paper_details(arxiv_id)
                    if paper_info:
                        papers.append(paper_info)
                    time.sleep(1)  # 避免请求过快
                
                print(f"Found {len(papers)} papers for {date_str}")
                return papers
                
            except json.JSONDecodeError as e:
                print(f"JSON parsing error for {date_str}: {e}")
                # 备用方案：使用正则表达式提取arXiv ID
                arxiv_pattern = r'"id":"(24\d{2}\.\d+)"'
                arxiv_ids = re.findall(arxiv_pattern, html_content)
                
                papers = []
                for arxiv_id in arxiv_ids:
                    paper_info = self.get_arxiv_paper_details(arxiv_id)
                    if paper_info:
                        papers.append(paper_info)
                    time.sleep(1)
                
                print(f"Found {len(papers)} papers for {date_str} (backup method)")
                return papers
            
        except Exception as e:
            print(f"Error fetching from Hugging Face: {e}")
            return []
    
    def get_arxiv_paper_details(self, arxiv_id: str) -> Dict:
        """从arXiv API获取论文详细信息"""
        try:
            url = f"http://export.arxiv.org/api/query?id_list={arxiv_id}"
            response = requests.get(url, timeout=10)
            
            if response.status_code != 200:
                return None
            
            feed = feedparser.parse(response.text)
            if not feed.entries:
                return None
            
            entry = feed.entries[0]
            
            paper = {
                'id': arxiv_id,
                'title': entry.title.replace('\n', ' ').strip(),
                'authors': [author.name for author in entry.authors],
                'summary': entry.summary.replace('\n', ' ').strip(),
                'published': entry.published[:10],  # YYYY-MM-DD格式
                'updated': entry.updated,
                'arxiv_url': f"https://arxiv.org/abs/{arxiv_id}",
                'pdf_url': f"https://arxiv.org/pdf/{arxiv_id}.pdf",
                'categories': [tag.term for tag in entry.tags],
                'status': 'todo',
                'github_url': None,
                'has_github': False,
                'notes': '',
                'collected_at': datetime.now().isoformat(),
                'favorited': False
            }
            
            # 尝试从摘要中提取GitHub链接
            github_pattern = r'https?://github\.com/[\w-]+/[\w-]+'
            github_matches = re.findall(github_pattern, entry.summary)
            if github_matches:
                paper['github_url'] = github_matches[0]
                paper['has_github'] = True
            else:
                paper['has_github'] = False
            
            # 分配主要类别
            paper['primary_category'] = self.categorize_paper(paper)
            
            # 计算分数
            paper['score'] = self.calculate_paper_score(paper)
            
            return paper
            
        except Exception as e:
            print(f"Error fetching arXiv details for {arxiv_id}: {e}")
            return None
    
    def categorize_paper(self, paper: Dict) -> str:
        """根据论文内容自动分类"""
        title = paper.get('title', '').lower()
        summary = paper.get('summary', '').lower()
        categories = paper.get('categories', [])
        
        # 检查主要arXiv类别
        primary_cat = categories[0] if categories else ''
        
        # 智能体相关
        if any(keyword in title or keyword in summary for keyword in 
               ['agent', 'multi-agent', 'autonomous', 'llm agent']):
            return 'agent-framework'
        
        # 语音音频
        elif any(keyword in title or keyword in summary for keyword in 
                ['speech', 'audio', 'tts', 'voice', 'sound']):
            return 'speech-audio'
        
        # 推理
        elif any(keyword in title or keyword in summary for keyword in 
                ['reasoning', 'chain of thought', 'logical', 'causal']):
            return 'reasoning'
        
        # 多模态
        elif any(keyword in title or keyword in summary for keyword in 
                ['multimodal', 'vision language', 'vlm', 'cross-modal']):
            return 'multimodal'
        
        # 强化学习
        elif any(keyword in title or keyword in summary for keyword in 
                ['reinforcement', 'rl', 'ppo', 'dqn']):
            return 'reinforcement-learning'
        
        # 自然语言处理
        elif 'cs.CL' in primary_cat or any(keyword in title or keyword in summary for keyword in 
                ['nlp', 'language model', 'text', 'translation']):
            return 'nlp'
        
        # 计算机视觉
        elif 'cs.CV' in primary_cat or any(keyword in title or keyword in summary for keyword in 
                ['vision', 'image', 'visual', 'detection']):
            return 'computer-vision'
        
        # 机器人
        elif 'cs.RO' in primary_cat or any(keyword in title or keyword in summary for keyword in 
                ['robot', 'manipulation', 'navigation']):
            return 'robotics'
        
        # 图神经网络
        elif any(keyword in title or keyword in summary for keyword in 
                ['graph', 'gnn', 'knowledge graph']):
            return 'graph-ml'
        
        # 检索
        elif any(keyword in title or keyword in summary for keyword in 
                ['retrieval', 'rag', 'search', 'information retrieval']):
            return 'retrieval'
        
        # 默认机器学习
        else:
            return 'machine-learning'
    
    def collect_month_from_huggingface(self, year_month: str) -> List[Dict]:
        """从Hugging Face收集整个月的论文 (格式: '2025-01')"""
        import calendar
        
        year, month = map(int, year_month.split('-'))
        last_day = calendar.monthrange(year, month)[1]
        
        all_papers = []
        print(f"Collecting papers for {year_month} (1-{last_day})")
        
        for day in range(1, last_day + 1):
            date_str = f"{year_month}-{day:02d}"
            daily_papers = self.collect_from_huggingface_date(date_str)
            all_papers.extend(daily_papers)
            print(f"  {date_str}: {len(daily_papers)} papers")
            time.sleep(2)  # 避免请求过快
        
        print(f"Total collected for {year_month}: {len(all_papers)} papers")
        return all_papers
    
    def generate_html_update(self) -> str:
        """生成HTML更新代码"""
        stats = self.papers['stats']
        
        html_update = f"""
        // 更新统计数据
        document.querySelector('[data-stat="total"]').textContent = '{stats["total"]}';
        document.querySelector('[data-stat="completed"]').textContent = '{stats["completed"]}';
        document.querySelector('[data-stat="todo"]').textContent = '{stats["todo"]}';
        document.querySelector('[data-stat="with-github"]').textContent = '{stats["with_github"]}';
        document.querySelector('[data-stat="favorited"]').textContent = '{stats["favorited"]}';
        
        // 更新侧边栏计数
        document.querySelector('[data-status="todo"] .category-count').textContent = '{stats["todo"]}';
        document.querySelector('[data-status="completed"] .category-count').textContent = '{stats["completed"]}';
        document.querySelector('[data-status="reading"] .category-count').textContent = '{stats["reading"]}';
        """
        
        return html_update


def main():
    """主函数：演示用法"""
    collector = PaperCollector()
    
    # 1. 收集最新的智能体和语音相关论文
    print("Collecting recent papers...")
    categories = ['agent-framework', 'speech-audio', 'reasoning', 'multimodal']
    new_papers = collector.collect_papers_by_category(categories, days_back=7)
    
    # 2. 添加到数据库
    added = collector.add_papers(new_papers)
    print(f"Added {added} new papers to database")
    
    # 3. 显示统计
    stats = collector.papers['stats']
    print("\n=== Statistics ===")
    print(f"Total papers: {stats['total']}")
    print(f"Completed: {stats['completed']}")
    print(f"Todo: {stats['todo']}")
    print(f"With GitHub: {stats['with_github']}")
    print(f"Categories: {stats['categories']}")
    
    # 4. 生成HTML更新
    print("\n=== HTML Update Code ===")
    print(collector.generate_html_update())


if __name__ == '__main__':
    main()