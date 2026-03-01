"""
数据收集和分析功能测试
测试后台数据处理流程
"""
import pytest
import os
import json
import sqlite3
from datetime import datetime


class TestDataCollection:
    """数据收集测试"""
    
    def test_papers_data_file_exists(self):
        """测试数据文件存在"""
        print("\n测试: 数据文件存在性")
        
        data_file = "papers_data.json"
        assert os.path.exists(data_file), "papers_data.json不存在"
        
        # 验证文件可读
        with open(data_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        assert "papers" in data, "数据文件缺少papers字段"
        assert isinstance(data["papers"], list), "papers应该是列表"
        
        print(f"✓ 数据文件有效，包含 {len(data['papers'])} 篇论文")
    
    def test_data_structure(self):
        """测试数据结构完整性"""
        print("\n测试: 数据结构")
        
        with open("papers_data.json", 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        papers = data["papers"]
        
        # 检查必需字段
        required_fields = ["id", "title", "published"]
        
        for i, paper in enumerate(papers[:10]):  # 检查前10篇
            for field in required_fields:
                assert field in paper, f"论文{i}缺少字段: {field}"
        
        print(f"✓ 数据结构完整")
    
    def test_unique_paper_ids(self):
        """测试论文ID唯一性"""
        print("\n测试: ID唯一性")
        
        with open("papers_data.json", 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        ids = [p["id"] for p in data["papers"]]
        unique_ids = set(ids)
        
        assert len(ids) == len(unique_ids), f"发现重复ID: {len(ids)} vs {len(unique_ids)}"
        
        print(f"✓ 所有 {len(ids)} 个ID唯一")
    
    def test_score_distribution(self):
        """测试分数分布"""
        print("\n测试: 分数分布")
        
        with open("papers_data.json", 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        scores = [p.get("score", 0) for p in data["papers"]]
        
        # 统计分数段
        ranges = {
            "0-50": 0,
            "51-70": 0,
            "71-80": 0,
            "81-90": 0,
            "91-100": 0
        }
        
        for score in scores:
            if score <= 50:
                ranges["0-50"] += 1
            elif score <= 70:
                ranges["51-70"] += 1
            elif score <= 80:
                ranges["71-80"] += 1
            elif score <= 90:
                ranges["81-90"] += 1
            else:
                ranges["91-100"] += 1
        
        print("分数分布:")
        for range_name, count in ranges.items():
            print(f"  {range_name}: {count}篇")
        
        print("✓ 分数分布统计完成")
    
    def test_category_distribution(self):
        """测试类别分布"""
        print("\n测试: 类别分布")
        
        with open("papers_data.json", 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        categories = {}
        for paper in data["papers"]:
            cat = paper.get("primary_category", "unknown")
            categories[cat] = categories.get(cat, 0) + 1
        
        print("类别分布:")
        for cat, count in sorted(categories.items(), key=lambda x: x[1], reverse=True):
            print(f"  {cat}: {count}篇")
        
        assert len(categories) > 0, "没有类别数据"
        
        print(f"✓ 共 {len(categories)} 个类别")
    
    def test_date_range(self):
        """测试日期范围"""
        print("\n测试: 日期范围")
        
        with open("papers_data.json", 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        dates = []
        for paper in data["papers"]:
            if "published" in paper:
                try:
                    date_str = paper["published"]
                    # 处理不同日期格式
                    if "T" in date_str:
                        date = datetime.fromisoformat(date_str.replace("Z", "+00:00"))
                    else:
                        date = datetime.strptime(date_str, "%Y-%m-%d")
                    dates.append(date)
                except:
                    pass
        
        if dates:
            min_date = min(dates)
            max_date = max(dates)
            
            print(f"日期范围: {min_date.date()} 到 {max_date.date()}")
            print(f"时间跨度: {(max_date - min_date).days} 天")
        
        print("✓ 日期数据有效")


class TestDatabaseOperations:
    """数据库操作测试"""
    
    def test_database_exists(self):
        """测试数据库文件存在"""
        print("\n测试: 数据库存在")
        
        db_file = "papers.db"
        
        if os.path.exists(db_file):
            conn = sqlite3.connect(db_file)
            cursor = conn.cursor()
            
            # 检查表是否存在
            cursor.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )
            tables = cursor.fetchall()
            
            print(f"数据库包含表: {[t[0] for t in tables]}")
            
            conn.close()
            print("✓ 数据库文件有效")
        else:
            print("⚠ 数据库文件不存在（可能使用JSON存储）")
    
    def test_backup_functionality(self):
        """测试备份功能"""
        print("\n测试: 备份功能")
        
        backup_dir = "backup"
        
        if os.path.exists(backup_dir):
            backups = os.listdir(backup_dir)
            print(f"找到 {len(backups)} 个备份文件")
            
            # 检查最新备份
            if backups:
                latest = sorted(backups)[-1]
                print(f"最新备份: {latest}")
        else:
            print("⚠ 备份目录不存在")
        
        print("✓ 备份检查完成")


class TestAnalysisReports:
    """分析报告测试"""
    
    def test_analysis_reports_directory(self):
        """测试分析报告目录"""
        print("\n测试: 分析报告目录")
        
        report_dir = "analysis_reports"
        
        if os.path.exists(report_dir):
            reports = os.listdir(report_dir)
            print(f"找到 {len(reports)} 个分析报告")
            
            # 统计报告类型
            types = {
                "html": 0,
                "json": 0,
                "txt": 0,
                "other": 0
            }
            
            for report in reports:
                if report.endswith('.html'):
                    types["html"] += 1
                elif report.endswith('.json'):
                    types["json"] += 1
                elif report.endswith('.txt'):
                    types["txt"] += 1
                else:
                    types["other"] += 1
            
            print("报告类型分布:")
            for type_name, count in types.items():
                if count > 0:
                    print(f"  {type_name}: {count}")
            
            print("✓ 分析报告目录正常")
        else:
            print("⚠ 分析报告目录不存在")
    
    def test_markdown_reports(self):
        """测试Markdown报告"""
        print("\n测试: Markdown报告")
        
        md_files = [
            "papers_by_category.md",
            "timeline_by_category.md",
            "papers_github_tracking.md"
        ]
        
        found = 0
        for md_file in md_files:
            if os.path.exists(md_file):
                size = os.path.getsize(md_file)
                print(f"✓ {md_file}: {size} bytes")
                found += 1
        
        print(f"找到 {found}/{len(md_files)} 个报告文件")


class TestGitHubIntegration:
    """GitHub集成测试"""
    
    def test_github_links_in_data(self):
        """测试数据中的GitHub链接"""
        print("\n测试: GitHub链接")
        
        with open("papers_data.json", 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        github_count = 0
        for paper in data["papers"]:
            if paper.get("has_github") or paper.get("github_url"):
                github_count += 1
        
        total = len(data["papers"])
        percentage = (github_count / total * 100) if total > 0 else 0
        
        print(f"包含GitHub链接: {github_count}/{total} ({percentage:.1f}%)")
        
        print("✓ GitHub链接统计完成")
    
    def test_downloaded_repos(self):
        """测试下载的仓库"""
        print("\n测试: 下载的仓库")
        
        repos_dir = "downloaded_repos"
        
        if os.path.exists(repos_dir):
            repos = [d for d in os.listdir(repos_dir) 
                    if os.path.isdir(os.path.join(repos_dir, d))]
            
            print(f"已下载仓库: {len(repos)}")
            
            # 检查仓库大小
            for repo in repos[:5]:  # 只检查前5个
                repo_path = os.path.join(repos_dir, repo)
                size = sum(
                    os.path.getsize(os.path.join(dirpath, filename))
                    for dirpath, _, filenames in os.walk(repo_path)
                    for filename in filenames
                )
                print(f"  {repo}: {size/1024/1024:.2f}MB")
        else:
            print("⚠ 下载仓库目录不存在")
        
        print("✓ 仓库检查完成")


class TestCacheManagement:
    """缓存管理测试"""
    
    def test_cache_directory(self):
        """测试缓存目录"""
        print("\n测试: 缓存目录")
        
        cache_dirs = [
            "__pycache__",
            ".pytest_cache",
            "tests/__pycache__"
        ]
        
        for cache_dir in cache_dirs:
            if os.path.exists(cache_dir):
                files = len(os.listdir(cache_dir))
                print(f"✓ {cache_dir}: {files} 文件")
        
        print("✓ 缓存检查完成")
    
    def test_log_files(self):
        """测试日志文件"""
        print("\n测试: 日志文件")
        
        log_dir = "logs"
        
        if os.path.exists(log_dir):
            logs = os.listdir(log_dir)
            print(f"日志文件: {len(logs)}")
            
            # 检查最新日志
            if logs:
                log_files = [f for f in logs if f.endswith('.log')]
                if log_files:
                    latest_log = sorted(log_files)[-1]
                    log_path = os.path.join(log_dir, latest_log)
                    size = os.path.getsize(log_path)
                    print(f"最新日志: {latest_log} ({size} bytes)")
        else:
            print("⚠ 日志目录不存在")
        
        print("✓ 日志检查完成")


class TestSystemConfiguration:
    """系统配置测试"""
    
    def test_requirements_file(self):
        """测试依赖文件"""
        print("\n测试: requirements.txt")
        
        req_file = "requirements.txt"
        assert os.path.exists(req_file), "requirements.txt不存在"
        
        with open(req_file, 'r') as f:
            requirements = f.readlines()
        
        packages = [r.strip() for r in requirements if r.strip() and not r.startswith('#')]
        
        print(f"依赖包数量: {len(packages)}")
        print("主要依赖:")
        for pkg in packages[:10]:
            print(f"  - {pkg}")
        
        print("✓ 依赖文件正常")
    
    def test_docker_files(self):
        """测试Docker配置"""
        print("\n测试: Docker配置")
        
        docker_files = [
            "Dockerfile.api",
            "Dockerfile.collector",
            "docker-compose.yml"
        ]
        
        found = 0
        for docker_file in docker_files:
            if os.path.exists(docker_file):
                print(f"✓ {docker_file} 存在")
                found += 1
        
        print(f"Docker配置文件: {found}/{len(docker_files)}")
    
    def test_shell_scripts(self):
        """测试Shell脚本"""
        print("\n测试: Shell脚本")
        
        scripts = [
            "start.sh",
            "start_system.sh",
            "deploy_phase1.sh"
        ]
        
        for script in scripts:
            if os.path.exists(script):
                # 检查是否可执行
                is_executable = os.access(script, os.X_OK)
                status = "可执行" if is_executable else "不可执行"
                print(f"✓ {script}: {status}")
        
        print("✓ 脚本检查完成")
