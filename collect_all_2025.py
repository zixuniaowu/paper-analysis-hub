#!/usr/bin/env python3
"""
收集2025年1月到9月所有论文数据
"""

from paper_collector import PaperCollector
from datetime import datetime, timedelta
import time

def collect_month_data(collector, year, month):
    """收集指定月份的所有论文"""
    print(f"\n📅 收集 {year}-{month:02d} 的论文...")
    
    # 获取该月的天数
    if month == 2:
        days_in_month = 28  # 2025年不是闰年
    elif month in [4, 6, 9, 11]:
        days_in_month = 30
    else:
        days_in_month = 31
    
    # 如果是当前月份，只收集到今天
    if year == 2025 and month == 9:
        days_in_month = min(days_in_month, 18)  # 今天是9月18日
    
    all_papers = []
    
    # 收集每一天的论文
    for day in range(1, days_in_month + 1):
        date_str = f"{year}-{month:02d}-{day:02d}"
        papers = collector.collect_from_huggingface_date(date_str)
        all_papers.extend(papers)
        
        # 每5天显示一次进度
        if day % 5 == 0 or day == days_in_month:
            print(f"  进度: {day}/{days_in_month} 天, 当前月累计: {len(all_papers)} 篇")
    
    return all_papers

def main():
    print("🚀 开始收集2025年1月到9月的所有论文数据")
    print(f"⏰ 开始时间: {datetime.now()}")
    
    # 初始化收集器
    collector = PaperCollector('papers_data.json')
    
    # 清空数据库
    print("\n🗑️ 清空数据库...")
    collector.clear_database()
    
    # 收集2025年1月到9月的数据
    total_papers = 0
    month_summary = {}
    
    for month in range(1, 10):  # 1月到9月
        month_papers = collect_month_data(collector, 2025, month)
        
        if month_papers:
            added = collector.add_papers(month_papers)
            month_summary[f"2025-{month:02d}"] = len(month_papers)
            total_papers += len(month_papers)
            print(f"  ✅ {month}月完成: 收集 {len(month_papers)} 篇, 新增 {added} 篇")
        else:
            month_summary[f"2025-{month:02d}"] = 0
            print(f"  ⚠️ {month}月完成: 没有收集到论文")
        
        # 月份之间暂停2秒
        time.sleep(2)
    
    # 显示最终统计
    print("\n" + "="*60)
    print("📊 收集完成统计")
    print("="*60)
    
    stats = collector.papers['stats']
    print(f"📚 总论文数: {stats['total']}")
    print(f"✅ 有GitHub链接: {stats['with_github']}")
    
    print("\n📅 按月分布:")
    for month, count in sorted(month_summary.items()):
        bar = "█" * (count // 10)  # 每10篇一个方块
        print(f"  {month}: {count:4d} 篇 {bar}")
    
    if stats.get('categories'):
        print("\n🏷️ 按类别分布 (前10):")
        for category, count in sorted(stats['categories'].items(), 
                                     key=lambda x: x[1], reverse=True)[:10]:
            print(f"  {category:20s}: {count:4d} 篇")
    
    # 计算平均分数
    if collector.papers['papers']:
        scores = [p.get('score', 0) for p in collector.papers['papers'] if p.get('score')]
        if scores:
            avg_score = sum(scores) / len(scores)
            high_quality = len([s for s in scores if s >= 80])
            print(f"\n🎯 质量统计:")
            print(f"  平均分数: {avg_score:.1f}")
            print(f"  高质量论文 (80+分): {high_quality} 篇")
    
    print(f"\n🎉 收集完成！")
    print(f"⏰ 结束时间: {datetime.now()}")
    print("\n📍 访问 http://localhost:8080/paper_research_hub.html 查看结果")

if __name__ == '__main__':
    main()