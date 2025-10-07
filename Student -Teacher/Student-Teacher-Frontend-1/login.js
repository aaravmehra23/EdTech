// ../JS/auth.js
// Full front-end logic for SecureAuth ⚡ Dashboard
// Uses absolute URLs for every API call (no base variable)
// Requires: your Flask server running on http://127.0.0.1:5000

/* ------------ API HELPERS ------------ */
async function apiRequest(url, method = 'GET', body = null) {
    const opts = {
        method,
        headers: { 'Content-Type': 'application/json' },
        credentials: 'include'
    };
    if (body) opts.body = JSON.stringify(body);

    const res = await fetch(url, opts);
    let data = null;
    try { data = await res.json(); } catch {}
    if (!res.ok) throw new Error((data && data.error) || res.statusText);
    return data;
}

/* ------------ DOM ELEMENTS ------------ */
const spinner = document.getElementById('loading-spinner');
const msgBox = document.getElementById('message-box');
const authView = document.getElementById('auth-view');
const profileDashboard = document.getElementById('profile-dashboard');
const userDisplayName = document.getElementById('user-display-name');
const detailUsername = document.getElementById('detail-username');
const detailEmail = document.getElementById('detail-email');
const detailFullName = document.getElementById('detail-full-name');
const detailRole = document.getElementById('detail-role');
const roleSpecificDetails = document.getElementById('role-specific-details');
const updateRoleFields = document.getElementById('update-role-fields');

/* ------------ UTILITIES ------------ */
function show(el) { el.classList.remove('hidden'); }
function hide(el) { el.classList.add('hidden'); }
function flashMsg(text, isError = false) {
    msgBox.textContent = text;
    msgBox.className = 'message' + (isError ? ' error' : ' success');
    show(msgBox);
    setTimeout(() => hide(msgBox), 4000);
}
function setLoading(state) {
    state ? show(spinner) : hide(spinner);
}

/* ------------ AUTH UI LOGIC ------------ */
function toggleTab(view) {
    document.querySelectorAll('#auth-tabs .tab-btn').forEach(btn =>
        btn.classList.toggle('active', btn.dataset.view === view)
    );
    document.getElementById('login-form').classList.toggle('hidden', view !== 'login');
    document.getElementById('register-form').classList.toggle('hidden', view !== 'register');
}
document.querySelectorAll('#auth-tabs .tab-btn')
    .forEach(btn => btn.addEventListener('click', () => toggleTab(btn.dataset.view)));

/* Role fields show/hide on register */
const roleSelect = document.getElementById('reg-role');
roleSelect.addEventListener('change', () => {
    const val = roleSelect.value;
    const container = document.getElementById('role-fields-container');
    const stu = document.getElementById('student-fields');
    const tch = document.getElementById('teacher-fields');
    if (!val) { hide(container); hide(stu); hide(tch); return; }
    show(container);
    if (val === 'student') { show(stu); hide(tch); }
    else { show(tch); hide(stu); }
});

/* ------------ API WRAPPERS ------------ */
const API = {
    register: data => apiRequest('http://127.0.0.1:5000/api/auth/register', 'POST', data),
    login: data => apiRequest('http://127.0.0.1:5000/api/auth/login', 'POST', data),
    profileGet: () => apiRequest('http://127.0.0.1:5000/api/auth/profile', 'GET'),
    profileUpdate: data => apiRequest('http://127.0.0.1:5000/api/auth/profile', 'PUT', data),
    changePassword: data => apiRequest('http://127.0.0.1:5000/api/auth/change-password', 'PUT', data),
    checkAuth: () => apiRequest('http://127.0.0.1:5000/api/auth/check-auth', 'GET'),
    logout: () => apiRequest('http://127.0.0.1:5000/api/auth/logout', 'POST')
};

/* ------------ FORM HANDLERS ------------ */
// Login
document.getElementById('login-form').addEventListener('submit', async e => {
    e.preventDefault();
    setLoading(true);
    try {
        const username = document.getElementById('login-username').value.trim();
        const password = document.getElementById('login-password').value;
        const res = await API.login({ username, password });
        flashMsg(`Welcome back, ${res.user.first_name}!`);
        if (res.user.role === 'student') {
            window.location.href = './student/index.html';
        } else if (res.user.role === 'teacher') {
            window.location.href = './teacher/index.html';
        } else {
            await loadProfile();
        }
    } catch (err) { flashMsg(err.message, true); }
    setLoading(false);
});

// Register
document.getElementById('register-form').addEventListener('submit', async e => {
    e.preventDefault();
    setLoading(true);
    try {
        const payload = {
            username: document.getElementById('reg-username').value.trim(),
            email: document.getElementById('reg-email').value.trim(),
            password: document.getElementById('reg-password').value,
            first_name: document.getElementById('reg-first-name').value.trim(),
            last_name: document.getElementById('reg-last-name').value.trim(),
            role: document.getElementById('reg-role').value
        };
        if (payload.role === 'student') {
            payload.student_data = {
                class: document.getElementById('stu-class').value.trim(),
                section: document.getElementById('stu-section').value.trim()
            };
        } else if (payload.role === 'teacher') {
            payload.teacher_data = {
                subjects: document.getElementById('tch-subjects').value.split(',').map(s => s.trim()).filter(Boolean),
                classes_assigned: document.getElementById('tch-classes').value.split(',').map(s => s.trim()).filter(Boolean)
            };
        }
        await API.register(payload);
        flashMsg('Registration successful! You can now log in.');
        toggleTab('login');
    } catch (err) { flashMsg(err.message, true); }
    setLoading(false);
});

// Update profile
document.getElementById('update-profile-form').addEventListener('submit', async e => {
    e.preventDefault();
    setLoading(true);
    try {
        const payload = {
            first_name: document.getElementById('upd-first-name').value.trim(),
            last_name: document.getElementById('upd-last-name').value.trim(),
            email: document.getElementById('upd-email').value.trim()
        };
        if (updateRoleFields.dataset.role === 'student') {
            payload.student_data = {
                class: document.getElementById('upd-class')?.value || '',
                section: document.getElementById('upd-section')?.value || ''
            };
        } else if (updateRoleFields.dataset.role === 'teacher') {
            payload.teacher_data = {
                subjects: document.getElementById('upd-subjects')?.value.split(',').map(s => s.trim()).filter(Boolean) || [],
                classes_assigned: document.getElementById('upd-classes')?.value.split(',').map(s => s.trim()).filter(Boolean) || []
            };
        }
        await API.profileUpdate(payload);
        flashMsg('Profile updated!');
        await loadProfile();
    } catch (err) { flashMsg(err.message, true); }
    setLoading(false);
});

// Change password
document.getElementById('change-password-form').addEventListener('submit', async e => {
    e.preventDefault();
    setLoading(true);
    try {
        await API.changePassword({
            current_password: document.getElementById('cp-current-password').value,
            new_password: document.getElementById('cp-new-password').value
        });
        flashMsg('Password changed successfully!');
        e.target.reset();
    } catch (err) { flashMsg(err.message, true); }
    setLoading(false);
});

// Logout
document.getElementById('logout-btn').addEventListener('click', async () => {
    setLoading(true);
    try {
        await API.logout();
        flashMsg('Logged out successfully');
        show(authView);
        hide(profileDashboard);
    } catch (err) { flashMsg(err.message, true); }
    setLoading(false);
});

/* ------------ PROFILE RENDERING ------------ */
async function loadProfile() {
    setLoading(true);
    try {
        const data = await API.profileGet();
        const u = data.user;
        userDisplayName.textContent = u.first_name;
        detailUsername.textContent = u.username;
        detailEmail.textContent = u.email;
        detailFullName.textContent = `${u.first_name} ${u.last_name}`;
        detailRole.textContent = u.role;
        roleSpecificDetails.innerHTML = '';

        // role specific details
        if (u.role === 'student') {
            roleSpecificDetails.innerHTML = `
                <div class="detail-row"><span class="detail-label">Class:</span> ${u.class || ''}</div>
                <div class="detail-row"><span class="detail-label">Section:</span> ${u.section || ''}</div>`;
        } else if (u.role === 'teacher') {
            roleSpecificDetails.innerHTML = `
                <div class="detail-row"><span class="detail-label">Subjects:</span> ${(u.subjects || []).join(', ')}</div>
                <div class="detail-row"><span class="detail-label">Classes Assigned:</span> ${(u.classes_assigned || []).join(', ')}</div>`;
        }

        // Prefill update form
        document.getElementById('upd-first-name').value = u.first_name;
        document.getElementById('upd-last-name').value = u.last_name;
        document.getElementById('upd-email').value = u.email;
        updateRoleFields.innerHTML = '';
        updateRoleFields.dataset.role = u.role;
        if (u.role === 'student') {
            updateRoleFields.innerHTML = `
                <div class="form-group">
                    <label for="upd-class">Class</label>
                    <input type="text" id="upd-class" value="${u.class || ''}">
                </div>
                <div class="form-group">
                    <label for="upd-section">Section</label>
                    <input type="text" id="upd-section" value="${u.section || ''}">
                </div>`;
        } else if (u.role === 'teacher') {
            updateRoleFields.innerHTML = `
                <div class="form-group">
                    <label for="upd-subjects">Subjects (comma separated)</label>
                    <input type="text" id="upd-subjects" value="${(u.subjects || []).join(', ')}">
                </div>
                <div class="form-group">
                    <label for="upd-classes">Classes Assigned (comma separated)</label>
                    <input type="text" id="upd-classes" value="${(u.classes_assigned || []).join(', ')}">
                </div>`;
        }

        hide(authView);
        show(profileDashboard);
    } catch (err) {
        // if not authenticated show auth view
        show(authView);
        hide(profileDashboard);
    }
    setLoading(false);
}

/* ------------ INITIAL CHECK ------------ */
(async function init() {
    try {
        const data = await API.profileGet();
        if (data.user.role === 'student') {
            window.location.href = './student/index.html';
            return;
        }
        if (data.user.role === 'teacher') {
            window.location.href = './teacher/index.html';
            return;
        }
        await loadProfile();
    } catch {
        // show auth view if not logged in
        document.getElementById('auth-view').classList.remove('hidden');
    }
})();
