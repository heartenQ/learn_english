// SPA Router and global state
const state = {
    currentUser: null,  // {id, username}
    users: [],
};

const routeMap = {
    'login': 'renderLogin',
    'dashboard': 'renderDashboard',
    'review': 'renderReview',
    'reading': 'renderReading',
    'reader': 'renderReader',
    'words': 'renderWords',
};

function navigate(hash) {
    if (hash && hash.startsWith('#')) hash = hash.slice(1);
    if (!hash) hash = 'login';
    window.location.hash = '#' + hash;
    route();
}

function route() {
    const hash = window.location.hash.slice(1) || 'login';
    const mainHash = hash.split('/')[0];

    if (!state.currentUser && mainHash !== 'login') {
        window.location.hash = '#login';
        return;
    }

    const nav = document.getElementById('navbar');
    const userEl = document.getElementById('nav-user');
    if (state.currentUser) {
        nav.style.display = 'flex';
        userEl.textContent = state.currentUser.username;
    } else {
        nav.style.display = 'none';
    }

    document.querySelectorAll('.nav-links a').forEach(a => {
        a.classList.toggle('active', a.getAttribute('href') === '#' + mainHash);
    });

    const fnName = routeMap[mainHash] || 'renderLogin';
    const renderFn = window[fnName];
    if (typeof renderFn === 'function') {
        renderFn();
    }
}

window.addEventListener('hashchange', route);

function showToast(msg, type = '') {
    const toast = document.getElementById('toast');
    toast.textContent = msg;
    toast.className = 'toast ' + type;
    toast.style.display = 'block';
    clearTimeout(toast._timer);
    toast._timer = setTimeout(() => { toast.style.display = 'none'; }, 3000);
}

async function initApp() {
    try {
        state.users = await api.get('/api/users');
    } catch (e) {
        state.users = [];
    }
    route();
}

// initApp() called at end of <body> after all scripts loaded
