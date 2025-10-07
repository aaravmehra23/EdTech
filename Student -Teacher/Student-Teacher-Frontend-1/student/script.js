const API_BASE = 'http://127.0.0.1:5000/api/student';
const api = (path) => API_BASE + path;
function request(url, options = {}) {
  const opts = Object.assign({ credentials: 'include' }, options || {});
  return fetch(url, opts).then(async (res) => {
    if (res.status === 401) {
      window.location.href = '../login.html';
      throw new Error('Unauthorized');
    }
    return res.json();
  });
}

function fetchDashboard() {
  request(api('/dashboard'))
    .then((data) => {
      if (data.error) return;
      document.getElementById('studentInfo').innerHTML =
        `<span class="chip">${data.student.student_id}</span> ` +
        data.student.name +
        ` (${data.student.class}, Section ${data.student.section})`;

      document.getElementById('attendanceStat').textContent = data.stats.attendance_percentage + '%';
      document.getElementById('pomodoroStat').textContent = data.stats.work_sessions_today;
      document.getElementById('weeklyPomodoroStat').textContent = data.stats.total_work_sessions_week;

      let marksHtml = '';
      (data.recent_marks || []).forEach(
        (m) =>
          (marksHtml += `<tr>
          <td>${m.test_name}</td>
          <td>${m.subject}</td>
          <td>${m.marks_obtained}/${m.total_marks}</td>
          <td>${m.percentage.toFixed(1)}%</td>
          <td>${m.date ? m.date.split('T')[0] : ''}</td>
        </tr>`)
      );
      document.querySelector('#marksTable tbody').innerHTML = marksHtml;

      if (data.pomodoro_settings) {
        for (let k in data.pomodoro_settings) {
          if (document.querySelector(`[name="${k}"]`)) document.querySelector(`[name="${k}"]`).value = data.pomodoro_settings[k];
        }
      }
    });
}

function fetchAttendance(params = {}) {
  let url = api('/attendance');
  if (Object.keys(params).length > 0) {
    url += '?' + new URLSearchParams(params);
  }
  request(url)
    .then((data) => {
      if (data.error) return;
      let html = '';
      (data.attendance || []).forEach(
        (a) =>
          (html += `<tr>
          <td>${a.date}</td>
          <td>${a.status.charAt(0).toUpperCase() + a.status.slice(1)}</td>
        </tr>`)
      );
      document.querySelector('#attendanceTable tbody').innerHTML = html;

      let s = data.statistics;
      document.getElementById('attendanceStats').innerHTML = s
        ? `<span class="chip">Present: ${s.present_days}</span>
            <span class="chip">Absent: ${s.absent_days}</span>
            <span class="chip">Late: ${s.late_days}</span>
            <span class="chip">Overall: ${s.percentage}%</span>`
        : '';
    });
}

function filterAttendance() {
  const m = document.getElementById('attendanceMonth').value;
  if (m) fetchAttendance({ month: m });
}

function showMarksModal() {
  document.getElementById('marksModal').style.display = 'flex';
  fetchAndRenderMarks();
}
function hideMarksModal() {
  document.getElementById('marksModal').style.display = 'none';
}
function fetchAndRenderMarks() {
  let params = {};
  let s = document.getElementById('subjectFilter').value;
  let start = document.getElementById('marksStart').value;
  let end = document.getElementById('marksEnd').value;
  if (s) params.subject = s;
  if (start) params.start_date = start;
  if (end) params.end_date = end;

  let url = api('/marks') + (Object.keys(params).length ? '?' + new URLSearchParams(params) : '');
  request(url)
    .then((data) => {
      if (data.error) return;
      let html = '';
      (data.marks || []).forEach(
        (m) =>
          (html += `<tr>
          <td>${m.test_name}</td>
          <td>${m.subject}</td>
          <td>${m.marks_obtained}/${m.total_marks}</td>
          <td>${m.percentage.toFixed(1)}%</td>
          <td>${m.date_conducted ? m.date_conducted.split('T')[0] : ''}</td>
          <td>${m.remarks || ''}</td>
        </tr>`)
      );
      document.querySelector('#allMarksTable tbody').innerHTML = html;

      let subs = data.subjects || [];
      let opts = `<option value="">All Subjects</option>`;
      subs.forEach((sub) => {
        opts += `<option value="${sub}">${sub}</option>`;
      });
      document.getElementById('subjectFilter').innerHTML = opts;

      let stat = '';
      if (data.subject_stats) {
        for (let k in data.subject_stats) {
          let st = data.subject_stats[k];
          stat += `<div class="chip">${k}: Avg ${st.average}%, Hi ${st.highest}%, Lo ${st.lowest}%</div>`;
        }
      }
      document.getElementById('marksStats').innerHTML = stat;
    });
}

function startPomodoro(type) {
  request(api('/pomodoro/start'), {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ session_type: type }),
  })
    .then((data) => {
      if (data.error) {
        document.getElementById('pomodoroStatus').innerHTML = `<span style="color: var(--accent);">${data.error}</span>`;
        return;
      }
      document.getElementById('pomodoroStatus').innerHTML =
        `<span class="chip">${data.session.session_type.replace('_', ' ').toUpperCase()} Started</span>
         <button onclick="completePomodoro()">Complete</button>`;
    });
}
function completePomodoro() {
  request(api('/pomodoro/complete'), {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ notes: '' }),
  })
    .then((data) => {
      if (data.error) {
        document.getElementById('pomodoroStatus').innerHTML = `<span style="color: var(--accent);">${data.error}</span>`;
        return;
      }
      document.getElementById('pomodoroStatus').innerHTML =
        `<span class="chip">${data.session.session_type.replace('_', ' ').toUpperCase()} Completed</span>
         Duration: ${data.session.duration} sec`;
      fetchDashboard();
    });
}

function showPomodoroHistory() {
  document.getElementById('pomodoroModal').style.display = 'flex';
  request(api('/pomodoro/history?limit=30'))
    .then((data) => {
      if (data.error) return;
      let html = '';
      (data.sessions || []).forEach(
        (s) =>
          (html += `<tr>
          <td>${s.session_type.replace('_', ' ').toUpperCase()}</td>
          <td>${s.start_time ? s.start_time.replace('T', ' ').slice(0, 16) : ''}</td>
          <td>${s.end_time ? s.end_time.replace('T', ' ').slice(0, 16) : ''}</td>
          <td>${s.duration || 0}s</td>
          <td>${s.notes || ''}</td>
        </tr>`)
      );
      document.querySelector('#pomodoroHistoryTable tbody').innerHTML = html;
      let stats = data.statistics;
      let statsHtml = '';
      for (let k in stats) {
        statsHtml += `<div class="chip">${k}: ${JSON.stringify(stats[k])}</div>`;
      }
      document.getElementById('pomodoroHistoryStats').innerHTML = statsHtml;
    });
}
function hidePomodoroModal() {
  document.getElementById('pomodoroModal').style.display = 'none';
}

function fetchPomodoroSettings() {
  request(api('/pomodoro/settings'))
    .then((data) => {
      if (data.error) return;
      if (data.settings) {
        for (let k in data.settings) {
          if (document.querySelector(`[name="${k}"]`)) {
            document.querySelector(`[name="${k}"]`).value = data.settings[k];
          }
        }
      }
    });
}
function updatePomodoroSettings(e) {
  e.preventDefault();
  let form = document.getElementById('pomodoroSettingsForm');
  let obj = {};
  new FormData(form).forEach((v, k) => (obj[k] = parseInt(v)));
  request(api('/pomodoro/settings'), {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(obj),
  })
    .then((data) => {
      document.getElementById('settingMsg').innerText = data.message || data.error || '';
    });
}

// --- Init ---
fetchDashboard();
fetchAttendance();
fetchPomodoroSettings();
