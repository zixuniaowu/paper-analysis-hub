#!/usr/bin/env python3
"""
测试收集2025年1月的论文
"""

from paper_collector import PaperCollector
from datetime import datetime

def main():
    print("🔄 开始收集2025年1月的论文...")
    print(f"⏰ 开始时间: {datetime.now()}")
    
    # 初始化收集器
    collector = PaperCollector('papers_data.json')
    
    # 收集2025年1月的前5天
    all_papers = []
    dates = ['2025-01-01', '2025-01-02', '2025-01-03', '2025-01-04', '2025-01-05']
    
    for date_str in dates:
        print(f"\n📅 收集 {date_str} 的论文...")
        papers = collector.collect_from_huggingface_date(date_str)
        all_papers.extend(papers)
        print(f"  当前总计: {len(all_papers)} 篇")
    
    # 添加到数据库
    if all_papers:
        added = collector.add_papers(all_papers)
        print(f"\n✅ 新增 {added} 篇论文到数据库")
        
        # 显示前3篇论文
        print("\n📋 收集到的论文示例:")
        for i, paper in enumerate(all_papers[:3]):
            print(f"{i+1}. {paper['title'][:60]}...")
            print(f"   分数: {paper.get('score', 'N/A')} | 类别: {paper.get('primary_category', 'N/A')}")
    else:
        print("\n⚠️ 没有收集到任何论文")
    
    # 显示最终统计
    stats = collector.papers['stats']
    print(f"\n📊 最终统计:")
    print(f"  总论文数: {stats['total']}")
    print(f"  月份分布: {stats.get('monthly_count', {})}")
    print(f"\n⏰ 结束时间: {datetime.now()}")

if __name__ == '__main__':
    main()