let readerState = {
    article: null,
    wordMap: {},
    questions: [],
    answers: {},
    showQuiz: false,
    quizSubmitted: false,
    quizScore: null,
};

async function renderReader() {
    const app = document.getElementById('app');
    const hash = window.location.hash.slice(1); // "reader/123"
    const articleId = parseInt(hash.split('/')[1]);

    if (!articleId) {
        app.innerHTML = '<div class="empty-state"><p>无效的文章ID</p><a href="#reading" class="btn btn-primary">返回列表</a></div>';
        return;
    }

    app.innerHTML = '<div class="card"><p class="text-secondary text-center">加载文章...</p></div>';

    try {
        const data = await api.get(`/api/articles/${articleId}`, { user_id: state.currentUser.id });
        readerState.article = data.article;
        readerState.wordMap = data.word_map || {};
        readerState.questions = data.questions || [];
        readerState.showQuiz = false;
        readerState.quizSubmitted = false;
        readerState.answers = {};
        renderArticleView();
    } catch (e) {
        app.innerHTML = `<div class="empty-state">
            <h3>加载失败</h3><p>${escHtml(e.message)}</p>
            <a href="#reading" class="btn btn-primary">返回列表</a></div>`;
    }
}

function renderArticleView() {
    const app = document.getElementById('app');
    const art = readerState.article;

    // Annotate content - wrap known words with span
    let contentHtml = escHtml(art.content);
    // Sort by word length (desc) to avoid partial matches
    const knownWords = Object.keys(readerState.wordMap).sort((a, b) => b.length - a.length);

    for (const w of knownWords) {
        const info = readerState.wordMap[w];
        const cls = info.user_state && info.user_state.is_learned ? 'learned' : 'unlearned';
        const pattern = new RegExp('\\b(' + escRegex(w) + ')\\b', 'gi');
        contentHtml = contentHtml.replace(pattern,
            `<span class="word-annotated ${cls}" data-word="${escHtml(w.toLowerCase())}">$1</span>`);
    }

    let quizBtnHtml = '';
    if (readerState.questions.length > 0) {
        quizBtnHtml = readerState.showQuiz
            ? ''
            : `<button class="btn btn-primary" onclick="showQuizSection()">📝 开始答题 (${readerState.questions.length} 题)</button>`;
    }

    let quizSectionHtml = '';
    if (readerState.showQuiz) {
        quizSectionHtml = renderQuizSection();
    }

    app.innerHTML = `
        <div class="card">
            <a href="#reading" class="btn btn-sm btn-outline mb-4">&larr; 返回列表</a>
            <h1>${escHtml(art.title)}</h1>
            <div class="article-meta mt-2 mb-4">
                <span class="badge badge-${art.difficulty.toLowerCase()}">${art.difficulty}</span>
                <span>${art.source || ''}</span>
            </div>
            <hr style="border:none;border-top:1px solid var(--border);margin:16px 0">
            <div class="article-content" id="article-text">${contentHtml}</div>
            <div style="margin-top:24px;display:flex;gap:12px">
                ${quizBtnHtml}
                <button class="btn btn-outline" onclick="completeReading()">✅ 完成阅读</button>
            </div>
        </div>
        ${quizSectionHtml}`;

    // Attach click handlers to annotated words
    document.querySelectorAll('.word-annotated').forEach(el => {
        el.addEventListener('click', (e) => {
            e.stopPropagation();
            const word = el.dataset.word;
            showWordTooltip(word, e);
        });
    });

    // Dismiss tooltip on click elsewhere
    document.addEventListener('click', dismissTooltip);
}

function renderQuizSection() {
    if (readerState.quizSubmitted) {
        return `
            <div class="card">
                <h2>测验结果</h2>
                <div class="stat-card" style="margin:16px auto;max-width:200px">
                    <div class="stat-value" style="color:${readerState.quizScore >= 0.6 ? 'var(--success)' : 'var(--danger)'}">
                        ${Math.round(readerState.quizScore * 100)}%
                    </div>
                    <div class="stat-label">正确率</div>
                </div>
                <a href="#reading" class="btn btn-primary">返回列表</a>
            </div>`;
    }

    let html = '<div class="card"><h2>阅读理解题</h2>';
    readerState.questions.forEach((q, qi) => {
        let options;
        try {
            options = JSON.parse(q.options);
        } catch (e) {
            options = Array.isArray(q.options) ? q.options : [q.options];
        }

        html += `<div class="quiz-question">
            <p><strong>${qi + 1}. ${escHtml(q.question)}</strong></p>
            <div class="quiz-options">`;
        options.forEach((opt, oi) => {
            const selected = readerState.answers[qi] === oi;
            html += `<div class="quiz-option ${selected ? 'selected' : ''}"
                         onclick="selectAnswer(${qi}, ${oi})">
                ${String.fromCharCode(65 + oi)}. ${escHtml(opt)}
            </div>`;
        });
        html += '</div></div>';
    });

    html += `<button class="btn btn-primary btn-lg" style="width:100%" onclick="submitQuiz()">提交答案</button></div>`;
    return html;
}

function showQuizSection() {
    readerState.showQuiz = true;
    readerState.answers = {};
    readerState.questions.forEach((q, qi) => { readerState.answers[qi] = null; });
    renderArticleView();
}

function selectAnswer(questionIndex, optionIndex) {
    readerState.answers[questionIndex] = optionIndex;
    renderArticleView();
    // Re-scroll to quiz section
    const quizEl = document.querySelector('.quiz-question');
    if (quizEl) quizEl.scrollIntoView({ behavior: 'smooth' });
}

async function submitQuiz() {
    const art = readerState.article;
    const answers = Object.entries(readerState.answers)
        .filter(([qi, sel]) => sel !== null)
        .map(([qi, sel]) => ({ question_id: readerState.questions[parseInt(qi)].id, selected_index: sel }));

    if (answers.length < readerState.questions.length) {
        showToast('请回答所有问题', 'error');
        return;
    }

    try {
        const res = await api.post(`/api/articles/${art.id}/answers`, {
            user_id: state.currentUser.id,
            answers: answers,
        });
        readerState.quizSubmitted = true;
        readerState.quizScore = res.score;
        showToast(`正确率 ${Math.round(res.score * 100)}%`, 'success');
        renderArticleView();
    } catch (e) {
        showToast('提交失败: ' + e.message, 'error');
    }
}

async function completeReading() {
    try {
        await api.post(`/api/articles/${readerState.article.id}/progress`, {
            user_id: state.currentUser.id,
            completed: true,
            score: readerState.quizScore || null,
        });
        showToast('阅读进度已保存', 'success');
        navigate('reading');
    } catch (e) {
        showToast('保存失败: ' + e.message, 'error');
    }
}

// Word tooltip
let activeTooltip = null;

function showWordTooltip(word, event) {
    dismissTooltip();
    const info = readerState.wordMap[word.toLowerCase()];
    if (!info) return;

    const tooltip = document.createElement('div');
    tooltip.className = 'word-tooltip';
    tooltip.innerHTML = `
        <strong>${escHtml(word)}</strong>
        ${info.phonetic ? ` <span style="color:var(--text-secondary)">/${escHtml(info.phonetic)}/</span>` : ''}
        <span style="color:var(--primary)">${escHtml(info.pos || '')}</span>
        <br>${escHtml(info.definition)}
        ${info.user_state
            ? `<br><span style="font-size:11px;color:var(--text-secondary)">
                ${info.user_state.is_learned ? '已掌握' : '学习中'} | 间隔: ${info.user_state.interval_days}天
               </span>`
            : '<br><span style="font-size:11px;color:var(--warning)">未学习</span>'}
    `;
    tooltip.style.left = Math.min(event.clientX, window.innerWidth - 340) + 'px';
    tooltip.style.top = (event.clientY + 20) + 'px';
    tooltip.style.pointerEvents = 'auto';
    document.body.appendChild(tooltip);

    // Log click
    api.post(`/api/articles/${readerState.article.id}/click-word`, {
        user_id: state.currentUser.id,
        word_id: info.word_id,
    }).catch(() => {});

    activeTooltip = tooltip;
    // Click outside to dismiss
    setTimeout(() => {
        tooltip.addEventListener('click', (e) => { e.stopPropagation(); });
    }, 0);
}

function dismissTooltip() {
    if (activeTooltip) {
        activeTooltip.remove();
        activeTooltip = null;
    }
}

function escRegex(str) {
    return str.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
}
