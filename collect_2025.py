#!/usr/bin/env python3
"""
收集2025年1月到9月的论文数据
"""

import requests
import time
from datetime import datetime

API_BASE = 'http://localhost:5002/api'

def collect_month(year_month):
    """收集指定月份的论文"""
    print(f"\n📅 收集 {year_month} 的论文...")
    
    try:
        response = requests.post(f"{API_BASE}/collect/month", 
                               json={'year_month': year_month},
                               timeout=1800)  # 30分钟超时
        
        if response.status_code == 200:
            data = response.json()
            print(f"  ✅ {year_month} 收集完成:")
            print(f"     - 从源获取: {data['collected']} 篇")
            print(f"     - 新增论文: {data['added']} 篇")
            print(f"     - 数据库总计: {data['stats']['total']} 篇")
            return True, data['collected']
        else:
            print(f"  ❌ {year_month} 收集失败: {response.status_code}")
            return False, 0
            
    except Exception as e:
        print(f"  ❌ {year_month} 收集异常: {e}")
        return False, 0

def main():
    """主函数：收集2025年1-9月数据"""
    print("🚀 开始收集2025年1月到9月的论文数据")
    print("⏰ 开始时间:", datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
    
    # 2025年1月到9月
    months = [
        '2025-01', '2025-02', '2025-03', 
        '2025-04', '2025-05', '2025-06',
        '2025-07', '2025-08', '2025-09'
    ]
    
    successful = []
    failed = []
    total_collected = 0
    
    for month in months:
        success, collected = collect_month(month)
        
        if success:
            successful.append(month)
            total_collected += collected
        else:
            failed.append(month)
        
        # 月份之间暂停3秒
        time.sleep(3)
    
    # 显示最终统计
    print("\n" + "="*60)
    print("📊 收集完成统计")
    print("="*60)
    
    try:
        response = requests.get(f"{API_BASE}/stats")
        if response.status_code == 200:
            stats = response.json()
            print(f"📚 总论文数: {stats['total']}")
            print(f"📈 平均每月: {stats['total'] // len(successful) if successful else 0} 篇")
            
            if stats.get('monthly_count'):
                print("\n📅 按月分布:")
                for month in sorted(stats['monthly_count'].keys()):
                    count = stats['monthly_count'][month]
                    print(f"   {month}: {count} 篇")
            
            if stats.get('categories'):
                print("\n🏷️ 按类别分布:")
                for category, count in sorted(stats['categories'].items(), 
                                             key=lambda x: x[1], reverse=True)[:5]:
                    print(f"   {category}: {count} 篇")
    except:
        pass
    
    print(f"\n✅ 成功收集月份: {successful}")
    if failed:
        print(f"❌ 失败月份: {failed}")
    
    print(f"\n🎉 收集完成！")
    print(f"   总计收集 {total_collected} 篇论文")
    print(f"⏰ 结束时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("\n📍 访问 http://localhost:8080/paper_research_hub.html 查看结果")

if __name__ == '__main__':
    main()