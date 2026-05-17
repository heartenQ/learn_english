async function renderDashboard() {
    const app = document.getElementById('app');
    app.innerHTML = '<div class="card"><p class="text-secondary text-center">加载中...</p></div>';

    try {
        const data = await api.get('/api/dashboard', { user_id: state.currentUser.id });
        const s = data.stats;
        const plan = data.today_plan;

        const newDone = plan.new_words_done;
        const newTotal = plan.new_words_planned;
        const revDone = plan.review_words_done;
        const revTotal = plan.review_words_planned;
        const totalDone = newDone + revDone;
        const totalPlanned = newTotal + revTotal;
        const planComplete = plan.is_completed;

        let actionHtml = '';
        let statusHtml = '';

        if (planComplete) {
            statusHtml = '<div class="card text-center" style="background:var(--success-bg)">' +
                '<h2 style="color:var(--success)">🎉 今日任务已完成！</h2>' +
                '<p class="text-secondary mt-2">休息一下，或者去阅读区看看文章。</p>' +
                '</div>';
            actionHtml = `
                <a href="#reading" class="btn btn-outline btn-lg" style="width:100%">📖 去阅读</a>`;
        } else if (totalPlanned === 0) {
            statusHtml = '<div class="card text-center"><p>暂无可学习内容，请尝试重新生成计划</p>' +
                '<button class="btn btn-outline btn-sm mt-2" onclick="regeneratePlan()">重新生成</button></div>';
            actionHtml = `
                <button class="btn btn-outline btn-lg" style="width:100%" onclick="regeneratePlan()">
                    🔄 重新生成今日计划</button>`;
        } else {
            const pct = totalPlanned > 0 ? Math.round((totalDone / totalPlanned) * 100) : 0;
            statusHtml = `
                <div class="progress-bar">
                    <div class="progress-fill" style="width:${pct}%"></div>
                </div>
                <p class="text-secondary text-center" style="font-size:13px">
                    新词 ${newDone}/${newTotal} &nbsp;|&nbsp; 复习 ${revDone}/${revTotal}
                </p>`;
            actionHtml = `
                <a href="#review" class="btn btn-primary btn-lg" style="width:100%">
                    🚀 开始学习 (${totalPlanned - totalDone} 个待完成)</a>`;
        }

        // Preview words
        let previewHtml = '';
        if (data.next_review_words.length > 0) {
            previewHtml = '<div class="mt-4"><h3>待学习预览</h3><div style="display:flex;flex-wrap:wrap;gap:8px">';
            data.next_review_words.forEach(w => {
                const cls = w.type === 'review' ? 'badge-review' : 'badge-new';
                previewHtml += `<span class="badge ${cls}">${escHtml(w.word)}</span>`;
            });
            previewHtml += '</div></div>';
        }

        app.innerHTML = `
            <div class="stats-grid">
                <div class="stat-card">
                    <div class="stat-value">${s.words_learned}</div>
                    <div class="stat-label">已掌握单词</div>
                </div>
                <div class="stat-card">
                    <div class="stat-value">${s.words_learning}</div>
                    <div class="stat-label">学习中单词</div>
                </div>
                <div class="stat-card">
                    <div class="stat-value">${s.total_reviews}</div>
                    <div class="stat-label">总复习次数</div>
                </div>
                <div class="stat-card">
                    <div class="stat-value">${s.current_streak_days ?? 0}</div>
                    <div class="stat-label">连续学习天数</div>
                </div>
            </div>

            <div class="card">
                <h2>今日任务</h2>
                ${statusHtml}
                <div class="mt-4">${actionHtml}</div>
                ${previewHtml}
            </div>

            <div class="card">
                <div class="flex-between">
                    <h2>快捷入口</h2>
                </div>
                <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px" class="mt-2">
                    <a href="#words" class="btn btn-outline">📝 词库浏览</a>
                    <a href="#reading" class="btn btn-outline">📖 阅读理解</a>
                </div>
            </div>`;
    } catch (e) {
        app.innerHTML = `<div class="card empty-state">
            <h3>加载失败</h3><p>${escHtml(e.message)}</p>
            <button class="btn btn-primary" onclick="renderDashboard()">重试</button></div>`;
    }
}

async function regeneratePlan() {
    try {
        const res = await api.post('/api/plan/regenerate', { user_id: state.currentUser.id });
        showToast('计划已重新生成', 'success');
        renderDashboard();
    } catch (e) {
        showToast(e.message, 'error');
    }
}
