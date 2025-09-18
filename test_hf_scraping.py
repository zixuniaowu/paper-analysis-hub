#!/usr/bin/env python3
"""
测试Hugging Face抓取
"""

import requests
import re
import json

def test_single_date(date_str):
    """测试单个日期的抓取"""
    url = f"https://huggingface.co/papers/date/{date_str}"
    print(f"Testing: {url}")
    
    response = requests.get(url, timeout=30)
    html_content = response.text
    
    print(f"Status: {response.status_code}")
    print(f"Content length: {len(html_content)}")
    
    # 方法1: 查找 SVELTE_HYDRATER 数据
    svelte_pattern = r'<div class="SVELTE_HYDRATER contents" data-target="DailyPapers" data-props="([^"]*)"'
    svelte_match = re.search(svelte_pattern, html_content)
    
    if svelte_match:
        print("✓ Found SVELTE_HYDRATER data")
        try:
            # 解码HTML实体
            props_data = svelte_match.group(1)
            props_data = props_data.replace('&quot;', '"').replace('&amp;', '&')
            data = json.loads(props_data)
            
            if 'dailyPapers' in data:
                papers = data['dailyPapers']
                print(f"✓ Found {len(papers)} papers in dailyPapers")
                
                for i, paper in enumerate(papers[:3]):  # 只显示前3篇
                    print(f"Paper {i+1}: {paper['paper']['id']} - {paper['paper']['title'][:50]}...")
            else:
                print("✗ No dailyPapers in props data")
                print("Available keys:", list(data.keys()))
                
        except Exception as e:
            print(f"✗ JSON parsing error: {e}")
            # 显示一部分原始数据
            print("Raw data sample:")
            print(props_data[:500] + "...")
    else:
        print("✗ No SVELTE_HYDRATER found")
        
    # 方法2: 查找简单的 dailyPapers JSON
    json_pattern = r'"dailyPapers":\[(.*?)\],'
    json_match = re.search(json_pattern, html_content, re.DOTALL)
    
    if json_match:
        print("✓ Found direct dailyPapers JSON data")
        try:
            json_str = '{"dailyPapers":[' + json_match.group(1) + ']}'
            json_str = json_str.replace('&quot;', '"')
            data = json.loads(json_str)
            papers = data['dailyPapers']
            print(f"✓ Parsed {len(papers)} papers")
            
        except Exception as e:
            print(f"✗ JSON parsing error: {e}")
    else:
        print("✗ No direct dailyPapers JSON found")
        
    # 方法2: 简单正则表达式查找 paper ID
    id_pattern = r'"id":"(24\d{2}\.\d+)"'
    ids = re.findall(id_pattern, html_content)
    print(f"Found {len(ids)} paper IDs using regex: {ids[:5]}")
    
    # 检查页面是否包含任何论文信息
    if "arxiv" in html_content.lower():
        print("✓ Page contains 'arxiv' references")
    else:
        print("✗ Page does not contain 'arxiv' references")
        
    # 显示页面的部分内容
    print("\nPage content sample (first 500 chars):")
    print(html_content[:500])

if __name__ == '__main__':
    # 测试几个日期
    test_dates = ['2024-12-18', '2024-12-17', '2024-12-16']
    
    for date in test_dates:
        print("=" * 60)
        test_single_date(date)
        print()