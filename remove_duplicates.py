#!/usr/bin/env python3
"""
去除重复论文的脚本
"""

from paper_collector import PaperCollector
import json

def remove_duplicate_papers():
    """去除重复论文"""
    print("🔧 开始去除重复论文...")
    
    # 加载数据
    collector = PaperCollector('papers_data.json')
    
    original_count = len(collector.papers['papers'])
    print(f"📊 原始论文数: {original_count}")
    
    # 用于跟踪已见过的论文
    seen_papers = {}  # key: (id, title), value: paper_index
    duplicates_to_remove = []  # 要删除的索引
    
    # 检查重复
    for i, paper in enumerate(collector.papers['papers']):
        paper_id = paper.get('id', '')
        paper_title = paper.get('title', '').strip()
        
        # 创建唯一标识符
        key = (paper_id, paper_title)
        
        if key in seen_papers:
            # 发现重复
            original_index = seen_papers[key]
            print(f"🔍 发现重复论文:")
            print(f"   原始索引: {original_index} | 重复索引: {i}")
            print(f"   ID: {paper_id}")
            print(f"   标题: {paper_title[:60]}...")
            print(f"   收集时间: {paper.get('collected_at', 'N/A')}")
            
            # 保留最早收集的，删除后面的
            duplicates_to_remove.append(i)
        else:
            # 第一次见到这篇论文
            seen_papers[key] = i
    
    print(f"\\n📋 发现 {len(duplicates_to_remove)} 篇重复论文需要删除")
    
    if duplicates_to_remove:
        # 按索引倒序删除（从后往前删除，避免索引偏移）
        duplicates_to_remove.sort(reverse=True)
        
        for index in duplicates_to_remove:
            paper = collector.papers['papers'][index]
            print(f"🗑️ 删除重复论文: {paper.get('title', 'N/A')[:50]}... (索引: {index})")
            del collector.papers['papers'][index]
        
        # 更新统计信息
        new_count = len(collector.papers['papers'])
        collector.papers['stats']['total'] = new_count
        
        # 重新计算其他统计信息
        with_github = 0
        categories = {}
        monthly_count = {}
        
        for paper in collector.papers['papers']:
            # GitHub统计
            if paper.get('has_github'):
                with_github += 1
            
            # 类别统计
            category = paper.get('primary_category', 'unknown')
            categories[category] = categories.get(category, 0) + 1
            
            # 月份统计
            published = paper.get('published', '')
            if published and len(published) >= 7:  # YYYY-MM格式
                month = published[:7]
                monthly_count[month] = monthly_count.get(month, 0) + 1
        
        collector.papers['stats']['with_github'] = with_github
        collector.papers['stats']['categories'] = categories
        collector.papers['stats']['monthly_count'] = monthly_count
        
        # 保存数据
        with open('papers_data.json', 'w', encoding='utf-8') as f:
            json.dump(collector.papers, f, ensure_ascii=False, indent=2)
        
        print(f"\\n✅ 去重完成!")
        print(f"   原始论文数: {original_count}")
        print(f"   删除重复: {len(duplicates_to_remove)} 篇")
        print(f"   最终论文数: {new_count}")
        print(f"   有GitHub: {with_github} 篇")
        
        # 验证ProgCo论文
        progco_count = 0
        for paper in collector.papers['papers']:
            if 'progco' in paper.get('title', '').lower():
                progco_count += 1
        
        print(f"   剩余ProgCo论文: {progco_count} 篇")
        
    else:
        print("✅ 没有发现重复论文")

if __name__ == '__main__':
    remove_duplicate_papers()