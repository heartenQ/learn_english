// Flashcard review engine - 4-phase state machine
let reviewState = {
    words: [],
    currentIndex: 0,
    phase: 'loading', // loading | showing | flipped | complete
    ratings: [],      // {word_id, quality}
    sessionId: '',
};

async function renderReview() {
    const app = document.getElementById('app');
    reviewState.phase = 'loading';
    reviewState.words = [];
    reviewState.currentIndex = 0;
    reviewState.ratings = [];
    app.innerHTML = '<div class="card"><p class="text-secondary text-center">准备学习会话...</p></div>';

    try {
        const data = await api.get('/api/reviews/session', { user_id: state.currentUser.id });
        if (!data.words || data.words.length === 0) {
            app.innerHTML = `
                <div class="card empty-state">
                    <h3>🎉 暂无需要学习的内容</h3>
                    <p>今天没有需要复习的单词，也没有新单词可学。</p>
                    <a href="#dashboard" class="btn btn-primary mt-2">返回 Dashboard</a>
                </div>`;
            return;
        }

        reviewState.words = data.words;
        reviewState.sessionId = data.session_id;
        reviewState.phase = 'showing';
        showFlashcard();
    } catch (e) {
        app.innerHTML = `<div class="card empty-state">
            <h3>加载失败</h3><p>${escHtml(e.message)}</p>
            <button class="btn btn-primary" onclick="renderReview()">重试</button></div>`;
    }
}

function showFlashcard() {
    const app = document.getElementById('app');
    const card = reviewState.words[reviewState.currentIndex];
    const idx = reviewState.currentIndex + 1;
    const total = reviewState.words.length;
    const typeLabel = card.type === 'new' ? '新词' : '复习';
    const typeBadge = card.type === 'new' ? 'badge-new' : 'badge-review';

    app.innerHTML = `
        <div class="card text-center">
            <div class="flex-between mb-4" style="font-size:13px;color:var(--text-secondary)">
                <span>${idx} / ${total}</span>
                <span class="badge ${typeBadge}">${typeLabel}</span>
                <span>${reviewState.sessionId}</span>
            </div>

            <div class="flashcard-container">
                <div class="flashcard" id="flashcard" onclick="flipCard()">
                    <div class="flashcard-face flashcard-front">
                        <div class="flashcard-word">${escHtml(card.word)}</div>
                        ${card.phonetic ? `<div class="flashcard-phonetic">/${escHtml(card.phonetic)}/</div>` : ''}
                        <div style="color:var(--text-secondary);font-size:13px;margin-top:16px">点击翻转查看释义</div>
                    </div>
                    <div class="flashcard-face flashcard-back">
                        <div class="flashcard-word" style="font-size:24px">${escHtml(card.word)}</div>
                        ${card.phonetic ? `<div class="flashcard-phonetic">/${escHtml(card.phonetic)}/</div>` : ''}
                        <div class="flashcard-pos">${escHtml(card.part_of_speech || '')}</div>
                        <div class="flashcard-definition">${escHtml(card.definition)}</div>
                        ${card.example ? `<div class="flashcard-example">"${escHtml(card.example)}"</div>` : ''}
                    </div>
                </div>
            </div>

            <div class="rating-buttons">
                <button class="rating-btn again" onclick="rateWord(1)">
                    <span class="key">1</span> Again
                </button>
                <button class="rating-btn hard" onclick="rateWord(2)">
                    <span class="key">2</span> Hard
                </button>
                <button class="rating-btn good" onclick="rateWord(3)">
                    <span class="key">3</span> Good
                </button>
                <button class="rating-btn easy" onclick="rateWord(4)">
                    <span class="key">4</span> Easy
                </button>
            </div>

            <div class="progress-bar mb-4">
                <div class="progress-fill" style="width:${Math.round((idx-1)/total*100)}%"></div>
            </div>
        </div>`;
}

function flipCard() {
    const card = document.getElementById('flashcard');
    if (card) {
        card.classList.toggle('flipped');
        reviewState.phase = reviewState.phase === 'showing' ? 'flipped' : 'showing';
    }
}

async function rateWord(quality) {
    const card = reviewState.words[reviewState.currentIndex];
    const idx = reviewState.currentIndex;

    try {
        await api.post('/api/reviews/submit', {
            user_id: state.currentUser.id,
            word_id: card.word_id,
            quality: quality,
        });
        reviewState.ratings.push({ word_id: card.word_id, quality });
    } catch (e) {
        showToast('提交失败: ' + e.message, 'error');
        // Retry logic - keep the card displayed
        return;
    }

    reviewState.currentIndex++;
    if (reviewState.currentIndex >= reviewState.words.length) {
        showSessionSummary();
    } else {
        reviewState.phase = 'showing';
        showFlashcard();
    }
}

function showSessionSummary() {
    const app = document.getElementById('app');
    reviewState.phase = 'complete';

    const total = reviewState.ratings.length;
    const again = reviewState.ratings.filter(r => r.quality === 1).length;
    const hard = reviewState.ratings.filter(r => r.quality === 2).length;
    const good = reviewState.ratings.filter(r => r.quality === 3).length;
    const easy = reviewState.ratings.filter(r => r.quality === 4).length;
    const accuracy = total > 0 ? Math.round((good + easy) / total * 100) : 0;

    app.innerHTML = `
        <div class="card summary">
            <h2>🎉 学习完成！</h2>
            <p class="text-secondary">Session: ${reviewState.sessionId}</p>
            <div class="summary-stats">
                <div class="stat-card">
                    <div class="stat-value">${total}</div>
                    <div class="stat-label">总复习数</div>
                </div>
                <div class="stat-card">
                    <div class="stat-value" style="color:var(--success)">${accuracy}%</div>
                    <div class="stat-label">正确率</div>
                </div>
            </div>
            <div style="display:flex;gap:8px;justify-content:center;margin:16px 0">
                <span class="badge" style="background:#fecaca;color:#991b1b">Again ${again}</span>
                <span class="badge" style="background:#fed7aa;color:#9a3412">Hard ${hard}</span>
                <span class="badge" style="background:#bbf7d0;color:#166534">Good ${good}</span>
                <span class="badge" style="background:#bfdbfe;color:#1e40af">Easy ${easy}</span>
            </div>
            <div style="display:flex;gap:12px;justify-content:center;margin-top:24px">
                <a href="#dashboard" class="btn btn-primary">返回 Dashboard</a>
                <button class="btn btn-outline" onclick="renderReview()">再学一轮</button>
            </div>
        </div>`;
}
