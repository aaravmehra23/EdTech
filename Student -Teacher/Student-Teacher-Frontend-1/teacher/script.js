const API_BASE = 'http://127.0.0.1:5000/api/teacher';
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
      if (data.error) return alert(data.error);

      const t = data.teacher;
      document.getElementById(
        'teacherInfo'
      ).innerHTML = `<strong>${t.teacher_id}</strong> - ${t.name} <br> Subjects: ${t.subjects.join(
        ', '
      )} <br> Classes: ${t.classes_assigned.join(', ')}`;

      document.getElementById('totalStudents').textContent = data.stats.total_students;
      document.getElementById('totalClasses').textContent = data.stats.total_classes;
      document.getElementById('totalSubjects').textContent = data.stats.total_subjects;

      // Recent Tests Table
      const rtBody = document.querySelector('#recentTestsTable tbody');
      rtBody.innerHTML = '';
      data.recent_tests.forEach((test) => {
        rtBody.innerHTML += `<tr>
          <td>${test.test_name}</td>
          <td>${test.subject}</td>
          <td>${test.class} - ${test.section}</td>
          <td>${test.date_conducted ? test.date_conducted.split('T')[0] : ''}</td>
          <td>${test.total_marks}</td>
        </tr>`;
      });

      // Today's Attendance Table
      const atBody = document.querySelector('#todayAttendanceTable tbody');
      atBody.innerHTML = '';
      for (const [clsSection, stats] of Object.entries(data.today_attendance)) {
        atBody.innerHTML += `<tr>
          <td>${clsSection}</td>
          <td>${stats.present}</td>
          <td>${stats.total}</td>
          <td>${stats.percentage.toFixed(2)}%</td>
        </tr>`;
      }
    });
}

function fetchStudents() {
  const classFilter = document.getElementById('filterClass').value.trim();
  const sectionFilter = document.getElementById('filterSection').value.trim();

  let url = api('/students');
  let params = new URLSearchParams();
  if (classFilter) params.append('class', classFilter);
  if (sectionFilter) params.append('section', sectionFilter);
  if (params.toString()) url += '?' + params.toString();

  request(url)
    .then((data) => {
      if (data.error) return alert(data.error);
      const tbody = document.querySelector('#studentsTable tbody');
      tbody.innerHTML = '';
      data.students.forEach((stu) => {
        tbody.innerHTML += `<tr>
          <td>${stu.student_id}</td>
          <td>${stu.name}</td>
          <td>${stu.email}</td>
          <td>${stu.class}</td>
          <td>${stu.section}</td>
          <td>${stu.attendance_percentage.toFixed(2)}%</td>
          <td>${stu.admission_date ? stu.admission_date.split('T')[0] : ''}</td>
        </tr>`;
      });
    });
}

function createTest(event) {
  event.preventDefault();
  const form = event.target;
  const data = {
    test_name: form.test_name.value,
    subject: form.subject.value,
    class: form.class.value,
    section: form.section.value,
    total_marks: parseInt(form.total_marks.value),
    date_conducted: form.date_conducted.value || null,
  };

  request(api('/test/create'), {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })
    .then((resp) => {
      const msg = document.getElementById('createTestMsg');
      if (resp.error) {
        msg.style.color = 'red';
        msg.textContent = resp.error;
      } else {
        msg.style.color = 'green';
        msg.textContent = resp.message;
        form.reset();
        fetchDashboard();
      }
    });
}

function displayAnalytics() {
  request(api('/analytics'))
    .then((data) => {
      if (data.error) return alert(data.error);
      const container = document.getElementById('analyticsContainer');

      let html = '<h3>Attendance (Top 10 Students)</h3><ul>';
      data.attendance_stats.forEach((s) => {
        html += `<li>${s.name} (${s.class}): ${s.percentage}%</li>`;
      });
      html += '</ul>';

      html += '<h3>Recent Tests Performance</h3><ul>';
      data.test_stats.forEach((t) => {
        html += `<li>${t.test_name} (${t.subject}, ${t.class}): Avg ${t.average}%, Students ${t.student_count}</li>`;
      });
      html += '</ul>';

      html += `<h3>Summary</h3>
        <ul>
          <li>Total Students: ${data.summary.total_students}</li>
          <li>Total Classes: ${data.summary.total_classes}</li>
          <li>Total Tests: ${data.summary.total_tests}</li>
        </ul>`;

      container.innerHTML = html;
    });
}

// Initialize dashboard and data
fetchDashboard();
fetchStudents();
displayAnalytics();
