#!/usr/bin/env python3
"""
遍历HuggingFace Papers指定月份的所有论文
"""

import requests
from datetime import datetime, timedelta
import json
import time

def get_papers_for_date(date_str):
    """获取指定日期的论文"""
    url = f"https://huggingface.co/papers/date/{date_str}"
    
    try:
        # 这里应该用实际的网页抓取，简化版本先生成结构
        print(f"正在抓取 {date_str} 的论文...")
        
        # 模拟抓取结果 - 实际应该解析网页内容
        papers = {
            "date": date_str,
            "papers": [
                # 这里应该填入实际抓取到的论文数据
            ],
            "count": 0  # 实际论文数量
        }
        
        return papers
    except Exception as e:
        print(f"抓取 {date_str} 失败: {e}")
        return {"date": date_str, "papers": [], "count": 0}

def crawl_month(year, month):
    """遍历指定月份的所有日期"""
    
    # 获取该月的天数
    if month in [1, 3, 5, 7, 8, 10, 12]:
        days_in_month = 31
    elif month in [4, 6, 9, 11]:
        days_in_month = 30
    else:  # 2月
        if year % 4 == 0 and (year % 100 != 0 or year % 400 == 0):
            days_in_month = 29
        else:
            days_in_month = 28
    
    all_papers = []
    total_count = 0
    
    print(f"\n开始遍历 {year}年{month}月 (共{days_in_month}天)")
    print("=" * 50)
    
    for day in range(1, days_in_month + 1):
        date_str = f"{year:04d}-{month:02d}-{day:02d}"
        
        # 检查日期是否已过（避免抓取未来日期）
        target_date = datetime(year, month, day)
        if target_date > datetime.now():
            print(f"跳过未来日期: {date_str}")
            continue
            
        papers_data = get_papers_for_date(date_str)
        all_papers.append(papers_data)
        total_count += papers_data["count"]
        
        # 避免过于频繁的请求
        time.sleep(0.1)
    
    print(f"\n{year}年{month}月总计: {total_count} 篇论文")
    return all_papers, total_count

def main():
    """主函数"""
    
    # 遍历2025年8月和9月
    months_to_crawl = [
        (2025, 8),  # 8月
        (2025, 9),  # 9月
    ]
    
    all_data = {}
    
    for year, month in months_to_crawl:
        month_papers, month_count = crawl_month(year, month)
        month_key = f"{year}-{month:02d}"
        all_data[month_key] = {
            "papers": month_papers,
            "total_count": month_count
        }
    
    # 保存结果
    output_file = "/home/zixuniaowu/paper/papers_8_9_month_data.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(all_data, f, ensure_ascii=False, indent=2)
    
    print(f"\n结果已保存到: {output_file}")
    
    # 打印总结
    print("\n" + "=" * 50)
    print("月份统计总结:")
    for month_key, data in all_data.items():
        print(f"{month_key}: {data['total_count']} 篇论文")

if __name__ == "__main__":
    main()