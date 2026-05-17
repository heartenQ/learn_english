let readingPage = 1;
let readingDifficulty = '';

async function renderReading() {
    const app = document.getElementById('app');

    app.innerHTML = `
        <div class="card">
            <div class="flex-between">
                <h2>📖 阅读理解</h2>
                <button class="btn btn-sm btn-outline" id="toggle-add-form">+ 添加文章</button>
            </div>
            <div id="add-article-form" style="display:none;margin-top:16px">
                <div class="form-group">
                    <label class="form-label">标题</label>
                    <input type="text" id="article-title" class="form-input" placeholder="文章标题">
                </div>
                <div class="form-group">
                    <label class="form-label">内容</label>
                    <textarea id="article-content" class="form-textarea" placeholder="粘贴英文文章内容（至少50字符）"></textarea>
                </div>
                <div class="form-group">
                    <label class="form-label">难度等级</label>
                    <select id="article-difficulty" class="form-select">
                        <option value="CET4">CET4</option>
                        <option value="CET6">CET6</option>
                        <option value="POSTGRAD">POSTGRAD</option>
                    </select>
                </div>
                <button class="btn btn-primary" onclick="addArticle()">提交</button>
                <button class="btn btn-outline btn-sm ml-2" id="cancel-add-form">取消</button>
            </div>
            <div class="mt-2" style="display:flex;gap:8px">
                <button class="btn btn-sm ${!readingDifficulty ? 'btn-primary' : 'btn-outline'}" onclick="filterReading('')">全部</button>
                <button class="btn btn-sm ${readingDifficulty === 'CET4' ? 'btn-primary' : 'btn-outline'}" onclick="filterReading('CET4')">CET4</button>
                <button class="btn btn-sm ${readingDifficulty === 'CET6' ? 'btn-primary' : 'btn-outline'}" onclick="filterReading('CET6')">CET6</button>
                <button class="btn btn-sm ${readingDifficulty === 'POSTGRAD' ? 'btn-primary' : 'btn-outline'}" onclick="filterReading('POSTGRAD')">POSTGRAD</button>
            </div>
        </div>
        <div id="article-list-container">
            <p class="text-secondary text-center">加载中...</p>
        </div>
        <div id="article-pagination" class="pagination"></div>`;

    document.getElementById('toggle-add-form').onclick = () => {
        const form = document.getElementById('add-article-form');
        form.style.display = form.style.display === 'none' ? 'block' : 'none';
    };
    document.getElementById('cancel-add-form').onclick = () => {
        document.getElementById('add-article-form').style.display = 'none';
    };

    await loadArticles();
}

async function filterReading(difficulty) {
    readingDifficulty = difficulty;
    readingPage = 1;
    renderReading();
}

async function loadArticles() {
    try {
        const data = await api.get('/api/articles', {
            user_id: state.currentUser.id,
            difficulty: readingDifficulty,
            page: readingPage,
            per_page: 20,
        });

        const container = document.getElementById('article-list-container');
        if (data.articles.length === 0) {
            container.innerHTML = '<div class="empty-state"><h3>暂无文章</h3><p>点击上方"添加文章"来添加第一篇。</p></div>';
            return;
        }

        container.innerHTML = '<div class="article-list">' + data.articles.map(a => {
            const diffClass = 'badge-' + a.difficulty.toLowerCase();
            let statusBadge = '';
            if (a.progress && a.progress.completed_at) {
                statusBadge = `<span class="badge badge-learned">已读 ${a.progress.comprehension_score ? Math.round(a.progress.comprehension_score*100)+'%' : ''}</span>`;
            } else if (a.progress) {
                statusBadge = '<span class="badge badge-new">阅读中</span>';
            } else {
                statusBadge = '<span class="badge badge-review">未读</span>';
            }
            return `
                <div class="article-card" onclick="openArticle(${a.id})">
                    <div class="flex-between">
                        <h3>${escHtml(a.title)}</h3>
                        <span class="badge ${diffClass}">${a.difficulty}</span>
                    </div>
                    <div class="article-meta">
                        <span>${a.word_count} 个生词</span>
                        <span>${a.source || '原创'}</span>
                        ${statusBadge}
                    </div>
                </div>`;
        }).join('') + '</div>';

        // Pagination
        const totalPages = Math.ceil(data.total / data.per_page);
        const pag = document.getElementById('article-pagination');
        pag.innerHTML = totalPages > 1 ? `
            <button class="btn btn-sm btn-outline" onclick="goPage(${readingPage-1})" ${readingPage <= 1 ? 'disabled' : ''}>上一页</button>
            <span class="text-secondary" style="font-size:13px">${readingPage} / ${totalPages}</span>
            <button class="btn btn-sm btn-outline" onclick="goPage(${readingPage+1})" ${readingPage >= totalPages ? 'disabled' : ''}>下一页</button>
        ` : '';
    } catch (e) {
        document.getElementById('article-list-container').innerHTML =
            `<div class="empty-state"><p>加载失败: ${escHtml(e.message)}</p></div>`;
    }
}

function goPage(p) {
    if (p < 1) return;
    readingPage = p;
    loadArticles();
}

async function addArticle() {
    const title = document.getElementById('article-title').value.trim();
    const content = document.getElementById('article-content').value.trim();
    const difficulty = document.getElementById('article-difficulty').value;

    if (!title || !content) {
        showToast('请填写标题和内容', 'error');
        return;
    }
    if (content.length < 50) {
        showToast('文章内容至少需要50个字符', 'error');
        return;
    }

    try {
        const res = await api.post('/api/articles', { title, content, difficulty });
        showToast(`文章已添加，包含 ${res.word_count} 个词库单词`, 'success');
        renderReading();
    } catch (e) {
        showToast('添加失败: ' + e.message, 'error');
    }
}

function openArticle(id) {
    navigate('reader/' + id);
}
