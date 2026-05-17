let wordsState = {
    page: 1,
    level: '',
    search: '',
    perPage: 50,
};

async function renderWords() {
    const app = document.getElementById('app');

    app.innerHTML = `
        <div class="card">
            <h2>📝 词库浏览</h2>
            <div class="flex-between mt-2" style="gap:8px;flex-wrap:wrap">
                <div style="display:flex;gap:8px;flex:1;max-width:400px">
                    <input type="text" id="word-search" class="form-input" placeholder="搜索单词..."
                           value="${escHtml(wordsState.search)}">
                    <button class="btn btn-primary btn-sm" onclick="searchWords()">搜索</button>
                </div>
                <div style="display:flex;gap:8px">
                    <button class="btn btn-sm ${!wordsState.level ? 'btn-primary' : 'btn-outline'}" onclick="filterWords('')">全部</button>
                    <button class="btn btn-sm ${wordsState.level === 'CET4' ? 'btn-primary' : 'btn-outline'}" onclick="filterWords('CET4')">CET4</button>
                    <button class="btn btn-sm ${wordsState.level === 'CET6' ? 'btn-primary' : 'btn-outline'}" onclick="filterWords('CET6')">CET6</button>
                    <button class="btn btn-sm ${wordsState.level === 'POSTGRAD' ? 'btn-primary' : 'btn-outline'}" onclick="filterWords('POSTGRAD')">考研</button>
                </div>
            </div>
        </div>
        <div id="words-table-container">
            <p class="text-secondary text-center">加载中...</p>
        </div>
        <div id="words-pagination" class="pagination"></div>`;

    document.getElementById('word-search').addEventListener('keydown', (e) => {
        if (e.key === 'Enter') searchWords();
    });

    await loadWords();
}

function filterWords(level) {
    wordsState.level = level;
    wordsState.page = 1;
    loadWords();
}

function searchWords() {
    wordsState.search = document.getElementById('word-search').value.trim();
    wordsState.page = 1;
    loadWords();
}

async function loadWords() {
    try {
        const data = await api.get('/api/words', {
            user_id: state.currentUser.id,
            level: wordsState.level,
            search: wordsState.search,
            page: wordsState.page,
            per_page: wordsState.perPage,
        });

        const container = document.getElementById('words-table-container');
        if (data.words.length === 0) {
            container.innerHTML = '<div class="empty-state"><h3>未找到单词</h3><p>试试修改搜索条件</p></div>';
            return;
        }

        let html = `<table class="word-table">
            <thead><tr>
                <th>单词</th><th>音标</th><th>释义</th><th>等级</th><th>状态</th>
            </tr></thead><tbody>`;

        data.words.forEach(w => {
            const diffClass = 'badge-' + w.level.toLowerCase();
            let statusHtml = '<span class="badge badge-review">未学</span>';
            if (w.user_state) {
                if (w.user_state.is_learned) {
                    statusHtml = `<span class="badge badge-learned">已掌握</span>
                        <span style="font-size:11px;color:var(--text-secondary);display:block">
                        间隔${w.user_state.interval_days}天</span>`;
                } else {
                    statusHtml = `<span class="badge badge-new">学习中</span>
                        <span style="font-size:11px;color:var(--text-secondary);display:block">
                        下次${w.user_state.next_review || '-'}</span>`;
                }
            }

            html += `<tr class="clickable-row" onclick="expandWord(${w.word_id})">
                <td><strong>${escHtml(w.word)}</strong></td>
                <td style="font-size:13px">${w.phonetic ? '/' + escHtml(w.phonetic) + '/' : ''}</td>
                <td style="font-size:13px;max-width:250px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${escHtml(w.definition)}</td>
                <td><span class="badge ${diffClass}">${w.level}</span></td>
                <td style="font-size:12px">${statusHtml}</td>
            </tr>
            <tr id="word-detail-${w.word_id}" style="display:none">
                <td colspan="5" style="background:var(--bg);padding:16px">
                    <strong>${escHtml(w.word)}</strong>
                    ${w.phonetic ? ' /' + escHtml(w.phonetic) + '/ ' : ''}
                    <span style="color:var(--primary)">${escHtml(w.pos || '')}</span>
                    <p style="margin-top:4px">${escHtml(w.definition)}</p>
                    ${w.example ? '<p style="color:var(--text-secondary);font-style:italic">"' + escHtml(w.example) + '"</p>' : ''}
                    ${w.user_state ? `
                        <div style="margin-top:8px;font-size:12px;color:var(--text-secondary)">
                            EF: ${w.user_state.easiness_factor} | 间隔: ${w.user_state.interval_days}天 | 重复: ${w.user_state.repetitions}次
                        </div>` : ''}
                </td>
            </tr>`;
        });

        html += '</tbody></table>';
        container.innerHTML = html;

        // Pagination
        const totalPages = Math.ceil(data.total / data.perPage);
        const pag = document.getElementById('words-pagination');
        if (totalPages > 1) {
            pag.innerHTML = `
                <button class="btn btn-sm btn-outline" onclick="wordsPage(${wordsState.page - 1})" ${wordsState.page <= 1 ? 'disabled' : ''}>上一页</button>
                <span class="text-secondary" style="font-size:13px">${wordsState.page} / ${totalPages} (共${data.total}词)</span>
                <button class="btn btn-sm btn-outline" onclick="wordsPage(${wordsState.page + 1})" ${wordsState.page >= totalPages ? 'disabled' : ''}>下一页</button>`;
        } else {
            pag.innerHTML = `<span class="text-secondary" style="font-size:13px">共 ${data.total} 词</span>`;
        }
    } catch (e) {
        document.getElementById('words-table-container').innerHTML =
            `<div class="empty-state"><p>加载失败: ${escHtml(e.message)}</p></div>`;
    }
}

function wordsPage(p) {
    if (p < 1) return;
    wordsState.page = p;
    loadWords();
}

function expandWord(wordId) {
    const detailRow = document.getElementById('word-detail-' + wordId);
    if (detailRow) {
        detailRow.style.display = detailRow.style.display === 'none' ? 'table-row' : 'none';
    }
}
