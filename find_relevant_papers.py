#!/usr/bin/env python3
import json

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

# 1. 3D CAD 相關論文
print('\n\n🔧 需求一：3D CAD文檔標註（鑄造行業湯口標註）')
print('-'*80)
print('推薦論文（按相關性排序）：\n')

keywords_3d = ['3D', 'CAD', 'annotation', 'labeling', 'segmentation', 'point cloud', 
               'mesh', 'manufacturing', 'industrial', 'part', 'component']
               
found_3d = []
for paper in papers:
    if isinstance(paper, dict):
        title = paper.get('title', '').lower()
        abstract = paper.get('abstract', '').lower()
        # 更嚴格的篩選
        if ('3d' in title or 'cad' in title or 'annotation' in title or 'segment' in title):
            if any(k.lower() in abstract for k in ['annotation', 'label', 'segment', 'part', 'component']):
                found_3d.append(paper)

found_3d.sort(key=lambda x: x.get('score', 0), reverse=True)

for i, paper in enumerate(found_3d[:5], 1):
    print('\n{}. 📄 {}'.format(i, paper.get('title', '')))
    print('   ID: {}'.format(paper.get('id', 'N/A')))
    print('   Score: {}'.format(paper.get('score', 0)))
    if paper.get('has_github'):
        print('   🔗 有GitHub代碼: {}'.format(paper.get('github_url', 'N/A')))
    abstract = paper.get('abstract', '')[:200]
    print('   摘要: {}...'.format(abstract))

# 2. 圖像識別相關論文
print('\n\n📸 需求二：街景充電器製造商/型號識別')
print('-'*80)
print('推薦論文（按相關性排序）：\n')

keywords_detection = ['detection', 'recognition', 'classification', 'street', 'urban',
                     'equipment', 'real-world', 'YOLO', 'vision', 'object']

found_det = []
for paper in papers:
    if isinstance(paper, dict):
        title = paper.get('title', '').lower()
        abstract = paper.get('abstract', '').lower()
        # 更嚴格的篩選
        if ('detection' in title or 'recognition' in title or 'vision' in title or 'yolo' in title):
            if any(k.lower() in abstract for k in ['object', 'real-world', 'equipment', 'classification']):
                found_det.append(paper)

found_det.sort(key=lambda x: x.get('score', 0), reverse=True)

for i, paper in enumerate(found_det[:5], 1):
    print('\n{}. 📸 {}'.format(i, paper.get('title', '')))
    print('   ID: {}'.format(paper.get('id', 'N/A')))
    print('   Score: {}'.format(paper.get('score', 0)))
    if paper.get('has_github'):
        print('   🔗 有GitHub代碼: {}'.format(paper.get('github_url', 'N/A')))
    abstract = paper.get('abstract', '')[:200]
    print('   摘要: {}...'.format(abstract))

print('\n\n' + '='*80)
print('💡 額外建議')
print('='*80)
print('''
1. 對於3D CAD標註任務：
   - 可以考慮使用預訓練的3D分割模型（如PointNet++, DGCNN）
   - 結合少量標註數據進行微調
   - 使用主動學習策略減少標註成本

2. 對於街景充電器識別：
   - 推薦使用YOLO系列或Faster R-CNN進行物體檢測
   - 可以收集充電器品牌/型號的數據集進行分類器訓練
   - 考慮使用OCR技術識別充電器上的文字信息

3. 數據收集建議：
   - 3D標註：可以從公開的CAD數據集開始（如ABC Dataset, ShapeNet）
   - 充電器識別：可以使用Google Street View API收集街景圖片
''')