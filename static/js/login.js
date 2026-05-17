function renderLogin() {
    const app = document.getElementById('app');
    let userListHtml = '';

    if (state.users.length > 0) {
        userListHtml = '<div class="login-user-list">';
        state.users.forEach(u => {
            const streak = u.streak_days > 0 ? ` ${u.streak_days} 天连续` : '';
            userListHtml += `
                <button class="login-user-btn" onclick="loginUser(${u.id})">
                    <span>${escHtml(u.username)}</span>
                    <span class="text-secondary">
                        ${u.learned_count}/${u.word_count} 词${streak}
                    </span>
                </button>`;
        });
        userListHtml += '</div>';
    } else {
        userListHtml = `<div class="empty-state"><p>暂无用户，请先创建</p></div>`;
    }

    app.innerHTML = `
        <div class="login-container">
            <h1>📚 英语学习助手</h1>
            <p class="subtitle">基于艾宾浩斯遗忘曲线的智能学习系统</p>
            ${userListHtml}
            <div class="form-group">
                <input type="text" id="new-username" class="form-input"
                       placeholder="输入新用户名" maxlength="50">
            </div>
            <button class="btn btn-primary btn-lg" style="width:100%"
                    onclick="createUser()">创建用户并开始</button>
        </div>`;

    document.getElementById('new-username')?.addEventListener('keydown', (e) => {
        if (e.key === 'Enter') createUser();
    });
}

async function loginUser(userId) {
    try {
        const user = await api.post('/api/users/switch', { user_id: userId });
        state.currentUser = user;
        navigate('dashboard');
    } catch (e) {
        showToast(e.message, 'error');
    }
}

async function createUser() {
    const input = document.getElementById('new-username');
    const username = input.value.trim();
    if (!username) {
        showToast('请输入用户名', 'error');
        return;
    }
    try {
        const user = await api.post('/api/users', { username });
        state.currentUser = user;
        navigate('dashboard');
    } catch (e) {
        showToast(e.message, 'error');
    }
}

function escHtml(str) {
    const div = document.createElement('div');
    div.textContent = str;
    return div.innerHTML;
}
