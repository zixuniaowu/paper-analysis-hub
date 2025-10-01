#!/usr/bin/env python3
import json
import re

# Load papers
with open('papers_data.json', 'r', encoding='utf-8') as f:
    data = json.load(f)
    
if isinstance(data, dict):
    papers = data.get('papers', [])
else:
    papers = data

print('\n' + '='*80)
print('📊 針對您的需求篩選的相關論文')
print('='*80)

# 1. 3D CAD 相關論文 - 放寬搜索條件
print('\n\n🔧 需求一：3D CAD文檔標註（鑄造行業湯口標註）')
print('-'*80)

# 更廣泛的關鍵字
cad_keywords = ['3d', 'three', 'dimensional', 'cad', 'annotation', 'label', 
                'segment', 'point', 'cloud', 'mesh', 'surface', 'geometry',
                'shape', 'part', 'component', 'industrial', 'manufacturing',
                'reconstruction', 'modeling', 'voxel', 'volumetric']

found_3d = []
for paper in papers:
    if isinstance(paper, dict):
        title = paper.get('title', '').lower()
        abstract = paper.get('abstract', '').lower()
        
        # 計算關鍵字匹配分數
        match_score = 0
        for kw in cad_keywords:
            if kw in title:
                match_score += 2
            if kw in abstract:
                match_score += 1
        
        if match_score >= 3:  # 至少匹配3分
            paper['match_score'] = match_score
            found_3d.append(paper)

# 排序：先按匹配分數，再按原始分數
found_3d.sort(key=lambda x: (x.get('match_score', 0), x.get('score', 0)), reverse=True)

print('找到 {} 篇相關論文，顯示前8篇：\n'.format(len(found_3d)))

for i, paper in enumerate(found_3d[:8], 1):
    print('\n{}. 📄 {}'.format(i, paper.get('title', '')[:100]))
    print('   論文ID: {}'.format(paper.get('id', 'N/A')))
    print('   評分: {} | 匹配度: {}'.format(paper.get('score', 0), paper.get('match_score', 0)))
    if paper.get('has_github'):
        print('   ✅ 有開源代碼')
    abstract = paper.get('abstract', '')[:150]
    print('   摘要: {}...'.format(abstract))

# 2. 圖像識別相關論文
print('\n\n📸 需求二：街景充電器製造商/型號識別')
print('-'*80)

# 更廣泛的關鍵字
vision_keywords = ['detection', 'detect', 'recognition', 'recogni', 'classification',
                   'classify', 'identification', 'identify', 'street', 'urban', 'scene',
                   'object', 'vision', 'visual', 'yolo', 'rcnn', 'transformer',
                   'real-world', 'equipment', 'device', 'infrastructure']

found_det = []
for paper in papers:
    if isinstance(paper, dict):
        title = paper.get('title', '').lower()
        abstract = paper.get('abstract', '').lower()
        
        # 計算關鍵字匹配分數
        match_score = 0
        for kw in vision_keywords:
            if kw in title:
                match_score += 2
            if kw in abstract:
                match_score += 1
        
        if match_score >= 3:  # 至少匹配3分
            paper['match_score'] = match_score
            found_det.append(paper)

# 排序：先按匹配分數，再按原始分數
found_det.sort(key=lambda x: (x.get('match_score', 0), x.get('score', 0)), reverse=True)

print('找到 {} 篇相關論文，顯示前8篇：\n'.format(len(found_det)))

for i, paper in enumerate(found_det[:8], 1):
    print('\n{}. 📸 {}'.format(i, paper.get('title', '')[:100]))
    print('   論文ID: {}'.format(paper.get('id', 'N/A')))
    print('   評分: {} | 匹配度: {}'.format(paper.get('score', 0), paper.get('match_score', 0)))
    if paper.get('has_github'):
        print('   ✅ 有開源代碼')
    abstract = paper.get('abstract', '')[:150]
    print('   摘要: {}...'.format(abstract))

# 3. 特別推薦的高分論文
print('\n\n⭐ 特別推薦（高分且有代碼的論文）')
print('-'*80)

# 合併兩個列表，找出有GitHub且分數高的
all_relevant = found_3d + found_det
# 去重
unique_papers = {}
for p in all_relevant:
    unique_papers[p.get('id', '')] = p

# 篩選有GitHub且分數高的
with_github = [p for p in unique_papers.values() if p.get('has_github') and p.get('score', 0) >= 80]
with_github.sort(key=lambda x: x.get('score', 0), reverse=True)

print('找到 {} 篇有開源代碼的高分論文：\n'.format(len(with_github)))

for i, paper in enumerate(with_github[:5], 1):
    print('\n{}. ⭐ {}'.format(i, paper.get('title', '')[:100]))
    print('   論文ID: {}'.format(paper.get('id', 'N/A')))
    print('   評分: {}'.format(paper.get('score', 0)))
    github_url = paper.get('github_url', '')
    if github_url:
        print('   🔗 GitHub: {}'.format(github_url))
    print('   類型: {}'.format('3D/CAD相關' if paper in found_3d else '圖像識別相關'))

print('\n' + '='*80)
print('💡 實施建議')
print('='*80)
print('''
對於您的具體需求：

1. 【鑄造行業湯口標註】
   - 建議從上述3D相關論文中選擇分割/標註方法
   - 重點關注工業應用的3D分割技術
   - 可以先用通用模型，再用行業數據微調
   
2. 【充電器識別系統】
   - 採用兩階段方法：檢測 + 分類
   - 第一階段：用YOLO/Faster R-CNN檢測充電器位置
   - 第二階段：用分類模型識別品牌型號
   - 可結合OCR技術讀取設備銘牌信息

訪問 http://localhost:8080/paper_research_hub.html 查看更多論文詳情
''')