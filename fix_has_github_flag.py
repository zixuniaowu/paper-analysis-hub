#!/usr/bin/env python3
"""
修复现有论文数据中的has_github字段
"""

from paper_collector import PaperCollector
import json

def fix_has_github_flags():
    """修复所有论文的has_github字段"""
    print("🔧 开始修复has_github字段...")
    
    # 加载数据
    collector = PaperCollector('papers_data.json')
    
    # 统计
    total_papers = len(collector.papers['papers'])
    has_github_url_count = 0
    fixed_count = 0
    
    print(f"📊 总论文数: {total_papers}")
    
    # 修复每篇论文
    for paper in collector.papers['papers']:
        github_url = paper.get('github_url')
        current_has_github = paper.get('has_github')
        
        if github_url and github_url != 'None' and github_url.strip():
            # 有GitHub URL
            has_github_url_count += 1
            if current_has_github != True:
                paper['has_github'] = True
                fixed_count += 1
                
        else:
            # 没有GitHub URL
            if current_has_github != False:
                paper['has_github'] = False
                fixed_count += 1
    
    # 更新统计信息
    stats = collector.papers.get('stats', {})
    stats['with_github'] = has_github_url_count
    collector.papers['stats'] = stats
    
    # 保存数据
    with open('papers_data.json', 'w', encoding='utf-8') as f:
        json.dump(collector.papers, f, ensure_ascii=False, indent=2)
    
    print(f"✅ 修复完成!")
    print(f"   有GitHub URL的论文: {has_github_url_count} 篇")
    print(f"   修复的字段数量: {fixed_count} 个")
    print(f"   统计信息已更新: with_github = {has_github_url_count}")
    
    # 验证修复结果
    print("\n🔍 验证修复结果...")
    
    # 重新加载数据验证
    collector_verify = PaperCollector('papers_data.json')
    
    correct_true = 0
    correct_false = 0
    incorrect = 0
    
    for paper in collector_verify.papers['papers']:
        github_url = paper.get('github_url')
        has_github = paper.get('has_github')
        
        should_be_true = bool(github_url and github_url != 'None' and github_url.strip())
        
        if should_be_true and has_github == True:
            correct_true += 1
        elif not should_be_true and has_github == False:
            correct_false += 1
        else:
            incorrect += 1
            print(f"❌ 错误: {paper['title'][:50]}... | github_url: {github_url} | has_github: {has_github}")
    
    print(f"   ✅ 正确设置为True: {correct_true} 篇")
    print(f"   ✅ 正确设置为False: {correct_false} 篇")
    print(f"   ❌ 仍然错误: {incorrect} 篇")
    
    if incorrect == 0:
        print("\n🎉 所有论文的has_github字段都已正确设置!")
    else:
        print(f"\n⚠️ 还有 {incorrect} 篇论文需要手动检查")

if __name__ == '__main__':
    fix_has_github_flags()