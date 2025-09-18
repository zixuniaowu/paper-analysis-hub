#!/usr/bin/env python3
"""
快速测试收集功能
"""

from paper_collector import PaperCollector
import json

def main():
    print("🔄 开始快速测试...")
    
    # 初始化收集器
    collector = PaperCollector('papers_data.json')
    
    # 测试收集2024年12月18日的论文
    print("📅 测试收集 2024-12-18 的论文...")
    papers = collector.collect_from_huggingface_date('2024-12-18')
    
    print(f"✅ 收集到 {len(papers)} 篇论文")
    
    if papers:
        # 添加到数据库
        added = collector.add_papers(papers)
        print(f"📝 新增 {added} 篇论文到数据库")
        
        # 显示前3篇论文
        print("\n📋 收集到的论文:")
        for i, paper in enumerate(papers[:3]):
            print(f"{i+1}. {paper['title'][:60]}...")
            print(f"   分数: {paper.get('score', 'N/A')} | 类别: {paper.get('primary_category', 'N/A')}")
            print(f"   arXiv: {paper['id']}")
            print()
    
    # 显示最终统计
    stats = collector.papers['stats']
    print("📊 最终统计:")
    print(f"  总论文数: {stats['total']}")
    print(f"  类别分布: {stats['categories']}")
    print(f"  月份分布: {stats['monthly_count']}")

if __name__ == '__main__':
    main()