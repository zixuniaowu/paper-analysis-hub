#!/usr/bin/env python3
"""
测试单日论文收集
"""

import requests
import json

def test_single_day():
    """测试收集单日论文"""
    api_url = 'http://localhost:5002/api/collect/month'
    
    # 测试收集2024年12月18日 (只有一天)
    payload = {'year_month': '2024-12'}
    
    print("Testing collection for December 2024...")
    
    try:
        response = requests.post(api_url, json=payload, timeout=300)
        
        if response.status_code == 200:
            data = response.json()
            print("✓ Collection completed successfully")
            print(f"  - Year/Month: {data['year_month']}")
            print(f"  - Collected: {data['collected']} papers")
            print(f"  - Added: {data['added']} papers")
            print(f"  - Total in DB: {data['stats']['total']}")
            
            if data['stats']['monthly_count']:
                print("  - Monthly distribution:")
                for month, count in data['stats']['monthly_count'].items():
                    print(f"    {month}: {count} papers")
            
        else:
            print(f"✗ Collection failed: {response.status_code}")
            print(response.text)
            
    except Exception as e:
        print(f"✗ Error: {e}")

if __name__ == '__main__':
    test_single_day()