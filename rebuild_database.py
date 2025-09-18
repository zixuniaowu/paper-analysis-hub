#!/usr/bin/env python3
"""
数据库重建脚本
清理本地数据库并从Hugging Face Papers API重新收集2025年1-9月的所有论文
"""

import requests
import json
import time
from datetime import datetime

API_BASE = 'http://localhost:5002/api'

def clear_database():
    """清空本地数据库"""
    print("=== 步骤1: 清空本地数据库 ===")
    
    try:
        response = requests.post(f"{API_BASE}/clear-database")
        if response.status_code == 200:
            print("✓ 数据库清理成功")
            return True
        else:
            print(f"✗ 数据库清理失败: {response.text}")
            return False
    except Exception as e:
        print(f"✗ 数据库清理异常: {e}")
        return False

def collect_month(year_month):
    """收集指定月份的论文"""
    print(f"\n=== 收集 {year_month} 的论文 ===")
    
    try:
        response = requests.post(f"{API_BASE}/collect/month", 
                               json={'year_month': year_month},
                               timeout=3600)  # 1小时超时
        
        if response.status_code == 200:
            data = response.json()
            print(f"✓ {year_month} 收集完成:")
            print(f"  - 从源获取: {data['collected']} 篇")
            print(f"  - 新增论文: {data['added']} 篇")
            print(f"  - 数据库总计: {data['stats']['total']} 篇")
            return True
        else:
            print(f"✗ {year_month} 收集失败: {response.text}")
            return False
            
    except Exception as e:
        print(f"✗ {year_month} 收集异常: {e}")
        return False

def get_current_stats():
    """获取当前统计信息"""
    try:
        response = requests.get(f"{API_BASE}/stats")
        if response.status_code == 200:
            return response.json()
        else:
            return None
    except:
        return None

def main():
    """主函数：执行完整的数据库重建流程"""
    print("🔄 开始数据库重建流程")
    print("时间:", datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
    
    # 步骤1: 清空数据库
    if not clear_database():
        print("❌ 数据库清理失败，退出")
        return
    
    # 步骤2: 按月收集2025年1-9月的论文
    months = ['2025-01', '2025-02', '2025-03', '2025-04', '2025-05', 
              '2025-06', '2025-07', '2025-08', '2025-09']
    
    print(f"\n=== 步骤2: 重新收集 {len(months)} 个月的论文 ===")
    
    successful_months = []
    failed_months = []
    
    for month in months:
        if collect_month(month):
            successful_months.append(month)
        else:
            failed_months.append(month)
        
        # 每个月之间暂停5秒
        time.sleep(5)
    
    # 步骤3: 显示最终统计
    print(f"\n=== 步骤3: 重建完成统计 ===")
    final_stats = get_current_stats()
    
    if final_stats:
        print(f"📊 最终统计:")
        print(f"  - 总论文数: {final_stats['total']}")
        print(f"  - 平均分数: {final_stats.get('average_score', 'N/A')}")
        print(f"  - 高质量论文(80+): {len([1 for p in final_stats.get('papers', []) if p.get('score', 0) >= 80])}")
        
        if final_stats.get('monthly_count'):
            print(f"  - 按月分布:")
            for month, count in sorted(final_stats['monthly_count'].items()):
                print(f"    {month}: {count} 篇")
    
    print(f"\n✅ 成功收集月份: {successful_months}")
    if failed_months:
        print(f"❌ 失败月份: {failed_months}")
    
    print(f"\n🎉 数据库重建完成!")
    print("访问 http://localhost:8080/paper_research_hub.html 查看结果")

if __name__ == '__main__':
    main()