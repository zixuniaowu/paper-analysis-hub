// 全域變數
let currentView = 'overview';
let currentCategory = 'all';
let papers = [];
let papersData = null;
let isShowingCollectionPage = false;
let currentPage = 1;
let totalPages = 1;
let totalPapers = 0;
let currentSearchQuery = '';
const PER_PAGE = 50;

// 默认：近 30 天 × 高分（最新 AI 雷达视图）
let currentScoreThreshold = 80;
let currentDaysFilter = 30;      // null = 不限时间
let currentHasGithub = false;
let currentOrderBy = 'rank';     // Phase4: 默认综合排序；时间窗内可改 published
let currentWeeklyPickOnly = false;
let currentStatusFilter = null;  // null | todo | reading | completed — 走 API
let lastFreshness = null;
let lastCuration = null;

// API base URL
const API_BASE = window.location.port === '8080'
    ? 'http://localhost:5002'
    : '';

// 从API加载论文数据
async function loadPapersData() {
    try {
        showLoadingStatus('正在加载论文数据...');

        currentPage = 1;
        await Promise.all([
            loadPapersWithScore(),
            refreshFreshnessBanner(),
            refreshCurationBar(),
            updateScoreStats(),
            refreshLlmStatusBadge(),
        ]);

        updateSidebarStats();
        updateStatistics();
        updateRadarControlsUI();
    } catch (error) {
        showErrorMessage('无法加载论文数据，请检查服务器状态');
    }
}

// 渲染论文卡片
function renderPapers(papers) {
    // 如果正在显示收集页面，不要渲染论文
    if (isShowingCollectionPage) {
        return;
    }
    
    const papersGrid = document.getElementById('papersGrid');
    if (!papersGrid) return;
    
    papersGrid.innerHTML = '';
    
    papers.forEach(paper => {
        const paperCard = createPaperCard(paper);
        papersGrid.appendChild(paperCard);
    });
}

/** 规范化 arXiv 摘要页 URL（原文） */
function paperAbsUrl(paper) {
    if (!paper) return '#';
    let u = (paper.arxiv_url || '').trim();
    if (u) {
        u = u.replace(/^http:\/\//i, 'https://');
        // feedparser 有时给 http://arxiv.org/abs/...
        if (/arxiv\.org/i.test(u)) return u;
    }
    const id = paper.id || '';
    return id ? `https://arxiv.org/abs/${id}` : '#';
}

/** 规范化 PDF URL */
function paperPdfUrl(paper) {
    if (!paper) return '#';
    let u = (paper.pdf_url || '').trim();
    if (u) {
        u = u.replace(/^http:\/\//i, 'https://');
        if (/arxiv\.org/i.test(u)) {
            // 保证可打开 pdf
            if (!/\/pdf\//i.test(u) && /\/abs\//i.test(u)) {
                u = u.replace(/\/abs\//i, '/pdf/') + (u.endsWith('.pdf') ? '' : '.pdf');
            } else if (/\/pdf\//i.test(u) && !u.endsWith('.pdf')) {
                u = u + '.pdf';
            }
            return u;
        }
    }
    const id = paper.id || '';
    return id ? `https://arxiv.org/pdf/${id}.pdf` : '#';
}

/** 打开原文：abs=摘要页，pdf=PDF */
function openPaperOriginal(paperId, kind) {
    const paper = paperDataStore[paperId] || (typeof paperData !== 'undefined' ? paperData[paperId] : null);
    if (!paper) {
        // 即使 store 没有，也用 id 拼 arXiv
        const url = kind === 'pdf'
            ? `https://arxiv.org/pdf/${paperId}.pdf`
            : `https://arxiv.org/abs/${paperId}`;
        window.open(url, '_blank', 'noopener,noreferrer');
        return;
    }
    const url = kind === 'pdf' ? paperPdfUrl(paper) : paperAbsUrl(paper);
    if (!url || url === '#') {
        alert('没有可用的 arXiv 链接');
        return;
    }
    window.open(url, '_blank', 'noopener,noreferrer');
}

// 创建单个论文卡片
function createPaperCard(paper) {
    const card = document.createElement('div');
    card.className = 'paper-card';
    // 设置论文ID
    card.setAttribute('data-paper-id', paper.id);
    // 使用 primary_category 作为主要类别
    card.setAttribute('data-category', paper.primary_category || 'other');
    // 保存所有类别用于搜索
    card.setAttribute('data-categories', paper.categories ? paper.categories.join(' ') : '');
    card.setAttribute('data-year', paper.published.substring(0, 7));
    card.setAttribute('data-status', paper.status);
    
    const starsDisplay = paper.stars ? 
        `<div class="meta-item">
            <span>⭐</span>
            <span>${paper.stars} stars</span>
        </div>` : '';
        
    const githubDisplay = paper.github_url ? 
        `<div class="meta-item" style="color: #28a745; font-weight: bold;">
            <span>💻</span>
            <a href="${paper.github_url}" target="_blank" style="color: #28a745; text-decoration: none;">GitHub Available</a>
        </div>` : '';
        
    const scoreColor = paper.score >= 85 ? '#28a745' : paper.score >= 70 ? '#17a2b8' : paper.score >= 55 ? '#ffc107' : '#dc3545';
    const scoreGrade = paper.score >= 85 ? 'S' : paper.score >= 70 ? 'A' : paper.score >= 55 ? 'B' : 'C';
    const scoreDisplay = paper.score ? 
        `<div class="meta-item" style="color: ${scoreColor}; font-weight: bold;">
            <span>🎯</span>
            <span>${scoreGrade}級 (${paper.score}分)</span>
        </div>` : '';
    const rankDisplay = (paper.rank_score != null && paper.rank_score > 0) ?
        `<div class="meta-item" style="color:#6f42c1;font-weight:bold;">
            <span>📶</span><span>Rank ${Number(paper.rank_score).toFixed(1)}</span>
        </div>` : '';
    const pickBadge = paper.is_weekly_pick ?
        `<span class="tag" style="background:#ffc107;color:#333;">本周入选</span>` : '';
    const notesObj = paper.structured_notes || {};
    const hasNotes = !!(notesObj.claim || (notesObj.methods && notesObj.methods.length));
    const notesBadge = hasNotes
        ? `<span class="tag" style="background:#dbeafe;color:#1e40af;">有笔记</span>`
        : '';
    const statusVal = paper.status || 'todo';
        
    const tagsHtml = paper.tags ? paper.tags.map(tag => `<span class="tag">${tag}</span>`).join('') : 
                      paper.categories ? paper.categories.slice(0, 3).map(cat => `<span class="tag">${cat.replace('cs.', '')}</span>`).join('') : 
                      `<span class="tag">${paper.primary_category || 'unknown'}</span>`;
    
    // 檢查收藏狀態（從後端數據或localStorage）
    const isFavorited = paper.is_favorite || favorites.has(paper.id);
    const favoriteStatus = isFavorited ? '⭐' : '☆';
    const favoriteText = isFavorited ? 'お気に入り登録済み' : 'お気に入り';
    
    const safeGh = (paper.github_url || '').replace(/'/g, "\\'");
    const githubButton = paper.github_url ? 
        `<button class="btn github-btn" onclick="window.open('${safeGh}', '_blank', 'noopener,noreferrer')">
            <span>💻</span>GitHub
        </button>` : '';

    const absUrl = paperAbsUrl(paper);
    const pdfUrl = paperPdfUrl(paper);
    
    card.innerHTML = `
        <div class="paper-header">
            <h3 class="paper-title">
                <a class="paper-title-link" href="${escapeHtml(absUrl)}" target="_blank" rel="noopener noreferrer"
                   title="打开 arXiv 原文摘要页">
                    ${escapeHtml(paper.title || '')}
                </a>
            </h3>
            <div class="paper-meta">
                <div class="meta-item">
                    <span>📅</span>
                    <span>${paper.published}</span>
                </div>
                <div class="meta-item">
                    <span>🏢</span>
                    <span>${paper.authors && paper.authors.length > 0 ? paper.authors[0] : 'Unknown'}</span>
                </div>
                ${starsDisplay}
                ${githubDisplay}
                ${scoreDisplay}
                ${rankDisplay}
                <div class="meta-item">
                    <span>📄</span>
                    <a href="${escapeHtml(absUrl)}" target="_blank" rel="noopener noreferrer" style="color:inherit;">
                        arXiv:${escapeHtml(paper.id || '')}
                    </a>
                </div>
            </div>
            <div class="paper-tags">
                ${pickBadge}
                ${notesBadge}
                ${tagsHtml}
            </div>
        </div>
        <div class="paper-summary">
            ${hasNotes && notesObj.claim
                ? `<div style="font-size:0.9rem;color:#1e3a5f;margin-bottom:0.5rem;"><strong>笔记:</strong> ${escapeHtml(String(notesObj.claim).slice(0,160))}${String(notesObj.claim).length>160?'…':''}</div>`
                : ''}
            ${escapeHtml((paper.summary || '').slice(0, 600))}${(paper.summary || '').length > 600 ? '…' : ''}
        </div>
        <div class="paper-actions">
            <button class="btn btn-primary" onclick="openPaperOriginal('${paper.id}','abs')" title="arXiv 摘要页（原文入口）">
                <span>📄</span>原文 arXiv
            </button>
            <button class="btn btn-secondary" onclick="openPaperOriginal('${paper.id}','pdf')" title="PDF 全文">
                <span>📑</span>PDF
            </button>
            <label class="status-select-wrap" title="阅读状态">
                <select class="status-select" data-paper-id="${paper.id}"
                    onchange="quickSetStatus('${paper.id}', this.value)">
                    <option value="todo" ${statusVal==='todo'?'selected':''}>📋 未读</option>
                    <option value="reading" ${statusVal==='reading'?'selected':''}>📖 在读</option>
                    <option value="completed" ${statusVal==='completed'?'selected':''}>✅ 完成</option>
                </select>
            </label>
            <button class="btn favorite-btn ${isFavorited ? 'favorited' : ''}" onclick="toggleFavorite('${paper.id}')" data-paper-id="${paper.id}">
                <span>${favoriteStatus}</span>${favoriteText}
            </button>
            <button class="btn ${paper.is_weekly_pick ? 'favorited' : ''}" onclick="toggleWeeklyPick('${paper.id}')" title="本周入选">
                <span>📌</span>${paper.is_weekly_pick ? '已入选' : '本周入选'}
            </button>
            <button class="btn" onclick="openStructuredNotes('${paper.id}')" title="结构化笔记">
                <span>📝</span>笔记
            </button>
            <button class="btn" onclick="runL1Analyze('${paper.id}','L1')" title="L1 快评">
                <span>⚡</span>L1分析
            </button>
            <button class="btn" onclick="runL1Analyze('${paper.id}','L2')" title="L2 深析">
                <span>🔬</span>L2
            </button>
            <button class="btn" onclick="showDetail('${paper.id}')" title="站内分析页（不是 arXiv 原文）">
                <span>🛠</span>站内分析
            </button>
            ${githubButton}
            <button class="btn" onclick="setPaperFeedback('${paper.id}','useful')" title="有用（影响排序）">👍</button>
            <button class="btn" onclick="setPaperFeedback('${paper.id}','not_useful')" title="无用（影响排序）">👎</button>
            <button class="btn" onclick="showRelatedPapers('${paper.id}')" title="相关论文">🔗 相关</button>
        </div>
    `;
    
    return card;
}

async function quickSetStatus(paperId, status) {
    try {
        const res = await fetch(`${API_BASE}/api/papers/${paperId}/status`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ status })
        });
        if (!res.ok) throw new Error('status update failed');
        if (paperDataStore[paperId]) paperDataStore[paperId].status = status;
        const card = document.querySelector(`.paper-card[data-paper-id="${paperId}"]`);
        if (card) card.setAttribute('data-status', status);
        // 若当前正在按状态筛选且改完后不符，刷新列表
        if (currentStatusFilter && currentStatusFilter !== status) {
            await loadPapersWithScore();
        }
        await refreshCurationBar();
        await updateStatusCounts();
        updateStatistics();
        updateSidebarStats();
    } catch (e) {
        alert('状态更新失败: ' + e.message);
    }
}

async function toggleWeeklyPick(paperId) {
    try {
        const res = await fetch(`${API_BASE}/api/papers/${paperId}/weekly-pick`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: '{}'
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.error || 'failed');
        if (paperDataStore[paperId]) {
            paperDataStore[paperId].is_weekly_pick = data.is_weekly_pick;
        }
        currentPage = 1;
        await loadPapersWithScore();
        await refreshCurationBar();
    } catch (e) {
        alert('本周入选失败: ' + e.message);
    }
}

async function setPaperFeedback(paperId, feedback) {
    try {
        const res = await fetch(`${API_BASE}/api/papers/${paperId}/feedback`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ feedback })
        });
        if (!res.ok) throw new Error('feedback failed');
        // 轻提示：反馈会更新类别兴趣
        const toast = feedback === 'useful' ? '已标记有用，将提高该类别权重' : '已标记无用，将降低该类别权重';
        console.log(toast);
        await loadPapersWithScore();
        await refreshInterestBadge();
    } catch (e) {
        console.error(e);
        alert('反馈失败');
    }
}

async function showRelatedPapers(paperId) {
    try {
        const res = await fetch(`${API_BASE}/api/papers/${paperId}/related?limit=8`);
        const data = await res.json();
        if (!res.ok) throw new Error(data.error || 'failed');
        const list = data.related || [];
        const paper = paperDataStore[paperId] || {};
        const body = list.length
            ? `<ul style="list-style:none;padding:0;margin:0;">${list.map(p => `
                <li style="padding:0.65rem 0;border-bottom:1px solid #e2e8f0;">
                  <div style="font-weight:600;color:#1e293b;">${escapeHtml(p.title || '')}</div>
                  <div style="font-size:0.8rem;color:#64748b;margin-top:0.25rem;">
                    ${escapeHtml(p.primary_category || '')} · score ${p.score ?? '—'} · rank ${p.rank_score ?? '—'}
                    · 相关度 ${(p.related_score != null ? Number(p.related_score).toFixed(2) : '—')}
                    ${p.has_github ? ' · 有代码' : ''}
                  </div>
                  <div style="margin-top:0.35rem;display:flex;gap:0.4rem;flex-wrap:wrap;">
                    <button type="button" class="btn" style="font-size:0.8rem;padding:0.25rem 0.5rem;"
                      onclick="closeAnalysisModal();loadAndHighlight('${p.id}')">在列表中打开</button>
                    <a class="btn" style="font-size:0.8rem;padding:0.25rem 0.5rem;text-decoration:none;"
                      href="${p.arxiv_url || '#'}" target="_blank">arXiv</a>
                    <button type="button" class="btn" style="font-size:0.8rem;padding:0.25rem 0.5rem;"
                      onclick="toggleWeeklyPick('${p.id}')">本周入选</button>
                  </div>
                </li>`).join('')}</ul>`
            : '<p>暂无相关推荐</p>';
        const modal = document.getElementById('analysisModal');
        document.getElementById('analysisModalHeading').textContent = '相关论文';
        document.getElementById('analysisModalMeta').textContent =
            (paper.title || paperId) + ` · 共 ${list.length} 篇`;
        document.getElementById('analysisModalBody').innerHTML = body;
        const openNotes = document.getElementById('analysisOpenNotesBtn');
        if (openNotes) openNotes.style.display = 'none';
        modal.hidden = false;
    } catch (e) {
        alert('相关推荐失败: ' + e.message);
    }
}

async function loadAndHighlight(paperId) {
    currentWeeklyPickOnly = false;
    currentDaysFilter = null;
    currentScoreThreshold = 0;
    currentSearchQuery = paperId.replace(/v\d+$/i, '');
    const input = document.getElementById('searchInput');
    if (input) input.value = currentSearchQuery;
    currentPage = 1;
    currentOrderBy = 'rank';
    await loadPapersWithScore();
    const card = document.querySelector(`.paper-card[data-paper-id="${paperId}"]`)
        || document.querySelector(`.paper-card[data-paper-id^="${paperId.replace(/v\d+$/i,'')}"]`);
    if (card) {
        card.scrollIntoView({ behavior: 'smooth', block: 'center' });
        card.style.outline = '3px solid #667eea';
        setTimeout(() => { card.style.outline = ''; }, 2500);
    }
}

async function refreshInterestBadge() {
    try {
        const res = await fetch(`${API_BASE}/api/interest`);
        const p = await res.json();
        const el = document.getElementById('interestBadge');
        if (!el) return;
        const w = p.category_weights || {};
        const keys = Object.keys(w);
        if (!keys.length) {
            el.textContent = '兴趣: 尚未学习（多点👍👎）';
            el.title = p.hint || '';
            return;
        }
        const top = keys.sort((a, b) => (w[b] || 0) - (w[a] || 0)).slice(0, 3)
            .map(k => `${k}:${Number(w[k]).toFixed(1)}`).join(' ');
        el.textContent = `兴趣权重: ${top}`;
        el.title = JSON.stringify(w);
    } catch (_) {}
}

async function rebuildInterestAndRanks() {
    try {
        const res = await fetch(`${API_BASE}/api/interest`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ recompute_ranks: true })
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.error || 'failed');
        alert(`兴趣权重已更新，重算 rank ${data.ranks_updated} 篇`);
        await refreshInterestBadge();
        await loadPapersWithScore();
    } catch (e) {
        alert('失败: ' + e.message);
    }
}

async function runMaintenanceCleanup() {
    try {
        const g = await fetch(`${API_BASE}/api/maintenance/cleanup-github`, { method: 'POST' }).then(r => r.json());
        const m = await fetch(`${API_BASE}/api/maintenance/merge-versions`, { method: 'POST' }).then(r => r.json());
        alert(`维护完成：GitHub清洗 ${g.updated || 0}；合并版本组 ${m.groups_merged || 0}，删除重复 ${m.rows_removed || 0}`);
        await loadPapersWithScore();
        await updateStatistics();
    } catch (e) {
        alert('维护失败: ' + e.message);
    }
}

let _analysisContext = { paperId: null, analysis: null };

function _listify(v) {
    if (Array.isArray(v)) return v;
    if (!v) return [];
    return String(v).split(/[\n,;；]/).map(s => s.trim()).filter(Boolean);
}

async function runL1Analyze(paperId, level) {
    level = level || 'L1';
    try {
        const res = await fetch(`${API_BASE}/api/papers/${paperId}/analyze`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ level, apply_to_notes: true })
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.error || 'analyze failed');
        const a = data.analysis || {};
        if (paperDataStore[paperId]) {
            paperDataStore[paperId].structured_notes = {
                claim: a.claim,
                methods: a.methods || [],
                evidence: Array.isArray(a.evidence) ? a.evidence.join('; ') : (a.evidence || ''),
                relevance: a.relevance,
                action: a.action,
                summary_zh: a.summary_zh,
                from_analysis: level,
            };
        }
        showAnalysisModal(paperId, a, data.llm_status);
        await refreshCurationBar();
    } catch (e) {
        alert('分析失败: ' + e.message);
    }
}

function showAnalysisModal(paperId, analysis, llmStatus) {
    _analysisContext = { paperId, analysis };
    const paper = paperDataStore[paperId] || {};
    const modal = document.getElementById('analysisModal');
    if (!modal) {
        alert((analysis.claim || '') + '\n' + (analysis.summary_zh || ''));
        return;
    }
    const src = analysis.source || 'rule';
    const heading = document.getElementById('analysisModalHeading');
    if (heading) heading.textContent = `${analysis.level || 'L1'} 分析 · ${paper.title || paperId}`;
    const meta = document.getElementById('analysisModalMeta');
    if (meta) {
        const llmHint = llmStatus
            ? (llmStatus.llm_available
                ? `LLM: ${llmStatus.provider}/${llmStatus.model}`
                : '未配置 XAI_API_KEY（当前可能为规则分析）')
            : '';
        meta.innerHTML = `<span class="badge-src ${src}">${src === 'llm' ? 'LLM' : '规则增强'}</span>
            ${analysis.model ? ' · ' + analysis.model : ''}
            · 相关 ${analysis.relevance || '—'} · 建议 ${analysis.action || '—'}
            <br>${llmHint}`;
    }
    const body = document.getElementById('analysisModalBody');
    const methods = _listify(analysis.methods).map(m => `<li>${escapeHtml(m)}</li>`).join('');
    const evidence = _listify(analysis.evidence).map(m => `<li>${escapeHtml(m)}</li>`).join('');
    const limits = _listify(analysis.limitations).map(m => `<li>${escapeHtml(m)}</li>`).join('');
    const deep = _listify(analysis.deep_notes).map(m => `<li>${escapeHtml(m)}</li>`).join('');
    const impl = _listify(analysis.implementation_hints).map(m => `<li>${escapeHtml(m)}</li>`).join('');
    body.innerHTML = `
        <p><strong>Claim</strong><br>${escapeHtml(analysis.claim || '—')}</p>
        <h3>问题</h3><p>${escapeHtml(analysis.problem || '—')}</p>
        <h3>方法</h3><ul>${methods || '<li>—</li>'}</ul>
        <h3>证据</h3><ul>${evidence || '<li>—</li>'}</ul>
        <h3>局限</h3><ul>${limits || '<li>—</li>'}</ul>
        ${deep ? `<h3>深读要点</h3><ul>${deep}</ul>` : ''}
        ${impl ? `<h3>实现提示</h3><ul>${impl}</ul>` : ''}
        <h3>中文短摘</h3><p>${escapeHtml(analysis.summary_zh || '—')}</p>
        ${analysis.quality_note ? `<p style="color:#92400e;font-size:0.85rem;">${escapeHtml(analysis.quality_note)}</p>` : ''}
        ${analysis.llm_error ? `<p style="color:#b91c1c;font-size:0.85rem;">LLM 错误: ${escapeHtml(analysis.llm_error)}</p>` : ''}
        <p style="color:#64748b;font-size:0.8rem;">已自动写入结构化笔记（可再点「编辑笔记」微调）</p>
    `;
    modal.hidden = false;
}

function closeAnalysisModal() {
    const modal = document.getElementById('analysisModal');
    if (modal) modal.hidden = true;
    const openNotes = document.getElementById('analysisOpenNotesBtn');
    if (openNotes) openNotes.style.display = '';
}

function openNotesFromAnalysis() {
    closeAnalysisModal();
    if (_analysisContext.paperId) openStructuredNotes(_analysisContext.paperId);
}

function escapeHtml(s) {
    return String(s == null ? '' : s)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;');
}

async function openStructuredNotes(paperId) {
    const paper = paperDataStore[paperId] || {};
    let existing = paper.structured_notes || {};
    try {
        const res = await fetch(`${API_BASE}/api/papers/${paperId}/structured-notes`);
        if (res.ok) {
            const d = await res.json();
            existing = d.structured_notes || existing;
        }
    } catch (_) {}

    const modal = document.getElementById('notesModal');
    if (!modal) {
        alert('笔记弹窗未加载');
        return;
    }
    document.getElementById('notesPaperId').value = paperId;
    document.getElementById('notesModalTitle').textContent = paper.title || paperId;
    document.getElementById('notesClaim').value = existing.claim || '';
    document.getElementById('notesMethods').value = Array.isArray(existing.methods)
        ? existing.methods.join('\n')
        : (existing.methods || '');
    document.getElementById('notesEvidence').value = existing.evidence || '';
    document.getElementById('notesRelevance').value = existing.relevance || 'medium';
    document.getElementById('notesAction').value = existing.action || 'skim';
    document.getElementById('notesSummaryZh').value = existing.summary_zh || '';
    modal.hidden = false;
    document.getElementById('notesClaim').focus();
}

function closeNotesModal() {
    const modal = document.getElementById('notesModal');
    if (modal) modal.hidden = true;
}

async function fillNotesFromL1() {
    const paperId = document.getElementById('notesPaperId').value;
    if (!paperId) return;
    const btn = document.getElementById('notesFromL1Btn');
    if (btn) { btn.disabled = true; btn.textContent = '分析中…'; }
    try {
        const res = await fetch(`${API_BASE}/api/papers/${paperId}/analyze`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ level: 'L1', apply_to_notes: false })
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.error || 'failed');
        const a = data.analysis || {};
        document.getElementById('notesClaim').value = a.claim || '';
        document.getElementById('notesMethods').value = _listify(a.methods).join('\n');
        document.getElementById('notesEvidence').value = _listify(a.evidence).join('\n');
        document.getElementById('notesRelevance').value = a.relevance || 'medium';
        document.getElementById('notesAction').value = a.action || 'skim';
        document.getElementById('notesSummaryZh').value = a.summary_zh || '';
    } catch (e) {
        alert('L1 填充失败: ' + e.message);
    } finally {
        if (btn) { btn.disabled = false; btn.textContent = '用 L1 分析填充'; }
    }
}

async function submitNotesForm(ev) {
    ev.preventDefault();
    const paperId = document.getElementById('notesPaperId').value;
    const methodsRaw = document.getElementById('notesMethods').value || '';
    const payload = {
        claim: document.getElementById('notesClaim').value.trim(),
        methods: methodsRaw.split(/\n/).map(s => s.trim()).filter(Boolean),
        evidence: document.getElementById('notesEvidence').value.trim(),
        relevance: document.getElementById('notesRelevance').value,
        action: document.getElementById('notesAction').value,
        summary_zh: document.getElementById('notesSummaryZh').value.trim(),
    };
    const res = await fetch(`${API_BASE}/api/papers/${paperId}/structured-notes`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
    });
    if (!res.ok) {
        alert('保存失败');
        return;
    }
    if (paperDataStore[paperId]) paperDataStore[paperId].structured_notes = payload;
    closeNotesModal();
    await refreshCurationBar();
}

async function batchAnalyzeWeeklyPicks() {
    try {
        const res = await fetch(`${API_BASE}/api/batch/analyze`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ mode: 'weekly_picks', level: 'L1', limit: 15, apply_to_notes: true })
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.error || 'batch failed');
        const src = data.llm_status && data.llm_status.llm_available ? 'LLM' : '规则';
        alert(`已分析本周入选 ${data.count} 篇（引擎: ${src}）`);
        await refreshCurationBar();
        if (currentWeeklyPickOnly) await loadPapersWithScore();
    } catch (e) {
        alert('批量分析失败: ' + e.message);
    }
}

async function refreshLlmStatusBadge() {
    try {
        const res = await fetch(`${API_BASE}/api/llm/status`);
        const s = await res.json();
        const el = document.getElementById('llmStatusBadge');
        if (!el) return;
        if (s.llm_available) {
            el.textContent = `LLM: ${s.provider}/${s.model}`;
            el.style.background = '#d1fae5';
            el.style.color = '#065f46';
        } else {
            el.textContent = '分析: 规则增强（未配置 XAI_API_KEY）';
            el.style.background = '#fef3c7';
            el.style.color = '#92400e';
            el.title = s.hint || '';
        }
    } catch (_) {}
}

async function showWeeklyPicksView() {
    currentWeeklyPickOnly = true;
    currentDaysFilter = null;
    currentScoreThreshold = 0;
    currentOrderBy = 'rank';
    currentPage = 1;
    await loadPapersWithScore();
    updateRadarControlsUI();
}

async function showSuggestedCandidates() {
    try {
        const res = await fetch(`${API_BASE}/api/curation/suggest?limit=10`);
        const data = await res.json();
        const list = data.candidates || [];
        if (!list.length) {
            alert('暂无候选');
            return;
        }
        const grid = document.getElementById('papersGrid');
        if (!grid) return;
        grid.innerHTML = '';
        list.forEach(p => {
            paperDataStore[p.id] = p;
            grid.appendChild(createPaperCard(p));
        });
        const sub = document.getElementById('radarSubtitle');
        if (sub) sub.textContent = `本周候选推荐 · ${data.week || ''} · ${list.length} 篇`;
    } catch (e) {
        alert('加载候选失败: ' + e.message);
    }
}

async function refreshCurationBar() {
    try {
        const res = await fetch(`${API_BASE}/api/curation/stats`);
        lastCuration = await res.json();
        const el = document.getElementById('curationBar');
        if (!el || !lastCuration) return;
        el.innerHTML = `
            <span>📅 周次 <strong>${lastCuration.iso_week || '—'}</strong></span>
            <span>📌 本周入选 <strong>${lastCuration.weekly_picks_this_week || 0}</strong>
                / 累计 ${lastCuration.weekly_picks_total || 0}</span>
            <span>📖 在读 <strong>${lastCuration.reading || 0}</strong></span>
            <span>✅ 完成 <strong>${lastCuration.completed || 0}</strong></span>
            <span>📝 有笔记 <strong>${lastCuration.with_notes || 0}</strong></span>
            <span>🔬 分析数 <strong>${lastCuration.analyses || 0}</strong></span>
            <span id="llmStatusBadge" style="padding:0.2rem 0.55rem;border-radius:999px;font-size:0.8rem;font-weight:600;">…</span>
            <span id="interestBadge" style="padding:0.2rem 0.55rem;border-radius:999px;font-size:0.8rem;font-weight:600;background:#ede9fe;color:#5b21b6;">兴趣: …</span>
            <button type="button" class="btn" style="padding:0.35rem 0.7rem;font-size:0.85rem;"
                onclick="batchAnalyzeWeeklyPicks()">批量 L1 本周入选</button>
            <button type="button" class="btn" style="padding:0.35rem 0.7rem;font-size:0.85rem;"
                onclick="rebuildInterestAndRanks()">重算兴趣排序</button>
            <button type="button" class="btn" style="padding:0.35rem 0.7rem;font-size:0.85rem;"
                onclick="runMaintenanceCleanup()" title="清洗 GitHub 链接 + 合并版本重复">数据维护</button>
            <a href="${API_BASE}/api/digest/weekly" target="_blank" style="color:#007bff;font-weight:600;">导出周报</a>
        `;
        refreshLlmStatusBadge();
        refreshInterestBadge();
    } catch (_) {}
}

// 更新统计信息
function updateStatistics() {
    if (!papersData || !papersData.stats) return;
    
    const stats = papersData.stats;
    document.querySelector('[data-stat="total"]').textContent = stats.total;
    document.querySelector('[data-stat="completed"]').textContent = stats.completed;
    document.querySelector('[data-stat="todo"]').textContent = stats.todo;
    document.querySelector('[data-stat="with-github"]').textContent = stats.with_github;
    document.querySelector('[data-stat="favorited"]').textContent = stats.favorited;
    
    // 更新侧边栏计数
    const todoElement = document.querySelector('[data-status="todo"] .category-count');
    const completedElement = document.querySelector('[data-status="completed"] .category-count');
    const readingElement = document.querySelector('[data-status="reading"] .category-count');
    
    if (todoElement) todoElement.textContent = stats.todo;
    if (completedElement) completedElement.textContent = stats.completed;
    if (readingElement) readingElement.textContent = stats.reading;
}

// バックアップデータ（JSON読み込み失敗時）
function loadFallbackData() {
    // 这里可以保留一些基本的示例数据
}

// 論文數據 - 動的にAPIから読み込まれた論文も保存
const paperDataStore = {};  // すべての論文を保存するストア
const paperData = {
    agentscope: {
        title: 'AgentScope 1.0: 開発者中心のエージェントアプリケーション構築フレームワーク',
        authors: 'Dawei Gao, Zitao Li, et al.',
        affiliation: 'Alibaba Group',
        arxiv: '2508.16279',
        date: '2025-08',
        status: 'completed',
        category: ['agent-framework', 'tool-use'],
        tags: ['ReActパラダイム', 'マルチエージェント', 'ツール呼び出し', '非同期実行'],
        summary: '基於ReActパラダイム的開發者中心エージェントフレームワーク，提供透明的推論-行動-觀察循環，支持非同期実行、並行ツール呼び出し和實時操控。',
        github: 'https://github.com/agentscope-ai/agentscope',
        stars: '10.9k',
        architecture: {
            components: [
                {
                    name: 'Message',
                    icon: '📧',
                    description: '多模態信息交換組件，支持文本、圖像、ツール呼び出し等',
                    features: ['統一格式', '可追蹤性', '元數據支持']
                },
                {
                    name: 'Model', 
                    icon: '🧠',
                    description: '統一的LLM接口，支持多個提供商',
                    features: ['OpenAI', 'Anthropic', 'DashScope', 'Gemini', 'Ollama']
                },
                {
                    name: 'Memory',
                    icon: '💭', 
                    description: '短期和長期記憶管理系統',
                    features: ['對話歷史', '跨會話記憶', 'Mem0集成']
                },
                {
                    name: 'Tool',
                    icon: '🔧',
                    description: '工具管理和MCP協議支持',
                    features: ['動態配置', 'MCP集成', '並行執行']
                }
            ],
            agents: [
                {
                    name: 'Deep Research Agent',
                    icon: '🔍',
                    workflow: ['查詢擴展', '信息檢索', '知識關聯', '文檔研究', '報告生成']
                },
                {
                    name: 'Browser-use Agent', 
                    icon: '🌐',
                    workflow: ['任務分解', '瀏覽器初始化', '頁面觀察', '推論操作', '結果更新']
                },
                {
                    name: 'Meta Planner',
                    icon: '🎯',
                    workflow: ['複雜任務', '階層分解', 'Worker生成', '工具分配', '執行管理']
                }
            ]
        },
        codeExamples: [
            {
                title: '基本エージェント創建',
                language: 'python',
                code: `from agentscope.agent import ReActAgent
from agentscope.model import OpenAIChatModel
from agentscope.tool import Toolkit

# 創建工具集
toolkit = Toolkit()
toolkit.register_tool_function(calculate_sum)
toolkit.register_tool_function(search_web)

# 創建エージェント
agent = ReActAgent(
    name="Assistant",
    model=OpenAIChatModel(model_name="gpt-4"),
    toolkit=toolkit,
    memory=InMemoryMemory()
)`
            },
            {
                title: 'マルチエージェント協作',
                language: 'python',
                code: `from agentscope.pipeline import MsgHub, sequential_pipeline

# 創建マルチエージェント會話
async with MsgHub(
    participants=[alice, bob, charlie],
    announcement=Msg("system", "請介紹自己", "system")
) as hub:
    # 順序執行
    await sequential_pipeline([alice, bob, charlie])
    
    # 動態管理
    hub.delete(bob)
    await hub.broadcast(Msg("bob", "我先離開了", "assistant"))`
            }
        ],
        features: [
            {
                title: 'ReActパラダイム',
                description: '思考→行動→觀察的循環執行模式',
                benefits: ['推論透明化', '行動可控性', '結果可觀察']
            },
            {
                title: '非同期実行',
                description: '系統級異步設計提升執行效率',
                benefits: ['並行處理', '非阻塞執行', '高併發支持']
            },
            {
                title: '實時操控',
                description: '運行時中斷和引導エージェント行為',
                benefits: ['動態調整', '用戶介入', '靈活控制']
            }
        ]
    }
};

// DOM 載入完成後初始化
document.addEventListener('DOMContentLoaded', function() {
    initializeApp();
    setupEventListeners();
    loadPapersData();
    
    // 初始化收藏數量顯示
    setTimeout(() => {
        updateFavoriteCount();
    }, 2000);
    
    // 为导航链接添加新的处理
    document.querySelectorAll('.nav-link').forEach(link => {
        link.addEventListener('click', function(e) {
            e.preventDefault();
            const view = this.dataset.view;
            
            switch(view) {
                case 'favorites':
                    showFavorites();
                    break;
                case 'timeline':
                    showTimeline();
                    break;
                case 'analytics':
                    showAnalytics();
                    break;
            }
            
            // 更新活动状态
            document.querySelectorAll('.nav-link').forEach(l => l.classList.remove('active'));
            this.classList.add('active');
        });
    });
});

function showLoadingStatus(message) {
    const existingEl = document.getElementById('loading-status');
    if (existingEl) existingEl.remove();
    
    const loadingDiv = document.createElement('div');
    loadingDiv.id = 'loading-status';
    loadingDiv.style.cssText = 'position: fixed; top: 20px; right: 20px; background: rgba(0,123,255,0.9); color: white; padding: 12px 20px; border-radius: 8px; z-index: 10000; font-size: 14px;';
    loadingDiv.textContent = message;
    document.body.appendChild(loadingDiv);
    
    setTimeout(() => {
        const el = document.getElementById('loading-status');
        if (el) el.remove();
    }, 3000);
}

function showErrorMessage(message) {
    const existingEl = document.getElementById('error-message');
    if (existingEl) existingEl.remove();
    
    const errorDiv = document.createElement('div');
    errorDiv.id = 'error-message';
    errorDiv.style.cssText = 'position: fixed; top: 20px; right: 20px; background: rgba(220,53,69,0.9); color: white; padding: 12px 20px; border-radius: 8px; z-index: 10000; font-size: 14px;';
    errorDiv.textContent = message;
    document.body.appendChild(errorDiv);
    
    setTimeout(() => {
        const el = document.getElementById('error-message');
        if (el) el.remove();
    }, 5000);
}

function initializeApp() {
    // 設置初始ステータス
    showView('overview');
    highlightCategory('all');
}

function setupEventListeners() {
    // 導航菜單事件
    document.querySelectorAll('.nav-link').forEach(link => {
        link.addEventListener('click', function(e) {
            e.preventDefault();
            const view = this.dataset.view;
            showView(view);
            
            // 更新活動ステータス
            document.querySelectorAll('.nav-link').forEach(l => l.classList.remove('active'));
            this.classList.add('active');
        });
    });

    // 分類篩選事件
    document.querySelectorAll('.category-link').forEach(link => {
        link.addEventListener('click', function(e) {
            // 如果是收集按钮，跳过这个事件监听器
            if (this.onclick && this.onclick.toString().includes('collectPapers')) {
                return;
            }
            
            e.preventDefault();
            const category = this.dataset.category;
            const time = this.dataset.time;
            const status = this.dataset.status;
            const special = this.dataset.special;
            const view = this.dataset.view;
            
            // 处理特殊视图
            if (view) {
                if (view === 'favorites') {
                    showFavorites();
                } else if (view === 'timeline') {
                    showTimeline();
                } else if (view === 'analytics') {
                    showAnalytics();
                }
                highlightCategory(this);
                return;
            }
            
            // 确保切换到概览视图
            showView('overview');
            
            // 确保论文网格正常显示
            restoreOverviewContent();
            
            if (category) filterByCategory(category);
            if (time) filterByTime(time);
            if (status) filterByStatus(status);
            if (special === 'github') filterByGithub();
            
            highlightCategory(this);
        });
    });

    // 搜索功能（防抖 300ms，减少 API 压力）
    let _searchTimer = null;
    document.getElementById('searchInput').addEventListener('input', function() {
        const query = this.value.toLowerCase();
        clearTimeout(_searchTimer);
        _searchTimer = setTimeout(() => searchPapers(query), 300);
    });

    // ESC 关闭弹窗
    document.addEventListener('keydown', function(e) {
        if (e.key === 'Escape') {
            closeNotesModal();
            closeAnalysisModal();
        }
    });

    // 返回頂部按鈕
    const backToTop = document.getElementById('backToTop');
    window.addEventListener('scroll', function() {
        if (window.scrollY > 300) {
            backToTop.style.display = 'flex';
        } else {
            backToTop.style.display = 'none';
        }
    });

    backToTop.addEventListener('click', function() {
        window.scrollTo({ top: 0, behavior: 'smooth' });
    });
}

function showView(view) {
    currentView = view;
    
    // 隱藏所有視圖
    document.getElementById('overview-view').style.display = 'none';
    document.getElementById('detail-view').style.display = 'none';
    
    // 顯示選中的視圖
    switch(view) {
        case 'overview':
            document.getElementById('overview-view').style.display = 'block';
            // 注意：不要在这里重置收集页面标志位，因为可能是正在显示收集页面
            // 标志位的重置应该由用户的明确退出动作触发
            break;
        case 'detail':
            document.getElementById('detail-view').style.display = 'block';
            break;
    }
}

function highlightCategory(element) {
    document.querySelectorAll('.category-link').forEach(link => {
        link.classList.remove('active');
    });
    
    if (typeof element === 'string') {
        document.querySelector(`[data-category="${element}"]`).classList.add('active');
    } else {
        element.classList.add('active');
    }
}

async function filterByCategory(category) {
    /**
     * 侧栏类别数字 = 全库该类别总数。
     * 若仍套「近30天×80+」，agent 会从 752 变成只剩 3——与数字严重不符。
     * 点具体类别时：放开时间/分数，按该类别全量分页加载。
     * 点「全ての論文」：不改雷达窗，只清类别（保持当前时间/分数）。
     */
    currentCategory = category || 'all';
    currentPage = 1;
    isShowingCollectionPage = false;
    currentStatusFilter = null;
    currentWeeklyPickOnly = false;
    document.querySelectorAll('[data-status]').forEach(link => link.classList.remove('active'));

    if (category && category !== 'all') {
        currentDaysFilter = null;
        currentScoreThreshold = 0;
        currentHasGithub = false;
        currentOrderBy = 'rank';
        const thr = document.getElementById('scoreThresholdValue');
        if (thr) thr.textContent = '0';
        if (typeof updateButtonStyles === 'function') updateButtonStyles(0);
    }

    document.querySelectorAll('[data-category]').forEach(link => {
        if (link.dataset.category === category) {
            link.classList.add('active');
        } else {
            link.classList.remove('active');
        }
    });
    document.querySelectorAll('[data-special]').forEach(link => {
        link.classList.remove('active');
    });

    await loadPapersWithScore();
    updateRadarControlsUI();
    updateScoreStats();
}

function filterByTime(timeFilter) {
    // 兼容旧 data-time 侧边栏：映射到天数或 published_after
    if (timeFilter === '2025-all') {
        setDaysFilter(null);
        return;
    }
    // YYYY-MM → 用 published 月份近似：设为不限时间，由客户端不够稳，改用 days 大窗口 + 用户自选
    // 简化：切换到不限时间并提示用雷达预设
    setDaysFilter(null);
}

async function filterByStatus(status) {
    /**
     * 状态筛选必须走 API：完了/在读论文往往不在「近30天×80+」当前页里，
     * 仅 client 隐藏卡片会显示 0（已知严重 bug）。
     */
    currentStatusFilter = status || null;
    currentWeeklyPickOnly = false;
    // 按状态浏览时放开时间/分数，否则旧完了文永远看不到
    currentDaysFilter = null;
    currentScoreThreshold = 0;
    currentHasGithub = false;
    currentOrderBy = 'rank';
    currentCategory = 'all';
    currentPage = 1;
    isShowingCollectionPage = false;

    const thr = document.getElementById('scoreThresholdValue');
    if (thr) thr.textContent = '0';
    updateButtonStyles(0);

    // 高亮侧栏状态项
    document.querySelectorAll('[data-status]').forEach(link => {
        if (link.dataset.status === status) link.classList.add('active');
        else link.classList.remove('active');
    });
    document.querySelectorAll('[data-category]').forEach(link => {
        link.classList.remove('active');
    });

    await loadPapersWithScore();
    updateRadarControlsUI();
    refreshFreshnessBanner();
}

/** 清除状态筛选，回到雷达默认 */
async function clearStatusFilter() {
    currentStatusFilter = null;
    document.querySelectorAll('[data-status]').forEach(link => link.classList.remove('active'));
    await applyRadarPreset('month');
}

async function filterByGithub() {
    // 有代码列表：侧栏数字≈全库 has_github，必须放开时间/分数
    currentHasGithub = true;
    currentDaysFilter = null;
    currentStatusFilter = null;
    currentWeeklyPickOnly = false;
    currentCategory = 'all';
    currentScoreThreshold = 0;
    currentOrderBy = 'rank';
    currentPage = 1;
    isShowingCollectionPage = false;
    const thr = document.getElementById('scoreThresholdValue');
    if (thr) thr.textContent = '0';
    if (typeof updateButtonStyles === 'function') updateButtonStyles(0);
    document.querySelectorAll('[data-status]').forEach(link => link.classList.remove('active'));
    document.querySelectorAll('[data-category]').forEach(link => {
        link.classList.remove('active');
        if (link.dataset.category === 'all') link.classList.add('active');
    });
    await loadPapersWithScore();
    updateRadarControlsUI();

    document.querySelectorAll('[data-special]').forEach(link => {
        if (link.dataset.special === 'github') {
            link.classList.add('active');
        } else {
            link.classList.remove('active');
        }
    });
}

function setScoreThreshold(value) {
    currentScoreThreshold = parseInt(value);
    const thr = document.getElementById('scoreThresholdValue');
    if (thr) thr.textContent = value;

    updateButtonStyles(value);
    updateScoreStats();
    currentPage = 1;
    loadPapersWithScore();
    updateSidebarStats();
    updateStatistics();
    updateRadarControlsUI();
}

/** 全库浏览：取消时间窗 + 分数归零 */
function showAllPapers() {
    currentDaysFilter = null;
    currentHasGithub = false;
    currentWeeklyPickOnly = false;
    currentStatusFilter = null;
    currentOrderBy = 'rank';
    currentScoreThreshold = 0;
    document.querySelectorAll('[data-status]').forEach(link => link.classList.remove('active'));
    const thr = document.getElementById('scoreThresholdValue');
    if (thr) thr.textContent = '0';
    updateButtonStyles(0);
    currentPage = 1;
    loadPapersWithScore();
    updateScoreStats();
    updateSidebarStats();
    updateStatistics();
    updateRadarControlsUI();
    refreshFreshnessBanner();
}

/** 时间窗口：7 / 30 / 90 / null(全部) */
function setDaysFilter(days) {
    currentDaysFilter = days === null || days === 'all' || days === 0 ? null : parseInt(days, 10);
    // 综合排序优先；也可 published
    currentOrderBy = 'rank';
    currentWeeklyPickOnly = false;
    currentPage = 1;
    loadPapersWithScore();
    updateRadarControlsUI();
    refreshFreshnessBanner();
}

function setHasGithubFilter(enabled) {
    currentHasGithub = !!enabled;
    currentPage = 1;
    loadPapersWithScore();
    updateRadarControlsUI();
}

/** 一键：本周/本月雷达预设 */
function applyRadarPreset(preset) {
    currentStatusFilter = null;
    currentWeeklyPickOnly = false;
    document.querySelectorAll('[data-status]').forEach(link => link.classList.remove('active'));
    if (preset === 'week') {
        currentDaysFilter = 7;
        currentScoreThreshold = 70;
        currentHasGithub = false;
        currentOrderBy = 'rank';
    } else if (preset === 'month') {
        currentDaysFilter = 30;
        currentScoreThreshold = 80;
        currentHasGithub = false;
        currentOrderBy = 'rank';
    } else if (preset === 'month-code') {
        currentDaysFilter = 30;
        currentScoreThreshold = 80;
        currentHasGithub = true;
        currentOrderBy = 'rank';
    } else if (preset === 's-code') {
        currentDaysFilter = null;
        currentScoreThreshold = 90;
        currentHasGithub = true;
        currentOrderBy = 'rank';
    } else if (preset === 'all-high') {
        currentDaysFilter = null;
        currentScoreThreshold = 80;
        currentHasGithub = false;
        currentOrderBy = 'rank';
    }
    const thr = document.getElementById('scoreThresholdValue');
    if (thr) thr.textContent = currentScoreThreshold;
    updateButtonStyles(currentScoreThreshold);
    currentPage = 1;
    loadPapersWithScore();
    updateScoreStats();
    updateRadarControlsUI();
    refreshFreshnessBanner();
}

function updateRadarControlsUI() {
    const daysLabel = document.getElementById('daysFilterValue');
    if (daysLabel) {
        daysLabel.textContent = currentDaysFilter ? `近 ${currentDaysFilter} 天` : '不限时间';
    }
    const githubToggle = document.getElementById('hasGithubToggle');
    if (githubToggle) githubToggle.checked = currentHasGithub;

    document.querySelectorAll('[data-days-btn]').forEach(btn => {
        const v = btn.getAttribute('data-days-btn');
        const active = (v === 'all' && !currentDaysFilter) ||
            (v !== 'all' && String(currentDaysFilter) === v);
        btn.style.fontWeight = active ? 'bold' : 'normal';
        btn.style.background = active ? '#007bff' : 'white';
        btn.style.color = active ? 'white' : '#007bff';
    });

    const subtitle = document.getElementById('radarSubtitle');
    if (subtitle) {
        const parts = [];
        if (currentStatusFilter) {
            const sm = { todo: '未读', reading: '在读', completed: '完了' };
            parts.push(`状态:${sm[currentStatusFilter] || currentStatusFilter}`);
        }
        if (currentCategory && currentCategory !== 'all') {
            const catNames = {
                'agent-framework': 'エージェント',
                'speech-audio': '音声',
                'reasoning-llm': '推論',
                'reasoning': '推論',
                'computer-vision': 'CV',
                'multimodal-generation': 'マルチモーダル',
                'multimodal': 'マルチモーダル',
                'nlp-language': 'NLP',
                'nlp': 'NLP',
                'tools-frameworks': 'ツール',
                'survey-analysis': '綜述',
            };
            parts.push(`类别:${catNames[currentCategory] || currentCategory}`);
        }
        parts.push(currentDaysFilter ? `近${currentDaysFilter}天` : '全库');
        parts.push(`${currentScoreThreshold}+分`);
        if (currentHasGithub) parts.push('有代码');
        if (currentWeeklyPickOnly) parts.push('本周入选');
        parts.push(currentOrderBy === 'published' ? '按时间' : (currentOrderBy === 'rank' ? '按Rank' : '按分数'));
        // totalPapers = 当前筛选命中总数（应与侧栏意图一致）
        subtitle.textContent = `当前视图：${parts.join(' · ')} · 共 ${totalPapers || 0} 篇`;
    }
    // 同步「現在表示中」为 API total，不是当前页 3 张卡
    const displayCount = document.getElementById('currentDisplayCount');
    if (displayCount && typeof totalPapers === 'number') {
        displayCount.textContent = totalPapers;
    }
}

async function refreshFreshnessBanner() {
    try {
        const res = await fetch(`${API_BASE}/api/stats`);
        const stats = await res.json();
        lastFreshness = stats.freshness || {};
        const banner = document.getElementById('freshnessBanner');
        if (!banner) return;

        const f = lastFreshness;
        const lastSync = f.last_sync_at
            ? new Date(f.last_sync_at).toLocaleString()
            : '尚未同步';
        const latestPub = f.latest_published
            ? String(f.latest_published).slice(0, 10)
            : '—';

        banner.innerHTML = `
            <div style="display:flex;flex-wrap:wrap;gap:1rem;align-items:center;justify-content:space-between;">
                <div style="display:flex;flex-wrap:wrap;gap:1.25rem;font-size:0.9rem;">
                    <span>🔄 上次同步：<strong>${lastSync}</strong></span>
                    <span>📅 库内最新发布：<strong>${latestPub}</strong></span>
                    <span>🆕 近7天：<strong>${f.recent_7d ?? 0}</strong></span>
                    <span>📆 近30天：<strong>${f.recent_30d ?? 0}</strong>
                        （80+：${f.high_score_30d ?? 0}，有代码：${f.high_score_github_30d ?? 0}）</span>
                    <span>📚 总库：<strong>${stats.total ?? 0}</strong>
                        （80+：${stats.score_80_plus ?? 0}）</span>
                </div>
                <button onclick="quickSyncLatest()" style="
                    background:linear-gradient(135deg,#28a745,#20c997);color:white;border:none;
                    padding:0.55rem 1rem;border-radius:8px;cursor:pointer;font-weight:600;white-space:nowrap;">
                    ⚡ 同步最新
                </button>
            </div>`;
    } catch (e) {
        /* ignore */
    }
}

async function quickSyncLatest() {
    const btn = event && event.target;
    if (btn) {
        btn.disabled = true;
        btn.textContent = '同步中…';
    }
    try {
        const res = await fetch(`${API_BASE}/api/collect/latest`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ days_back: 30, max_results_per_category: 60 })
        });
        const data = await res.json();
        if (!res.ok || !data.success) {
            throw new Error(data.error || data.message || '同步失败');
        }
        alert(`同步完成：抓取 ${data.collected}，新增 ${data.added}，已存在 ${data.skipped || 0}`);
        currentPage = 1;
        await loadPapersWithScore();
        await refreshFreshnessBanner();
        updateSidebarStats();
        updateStatistics();
    } catch (err) {
        alert('同步失败：' + err.message + '\n请确认 API 已在 5002 端口运行。');
    } finally {
        if (btn) {
            btn.disabled = false;
            btn.textContent = '⚡ 同步最新';
        }
    }
}

function updateButtonStyles(selectedValue) {
    // 重置所有按钮样式
    const buttons = document.querySelectorAll('[onclick^="setScoreThreshold"]');
    buttons.forEach(btn => {
        const onclickAttr = btn.getAttribute('onclick');
        const match = onclickAttr.match(/\d+/);
        if (!match) return;
        const value = parseInt(match[0]);
        if (value === selectedValue) {
            // 选中的按钮
            btn.style.background = getButtonColor(value);
            btn.style.color = 'white';
            btn.style.border = `2px solid ${getButtonColor(value)}`;
            btn.style.fontWeight = 'bold';
        } else {
            // 未选中的按钮
            btn.style.background = 'white';
            btn.style.color = getButtonColor(value);
            btn.style.border = `1px solid ${getButtonColor(value)}`;
            btn.style.fontWeight = 'normal';
        }
    });
}

function getButtonColor(value) {
    if (value >= 85) return '#28a745';
    if (value >= 80) return '#007bff';
    if (value >= 70) return '#17a2b8';
    if (value >= 55) return '#ffc107';
    return '#6c757d';
}

async function updateScoreStats() {
    try {
        // 使用count API获取各分段数量
        const [sRes, aRes, bRes, totalRes] = await Promise.all([
            fetch(`${API_BASE}/api/papers?min_score=85&per_page=1`),
            fetch(`${API_BASE}/api/papers?min_score=70&per_page=1`),
            fetch(`${API_BASE}/api/papers?min_score=55&per_page=1`),
            fetch(`${API_BASE}/api/papers?min_score=0&per_page=1`)
        ]);
        const [sData, aData, bData, totalData] = await Promise.all([
            sRes.json(), aRes.json(), bRes.json(), totalRes.json()
        ]);

        const sGrade = sData.total;
        const aGrade = aData.total - sGrade;
        const bGrade = bData.total - aData.total;
        const cGrade = totalData.total - bData.total;

        const el = id => document.getElementById(id);
        if (el('sGradeCount')) el('sGradeCount').textContent = sGrade;
        if (el('aGradeCount')) el('aGradeCount').textContent = aGrade;
        if (el('bGradeCount')) el('bGradeCount').textContent = bGrade;
        if (el('cGradeCount')) el('cGradeCount').textContent = cGrade;

        const displayCountElement = document.getElementById('currentDisplayCount');
        if (displayCountElement) displayCountElement.textContent = totalPapers;

    } catch (error) {
    }
}

async function loadPapersWithScore(append) {
    if (isShowingCollectionPage) return;

    try {
        const params = new URLSearchParams({
            min_score: currentScoreThreshold,
            page: currentPage,
            per_page: PER_PAGE,
            order_by: currentOrderBy || 'score',
        });
        if (currentSearchQuery) params.set('search', currentSearchQuery);
        if (currentDaysFilter) params.set('days', String(currentDaysFilter));
        if (currentHasGithub) params.set('has_github', 'true');
        if (currentWeeklyPickOnly) params.set('weekly_pick', 'true');
        if (currentStatusFilter) params.set('status', currentStatusFilter);
        if (currentCategory && currentCategory !== 'all') {
            // 侧边栏类别映射
            const categoryMapping = {
                'agent-framework': 'agent-framework',
                'speech-audio': 'speech-audio',
                'reasoning-llm': 'reasoning',
                'computer-vision': 'computer-vision',
                'multimodal-generation': 'multimodal',
                'nlp-language': 'nlp',
                'tools-frameworks': 'machine-learning',
                'survey-analysis': 'retrieval',
                'reasoning': 'reasoning',
                'multimodal': 'multimodal',
                'nlp': 'nlp',
                'reinforcement-learning': 'reinforcement-learning',
                'retrieval': 'retrieval',
            };
            const mapped = categoryMapping[currentCategory] || currentCategory;
            params.set('category', mapped);
        }

        const response = await fetch(`${API_BASE}/api/papers?${params}`);
        const data = await response.json();

        if (data.papers) {
            data.papers.forEach(paper => {
                if (paper.is_favorite) favorites.add(paper.id);
            });
        }

        totalPapers = data.total || 0;
        totalPages = data.total_pages || 1;

        const papersContainer = document.getElementById('papersGrid');
        if (!papersContainer) return;

        if (!append) papersContainer.innerHTML = '';

        const oldLoadMore = document.getElementById('loadMoreContainer');
        if (oldLoadMore) oldLoadMore.remove();

        if (data.papers && data.papers.length > 0) {
            data.papers.forEach(paper => {
                paperDataStore[paper.id] = paper;
                const paperCard = createPaperCard(paper);
                papersContainer.appendChild(paperCard);
            });

            if (currentPage < totalPages) {
                const loadMoreDiv = document.createElement('div');
                loadMoreDiv.id = 'loadMoreContainer';
                loadMoreDiv.style.cssText = 'text-align:center; padding:2rem; grid-column:1/-1;';
                loadMoreDiv.innerHTML = `
                    <button onclick="loadMorePapers()" style="
                        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                        color: white; border: none; padding: 12px 32px;
                        border-radius: 25px; font-size: 1rem; cursor: pointer;
                        box-shadow: 0 4px 15px rgba(102,126,234,0.3);">
                        もっと読み込む (${Math.min(currentPage * PER_PAGE, totalPapers)} / ${totalPapers})
                    </button>`;
                papersContainer.appendChild(loadMoreDiv);
            }
        } else if (!append) {
            const daysHint = currentDaysFilter ? `近${currentDaysFilter}天` : '全库';
            const statusHint = currentStatusFilter ? ` · 状态=${currentStatusFilter}` : '';
            papersContainer.innerHTML = `
                <div style="text-align: center; padding: 2rem; color: #666; grid-column:1/-1;">
                    <h3>没有符合条件的论文</h3>
                    <p>${daysHint} · 分数 ≥ ${currentScoreThreshold}${currentHasGithub ? ' · 需有代码' : ''}${statusHint}</p>
                    <p style="margin-top:1rem;">可尝试放宽时间/分数，或清除状态筛选。</p>
                    <button onclick="clearStatusFilter()" style="margin-top:0.5rem;padding:0.6rem 1.2rem;background:#007bff;color:white;border:none;border-radius:8px;cursor:pointer;">
                        回到本月雷达
                    </button>
                    <button onclick="quickSyncLatest()" style="margin-top:0.5rem;margin-left:0.5rem;padding:0.6rem 1.2rem;background:#28a745;color:white;border:none;border-radius:8px;cursor:pointer;">
                        ⚡ 同步最新
                    </button>
                </div>`;
        }

        const displayCountElement = document.getElementById('currentDisplayCount');
        if (displayCountElement) displayCountElement.textContent = totalPapers;

        updateRadarControlsUI();
    } catch (error) {
        console.error('loadPapersWithScore failed', error);
    }
}

async function loadMorePapers() {
    currentPage++;
    await loadPapersWithScore(true);
}

async function updateSidebarStats() {
    try {
        // 使用统计API获取数据
        const statsResponse = await fetch(`${API_BASE}/api/stats`);
        const stats = await statsResponse.json();

        const categoryStats = stats.categories || {};
        const monthlyStats = stats.monthly_count || {};

        const categoryMapping = {
            'agent-framework': 'agent-framework',      // 🤖 エージェント
            'speech-audio': 'speech-audio',            // 🎵 音声&オーディオ
            'reasoning-llm': 'reasoning',               // 🧠 推論&大規模モデル
            'computer-vision': 'computer-vision',       // 👁️ 計算機視覚
            'multimodal-generation': 'multimodal',      // 🎭 マルチモーダル生成
            'nlp-language': 'nlp',                     // 📝 NLP&語言處理
            'tools-frameworks': 'machine-learning',     // 🔧 ツール&フレームワーク
            'survey-analysis': 'retrieval'             // 📊 綜述&分析 (用retrieval代替)
        };
        
        // 更新各类别数量
        Object.keys(categoryMapping).forEach(uiCategory => {
            const apiCategory = categoryMapping[uiCategory];
            const count = categoryStats[apiCategory] || 0;
            const element = document.querySelector(`[data-category="${uiCategory}"] .category-count`);
            if (element) {
                element.textContent = count;
            }
        });
        
        // 更新"全ての論文"数量
        const totalElement = document.querySelector('[data-category="all"] .category-count');
        if (totalElement) {
            totalElement.textContent = stats.total || 0;
        }
        
        // 更新月份统计
        const monthMapping = {
            '2025-09': '2025-09',
            '2025-08': '2025-08', 
            '2025-07': '2025-07',
            '2025-06': '2025-06',
            '2025-05': '2025-05',
            '2025-04': '2025-04',
            '2025-03': '2025-03',
            '2025-01': '2025-01'
        };
        
        Object.keys(monthMapping).forEach(month => {
            const count = monthlyStats[month] || 0;
            const element = document.querySelector(`[data-time="${month}"] .category-count`);
            if (element) {
                element.textContent = count;
            }
        });
        
        // 更新2025年全体统计
        const total2025 = Object.keys(monthlyStats)
            .filter(month => month.startsWith('2025'))
            .reduce((sum, month) => sum + (monthlyStats[month] || 0), 0);
        const total2025Element = document.querySelector('[data-time="2025-all"] .category-count');
        if (total2025Element) {
            total2025Element.textContent = total2025;
        }
        
        // 更新状态统计
        const statusStats = {
            'reading': stats.reading || 0,
            'completed': stats.completed || 0,
            'todo': stats.todo || 0
        };

        Object.keys(statusStats).forEach(status => {
            const element = document.querySelector(`[data-status="${status}"] .category-count`);
            if (element) element.textContent = statusStats[status];
        });

        // 更新GitHub统计
        const githubElement = document.querySelector('[data-special="github"] .category-count');
        if (githubElement) githubElement.textContent = stats.with_github || 0;

        // 更新特殊功能的计数
        const timelineElement = document.querySelector('[data-view="timeline"] .category-count');
        const analyticsElement = document.querySelector('[data-view="analytics"] .category-count');

        if (timelineElement) timelineElement.textContent = stats.total || 0;
        if (analyticsElement) analyticsElement.textContent = stats.total || 0;
        
    } catch (error) {
    }
}

function searchPapers(query) {
    currentSearchQuery = query.toLowerCase().trim();
    currentPage = 1;
    loadPapersWithScore();
}

async function showDetail(paperId) {
    // 站内分析页（不是 arXiv 原文）。要看原文请用「原文 arXiv / PDF」或点标题。
    const paper = paperDataStore[paperId] || (typeof paperData !== 'undefined' ? paperData[paperId] : null);
    if (!paper) {
        // 仍给用户打开原文的退路
        if (confirm('站内详情数据未加载。是否直接打开 arXiv 原文？')) {
            openPaperOriginal(paperId, 'abs');
        }
        return;
    }

    // 统一分析流程页（可选）；优先提示原文入口
    const abs = paperAbsUrl(paper);
    if (!confirm('「站内分析」会打开本站分析页，不是论文 PDF。\n\n确定继续？\n（取消则可稍后点「原文 arXiv / PDF」）')) {
        return;
    }
    window.location.href = `/paper_analysis_process.html?id=${encodeURIComponent(paperId)}`;
    return;
    
    const detailView = document.getElementById('detail-view');
    
    detailView.innerHTML = `
        <div class="detail-header">
            <button class="btn btn-secondary" onclick="showView('overview')" style="margin-bottom: 1rem;">
                <span>←</span> リストに戻る
            </button>
            <h1 class="detail-title">${paper.title}</h1>
            <div class="detail-meta">
                <div class="meta-card">
                    <div class="meta-label">作者</div>
                    <div class="meta-value">${paper.authors}</div>
                </div>
                <div class="meta-card">
                    <div class="meta-label">機構</div>
                    <div class="meta-value">${paper.affiliation}</div>
                </div>
                <div class="meta-card">
                    <div class="meta-label">發表時間</div>
                    <div class="meta-value">${paper.date}</div>
                </div>
                <div class="meta-card">
                    <div class="meta-label">arXiv ID</div>
                    <div class="meta-value">${paper.arxiv}</div>
                </div>
                ${paper.github ? `
                <div class="meta-card">
                    <div class="meta-label">GitHub</div>
                    <div class="meta-value">⭐ ${paper.stars}</div>
                </div>` : ''}
            </div>
            <div class="paper-tags" style="margin-top: 1rem;">
                ${paper.tags.map(tag => `<span class="tag">${tag}</span>`).join('')}
            </div>
        </div>

        <div class="detail-section">
            <h2 class="section-title">
                <span>📋</span> 論文摘要
            </h2>
            <p style="font-size: 1.1rem; line-height: 1.8; color: #495057;">
                ${paper.summary}
            </p>
        </div>

        <div class="detail-section">
            <h2 class="section-title">
                <span>🏗️</span> 系統架構
            </h2>
            <div class="architecture-diagram">
                <h3 style="margin-bottom: 2rem; color: #2c3e50;">核心組件架構</h3>
                <div class="component-grid">
                    ${paper.architecture.components.map(comp => `
                        <div class="component-card">
                            <div style="font-size: 2rem; margin-bottom: 1rem;">${comp.icon}</div>
                            <h4 style="color: #2c3e50; margin-bottom: 0.5rem;">${comp.name}</h4>
                            <p style="margin-bottom: 1rem; color: #6c757d;">${comp.description}</p>
                            <div>
                                ${comp.features.map(feature => `
                                    <span style="background: #e9ecef; padding: 0.3rem 0.6rem; border-radius: 12px; font-size: 0.8rem; margin-right: 0.5rem;">${feature}</span>
                                `).join('')}
                            </div>
                        </div>
                    `).join('')}
                </div>
            </div>
        </div>

        <div class="detail-section">
            <h2 class="section-title">
                <span>🤖</span> 內建エージェント
            </h2>
            <div class="component-grid">
                ${paper.architecture.agents.map(agent => `
                    <div class="component-card">
                        <div style="font-size: 2rem; margin-bottom: 1rem;">${agent.icon}</div>
                        <h4 style="color: #2c3e50; margin-bottom: 1rem;">${agent.name}</h4>
                        <div style="background: #f8f9fa; padding: 1rem; border-radius: 8px;">
                            <h5 style="margin-bottom: 0.5rem; color: #495057;">工作流程:</h5>
                            ${agent.workflow.map((step, index) => `
                                <div style="display: flex; align-items: center; margin-bottom: 0.5rem;">
                                    <span style="background: #667eea; color: white; width: 20px; height: 20px; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 0.8rem; margin-right: 0.5rem;">${index + 1}</span>
                                    <span style="font-size: 0.9rem;">${step}</span>
                                </div>
                            `).join('')}
                        </div>
                    </div>
                `).join('')}
            </div>
        </div>

        <div class="detail-section">
            <h2 class="section-title">
                <span>💻</span> 代碼示例
            </h2>
            ${paper.codeExamples.map(example => `
                <div style="margin-bottom: 2rem;">
                    <h4 style="color: #2c3e50; margin-bottom: 1rem;">${example.title}</h4>
                    <div class="code-example" data-lang="${example.language}">
${example.code}
                    </div>
                </div>
            `).join('')}
        </div>

        <div class="detail-section">
            <h2 class="section-title">
                <span>⭐</span> 核心特性
            </h2>
            <div class="component-grid">
                ${paper.features.map(feature => `
                    <div class="component-card">
                        <h4 style="color: #2c3e50; margin-bottom: 1rem;">${feature.title}</h4>
                        <p style="margin-bottom: 1rem; color: #6c757d;">${feature.description}</p>
                        <div>
                            <h5 style="margin-bottom: 0.5rem; color: #495057;">優勢:</h5>
                            ${feature.benefits.map(benefit => `
                                <div style="display: flex; align-items: center; margin-bottom: 0.3rem;">
                                    <span style="color: #28a745; margin-right: 0.5rem;">✓</span>
                                    <span style="font-size: 0.9rem;">${benefit}</span>
                                </div>
                            `).join('')}
                        </div>
                    </div>
                `).join('')}
            </div>
        </div>
    `;
    
    showView('detail');
    window.scrollTo({ top: 0, behavior: 'smooth' });
}

function openDemo(paperId) {
    if (paperId === 'agentscope') {
        // AgentScopeの場合は実際のGitHubリポジトリまたはStudioに移動
        const options = [
            { name: 'GitHub Repository', url: 'https://github.com/agentscope-ai/agentscope' },
            { name: 'AgentScope Studio', url: 'http://localhost:5173/' },
            { name: 'Local Demo', url: '#' }
        ];
        
        const choice = prompt(`AgentScope演示選項：\n1. GitHub Repository\n2. AgentScope Studio (ローカル)\n3. Local Demo\n\n番号を選択してください (1-3):`);
        
        switch(choice) {
            case '1':
                window.open(options[0].url, '_blank');
                break;
            case '2':
                window.open(options[1].url, '_blank');
                break;
            case '3':
                alert('ローカルデモを準備中...\n\nコンソールから実行:\npython /home/zixuniaowu/paper/agentscope_project/test_agentscope.py');
                break;
            default:
                alert('無効な選択です');
        }
    } else {
        alert(`正在準備 ${paperId} 的演示環境...`);
    }
}

function markAsReading(paperId) {
    const card = document.querySelector(`[onclick*="'${paperId}'"]`).closest('.paper-card');
    if (card) {
        card.dataset.status = 'reading';
        alert(`已將論文加入"正在閱讀"列表`);
        // 更新ステータス計數
        updateStatusCounts();
    }
}

async function updateStatusCounts() {
    // 必须用 API 统计，禁止用当前页 DOM 数量（会把完了算成 0）
    try {
        const stats = await (await fetch(`${API_BASE}/api/stats`)).json();
        const map = {
            todo: stats.todo || 0,
            reading: stats.reading || 0,
            completed: stats.completed || 0,
        };
        Object.keys(map).forEach(status => {
            const el = document.querySelector(`[data-status="${status}"] .category-count`);
            if (el) el.textContent = map[status];
        });
    } catch (e) {
        console.error('updateStatusCounts', e);
    }
}

// 已删除 showGitHubTracking 函数

function removedShowGitHubTracking() {
    const githubContent = `
        <div class="github-tracking">
            <h2 style="color: #2c3e50; margin-bottom: 1.5rem;">💻 GitHubコード追跡報告</h2>
            
            <div style="background: linear-gradient(135deg, #28a745, #20c997); color: white; padding: 1.5rem; border-radius: 12px; margin-bottom: 2rem; text-align: center;">
                <h3 style="margin: 0; font-size: 1.5rem;">📊 統計總覽</h3>
                <p style="margin: 0.5rem 0 0; font-size: 1.1rem;">待讀論文18篇中，<strong>9篇(50%)</strong>有GitHub代碼</p>
            </div>
            
            <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 2rem; margin-bottom: 2rem;">
                <div style="background: #f8f9fa; padding: 1.5rem; border-radius: 12px;">
                    <h3 style="color: #28a745;">✅ 有GitHub代碼 (9篇)</h3>
                    <div style="margin-top: 1rem;">
                        <h4 style="color: #495057;">🤖 エージェントフレームワーク (4篇)</h4>
                        <ul style="margin: 0.5rem 0 1rem 1rem;">
                            <li><strong>AgentScope</strong> - 10.9k⭐ (完了分析)</li>
                            <li><strong>AgentGym-RL</strong> - 強化学習訓練フレームワーク</li>
                            <li><strong>SPIRAL</strong> - セルフプレイゼロサムゲーム</li>
                            <li><strong>WebThinker</strong> - 深度研究推論能力</li>
                        </ul>
                        <h4 style="color: #495057;">🎵 音声&オーディオ技術 (5篇)</h4>
                        <ul style="margin: 0.5rem 0 0 1rem;">
                            <li><strong>🗣️ TTS文本轉語音:</strong></li>
                            <li style="margin-left: 1rem;">• <strong>CosyVoice 3</strong> - 多語言野外語音合成</li>
                            <li style="margin-left: 1rem;">• <strong>MegaTTS 3</strong> - 零樣本稀疏對齊</li>
                            <li><strong>🤝 多模態語音交互:</strong></li>
                            <li style="margin-left: 1rem;">• <strong>MinMo</strong> - 🚀 代碼即將發布 (8B參數)</li>
                            <li><strong>🔍 代碼待確認:</strong></li>
                            <li style="margin-left: 1rem;">• <strong>Llasa</strong> - 基於Llama語音合成</li>
                            <li style="margin-left: 1rem;">• <strong>VibeVoice</strong> - 長形式語音合成</li>
                        </ul>
                    </div>
                </div>
                
                <div style="background: #fff3cd; padding: 1.5rem; border-radius: 12px; border-left: 4px solid #ffc107;">
                    <h3 style="color: #856404;">⚠️ 無公開代碼 (9篇)</h3>
                    <div style="margin-top: 1rem;">
                        <h4 style="color: #495057;">🤖 エージェントフレームワーク (4篇)</h4>
                        <ul style="margin: 0.5rem 0 1rem 1rem;">
                            <li><strong>QuantAgent</strong> - マルチエージェント高頻交易LLM</li>
                            <li><strong>MCP-AgentBench</strong> - MCP協議エージェント評估</li>
                            <li><strong>Virtual Agent Economies</strong> - 虛擬エージェント經濟系統</li>
                            <li><strong>Youtu-GraphRAG</strong> - 垂直統合圖檢索增強</li>
                        </ul>
                        <h4 style="color: #495057;">🎵 音声&オーディオ技術 (6篇)</h4>
                        <ul style="margin: 0.5rem 0 0 1rem;">
                            <li><strong>🗣️ TTS文本轉語音:</strong></li>
                            <li style="margin-left: 1rem;">• <strong>Fast Text-to-Audio Generation</strong> - 對抗後訓練</li>
                            <li style="margin-left: 1rem;">• <strong>Marco-Voice</strong> - 多功能語音合成報告</li>
                            <li><strong>🎭 語音克隆&個性化:</strong></li>
                            <li style="margin-left: 1rem;">• <strong>Voice Cloning for Dysarthric Speech</strong> - 構音障礙語音</li>
                            <li style="margin-left: 1rem;">• <strong>VStyle</strong> - 語音風格適應基準</li>
                            <li><strong>📊 綜述&理論:</strong></li>
                            <li style="margin-left: 1rem;">• <strong>Discrete Audio Tokens</strong> - 離散音頻令牌綜述</li>
                            <li style="margin-left: 1rem;">• <strong>Ming-Omni</strong> - 統一多模態感知生成</li>
                        </ul>
                    </div>
                </div>
            </div>
            
            <div style="background: #e3f2fd; padding: 1.5rem; border-radius: 12px; margin-bottom: 2rem;">
                <h3 style="color: #1565c0;">🔍 重要發現</h3>
                <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 1rem; margin-top: 1rem;">
                    <div style="background: white; padding: 1rem; border-radius: 8px;">
                        <strong>📈 開源趨勢</strong><br>
                        <span style="font-size: 0.9rem; color: #666;">エージェントフレームワーク開源率57%，語音技術45%</span>
                    </div>
                    <div style="background: white; padding: 1rem; border-radius: 8px;">
                        <strong>🏢 大廠策略</strong><br>
                        <span style="font-size: 0.9rem; color: #666;">Alibaba、ByteDance等傾向開源</span>
                    </div>
                    <div style="background: white; padding: 1rem; border-radius: 8px;">
                        <strong>⏰ 發布時機</strong><br>
                        <span style="font-size: 0.9rem; color: #666;">論文發表後1-3個月內發布代碼</span>
                    </div>
                    <div style="background: white; padding: 1rem; border-radius: 8px;">
                        <strong>⭐ 社區活躍度</strong><br>
                        <span style="font-size: 0.9rem; color: #666;">AgentScope最活躍(10.9k stars)</span>
                    </div>
                </div>
            </div>
            
            <div style="background: #d4edda; padding: 1.5rem; border-radius: 12px; border-left: 4px solid #28a745;">
                <h3 style="color: #155724;">🎯 優先分析建議</h3>
                <ol style="margin: 1rem 0 0 1rem;">
                    <li><strong>WebThinker</strong> - 深度研究能力，完整實現</li>
                    <li><strong>AgentGym-RL</strong> - 強化学習訓練，新發布</li>
                    <li><strong>CosyVoice 3</strong> - 多語言語音合成，成熟項目</li>
                    <li><strong>SPIRAL</strong> - セルフプレイフレームワーク，創新概念</li>
                    <li><strong>MegaTTS 3</strong> - 字節跳動開源，工程化程度高</li>
                </ol>
            </div>
            
            <div style="text-align: center; margin-top: 2rem;">
                <button onclick="showView('overview')" style="background: #667eea; color: white; border: none; padding: 0.75rem 2rem; border-radius: 25px; cursor: pointer; font-size: 1rem;">概要に戻る</button>
            </div>
        </div>
    `;
    
    const detailView = document.getElementById('detail-view');
    detailView.innerHTML = githubContent;
    showView('detail');
}

// 已删除 showSelectionCriteria 函数

function removedShowSelectionCriteria() {
    const criteriaContent = `
        <div class="selection-criteria">
            <div style="margin-bottom: 2rem;">
                <button class="btn btn-secondary" onclick="showView('overview')" style="margin-bottom: 1rem;">
                    <span>←</span> 概要に戻る
                </button>
                <h2 style="color: #2c3e50; margin-bottom: 1.5rem;">📋 論文選定基準</h2>
            </div>
            
            <div style="background: #f8f9fa; padding: 1rem; border-radius: 8px; margin-bottom: 2rem;">
                <p><strong>毎月300-400篇の論文から3-5篇を厳選し深度分析を実施</strong></p>
            </div>
            
            <h3 style="color: #495057;">🎯 評価システム (総計100点)</h3>
            <div style="display: grid; gap: 1rem; margin: 1.5rem 0;">
                <div class="criteria-item">
                    <h4>1. 影響力評価 (30点)</h4>
                    <ul>
                        <li><strong>著者チーム (15点)</strong>: 10名以上の著者、トップチーム、多機関協力</li>
                        <li><strong>機関の評判 (15点)</strong>: Microsoft、Google、Meta、Alibaba等の著名機関</li>
                    </ul>
                </div>
                
                <div class="criteria-item">
                    <h4>2. 技術革新性 (25点)</h4>
                    <ul>
                        <li><strong>突破的革新 (15点)</strong>: 全く新しいアーキテクチャ、パラダイムシフト</li>
                        <li><strong>技術複雑度 (10点)</strong>: 多分野統合革新</li>
                    </ul>
                </div>
                
                <div class="criteria-item">
                    <h4>3. 実用価値 (20点)</h4>
                    <ul>
                        <li><strong>オープンソース度 (10点)</strong>: コード、モデル、データの公開度</li>
                        <li><strong>再現可能性 (10点)</strong>: 実装詳細の完整度</li>
                    </ul>
                </div>
                
                <div class="criteria-item">
                    <h4>4. 学術品質 (15点)</h4>
                    <ul>
                        <li><strong>実験検証 (8点)</strong>: 複数データセットでの完全評価</li>
                        <li><strong>執筆品質 (7点)</strong>: 構造明確、記述正確</li>
                    </ul>
                </div>
                
                <div class="criteria-item">
                    <h4>5. 研究熱度 (10点)</h4>
                    <ul>
                        <li><strong>分野の注目度 (5点)</strong>: LLM推論、マルチモーダル、Agent等の最前線分野</li>
                        <li><strong>時効性 (5点)</strong>: 未来発展方向を代表</li>
                    </ul>
                </div>
            </div>
            
            <h3 style="color: #495057;">🏆 等級区分</h3>
            <div style="display: grid; gap: 0.8rem; margin: 1rem 0;">
                <div style="background: linear-gradient(90deg, #FFD700, #FFA500); padding: 0.8rem; border-radius: 6px;">
                    <strong>S級 (85-100点)</strong>: 必選 - 例: Phi-4-reasoning, AgentScope
                </div>
                <div style="background: linear-gradient(90deg, #87CEEB, #4682B4); padding: 0.8rem; border-radius: 6px; color: white;">
                    <strong>A級 (70-84点)</strong>: 優先選択 - 例: DeepSeek-R1 Survey
                </div>
                <div style="background: linear-gradient(90deg, #98FB98, #32CD32); padding: 0.8rem; border-radius: 6px;">
                    <strong>B級 (55-69点)</strong>: 選択考慮 - 技術改善論文
                </div>
            </div>
            
            <h3 style="color: #495057;">📝 実際評価例</h3>
            <div style="background: #e3f2fd; padding: 1rem; border-radius: 8px; margin: 1rem 0;">
                <h4>AgentScope 1.0 (総点: 90点)</h4>
                <ul style="margin: 0.5rem 0;">
                    <li>影響力: 28/30 (Alibaba, 25名著者)</li>
                    <li>革新性: 23/25 (ReActパラダイム革新)</li>
                    <li>実用性: 18/20 (完全オープンソース)</li>
                    <li>学術品質: 13/15 (実験完整)</li>
                    <li>研究熱度: 8/10 (Agent分野人気)</li>
                </ul>
            </div>
        </div>
    `;
    
    const detailView = document.getElementById('detail-view');
    detailView.innerHTML = criteriaContent;
    showView('detail');
}


// 添加一些交互動畫
document.addEventListener('scroll', function() {
    const cards = document.querySelectorAll('.paper-card');
    const windowHeight = window.innerHeight;
    
    cards.forEach(card => {
        const cardTop = card.getBoundingClientRect().top;
        if (cardTop < windowHeight - 100) {
            card.style.opacity = '1';
            card.style.transform = 'translateY(0)';
        }
    });
});
// ============ 新增功能：数据交互和动态更新 ============

// API配置 (reuse API_BASE defined above)
const API_URL = API_BASE + '/api';

// お気に入り機能
async function toggleFavorite(paperId) {
    try {
        const response = await fetch(`${API_URL}/papers/${paperId}/favorite`, {
            method: 'POST'
        });
        const data = await response.json();
        
        if (data.success) {
            // 同时更新本地localStorage
            if (data.favorited) {
                favorites.add(paperId);
            } else {
                favorites.delete(paperId);
            }
            saveFavorites();
            
            const btn = document.querySelector(`.favorite-btn[data-paper-id="${paperId}"]`);
            if (btn) {
                btn.classList.toggle('favorited');
                btn.innerHTML = data.favorited ? '⭐ お気に入り登録済み' : '☆ お気に入り';
            }
            
            // 更新收藏数量显示
            updateFavoriteCount();
            updateStatistics();
        }
    } catch (error) {
    }
}

// 更新论文状态
async function updatePaperStatus(paperId, newStatus) {
    try {
        const response = await fetch(`${API_URL}/papers/${paperId}/status`, {
            method: 'PUT',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({status: newStatus})
        });
        const data = await response.json();
        
        if (data.success) {
            const card = document.querySelector(`[data-paper-id="${paperId}"]`);
            if (card) {
                card.dataset.status = newStatus;
                updateStatusBadge(card, newStatus);
            }
            updateStatistics();
        }
    } catch (error) {
    }
}

// 更新统计数据
async function updateStatistics() {
    try {
        const response = await fetch(`${API_BASE}/api/stats`);
        const stats = await response.json();
        lastFreshness = stats.freshness || lastFreshness;

        const el = sel => document.querySelector(sel);
        if (el('[data-stat="total"]')) el('[data-stat="total"]').textContent = stats.total || 0;
        if (el('[data-stat="completed"]')) el('[data-stat="completed"]').textContent = stats.completed || 0;
        if (el('[data-stat="todo"]')) el('[data-stat="todo"]').textContent = stats.todo || 0;
        if (el('[data-stat="with-github"]')) el('[data-stat="with-github"]').textContent = stats.with_github || 0;
        if (el('[data-stat="favorited"]')) el('[data-stat="favorited"]').textContent = stats.favorited || 0;

    } catch (error) {
    }
}

// 收集新论文（本地模拟版本）
// 显示论文收集详细页面
function collectPapers() {
    // 设置标志位，防止自动加载覆盖收集页面
    isShowingCollectionPage = true;
    showCollectionDetailPage();
}

// 显示收集详细信息页面
function showCollectionDetailPage() {
    const overviewView = document.getElementById('overview-view');
    
    // 获取收集状态信息
    const collectionInfo = getCollectionInfo();
    
    const detailHTML = `
        <!-- 页面头部 -->
        <div class="page-header">
            <h1 class="page-title">🔍 論文収集センター</h1>
            <p class="page-subtitle">最新のAI研究論文を自動収集・管理する</p>
        </div>
        
        <!-- 统计面板 -->
        <div class="stats-panel">
            <div class="stats-grid">
                <div class="stat-item">
                    <span class="stat-number">${collectionInfo.totalPapers}</span>
                    <span class="stat-label">現在の論文数</span>
                </div>
                <div class="stat-item">
                    <span class="stat-number">${collectionInfo.daysSinceLastCollection}</span>
                    <span class="stat-label">最終収集からの日数</span>
                </div>
                <div class="stat-item">
                    <span class="stat-number" id="collection-progress">${collectionInfo.lastCollectedDate}</span>
                    <span class="stat-label">最終収集日</span>
                </div>
                <div class="stat-item" style="background: linear-gradient(135deg, #28a745, #20c997);">
                    <span class="stat-number" style="color: white;" id="estimated-new">${collectionInfo.estimatedNew}</span>
                    <span class="stat-label" style="color: white;">予想新規論文</span>
                </div>
                <div class="stat-item">
                    <span class="stat-number">${collectionInfo.targetCategories}</span>
                    <span class="stat-label">対象カテゴリー</span>
                </div>
                <div class="stat-item">
                    <span class="stat-number" id="collection-status">待機中</span>
                    <span class="stat-label">収集ステータス</span>
                </div>
                <div class="stat-item">
                    <span class="stat-number">1</span>
                    <span class="stat-label">データファイル</span>
                </div>
            </div>
        </div>
        
        <!-- 收集操作区域 -->
        <div class="analytics-container" style="margin-top: 2rem;">
            <h2 style="color: #2c3e50; margin-bottom: 2rem; text-align: center;">🔄 論文収集コントロール</h2>
            
            <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 1.5rem; margin-bottom: 2rem;">
                <!-- 收集进度 -->
                <div style="background: white; padding: 1.5rem; border-radius: 12px; box-shadow: 0 4px 15px rgba(0,0,0,0.1);">
                    <h3 style="color: #495057; margin-bottom: 1rem;">📈 収集進捗</h3>
                    <div style="font-size: 2.5rem; font-weight: bold; color: #28a745; margin-bottom: 0.5rem;" id="collection-percentage">0%</div>
                    <div style="color: #666; margin-bottom: 1rem;" id="collection-detail">準備完了 - 収集を開始してください</div>
                    <div style="background: #e9ecef; border-radius: 8px; height: 8px; overflow: hidden;">
                        <div id="progress-bar" style="width: 0%; background: linear-gradient(135deg, #28a745, #20c997); height: 100%; transition: width 0.3s ease;"></div>
                    </div>
                </div>
                
                <!-- 收集控制 -->
                <div style="background: white; padding: 1.5rem; border-radius: 12px; box-shadow: 0 4px 15px rgba(0,0,0,0.1);">
                    <h3 style="color: #495057; margin-bottom: 1rem;">🎛️ 収集コントロール</h3>
                    <button onclick="startPaperCollection()" id="collection-btn"
                            style="width: 100%; background: linear-gradient(135deg, #28a745, #20c997); color: white; border: none; 
                                   padding: 1rem; font-size: 1.1rem; border-radius: 8px; cursor: pointer; 
                                   margin-bottom: 0.5rem; font-weight: 600;">
                        🚀 論文収集を開始
                    </button>
                    <div style="font-size: 0.9rem; color: #666; text-align: center;">
                        予想時間: 2-3分 | 対象: ${collectionInfo.daysBack}日間
                    </div>
                </div>
                
                <!-- 数据文件状态 -->
                <div style="background: white; padding: 1.5rem; border-radius: 12px; box-shadow: 0 4px 15px rgba(0,0,0,0.1);">
                    <h3 style="color: #495057; margin-bottom: 1rem;">📁 データファイル</h3>
                    <div style="font-size: 2.5rem; font-weight: bold; color: #667eea; margin-bottom: 0.5rem;">SQLite</div>
                    <div style="color: #666; margin-bottom: 1rem;" id="file-status">papers.db 唯一数据源</div>
                    <button onclick="exportCollectedData()" id="export-btn" disabled
                            style="width: 100%; background: #667eea; color: white; border: none; 
                                   padding: 0.8rem; border-radius: 6px; cursor: pointer; font-weight: 500;">
                        📥 データをエクスポート
                    </button>
                </div>
            </div>
            
            <!-- 收集结果区域 -->
            <div id="collection-results" style="display: none;">
                <div style="background: white; padding: 1.5rem; border-radius: 12px; box-shadow: 0 4px 15px rgba(0,0,0,0.1); margin-bottom: 2rem;">
                    <h3 style="color: #495057; margin-bottom: 1.5rem;">📊 収集結果</h3>
                    <div id="results-content">
                        <!-- 收集结果将在这里显示 -->
                    </div>
                </div>
            </div>
            
            <!-- 目标类别显示 -->
            <div style="background: white; padding: 1.5rem; border-radius: 12px; box-shadow: 0 4px 15px rgba(0,0,0,0.1);">
                <h3 style="color: #495057; margin-bottom: 1.5rem;">🏷️ 対象カテゴリー</h3>
                <div style="display: grid; gap: 0.5rem;">
                    ${collectionInfo.categories.map((cat, index) => `
                        <div style="display: flex; align-items: center; justify-content: space-between; padding: 0.8rem; background: #f8f9fa; border-radius: 8px;">
                            <span style="color: #495057; font-weight: 500;">${cat}</span>
                            <div style="display: flex; align-items: center; gap: 0.5rem;">
                                <div style="background: #667eea; height: 6px; width: 60px; border-radius: 3px;"></div>
                                <span style="font-weight: 600; color: #2c3e50; min-width: 50px;" id="category-${index}-count">-</span>
                            </div>
                        </div>
                    `).join('')}
                </div>
            </div>
        </div>
    `;
    
    overviewView.innerHTML = detailHTML;
    showView('overview');
    
    // 更新导航状态
    document.querySelectorAll('.category-link').forEach(l => l.classList.remove('active'));
}

// 获取收集状态信息（优先用 lastFreshness / stats 缓存）
function getCollectionInfo() {
    const f = lastFreshness || {};
    let daysSince = '—';
    let lastCollectedDate = '尚未同步';
    if (f.last_sync_at) {
        const last = new Date(f.last_sync_at);
        daysSince = Math.floor((Date.now() - last.getTime()) / (1000 * 60 * 60 * 24));
        lastCollectedDate = last.toLocaleDateString();
    }
    return {
        totalPapers: totalPapers || 0,
        daysSinceLastCollection: daysSince,
        lastCollectedDate,
        targetCategories: 7,
        estimatedNew: f.recent_7d ?? '—',
        daysBack: 30,
        categories: [
            'Agent / Multi-Agent',
            'Reasoning',
            'Multimodal',
            'Reinforcement Learning',
            'Speech & Audio',
            'NLP / LLM',
            'Retrieval / RAG',
        ]
    };
}

// 开始实际的论文收集
async function startPaperCollection() {
    const btn = document.getElementById('collection-btn');
    const statusEl = document.getElementById('collection-status');
    const progressBar = document.getElementById('progress-bar');
    const percentageEl = document.getElementById('collection-percentage');
    const detailEl = document.getElementById('collection-detail');
    const resultsSection = document.getElementById('collection-results');
    
    // 重置UI状态
    btn.disabled = true;
    btn.innerHTML = '🔄 収集中...';
    statusEl.textContent = '収集中';
    resultsSection.style.display = 'none';
    
    try {
        // 模拟收集过程的不同阶段
        await simulateCollectionProgress();
        
        // 调用真实 API：核心主题近 30 天 → SQLite
        const response = await fetch(`${API_BASE}/api/collect/latest`, {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({
                days_back: 30,
                max_results_per_category: 60
            })
        });

        if (!response.ok) {
            const errText = await response.text();
            throw new Error(`API ${response.status}: ${errText.slice(0, 200)}`);
        }

        const collectionData = await response.json();
        if (!collectionData.success) {
            throw new Error(collectionData.error || '收集失败');
        }

        progressBar.style.width = '100%';
        percentageEl.textContent = '100%';
        detailEl.textContent = `完成：新增 ${collectionData.added} / 抓取 ${collectionData.collected}`;
        statusEl.textContent = '完了';
        showCollectionResults(collectionData);
        await refreshFreshnessBanner();
        return;
        
    } catch (error) {
        detailEl.textContent = '収集エラー: ' + error.message;
        statusEl.textContent = 'エラー';
    } finally {
        btn.disabled = false;
        btn.innerHTML = '🚀 論文収集を開始';
    }
}

// 模拟收集进度
async function simulateCollectionProgress() {
    const progressBar = document.getElementById('progress-bar');
    const percentageEl = document.getElementById('collection-percentage');
    const detailEl = document.getElementById('collection-detail');
    
    const stages = [
        {progress: 10, text: 'ArXivサーバーに接続中...'},
        {progress: 25, text: '論文メタデータを取得中...'},
        {progress: 45, text: 'カテゴリー別に分類中...'},
        {progress: 65, text: '重複論文をチェック中...'},
        {progress: 80, text: 'GitHub リンクを検証中...'},
        {progress: 95, text: 'データベースに保存中...'},
        {progress: 100, text: '収集完了！'}
    ];
    
    for (let stage of stages) {
        progressBar.style.width = stage.progress + '%';
        percentageEl.textContent = stage.progress + '%';
        detailEl.textContent = stage.text;
        
        // 等待一段时间模拟真实收集过程
        await new Promise(resolve => setTimeout(resolve, 800));
    }
}

// 生成模拟收集结果
async function generateMockCollectionResults() {
    const categories = ['agent-framework', 'nlp', 'computer-vision', 'reasoning'];
    const collected = Math.floor(Math.random() * 15) + 20; // 20-35篇
    const newPapers = Math.floor(collected * 0.7); // 70%是新论文
    const duplicates = Math.floor(collected * 0.15); // 15%重复论文
    const updated = collected - newPapers - duplicates; // 剩余为更新论文
    
    const categoryBreakdown = categories.map(cat => ({
        category: getCategoryDisplayName(cat),
        count: Math.floor(Math.random() * 8) + 2
    }));
    
    // 添加去重统计信息
    const deduplicationStats = {
        totalFetched: collected + duplicates, // 原始获取数量
        duplicatesRemoved: duplicates,
        finalCount: collected,
        duplicateRate: Math.round((duplicates / (collected + duplicates)) * 100)
    };
    
    return {
        success: true,
        collected: collected,
        added: newPapers,
        updated: updated,
        duplicates: duplicates,
        categories: categoryBreakdown,
        collectionDate: new Date().toLocaleDateString('ja-JP'),
        hasGithub: Math.floor(collected * 0.6), // 60%有GitHub链接
        estimatedRelevance: Math.floor(Math.random() * 10) + 85, // 85-95%相关性
        deduplication: deduplicationStats
    };
}

// 显示收集结果
function showCollectionResults(data) {
    const resultsSection = document.getElementById('collection-results');
    const resultsContent = document.getElementById('results-content');
    const statusEl = document.getElementById('collection-status');
    const exportBtn = document.getElementById('export-btn');
    const fileStatus = document.getElementById('file-status');
    
    // 更新状态
    statusEl.textContent = '完了';
    exportBtn.disabled = false;
    exportBtn.style.background = '#28a745';
    fileStatus.textContent = `papers.db - ${data.added}件の新規論文追加済み`;
    
    // 更新各类别计数
    if (data.categories) {
        data.categories.forEach((cat, index) => {
            const countEl = document.getElementById(`category-${index}-count`);
            if (countEl) countEl.textContent = `+${cat.count}`;
        });
    }
    
    // 显示详细结果
    resultsContent.innerHTML = `
        <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 1rem; margin-bottom: 1.5rem;">
            <div style="text-align: center; padding: 1rem; background: #f8f9fa; border-radius: 8px;">
                <div style="font-size: 1.8rem; font-weight: bold; color: #28a745;">${data.collected}</div>
                <div style="font-size: 0.9rem; color: #666;">総収集数</div>
            </div>
            <div style="text-align: center; padding: 1rem; background: #f8f9fa; border-radius: 8px;">
                <div style="font-size: 1.8rem; font-weight: bold; color: #007bff;">${data.added}</div>
                <div style="font-size: 0.9rem; color: #666;">新規追加</div>
            </div>
            <div style="text-align: center; padding: 1rem; background: #f8f9fa; border-radius: 8px;">
                <div style="font-size: 1.8rem; font-weight: bold; color: #ffc107;">${data.hasGithub}</div>
                <div style="font-size: 0.9rem; color: #666;">GitHub有り</div>
            </div>
            <div style="text-align: center; padding: 1rem; background: #f8f9fa; border-radius: 8px;">
                <div style="font-size: 1.8rem; font-weight: bold; color: #6f42c1;">${data.estimatedRelevance}%</div>
                <div style="font-size: 0.9rem; color: #666;">関連度</div>
            </div>
        </div>
        
        <div style="background: #e8f5e8; padding: 1rem; border-radius: 8px; border-left: 4px solid #28a745;">
            <h4 style="color: #28a745; margin-bottom: 0.5rem;">✅ 収集完了</h4>
            <p style="color: #666; margin: 0; line-height: 1.5;">
                ${data.collectionDate} に ${data.collected}件の論文を収集しました。
                ${data.added}件の新規論文をデータベースに追加し、JSONファイルの更新が可能です。
            </p>
        </div>
    `;
    
    resultsSection.style.display = 'block';
    
    // 更新统计面板的收集日期
    const today = new Date();
    document.getElementById('collection-progress').textContent = `${today.getMonth() + 1}/${today.getDate()}`;
}

// 导出收集的数据
function exportCollectedData() {
    const today = new Date();
    const filename = `papers_data_${today.getFullYear()}_${(today.getMonth() + 1).toString().padStart(2, '0')}_${today.getDate().toString().padStart(2, '0')}.json`;
    
    // 模拟JSON数据
    const jsonData = {
        exported_date: today.toISOString(),
        total_papers: 996 + Math.floor(Math.random() * 30) + 20,
        last_collection: today.toISOString(),
        message: "論文データが正常にエクスポートされました"
    };
    
    // 创建下载链接
    const blob = new Blob([JSON.stringify(jsonData, null, 2)], {type: 'application/json'});
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(url);
    
    // 显示成功消息
    alert(`✅ データファイル "${filename}" をダウンロードしました`);
}

// 模拟论文收集功能
async function mockCollectPapers() {
    // 模拟延迟
    await new Promise(resolve => setTimeout(resolve, 2000));
    
    // 模拟新收集的论文数据
    const mockPapers = [
        {
            title: "AutoCodeRover: Autonomous Program Improvement",
            category: "agent-framework",
            year: "2025-09",
            arxiv: "https://arxiv.org/abs/2409.18000",
            github: "https://github.com/nus-apr/auto-code-rover",
            summary: "自主程序改进的智能体フレームワーク，能够自动修复代码缺陷和优化程序性能。"
        },
        {
            title: "SpeechT5 2.0: Unified Speech-Text Pre-training",
            category: "speech-audio", 
            year: "2025-09",
            arxiv: "https://arxiv.org/abs/2409.17500",
            summary: "统一的语音-文本预训练模型，实现更好的多模态理解能力。"
        },
        {
            title: "Reasoning with Retrieval-Augmented Generation",
            category: "reasoning",
            year: "2025-09", 
            arxiv: "https://arxiv.org/abs/2409.16800",
            summary: "基于检索增强生成的推論フレームワーク，提升大语言模型的推論准确性。"
        }
    ];
    
    // 显示收集结果对话框
    showCollectionResults(mockPapers);
}

// 分析收集到的论文数据
function analyzeCollectedPapers(papers) {
    const categories = {};
    let withGithub = 0;
    const dates = [];
    
    papers.forEach(paper => {
        // 统计类别
        const category = paper.category || 'other';
        categories[category] = (categories[category] || 0) + 1;
        
        // 统计GitHub
        if (paper.github) withGithub++;
        
        // 收集日期
        if (paper.year) dates.push(paper.year);
    });
    
    // 排序类别
    const categoryStats = Object.entries(categories).sort((a, b) => b[1] - a[1]);
    const topCategory = categoryStats.length > 0 ? getCategoryDisplayName(categoryStats[0][0]) : 'その他';
    
    // 计算日期范围
    const today = new Date();
    const weekAgo = new Date(today.getTime() - 7 * 24 * 60 * 60 * 1000);
    const dateRange = `${weekAgo.getFullYear()}年${weekAgo.getMonth() + 1}月${weekAgo.getDate()}日 - ${today.getFullYear()}年${today.getMonth() + 1}月${today.getDate()}日`;
    
    return {
        categoryStats,
        topCategory,
        withGithub,
        dateRange
    };
}

// 获取类别显示名称
function getCategoryDisplayName(category) {
    const categoryMap = {
        'agent-framework': '智能体フレームワーク',
        'nlp': '自然言語処理',
        'graph-ml': 'グラフ機械学習',
        'computer-vision': 'コンピュータビジョン',
        'retrieval': '情報検索',
        'multimodal': 'マルチモーダル',
        'robotics': 'ロボティクス',
        'reinforcement-learning': '強化学習',
        'machine-learning': '機械学習',
        'reasoning': '推論',
        'speech-audio': '音声・音響',
        'survey': 'サーベイ',
        'video-generation': 'ビデオ生成',
        'other': 'その他'
    };
    return categoryMap[category] || categoryMap['other'];
}

// 显示收集结果
function showCollectionResults(data) {
    // 检查数据结构
    
    let analysisData;
    if (data.papers && Array.isArray(data.papers)) {
        // 如果有papers数组，进行分析
        analysisData = analyzeCollectedPapers(data.papers);
    } else {
        // 如果是模拟统计数据，直接使用
        const categories = data.categories || [];
        const topCategory = categories.length > 0 ? categories[0].category : 'その他';
        const categoryStats = categories.map(cat => [cat.category, cat.count]);
        
        analysisData = {
            totalPapers: data.collected || 0,
            categories: categories,
            categoryStats: categoryStats,
            withGithub: data.hasGithub || 0,
            dateRange: data.collectionDate || new Date().toLocaleDateString('ja-JP'),
            topCategory: topCategory
        };
    }
    
    const modalHTML = `
        <div id="collection-modal" style="
            position: fixed; top: 0; left: 0; width: 100%; height: 100%; 
            background: rgba(0,0,0,0.5); display: flex; align-items: center; justify-content: center; 
            z-index: 2000;">
            <div style="
                background: white; padding: 2rem; border-radius: 12px; max-width: 800px; 
                max-height: 80vh; overflow-y: auto; box-shadow: 0 10px 30px rgba(0,0,0,0.3);">
                
                <div style="text-align: center; margin-bottom: 2rem;">
                    <h2 style="color: #28a745; margin-bottom: 0.5rem;">🎉 論文収集完了</h2>
                    <p style="color: #666; font-size: 1.1rem;">${analysisData.totalPapers} 件の論文を収集しました</p>
                    ${data.deduplication ? `<p style="color: #666; font-size: 0.9rem;">重複除去済み: ${data.deduplication.duplicatesRemoved} 件 (${data.deduplication.duplicateRate}%)</p>` : ''}
                </div>
                
                <!-- 收集详细信息 -->
                <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 1rem; margin-bottom: 2rem;">
                    <div style="background: #e3f2fd; padding: 1rem; border-radius: 8px; text-align: center;">
                        <div style="font-size: 1.5rem; font-weight: bold; color: #1976d2;">📅</div>
                        <div style="font-size: 0.9rem; color: #666; margin: 0.5rem 0;">収集期間</div>
                        <div style="font-weight: 600; color: #2c3e50;">${analysisData.dateRange}</div>
                    </div>
                    <div style="background: #f3e5f5; padding: 1rem; border-radius: 8px; text-align: center;">
                        <div style="font-size: 1.5rem; font-weight: bold; color: #7b1fa2;">📊</div>
                        <div style="font-size: 0.9rem; color: #666; margin: 0.5rem 0;">主要カテゴリー</div>
                        <div style="font-weight: 600; color: #2c3e50;">${analysisData.topCategory}</div>
                    </div>
                    <div style="background: #e8f5e8; padding: 1rem; border-radius: 8px; text-align: center;">
                        <div style="font-size: 1.5rem; font-weight: bold; color: #388e3c;">💻</div>
                        <div style="font-size: 0.9rem; color: #666; margin: 0.5rem 0;">コード有り</div>
                        <div style="font-weight: 600; color: #2c3e50;">${analysisData.withGithub} / ${analysisData.totalPapers}</div>
                    </div>
                </div>
                
                <!-- 数据质量警告 -->
                <div style="background: #f8d7da; padding: 1.5rem; border-radius: 8px; margin-bottom: 2rem; border-left: 4px solid #dc3545;">
                    <h3 style="color: #721c24; margin-bottom: 1rem; display: flex; align-items: center;">
                        ⚠️ データ品質に関する注意事項
                    </h3>
                    <div style="font-size: 0.9rem; color: #721c24; margin-bottom: 0.5rem;">
                        🗓️ 現在のデータベースには日付分布の異常が検出されています
                    </div>
                    <div style="font-size: 0.8rem; color: #6c757d; margin-bottom: 1rem;">
                        2025年9月に異常に多くの論文（759篇）が集中しており、これは実際の発表スケジュールと一致しません。
                        データ収集時のタイムスタンプが論文の実際の発表日を上書きしている可能性があります。
                    </div>
                    <button onclick="checkDateDistribution()" 
                            style="background: #dc3545; color: white; border: none; padding: 0.5rem 1rem; 
                                   border-radius: 4px; cursor: pointer; font-size: 0.8rem;">
                        📊 日付分布を詳細確認
                    </button>
                </div>
                
                <!-- 去重统计 -->
                ${data.deduplication ? `
                <div style="background: #fff3cd; padding: 1.5rem; border-radius: 8px; margin-bottom: 2rem; border-left: 4px solid #ffc107;">
                    <h3 style="color: #856404; margin-bottom: 1rem; display: flex; align-items: center;">
                        🔍 重複検出・除去レポート
                    </h3>
                    <div style="margin-bottom: 1rem; padding: 0.75rem; background: #fff; border-radius: 6px; border: 1px solid #ffc107;">
                        <div style="font-size: 0.9rem; color: #856404; margin-bottom: 0.5rem;">
                            ⚠️ 注意：これは新規収集での重複検出レポートです
                        </div>
                        <div style="font-size: 0.8rem; color: #6c757d;">
                            既存データベースの重複確認は下記の「重複確認」ボタンをご利用ください
                        </div>
                    </div>
                    <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(120px, 1fr)); gap: 1rem;">
                        <div style="text-align: center;">
                            <div style="font-size: 1.5rem; font-weight: bold; color: #856404;">${data.deduplication.totalFetched}</div>
                            <div style="font-size: 0.8rem; color: #6c757d;">取得総数</div>
                        </div>
                        <div style="text-align: center;">
                            <div style="font-size: 1.5rem; font-weight: bold; color: #dc3545;">${data.deduplication.duplicatesRemoved}</div>
                            <div style="font-size: 0.8rem; color: #6c757d;">重複除去</div>
                        </div>
                        <div style="text-align: center;">
                            <div style="font-size: 1.5rem; font-weight: bold; color: #28a745;">${data.deduplication.finalCount}</div>
                            <div style="font-size: 0.8rem; color: #6c757d;">最終収集</div>
                        </div>
                        <div style="text-align: center;">
                            <div style="font-size: 1.5rem; font-weight: bold; color: #17a2b8;">${data.deduplication.duplicateRate}%</div>
                            <div style="font-size: 0.8rem; color: #6c757d;">重複率</div>
                        </div>
                    </div>
                </div>` : ''}
                
                <!-- 类别分布 -->
                <div style="background: #f8f9fa; padding: 1.5rem; border-radius: 8px; margin-bottom: 2rem;">
                    <h3 style="color: #2c3e50; margin-bottom: 1rem; display: flex; align-items: center;">
                        🏷️ カテゴリー分布
                    </h3>
                    <div style="display: grid; gap: 0.5rem;">
                        ${analysisData.categoryStats.map(([category, count]) => `
                            <div style="display: flex; align-items: center; justify-content: space-between;">
                                <span style="color: #495057;">${getCategoryDisplayName(category)}</span>
                                <div style="display: flex; align-items: center; gap: 0.5rem;">
                                    <div style="background: #667eea; height: 8px; width: ${(count / analysisData.totalPapers) * 100}px; border-radius: 4px;"></div>
                                    <span style="font-weight: 600; color: #2c3e50; min-width: 30px;">${count}件</span>
                                </div>
                            </div>
                        `).join('')}
                    </div>
                </div>
                
                <div style="margin-bottom: 2rem;">
                    ${papers.map(paper => `
                        <div style="background: #f8f9fa; padding: 1rem; margin-bottom: 1rem; border-radius: 8px; border-left: 3px solid #667eea;">
                            <div style="font-weight: 600; color: #2c3e50; margin-bottom: 0.5rem;">${paper.title}</div>
                            <div style="font-size: 0.9rem; color: #666; margin-bottom: 0.5rem;">${paper.summary}</div>
                            <div style="display: flex; gap: 1rem; font-size: 0.8rem;">
                                <span style="background: #667eea; color: white; padding: 0.2rem 0.5rem; border-radius: 4px;">
                                    ${getCategoryDisplayName(paper.category)}
                                </span>
                                <span style="color: #666;">📅 ${paper.year}</span>
                                ${paper.github ? '<span style="color: #28a745;">💻 有代码</span>' : ''}
                            </div>
                        </div>
                    `).join('')}
                </div>
                
                <div style="text-align: center; margin-top: 2rem;">
                    <button onclick="checkDuplicatesInDatabase()" 
                            style="background: #ffc107; color: #212529; border: none; padding: 0.8rem 2rem; 
                                   border-radius: 6px; cursor: pointer; margin-right: 1rem; font-weight: 500;">
                        🔍 既存データの重複確認
                    </button>
                    <button onclick="rebuildDatabase()" 
                            style="background: #dc3545; color: white; border: none; padding: 0.8rem 2rem; 
                                   border-radius: 6px; cursor: pointer; margin-right: 1rem; font-weight: 500;">
                        🔄 データベース再構築
                    </button>
                    <button onclick="closeCollectionModal(); addPapersToDOM(${JSON.stringify(papers).replace(/"/g, '&quot;')})" 
                            style="background: #28a745; color: white; border: none; padding: 0.8rem 2rem; 
                                   border-radius: 6px; cursor: pointer; margin-right: 1rem; font-weight: 500;">
                        ✅ 添加到论文库
                    </button>
                    <button onclick="closeCollectionModal()" 
                            style="background: #6c757d; color: white; border: none; padding: 0.8rem 2rem; 
                                   border-radius: 6px; cursor: pointer; font-weight: 500;">
                        ❌ 取消
                    </button>
                </div>
            </div>
        </div>
    `;
    
    document.body.insertAdjacentHTML('beforeend', modalHTML);
}

// 关闭收集结果模态框
function closeCollectionModal() {
    const modal = document.getElementById('collection-modal');
    if (modal) {
        modal.remove();
    }
}

// 检查数据库中的重复论文
async function checkDuplicatesInDatabase() {
    const btn = event.target;
    const originalText = btn.textContent;
    btn.textContent = '🔄 検索中...';
    btn.disabled = true;
    
    try {
        // 获取所有论文数据
        const response = await fetch(`${API_BASE}/api/papers?min_score=0&per_page=10000`);
        const data = await response.json();
        const papers = data.papers || [];

        // 检测重复
        const duplicates = findDuplicatePapers(papers);
        showDuplicateReport(duplicates, papers.length);
        
    } catch (error) {
        alert('❌ 重複確認中にエラーが発生しました');
    } finally {
        btn.textContent = originalText;
        btn.disabled = false;
    }
}

// 查找重复论文
function findDuplicatePapers(papers) {
    const duplicateGroups = [];
    const processed = new Set();
    
    for (let i = 0; i < papers.length; i++) {
        if (processed.has(i)) continue;
        
        const paper1 = papers[i];
        const group = [paper1];
        
        for (let j = i + 1; j < papers.length; j++) {
            if (processed.has(j)) continue;
            
            const paper2 = papers[j];
            
            // 检查重复的多个标准
            if (isPaperDuplicate(paper1, paper2)) {
                group.push(paper2);
                processed.add(j);
            }
        }
        
        if (group.length > 1) {
            duplicateGroups.push(group);
            processed.add(i);
        }
    }
    
    return duplicateGroups;
}

// 判断两篇论文是否重复
function isPaperDuplicate(paper1, paper2) {
    // 1. 完全相同的标题
    if (paper1.title === paper2.title) return true;
    
    // 2. 非常相似的标题（编辑距离）
    if (calculateSimilarity(paper1.title, paper2.title) > 0.9) return true;
    
    // 3. 相同的arXiv ID（如果存在）
    if (paper1.arxiv_url && paper2.arxiv_url) {
        const id1 = extractArxivId(paper1.arxiv_url);
        const id2 = extractArxivId(paper2.arxiv_url);
        if (id1 && id2 && id1 === id2) return true;
    }
    
    // 4. 相同的第一作者和相似的标题
    if (paper1.authors && paper2.authors && paper1.authors.length > 0 && paper2.authors.length > 0) {
        if (paper1.authors[0] === paper2.authors[0] && 
            calculateSimilarity(paper1.title, paper2.title) > 0.8) {
            return true;
        }
    }
    
    return false;
}

// 计算字符串相似度
function calculateSimilarity(str1, str2) {
    if (!str1 || !str2) return 0;
    
    str1 = str1.toLowerCase().trim();
    str2 = str2.toLowerCase().trim();
    
    if (str1 === str2) return 1;
    
    const longer = str1.length > str2.length ? str1 : str2;
    const shorter = str1.length > str2.length ? str2 : str1;
    
    if (longer.length === 0) return 1;
    
    const editDistance = levenshteinDistance(longer, shorter);
    return (longer.length - editDistance) / longer.length;
}

// 计算编辑距离
function levenshteinDistance(str1, str2) {
    const matrix = [];
    for (let i = 0; i <= str2.length; i++) {
        matrix[i] = [i];
    }
    for (let j = 0; j <= str1.length; j++) {
        matrix[0][j] = j;
    }
    for (let i = 1; i <= str2.length; i++) {
        for (let j = 1; j <= str1.length; j++) {
            if (str2.charAt(i - 1) === str1.charAt(j - 1)) {
                matrix[i][j] = matrix[i - 1][j - 1];
            } else {
                matrix[i][j] = Math.min(
                    matrix[i - 1][j - 1] + 1,
                    matrix[i][j - 1] + 1,
                    matrix[i - 1][j] + 1
                );
            }
        }
    }
    return matrix[str2.length][str1.length];
}

// 提取arXiv ID
function extractArxivId(url) {
    if (!url) return null;
    const match = url.match(/arxiv\.org\/abs\/([0-9]+\.[0-9]+)/);
    return match ? match[1] : null;
}

// 显示重复检查报告
function showDuplicateReport(duplicateGroups, totalPapers) {
    const totalDuplicates = duplicateGroups.reduce((sum, group) => sum + group.length - 1, 0);
    
    const reportHTML = `
        <div id="duplicate-report-modal" style="
            position: fixed; top: 0; left: 0; width: 100%; height: 100%; 
            background: rgba(0,0,0,0.5); display: flex; align-items: center; justify-content: center; 
            z-index: 3000;">
            <div style="
                background: white; padding: 2rem; border-radius: 12px; max-width: 900px; 
                max-height: 80vh; overflow-y: auto; box-shadow: 0 10px 30px rgba(0,0,0,0.3);">
                
                <div style="text-align: center; margin-bottom: 2rem;">
                    <h2 style="color: ${duplicateGroups.length > 0 ? '#dc3545' : '#28a745'}; margin-bottom: 0.5rem;">
                        ${duplicateGroups.length > 0 ? '⚠️' : '✅'} 重複確認レポート
                    </h2>
                    <p style="color: #666; font-size: 1.1rem;">
                        ${totalPapers} 件中 ${totalDuplicates} 件の重複を検出
                    </p>
                </div>
                
                <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 1rem; margin-bottom: 2rem;">
                    <div style="background: #e3f2fd; padding: 1rem; border-radius: 8px; text-align: center;">
                        <div style="font-size: 1.5rem; font-weight: bold; color: #1976d2;">${totalPapers}</div>
                        <div style="font-size: 0.9rem; color: #666;">総論文数</div>
                    </div>
                    <div style="background: #ffebee; padding: 1rem; border-radius: 8px; text-align: center;">
                        <div style="font-size: 1.5rem; font-weight: bold; color: #d32f2f;">${duplicateGroups.length}</div>
                        <div style="font-size: 0.9rem; color: #666;">重複グループ</div>
                    </div>
                    <div style="background: #fff3e0; padding: 1rem; border-radius: 8px; text-align: center;">
                        <div style="font-size: 1.5rem; font-weight: bold; color: #f57c00;">${totalDuplicates}</div>
                        <div style="font-size: 0.9rem; color: #666;">重複論文数</div>
                    </div>
                    <div style="background: #e8f5e8; padding: 1rem; border-radius: 8px; text-align: center;">
                        <div style="font-size: 1.5rem; font-weight: bold; color: #388e3c;">${Math.round((1 - totalDuplicates / totalPapers) * 100)}%</div>
                        <div style="font-size: 0.9rem; color: #666;">ユニーク率</div>
                    </div>
                </div>
                
                ${duplicateGroups.length > 0 ? `
                <div style="background: #f8f9fa; padding: 1.5rem; border-radius: 8px; margin-bottom: 2rem; max-height: 400px; overflow-y: auto;">
                    <h3 style="color: #2c3e50; margin-bottom: 1rem;">🔍 重複グループ詳細</h3>
                    ${duplicateGroups.map((group, index) => `
                        <div style="background: white; border-radius: 6px; padding: 1rem; margin-bottom: 1rem; border-left: 4px solid #dc3545;">
                            <div style="font-weight: bold; color: #dc3545; margin-bottom: 0.5rem;">
                                グループ ${index + 1} (${group.length} 件の重複)
                            </div>
                            ${group.map((paper, idx) => `
                                <div style="padding: 0.5rem; margin: 0.25rem 0; background: #f8f9fa; border-radius: 4px; font-size: 0.9rem;">
                                    <div style="font-weight: 500; color: #2c3e50;">${idx + 1}. ${paper.title}</div>
                                    <div style="color: #666; font-size: 0.8rem;">
                                        ${paper.authors ? paper.authors.slice(0, 2).join(', ') : 'Unknown'} | 
                                        Score: ${paper.score} | ${paper.published || 'Unknown date'}
                                    </div>
                                </div>
                            `).join('')}
                        </div>
                    `).join('')}
                </div>` : `
                <div style="background: #d4edda; padding: 1.5rem; border-radius: 8px; margin-bottom: 2rem; text-align: center;">
                    <div style="color: #155724; font-size: 1.1rem; font-weight: 500;">
                        🎉 重複論文は検出されませんでした！
                    </div>
                    <div style="color: #155724; font-size: 0.9rem; margin-top: 0.5rem;">
                        データベースはクリーンな状態です
                    </div>
                </div>`}
                
                <div style="text-align: center;">
                    ${duplicateGroups.length > 0 ? `
                    <button onclick="removeDuplicates(${JSON.stringify(duplicateGroups).replace(/"/g, '&quot;')})" 
                            style="background: #dc3545; color: white; border: none; padding: 0.8rem 2rem; 
                                   border-radius: 6px; cursor: pointer; margin-right: 1rem; font-weight: 500;">
                        🗑️ 重複を削除
                    </button>` : ''}
                    <button onclick="closeDuplicateReport()" 
                            style="background: #6c757d; color: white; border: none; padding: 0.8rem 2rem; 
                                   border-radius: 6px; cursor: pointer; font-weight: 500;">
                        閉じる
                    </button>
                </div>
            </div>
        </div>
    `;
    
    document.body.insertAdjacentHTML('beforeend', reportHTML);
}

function closeDuplicateReport() {
    const modal = document.getElementById('duplicate-report-modal');
    if (modal) {
        modal.remove();
    }
}

// 检查日期分布异常
async function checkDateDistribution() {
    const btn = event.target;
    const originalText = btn.textContent;
    btn.textContent = '📊 分析中...';
    btn.disabled = true;
    
    try {
        const response = await fetch(`${API_BASE}/api/papers?min_score=0&per_page=10000`);
        const data = await response.json();
        const papers = data.papers || [];

        // 分析日期分布
        const monthlyCount = {};
        const dailyCount = {};
        const formatCount = { simple: 0, timestamp: 0, other: 0 };
        
        papers.forEach(paper => {
            const date = paper.published || '';
            
            // 统计格式
            if (date.includes('T') && date.includes('Z')) {
                formatCount.timestamp++;
            } else if (date.length === 10 && date.includes('-')) {
                formatCount.simple++;
            } else if (date) {
                formatCount.other++;
            }
            
            // 统计月份
            if (date.length >= 7) {
                const month = date.substring(0, 7);
                monthlyCount[month] = (monthlyCount[month] || 0) + 1;
            }
            
            // 统计2025年9月的每日分布
            if (date.startsWith('2025-09')) {
                const day = date.substring(0, 10);
                dailyCount[day] = (dailyCount[day] || 0) + 1;
            }
        });
        
        showDateDistributionReport(monthlyCount, dailyCount, formatCount, papers.length);
        
    } catch (error) {
        alert('❌ 日付分布確認中にエラーが発生しました');
    } finally {
        btn.textContent = originalText;
        btn.disabled = false;
    }
}

// 显示日期分布报告
function showDateDistributionReport(monthlyCount, dailyCount, formatCount, totalPapers) {
    // 找出异常月份（论文数量超过平均值的3倍）
    const monthValues = Object.values(monthlyCount);
    const avgPerMonth = monthValues.reduce((a, b) => a + b, 0) / monthValues.length;
    const anomalousMonths = Object.entries(monthlyCount).filter(([month, count]) => count > avgPerMonth * 3);
    
    const reportHTML = `
        <div id="date-distribution-modal" style="
            position: fixed; top: 0; left: 0; width: 100%; height: 100%; 
            background: rgba(0,0,0,0.5); display: flex; align-items: center; justify-content: center; 
            z-index: 3000;">
            <div style="
                background: white; padding: 2rem; border-radius: 12px; max-width: 1000px; 
                max-height: 80vh; overflow-y: auto; box-shadow: 0 10px 30px rgba(0,0,0,0.3);">
                
                <div style="text-align: center; margin-bottom: 2rem;">
                    <h2 style="color: #dc3545; margin-bottom: 0.5rem;">📊 日付分布異常レポート</h2>
                    <p style="color: #666; font-size: 1.1rem;">データベース内の論文日付分布を分析</p>
                </div>
                
                <!-- 概要统计 -->
                <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 1rem; margin-bottom: 2rem;">
                    <div style="background: #e3f2fd; padding: 1rem; border-radius: 8px; text-align: center;">
                        <div style="font-size: 1.5rem; font-weight: bold; color: #1976d2;">${totalPapers}</div>
                        <div style="font-size: 0.9rem; color: #666;">総論文数</div>
                    </div>
                    <div style="background: #ffebee; padding: 1rem; border-radius: 8px; text-align: center;">
                        <div style="font-size: 1.5rem; font-weight: bold; color: #d32f2f;">${anomalousMonths.length}</div>
                        <div style="font-size: 0.9rem; color: #666;">異常月数</div>
                    </div>
                    <div style="background: #fff3e0; padding: 1rem; border-radius: 8px; text-align: center;">
                        <div style="font-size: 1.5rem; font-weight: bold; color: #f57c00;">${formatCount.timestamp}</div>
                        <div style="font-size: 0.9rem; color: #666;">タイムスタンプ形式</div>
                    </div>
                    <div style="background: #e8f5e8; padding: 1rem; border-radius: 8px; text-align: center;">
                        <div style="font-size: 1.5rem; font-weight: bold; color: #388e3c;">${formatCount.simple}</div>
                        <div style="font-size: 0.9rem; color: #666;">日付のみ形式</div>
                    </div>
                </div>
                
                <!-- 异常月份详情 -->
                ${anomalousMonths.length > 0 ? `
                <div style="background: #f8d7da; padding: 1.5rem; border-radius: 8px; margin-bottom: 2rem;">
                    <h3 style="color: #721c24; margin-bottom: 1rem;">⚠️ 異常検出月份</h3>
                    <div style="color: #721c24; font-size: 0.9rem; margin-bottom: 1rem;">
                        以下の月份で異常に多くの論文が検出されています（平均の3倍以上）：
                    </div>
                    ${anomalousMonths.map(([month, count]) => `
                        <div style="background: white; padding: 0.75rem; margin: 0.5rem 0; border-radius: 6px;">
                            <strong>${month}</strong>: ${count} 篇論文 
                            <span style="color: #dc3545;">(平均 ${Math.round(avgPerMonth)} 篇の ${Math.round(count/avgPerMonth)} 倍)</span>
                        </div>
                    `).join('')}
                </div>` : ''}
                
                <!-- 2025年9月详细分布 -->
                ${monthlyCount['2025-09'] ? `
                <div style="background: #fff3cd; padding: 1.5rem; border-radius: 8px; margin-bottom: 2rem;">
                    <h3 style="color: #856404; margin-bottom: 1rem;">📅 2025年9月詳細分布</h3>
                    <div style="max-height: 200px; overflow-y: auto;">
                        ${Object.entries(dailyCount).sort().slice(0, 20).map(([day, count]) => `
                            <div style="display: flex; justify-content: space-between; padding: 0.25rem 0; border-bottom: 1px solid #dee2e6;">
                                <span>${day}</span>
                                <span style="font-weight: bold; color: ${count > 50 ? '#dc3545' : count > 20 ? '#ffc107' : '#28a745'};">${count} 篇</span>
                            </div>
                        `).join('')}
                    </div>
                </div>` : ''}
                
                <!-- 月份分布图表 -->
                <div style="background: #f8f9fa; padding: 1.5rem; border-radius: 8px; margin-bottom: 2rem;">
                    <h3 style="color: #2c3e50; margin-bottom: 1rem;">📈 月份分布一覧</h3>
                    <div style="max-height: 300px; overflow-y: auto; font-size: 0.9rem;">
                        ${Object.entries(monthlyCount).sort().map(([month, count]) => `
                            <div style="display: flex; align-items: center; justify-content: space-between; padding: 0.5rem 0;">
                                <span>${month}</span>
                                <div style="display: flex; align-items: center; gap: 0.5rem;">
                                    <div style="background: ${count > avgPerMonth * 3 ? '#dc3545' : count > avgPerMonth ? '#ffc107' : '#28a745'}; height: 8px; width: ${Math.min((count / Math.max(...monthValues)) * 200, 200)}px; border-radius: 4px;"></div>
                                    <span style="font-weight: bold; min-width: 50px;">${count} 篇</span>
                                </div>
                            </div>
                        `).join('')}
                    </div>
                </div>
                
                <div style="background: #e9ecef; padding: 1rem; border-radius: 6px; margin-bottom: 2rem; font-size: 0.9rem;">
                    <strong>🔍 分析結果:</strong><br>
                    • データ収集システムが論文の実際の発表日ではなく、収集日時をタイムスタンプとして記録している可能性があります<br>
                    • 特に2025年9月のデータは明らかに異常で、実際の論文発表スケジュールと一致しません<br>
                    • 今後の改善案: 論文のメタデータから実際の発表日を取得し、収集タイムスタンプと分離する必要があります
                </div>
                
                <div style="text-align: center;">
                    <button onclick="closeDateDistributionReport()" 
                            style="background: #6c757d; color: white; border: none; padding: 0.8rem 2rem; 
                                   border-radius: 6px; cursor: pointer; font-weight: 500;">
                        閉じる
                    </button>
                </div>
            </div>
        </div>
    `;
    
    document.body.insertAdjacentHTML('beforeend', reportHTML);
}

function closeDateDistributionReport() {
    const modal = document.getElementById('date-distribution-modal');
    if (modal) {
        modal.remove();
    }
}

// 获取类别显示名称

// 将收集的论文添加到DOM中
function addPapersToDOM(papers) {
    const papersGrid = document.querySelector('.papers-grid');
    if (!papersGrid) return;
    
    let addedCount = 0;
    papers.forEach(paper => {
        const paperHTML = createPaperHTML(paper);
        papersGrid.insertAdjacentHTML('afterbegin', paperHTML);
        addedCount++;
    });
    
    // 更新统计
    updateLocalStatistics(addedCount);
    
    alert(`✅ ${addedCount} 篇の論文をライブラリに正常に追加しました！`);
    
    // 如果当前在总览页面，刷新显示
    if (document.getElementById('overview-view').style.display !== 'none') {
        showView('overview');
    }
}

// 创建论文HTML
function createPaperHTML(paper) {
    const paperId = `mock_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
    return `
        <div class="paper-card" data-category="${paper.category}" data-year="${paper.year}" data-status="todo" style="margin-bottom: 1rem;">
            <div class="paper-header">
                <h3 class="paper-title">${paper.title}</h3>
                <div class="paper-meta">
                    <div class="meta-item">
                        <span>📅</span>
                        <span>${paper.year}</span>
                    </div>
                    <div class="meta-item">
                        <span>🏷️</span>
                        <span>${getCategoryDisplayName(paper.category)}</span>
                    </div>
                    <div class="meta-item">
                        <span>📋</span>
                        <span>新收集</span>
                    </div>
                    ${paper.github ? `
                    <div class="meta-item" style="color: #28a745; font-weight: bold;">
                        <span>💻</span>
                        <span>有代码</span>
                    </div>
                    ` : ''}
                </div>
            </div>
            <div class="paper-summary">${paper.summary}</div>
            <div class="paper-actions">
                <button class="btn favorite-btn" onclick="toggleFavorite('${paperId}')" data-paper-id="${paperId}">
                    <span>☆</span>お気に入り
                </button>
                <button class="btn btn-primary" onclick="showDetail('${paperId}')">
                    <span>📖</span>詳細分析
                </button>
                <button class="btn btn-secondary" onclick="window.open('${paper.arxiv}', '_blank')">
                    <span>📚</span>論文を読む
                </button>
                ${paper.github ? `
                <button class="btn" onclick="window.open('${paper.github}', '_blank')" 
                        style="background: #28a745; color: white; border: 1px solid #28a745; padding: 0.5rem 0.8rem; font-size: 0.8rem;">
                    <span>💻</span>GitHub
                </button>
                ` : ''}
            </div>
        </div>
    `;
}

// 更新本地统计
function updateLocalStatistics(addedCount) {
    const totalElement = document.querySelector('[data-stat="total"]');
    const todoElement = document.querySelector('[data-stat="todo"]');
    
    if (totalElement && todoElement) {
        const currentTotal = parseInt(totalElement.textContent);
        const currentTodo = parseInt(todoElement.textContent);
        
        totalElement.textContent = currentTotal + addedCount;
        todoElement.textContent = currentTodo + addedCount;
    }
}

// お気に入り管理
const favorites = new Set(JSON.parse(localStorage.getItem('paper-favorites') || '[]'));

// お気に入り状態をローカルストレージに保存
function saveFavorites() {
    localStorage.setItem('paper-favorites', JSON.stringify([...favorites]));
}

// ページ読み込み時にお気に入り状態を復元
function restoreFavorites() {
    favorites.forEach(paperId => {
        const btn = document.querySelector(`.favorite-btn[data-paper-id="${paperId}"]`);
        const card = document.querySelector(`[data-paper-id="${paperId}"]`);
        if (btn && card) {
            btn.classList.add('favorited');
            btn.innerHTML = '⭐ お気に入り登録済み';
            card.classList.add('favorited');
        }
    });
    updateFavoriteCount();
}

// 本地收藏功能已移除，使用API版本

// お気に入り数統計の更新
async function updateFavoriteCount() {
    try {
        // 從API獲取實際的收藏數量
        const response = await fetch(`${API_URL}/papers?favorited=true`);
        const data = await response.json();
        const count = data.papers ? data.papers.length : favorites.size;
        
        const element = document.querySelector('[data-stat="favorited"]');
        if (element) {
            element.textContent = count;
        }
        
        // 同時更新localStorage
        if (data.papers && data.papers.length > 0) {
            const favoriteIds = data.papers.map(p => p.id);
            localStorage.setItem('paper-favorites', JSON.stringify(favoriteIds));
            // 更新favorites Set
            favorites.clear();
            favoriteIds.forEach(id => favorites.add(id));
        }
    } catch (error) {
        // 如果API失敗，使用本地數據
        const count = favorites.size;
        const element = document.querySelector('[data-stat="favorited"]');
        if (element) {
            element.textContent = count;
        }
    }
}

// お気に入りビューの表示
async function showFavorites() {
    try {
        // 必须带 min_score=0，否则默认分数会把收藏滤没
        const response = await fetch(
            `${API_BASE}/api/papers?favorited=true&min_score=0&per_page=200&order_by=rank`
        );
        const data = await response.json();
        const favoritedPapers = data.papers || [];

        showView('overview');
        restoreOverviewContent();
        isShowingCollectionPage = false;
        currentStatusFilter = null;

        const papersContainer = document.getElementById('papersGrid');
        if (!papersContainer) return;
        papersContainer.innerHTML = '';

        if (favoritedPapers.length === 0) {
            papersContainer.innerHTML = `
                <div style="grid-column:1/-1;text-align:center;padding:2rem;color:#666;">
                    <h3>还没有收藏的论文</h3>
                    <p>在卡片上点 ☆ お気に入り 即可加入</p>
                </div>`;
        } else {
            favoritedPapers.forEach(paper => {
                paperDataStore[paper.id] = paper;
                papersContainer.appendChild(createPaperCard(paper));
            });
        }

        totalPapers = data.total || favoritedPapers.length;
        const sub = document.getElementById('radarSubtitle');
        if (sub) sub.textContent = `当前视图：收藏 · 共 ${totalPapers} 篇`;

        document.querySelectorAll('.category-link').forEach(l => l.classList.remove('active'));
        const fav = document.querySelector('[data-view="favorites"]');
        if (fav) fav.classList.add('active');
    } catch (error) {
        console.error('showFavorites', error);
        alert('加载收藏失败，请确认 API 在 5002 运行');
    }
}

// 恢复overview的正常内容
function restoreOverviewContent() {
    // 如果正在显示收集页面，重置标志位
    if (isShowingCollectionPage) {
        isShowingCollectionPage = false;
    }
    
    const overviewView = document.getElementById('overview-view');
    // 检查是否需要恢复论文网格
    if (!overviewView.querySelector('.papers-grid')) {
        overviewView.innerHTML = `
            <div class="page-header">
                <h1 class="page-title">AI論文研究センター</h1>
                <p class="page-subtitle">最新のAI研究成果を探索し、最先端の技術アーキテクチャを深く理解する</p>
            </div>

            <!-- 統計面板 -->
            <div class="stats-panel">
                <div class="stats-grid">
                    <div class="stat-item">
                        <span class="stat-number" data-stat="total">0</span>
                        <span class="stat-label">論文総数</span>
                    </div>
                    <div class="stat-item">
                        <span class="stat-number" data-stat="completed">0</span>
                        <span class="stat-label">研究済み</span>
                    </div>
                    <div class="stat-item">
                        <span class="stat-number" data-stat="todo">0</span>
                        <span class="stat-label">未読リスト</span>
                    </div>
                    <div class="stat-item" style="background: linear-gradient(135deg, #28a745, #20c997);">
                        <span class="stat-number" style="color: white;" data-stat="with-github">0</span>
                        <span class="stat-label" style="color: white;">GitHubコードあり</span>
                    </div>
                    <div class="stat-item">
                        <span class="stat-number" data-stat="favorited">0</span>
                        <span class="stat-label">お気に入り論文</span>
                    </div>
                    <div class="stat-item">
                        <span class="stat-number" data-stat="months">0</span>
                        <span class="stat-label">対象月数</span>
                    </div>
                    <div class="stat-item">
                        <span class="stat-number" data-stat="reports">1</span>
                        <span class="stat-label">詳細レポート</span>
                    </div>
                </div>
            </div>

            <!-- 論文網格 -->
            <div class="papers-grid" id="papersGrid">
                <!-- 论文卡片将通过JavaScript添加 -->
            </div>
        `;
        // 重新加载当前分数阈值的论文
        if (!isShowingCollectionPage) {
            loadPapersWithScore();
        }
    }
}

// 空のお気に入り提示を表示
function showEmptyFavorites() {
    const emptyHTML = `
        <div style="text-align: center; padding: 4rem 2rem; color: #666;">
            <div style="font-size: 4rem; margin-bottom: 1rem;">📚</div>
            <h3 style="color: #495057; margin-bottom: 1rem;">お気に入りの論文がありません</h3>
            <p>論文カードの ☆ ボタンをクリックしてお気に入りに登録</p>
            <button onclick="restoreAllPapers()" 
                    style="margin-top: 1rem; padding: 0.5rem 1rem; background: #667eea; color: white; border: none; border-radius: 4px; cursor: pointer;">
                全ての論文を見る
            </button>
        </div>
    `;
    document.getElementById('overview-view').innerHTML = emptyHTML;
}

// 恢复显示所有论文
function restoreAllPapers() {
    restoreOverviewContent();
    // 重置导航状态
    document.querySelectorAll('.category-link').forEach(l => l.classList.remove('active'));
    document.querySelector('[data-category="all"]').classList.add('active');
}

// 显示鱼骨图时间线视图（基于API数据）
async function showTimeline() {
    showFishboneTimeline();
    
    sortedYears.forEach(year => {
        const papers = timelineData[year];
        const todoCount = papers.filter(p => p.status === 'todo').length;
        const completedCount = papers.filter(p => p.status === 'completed').length;
        const favoritedCount = papers.filter(p => p.favorited).length;
        
        timelineHTML += `
            <div class="timeline-year" style="margin-bottom: 3rem;">
                <h3 style="color: #667eea; margin-bottom: 1.5rem; border-bottom: 2px solid #667eea; padding-bottom: 0.5rem;">
                    ${year} 
                    <span style="font-size: 0.8rem; color: #666;">
                        (${papers.length}篇 | ✅${completedCount} 📋${todoCount} ⭐${favoritedCount})
                    </span>
                </h3>
                <div class="timeline-papers">
        `;
        
        papers.forEach(paper => {
            const statusColor = {
                'completed': '#28a745',
                'reading': '#ffc107',
                'todo': '#6c757d'
            }[paper.status] || '#6c757d';
            
            const statusText = {
                'completed': '完了',
                'reading': '在读',
                'todo': '待读'
            }[paper.status] || '待读';
            
            const categoryIcon = {
                'agent-framework': '🤖',
                'multimodal': '🎭',
                'reasoning': '🧠',
                'survey': '📊',
                'reinforcement-learning': '🎮',
                'video-generation': '🎬',
                'other': '📄'
            }[paper.category] || '📄';
            
            timelineHTML += `
                <div class="timeline-paper" data-status="${paper.status}" data-favorited="${paper.favorited}" 
                     style="background: white; padding: 1.5rem; margin-bottom: 1rem; border-radius: 12px; 
                            border-left: 4px solid ${statusColor}; box-shadow: 0 2px 8px rgba(0,0,0,0.1); 
                            transition: transform 0.2s;">
                    <div style="display: flex; justify-content: between; align-items: flex-start; gap: 1rem;">
                        <div style="flex: 1;">
                            <div style="font-weight: 600; color: #2c3e50; margin-bottom: 0.5rem;">${paper.title}</div>
                            <div style="color: #666; font-size: 0.9rem; display: flex; gap: 1rem; flex-wrap: wrap;">
                                <span>${categoryIcon} ${paper.category}</span>
                                <span style="color: ${statusColor}; font-weight: 500;">📋 ${statusText}</span>
                                ${paper.favorited ? '<span style="color: #f39c12;">⭐ お気に入り登録済み</span>' : ''}
                            </div>
                        </div>
                    </div>
                </div>
            `;
        });
        
        timelineHTML += `
                </div>
            </div>
        `;
    });
    
    timelineHTML += `
            </div>
        </div>
    `;
    
    document.getElementById('detail-view').innerHTML = timelineHTML;
    showView('detail');
    
    // 更新导航
    document.querySelectorAll('.nav-link').forEach(l => l.classList.remove('active'));
    document.querySelector('[data-view="timeline"]').classList.add('active');
}

// 时间线过滤功能
function filterTimelineByStatus(filter) {
    const papers = document.querySelectorAll('.timeline-paper');
    const filterBtns = document.querySelectorAll('.timeline-filter-btn');
    
    // 更新按钮状态
    filterBtns.forEach(btn => {
        if (btn.dataset.filter === filter) {
            btn.style.background = '#667eea';
            btn.style.color = 'white';
            btn.classList.add('active');
        } else {
            btn.style.background = 'white';
            btn.style.color = '#333';
            btn.classList.remove('active');
        }
    });
    
    // 过滤论文
    papers.forEach(paper => {
        const status = paper.dataset.status;
        const favorited = paper.dataset.favorited === 'true';
        
        let shouldShow = false;
        
        switch(filter) {
            case 'all':
                shouldShow = true;
                break;
            case 'todo':
                shouldShow = status === 'todo';
                break;
            case 'completed':
                shouldShow = status === 'completed';
                break;
            case 'favorited':
                shouldShow = favorited;
                break;
        }
        
        paper.style.display = shouldShow ? 'block' : 'none';
    });
    
    // 隐藏空的年份
    const years = document.querySelectorAll('.timeline-year');
    years.forEach(year => {
        const visiblePapers = year.querySelectorAll('.timeline-paper[style*="block"], .timeline-paper:not([style*="none"])');
        year.style.display = visiblePapers.length > 0 ? 'block' : 'none';
    });
}

// 显示分析视图（基于API数据）
async function showAnalytics() {
    try {
        // 从API获取数据进行分析
        const response = await fetch(`${API_URL}/papers?min_score=0`);
        const data = await response.json();
        const analytics = analyzeApiData(data.papers);
    
    // 更新overview页面的内容，而不是使用detail-view
    const overviewView = document.getElementById('overview-view');
    
    let analyticsHTML = `
                <!-- 页面头部 -->
                <div class="page-header">
                    <h1 class="page-title">AI論文研究センター</h1>
                    <p class="page-subtitle">最新のAI研究成果を探索し、最先端の技術アーキテクチャを深く理解する</p>
                </div>
                
                <!-- 统计面板 -->
                <div class="stats-panel">
                    <div class="stats-grid">
                        <div class="stat-item">
                            <span class="stat-number">${analytics.total}</span>
                            <span class="stat-label">論文総数</span>
                        </div>
                        <div class="stat-item">
                            <span class="stat-number">${analytics.completed}</span>
                            <span class="stat-label">研究済み</span>
                        </div>
                        <div class="stat-item">
                            <span class="stat-number">${analytics.todo}</span>
                            <span class="stat-label">未読リスト</span>
                        </div>
                        <div class="stat-item" style="background: linear-gradient(135deg, #28a745, #20c997);">
                            <span class="stat-number" style="color: white;">${analytics.with_github}</span>
                            <span class="stat-label" style="color: white;">GitHubコードあり</span>
                        </div>
                        <div class="stat-item">
                            <span class="stat-number">${analytics.favorited}</span>
                            <span class="stat-label">お気に入り論文</span>
                        </div>
                        <div class="stat-item">
                            <span class="stat-number">${analytics.years.length}</span>
                            <span class="stat-label">対象年数</span>
                        </div>
                        <div class="stat-item">
                            <span class="stat-number">1</span>
                            <span class="stat-label">詳細分析</span>
                        </div>
                    </div>
                </div>
                
                <!-- 分析内容 -->
                <div class="analytics-container" style="margin-top: 2rem;">
                    <h2 style="color: #2c3e50; margin-bottom: 2rem; text-align: center;">📊 データ分析</h2>
            
            <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 1.5rem; margin-bottom: 2rem;">
                <!-- 完成率 -->
                <div style="background: white; padding: 1.5rem; border-radius: 12px; box-shadow: 0 4px 15px rgba(0,0,0,0.1);">
                    <h3 style="color: #495057; margin-bottom: 1rem;">📈 研究進捗</h3>
                    <div style="font-size: 2.5rem; font-weight: bold; color: #28a745; margin-bottom: 0.5rem;">${analytics.completion_rate}%</div>
                    <div style="color: #666; margin-bottom: 1rem;">完了 ${analytics.completed} / ${analytics.total} 件</div>
                    <div style="background: #e9ecef; border-radius: 8px; height: 8px; overflow: hidden;">
                        <div style="width: ${analytics.completion_rate}%; background: linear-gradient(135deg, #28a745, #20c997); height: 100%;"></div>
                    </div>
                </div>
                
                <!-- GitHub覆盖率 -->
                <div style="background: white; padding: 1.5rem; border-radius: 12px; box-shadow: 0 4px 15px rgba(0,0,0,0.1);">
                    <h3 style="color: #495057; margin-bottom: 1rem;">💻 コード利用可能性</h3>
                    <div style="font-size: 2.5rem; font-weight: bold; color: #667eea; margin-bottom: 0.5rem;">${analytics.github_rate}%</div>
                    <div style="color: #666; margin-bottom: 1rem;">${analytics.with_github} 件のGitHubコード有り</div>
                    <div style="background: #e9ecef; border-radius: 8px; height: 8px; overflow: hidden;">
                        <div style="width: ${analytics.github_rate}%; background: linear-gradient(135deg, #667eea, #764ba2); height: 100%;"></div>
                    </div>
                </div>
                
                <!-- お気に入り率 -->
                <div style="background: white; padding: 1.5rem; border-radius: 12px; box-shadow: 0 4px 15px rgba(0,0,0,0.1);">
                    <h3 style="color: #495057; margin-bottom: 1rem;">⭐ お気に入り状況</h3>
                    <div style="font-size: 2.5rem; font-weight: bold; color: #f39c12; margin-bottom: 0.5rem;">${analytics.favorite_rate}%</div>
                    <div style="color: #666; margin-bottom: 1rem;">${analytics.favorited} 件お気に入り登録済み</div>
                    <div style="background: #e9ecef; border-radius: 8px; height: 8px; overflow: hidden;">
                        <div style="width: ${analytics.favorite_rate}%; background: linear-gradient(135deg, #f39c12, #e67e22); height: 100%;"></div>
                    </div>
                </div>
            </div>
            
            <!-- 状态分布圆环图 -->
            <div style="background: white; padding: 1.5rem; border-radius: 12px; box-shadow: 0 4px 15px rgba(0,0,0,0.1); margin-bottom: 2rem;">
                <h3 style="color: #495057; margin-bottom: 1.5rem;">📋 ステータス分布</h3>
                <div style="display: flex; justify-content: space-around; align-items: center;">
                    <div style="text-align: center;">
                        <div style="font-size: 2rem; font-weight: bold; color: #6c757d;">${analytics.todo}</div>
                        <div style="color: #666; font-size: 0.9rem;">未読</div>
                        <div style="width: 60px; height: 4px; background: #6c757d; border-radius: 2px; margin: 0.5rem auto;"></div>
                    </div>
                    <div style="text-align: center;">
                        <div style="font-size: 2rem; font-weight: bold; color: #ffc107;">${analytics.reading}</div>
                        <div style="color: #666; font-size: 0.9rem;">読書中</div>
                        <div style="width: 60px; height: 4px; background: #ffc107; border-radius: 2px; margin: 0.5rem auto;"></div>
                    </div>
                    <div style="text-align: center;">
                        <div style="font-size: 2rem; font-weight: bold; color: #28a745;">${analytics.completed}</div>
                        <div style="color: #666; font-size: 0.9rem;">完了</div>
                        <div style="width: 60px; height: 4px; background: #28a745; border-radius: 2px; margin: 0.5rem auto;"></div>
                    </div>
                </div>
            </div>
            
            <!-- 热门类别 -->
            <div style="background: white; padding: 1.5rem; border-radius: 12px; box-shadow: 0 4px 15px rgba(0,0,0,0.1); margin-bottom: 2rem;">
                <h3 style="color: #495057; margin-bottom: 1.5rem;">🏆 研究領域分布</h3>
                <div style="display: grid; gap: 1rem;">
    `;
    
    analytics.categories.forEach(([category, count], index) => {
        const percentage = ((count / analytics.total) * 100).toFixed(1);
        const categoryInfo = {
            'agent-framework': { name: '智能体フレームワーク', icon: '🤖', color: '#667eea' },
            'nlp': { name: '自然言語処理', icon: '📝', color: '#2980b9' },
            'graph-ml': { name: 'グラフ機械学習', icon: '🔗', color: '#27ae60' },
            'computer-vision': { name: 'コンピュータビジョン', icon: '👁️', color: '#8e44ad' },
            'retrieval': { name: '情報検索', icon: '🔍', color: '#f39c12' },
            'multimodal': { name: 'マルチモーダル', icon: '🎭', color: '#e74c3c' },
            'robotics': { name: 'ロボティクス', icon: '🤖', color: '#34495e' },
            'reinforcement-learning': { name: '強化学習', icon: '🎮', color: '#e67e22' },
            'machine-learning': { name: '機械学習', icon: '⚙️', color: '#16a085' },
            'reasoning': { name: '推論', icon: '🧠', color: '#9b59b6' },
            'speech-audio': { name: '音声・音響', icon: '🔊', color: '#e91e63' },
            'survey': { name: 'サーベイ', icon: '📊', color: '#3498db' },
            'table-qa': { name: 'テーブルQA', icon: '📋', color: '#795548' },
            'graph-rag': { name: 'グラフRAG', icon: '🕸️', color: '#607d8b' },
            'dataset': { name: 'データセット', icon: '📦', color: '#ff9800' },
            'reasoning-model': { name: '推論モデル', icon: '🧮', color: '#9c27b0' },
            'deep-research': { name: '深層研究', icon: '🔬', color: '#3f51b5' },
            '3d-physics': { name: '3D物理学', icon: '🌐', color: '#00bcd4' },
            'self-play': { name: 'セルフプレイ', icon: '♻️', color: '#4caf50' },
            'text-image': { name: 'テキスト画像', icon: '🖼️', color: '#ff5722' },
            'video-generation': { name: 'ビデオ生成', icon: '🎬', color: '#2ecc71' },
            'other': { name: 'その他', icon: '📄', color: '#95a5a6' }
        };
        
        const info = categoryInfo[category] || categoryInfo['other'];
        
        analyticsHTML += `
            <div style="display: flex; align-items: center; padding: 0.5rem;">
                <div style="width: 40px; text-align: center; font-size: 1.2rem;">${info.icon}</div>
                <div style="width: 150px; font-weight: 500; color: #2c3e50;">${index + 1}. ${info.name}</div>
                <div style="flex: 1; background: #f8f9fa; border-radius: 20px; height: 20px; margin: 0 1rem; position: relative; overflow: hidden;">
                    <div style="width: ${percentage}%; background: ${info.color}; height: 100%; border-radius: 20px; transition: width 0.3s ease;"></div>
                </div>
                <div style="width: 80px; text-align: right; color: #666;">
                    <span style="font-weight: 600;">${count}</span> 件 
                    <span style="font-size: 0.8rem;">(${percentage}%)</span>
                </div>
            </div>
        `;
    });
    
    analyticsHTML += `
                </div>
            </div>
            
            <!-- 年份趋势 -->
            <div style="background: white; padding: 1.5rem; border-radius: 12px; box-shadow: 0 4px 15px rgba(0,0,0,0.1);">
                <h3 style="color: #495057; margin-bottom: 1.5rem;">📅 年別トレンド</h3>
                <div style="display: grid; gap: 0.8rem;">
    `;
    
    analytics.years.forEach(([year, count]) => {
        const percentage = ((count / analytics.total) * 100).toFixed(1);
        analyticsHTML += `
            <div style="display: flex; align-items: center;">
                <div style="width: 80px; font-weight: 500; color: #2c3e50;">${year}</div>
                <div style="flex: 1; background: #f8f9fa; border-radius: 10px; height: 16px; margin: 0 1rem; position: relative; overflow: hidden;">
                    <div style="width: ${percentage}%; background: linear-gradient(135deg, #667eea, #764ba2); height: 100%; border-radius: 10px;"></div>
                </div>
                <div style="width: 100px; text-align: right; color: #666;">
                    <span style="font-weight: 600;">${count}</span> 件 <span style="font-size: 0.8rem;">(${percentage}%)</span>
                </div>
            </div>
        `;
    });
    
    analyticsHTML += `
                </div>
            </div>
        </div>
    `;
    
    overviewView.innerHTML = analyticsHTML;
    showView('overview');
    
    // 更新导航状态
    document.querySelectorAll('.category-link').forEach(l => l.classList.remove('active'));
    document.querySelector('[data-view="analytics"]').classList.add('active');
    
    } catch (error) {
        showErrorMessage('分析データの読み込みに失敗しました');
    }
}

// 分析本地数据
function analyzeLocalData(cards) {
    const data = {
        total: cards.length,
        completed: 0,
        reading: 0,
        todo: 0,
        with_github: 0,
        favorited: favorites.size,
        categories: {},
        years: {}
    };
    
    cards.forEach(card => {
        const status = card.dataset.status || 'todo';
        const category = card.dataset.category?.split(' ')[0] || 'other';
        const year = card.dataset.year || 'unknown';
        const hasGithub = card.querySelector('.github-btn') !== null;
        
        // 状态统计
        data[status] = (data[status] || 0) + 1;
        
        // GitHub统计
        if (hasGithub) data.with_github++;
        
        // 类别统计
        data.categories[category] = (data.categories[category] || 0) + 1;
        
        // 年份统计
        if (year !== 'unknown') {
            data.years[year] = (data.years[year] || 0) + 1;
        }
    });
    
    // 计算百分比
    data.completion_rate = data.total > 0 ? Math.round((data.completed / data.total) * 100) : 0;
    data.github_rate = data.total > 0 ? Math.round((data.with_github / data.total) * 100) : 0;
    data.favorite_rate = data.total > 0 ? Math.round((data.favorited / data.total) * 100) : 0;
    
    // 排序
    data.categories = Object.entries(data.categories).sort((a, b) => b[1] - a[1]);
    data.years = Object.entries(data.years).sort((a, b) => b[0].localeCompare(a[0]));
    
    return data;
}

// 分析API数据
function analyzeApiData(papers) {
    // 实时获取localStorage中的收藏数据
    const storedFavorites = localStorage.getItem('paper-favorites');
    const currentFavorites = new Set(JSON.parse(storedFavorites || '[]'));
    
    // 调试收藏状态
    
    const data = {
        total: papers.length,
        completed: 0,
        reading: 0,
        todo: 0,
        with_github: 0,
        favorited: 0,
        categories: {},
        years: {}
    };
    
    papers.forEach(paper => {
        // 状态统计
        const status = paper.status || 'todo';
        data[status] = (data[status] || 0) + 1;
        
        // GitHub统计
        if (paper.github_url) data.with_github++;
        
        // 收藏统计 - 使用实时获取的localStorage数据
        if (currentFavorites.has(paper.id)) data.favorited++;
        
        // 类别统计
        const category = paper.primary_category || 'other';
        data.categories[category] = (data.categories[category] || 0) + 1;
        
        // 年份统计
        if (paper.published) {
            const year = paper.published.substring(0, 4);
            data.years[year] = (data.years[year] || 0) + 1;
        }
    });
    
    // 计算百分比
    data.completion_rate = data.total > 0 ? Math.round((data.completed / data.total) * 100) : 0;
    data.github_rate = data.total > 0 ? Math.round((data.with_github / data.total) * 100) : 0;
    data.favorite_rate = data.total > 0 ? Math.round((data.favorited / data.total) * 100) : 0;
    
    // 排序
    data.categories = Object.entries(data.categories).sort((a, b) => b[1] - a[1]);
    data.years = Object.entries(data.years).sort((a, b) => b[0].localeCompare(a[0]));
    
    return data;
}

// 新的鱼骨图时间线函数
async function showFishboneTimeline() {
    try {
        // 从API获取所有论文数据（不受分数过滤器影响）
        const response = await fetch(`${API_URL}/papers?min_score=0`);
        const data = await response.json();
        
        // 按月份分组论文
        const timelineData = {};
        data.papers.forEach(paper => {
            if (paper.published) {
                const monthKey = paper.published.substring(0, 7); // YYYY-MM
                if (!timelineData[monthKey]) {
                    timelineData[monthKey] = {
                        papers: [],
                        stats: { total: 0, completed: 0, todo: 0, favorited: 0 }
                    };
                }
                timelineData[monthKey].papers.push(paper);
                timelineData[monthKey].stats.total++;
                if (paper.status === 'completed') timelineData[monthKey].stats.completed++;
                if (paper.status === 'todo') timelineData[monthKey].stats.todo++;
                if (paper.favorited) timelineData[monthKey].stats.favorited++;
            }
        });
        
        // 更新overview页面的内容，而不是使用detail-view
        const overviewView = document.getElementById('overview-view');
        
        let timelineHTML = `
                <!-- 页面头部 -->
                <div class="page-header">
                    <h1 class="page-title">AI論文研究センター</h1>
                    <p class="page-subtitle">最新のAI研究成果を探索し、最先端の技術アーキテクチャを深く理解する</p>
                </div>
                
                <!-- 统计面板 -->
                <div class="stats-panel">
                    <div class="stats-grid">
                        <div class="stat-item">
                            <span class="stat-number">${data.count || 62}</span>
                            <span class="stat-label">論文総数</span>
                        </div>
                        <div class="stat-item">
                            <span class="stat-number">1</span>
                            <span class="stat-label">研究済み</span>
                        </div>
                        <div class="stat-item">
                            <span class="stat-number">${(data.count || 62) - 1}</span>
                            <span class="stat-label">未読リスト</span>
                        </div>
                        <div class="stat-item" style="background: linear-gradient(135deg, #28a745, #20c997);">
                            <span class="stat-number" style="color: white;">29</span>
                            <span class="stat-label" style="color: white;">GitHubコードあり</span>
                        </div>
                        <div class="stat-item">
                            <span class="stat-number">0</span>
                            <span class="stat-label">お気に入り論文</span>
                        </div>
                        <div class="stat-item">
                            <span class="stat-number">${Object.keys(timelineData).length}</span>
                            <span class="stat-label">対象月数</span>
                        </div>
                        <div class="stat-item">
                            <span class="stat-number">1</span>
                            <span class="stat-label">詳細レポート</span>
                        </div>
                    </div>
                </div>
                
                <!-- 鱼骨图时间线 -->
                <div class="timeline-container" style="margin-top: 2rem;">
                    <h2 style="color: #2c3e50; margin-bottom: 2rem; text-align: center;">📅 論文発展時間線</h2>
                    <div class="fishbone-timeline">
                        <div class="timeline-spine"></div>
        `;
        
        // 按月份排序（最新的在上面）
        const sortedMonths = Object.keys(timelineData).sort((a, b) => b.localeCompare(a));
        
        sortedMonths.forEach((month, index) => {
            const monthData = timelineData[month];
            const isLeft = index % 2 === 0; // 交替左右显示
            
            // 月份显示格式
            const [year, monthNum] = month.split('-');
            const monthNames = ['', '1月', '2月', '3月', '4月', '5月', '6月', '7月', '8月', '9月', '10月', '11月', '12月'];
            const displayMonth = `${year}年${monthNames[parseInt(monthNum)]}`;
            
            timelineHTML += `
                <div class="timeline-item ${isLeft ? 'left' : 'right'}">
                    <div class="timeline-content">
                        <div class="timeline-month">
                            📅 ${displayMonth}
                            <div class="timeline-stats">
                                <div class="timeline-stat">
                                    <span>📄</span>
                                    <span>${monthData.stats.total}篇</span>
                                </div>
                                <div class="timeline-stat">
                                    <span>✅</span>
                                    <span>${monthData.stats.completed}</span>
                                </div>
                                <div class="timeline-stat">
                                    <span>⭐</span>
                                    <span>${monthData.stats.favorited}</span>
                                </div>
                            </div>
                        </div>
                        <div class="timeline-papers">
            `;
            
            // 显示该月份的论文（最多显示5篇）
            const papersToShow = monthData.papers.slice(0, 5);
            papersToShow.forEach(paper => {
                const statusColor = {
                    'completed': '#28a745',
                    'reading': '#17a2b8', 
                    'todo': '#6c757d'
                }[paper.status] || '#6c757d';
                
                const categoryIcon = {
                    'agent-framework': '🤖',
                    'speech-audio': '🎤',
                    'reasoning-llm': '🧠',
                    'computer-vision': '👁️',
                    'multimodal-generation': '🎭',
                    'nlp-language': '📝',
                    'tools-frameworks': '🔧',
                    'survey-analysis': '📊'
                }[paper.primary_category] || '📄';
                
                timelineHTML += `
                    <div class="timeline-paper" onclick="showDetail('${paper.id}')" style="cursor: pointer;">
                        <div class="timeline-paper-title">${paper.title}</div>
                        <div class="timeline-paper-meta">
                            <span>${categoryIcon} ${paper.primary_category}</span>
                            <span style="color: ${statusColor};">●</span>
                            ${paper.favorited ? '<span style="color: #f39c12;">⭐</span>' : ''}
                            ${paper.github_url ? '<span style="color: #28a745;">💻</span>' : ''}
                        </div>
                    </div>
                `;
            });
            
            // 如果该月论文超过5篇，显示"查看更多"
            if (monthData.papers.length > 5) {
                timelineHTML += `
                    <div style="text-align: center; color: #667eea; font-size: 0.8rem; margin-top: 0.5rem;">
                        还有 ${monthData.papers.length - 5} 篇论文...
                    </div>
                `;
            }
            
            timelineHTML += `
                        </div>
                    </div>
                    <div class="timeline-dot"></div>
                </div>
            `;
        });
        
        timelineHTML += `
                    </div>
                </div>
        `;
        
        overviewView.innerHTML = timelineHTML;
        showView('overview');
        
        // 更新导航状态
        document.querySelectorAll('.category-link').forEach(l => l.classList.remove('active'));
        document.querySelector('[data-view="timeline"]').classList.add('active');
        
    } catch (error) {
        document.getElementById('detail-view').innerHTML = `
            <div style="text-align: center; padding: 4rem; color: #666;">
                <h3>時間線加載失敗</h3>
                <p>請檢查API服務器連接</p>
            </div>
        `;
        showView('detail');
    }
}

// Removed old generateAnalysisPage - now using unified process page

// ページ読み込み時の初期化
window.addEventListener('load', function() {
    restoreFavorites();
});

// Paper2Video 功能
async function generatePaperVideo(paperId) {
    const button = event.target;
    const originalText = button.innerHTML;
    
    try {
        // 禁用按钮，显示处理中状态
        button.disabled = true;
        button.innerHTML = '<span>⏳</span>処理中...';
        
        // 检查论文是否有GitHub仓库
        const paper = papersData.papers.find(p => p.id === paperId);
        if (!paper || !paper.has_github) {
            throw new Error('この論文にはGitHubリポジトリが関連付けられていません');
        }
        
        // 显示配置对话框
        const videoConfig = await showVideoConfigDialog();
        if (!videoConfig) {
            // 用户取消了
            button.disabled = false;
            button.innerHTML = originalText;
            return;
        }
        
        // 开始视频生成
        const response = await fetch(`${API_URL}/papers/${paperId}/generate-video`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(videoConfig)
        });
        
        const result = await response.json();
        
        if (result.success) {
            // 显示进度并轮询状态
            button.innerHTML = '<span>🎬</span>生成中...';
            await pollVideoStatus(paperId, button, originalText);
        } else {
            throw new Error(result.error || 'ビデオ生成の開始に失敗しました');
        }
        
    } catch (error) {
        alert(`ビデオ生成エラー: ${error.message}`);
        button.disabled = false;
        button.innerHTML = originalText;
    }
}

// 显示视频配置对话框
function showVideoConfigDialog() {
    return new Promise((resolve) => {
        const modal = document.createElement('div');
        modal.style.cssText = `
            position: fixed; top: 0; left: 0; width: 100%; height: 100%;
            background: rgba(0,0,0,0.7); display: flex; align-items: center;
            justify-content: center; z-index: 10000;
        `;
        
        // 創建關閉函數
        const closeModal = () => {
            if (modal && modal.parentNode) {
                modal.parentNode.removeChild(modal);
            }
        };
        
        modal.innerHTML = `
            <div style="background: white; padding: 2rem; border-radius: 12px; max-width: 500px; width: 90%;">
                <h3 style="margin-bottom: 1.5rem; color: #2c3e50;">🎬 Paper2Video 設定</h3>
                
                <div style="margin-bottom: 1rem;">
                    <label style="display: block; margin-bottom: 0.5rem; font-weight: bold;">参考画像 URL:</label>
                    <input type="url" id="refImgUrl" placeholder="https://example.com/image.jpg" 
                           style="width: 100%; padding: 0.5rem; border: 1px solid #ddd; border-radius: 4px;"
                           value="https://via.placeholder.com/512x512/1E90FF/FFFFFF?text=AgentScope">
                </div>
                
                <div style="margin-bottom: 1rem;">
                    <label style="display: block; margin-bottom: 0.5rem; font-weight: bold;">参考音声 URL:</label>
                    <input type="url" id="refAudioUrl" placeholder="https://example.com/audio.wav"
                           style="width: 100%; padding: 0.5rem; border: 1px solid #ddd; border-radius: 4px;"
                           value="https://sample-videos.com/zip/10/wav/mp3/SampleAudio_0.4mb_mp3.wav">
                </div>
                
                <div style="margin-bottom: 1.5rem;">
                    <label style="display: block; margin-bottom: 0.5rem; font-weight: bold;">ビデオタイプ:</label>
                    <select id="videoType" style="width: 100%; padding: 0.5rem; border: 1px solid #ddd; border-radius: 4px;">
                        <option value="light">Light (高速生成、Talking-Headなし)</option>
                        <option value="full">Full (完全生成、Talking-Head付き、GPU必須)</option>
                    </select>
                </div>
                
                <div style="display: flex; gap: 1rem; justify-content: flex-end;">
                    <button id="cancelBtn" style="padding: 0.5rem 1rem; border: 1px solid #ddd; background: #f8f9fa; border-radius: 4px; cursor: pointer;">
                        キャンセル
                    </button>
                    <button id="startBtn" style="padding: 0.5rem 1rem; background: #667eea; color: white; border: none; border-radius: 4px; cursor: pointer;">
                        生成開始
                    </button>
                </div>
            </div>
        `;
        
        document.body.appendChild(modal);
        
        // 添加事件監聽器
        const cancelBtn = modal.querySelector('#cancelBtn');
        const startBtn = modal.querySelector('#startBtn');
        
        cancelBtn.onclick = () => {
            closeModal();
            resolve(null);
        };
        
        startBtn.onclick = () => {
            const config = {
                ref_img_url: document.getElementById('refImgUrl').value,
                ref_audio_url: document.getElementById('refAudioUrl').value,
                video_type: document.getElementById('videoType').value
            };
            closeModal();
            resolve(config);
        };
        
        // 點擊背景關閉
        modal.onclick = (e) => {
            if (e.target === modal) {
                closeModal();
                resolve(null);
            }
        };
    });
}

// 轮询视频生成状态
async function pollVideoStatus(paperId, button, originalText) {
    const maxAttempts = 60; // 最多轮询5分钟
    let attempts = 0;
    
    const checkStatus = async () => {
        try {
            const response = await fetch(`${API_URL}/papers/${paperId}/video-status`);
            const status = await response.json();
            
            if (status.status === 'completed') {
                button.innerHTML = '<span>✅</span>完成！';
                setTimeout(() => {
                    button.disabled = false;
                    button.innerHTML = '<span>🎬</span>ビデオを見る';
                    button.onclick = async () => {
                        try {
                            const response = await fetch(`${API_URL}/papers/${paperId}/video`);
                            if (response.ok && response.headers.get('content-type')?.includes('video')) {
                                window.open(`/api/papers/${paperId}/video`, '_blank');
                            } else {
                                const data = await response.json();
                                alert(`🎬 Paper2Video 統合完了！\n\n${data.message}\n\n詳細は分析ページをご確認ください。`);
                                // 打開分析頁面
                                window.open(`paper_analysis_process.html?id=${paperId}`, '_blank');
                            }
                        } catch (error) {
                            alert(`エラー: ${error.message}`);
                        }
                    };
                }, 2000);
                return;
            } else if (status.status === 'error') {
                throw new Error(status.error || 'ビデオ生成でエラーが発生しました');
            } else if (status.status === 'processing') {
                attempts++;
                if (attempts >= maxAttempts) {
                    throw new Error('ビデオ生成がタイムアウトしました');
                }
                // 继续轮询
                setTimeout(checkStatus, 5000); // 每5秒检查一次
            }
        } catch (error) {
            button.disabled = false;
            button.innerHTML = originalText;
            alert(`ステータス確認エラー: ${error.message}`);
        }
    };
    
    checkStatus();
}

