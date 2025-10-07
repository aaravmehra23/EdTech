# student/routes.py - Student-specific routes
from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from models.student import Student
from models.attendance import Attendance
from models.marks import Marks
from models.pomodoro import PomodoroSession
from datetime import datetime, timedelta, date
from functools import wraps

student_bp = Blueprint('student', __name__)


def student_required(f):
    """Decorator to ensure user is a student"""

    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'student':
            return jsonify({'error': 'Student access required'}), 403
        return f(*args, **kwargs)

    return decorated_function


@student_bp.route('/dashboard', methods=['GET'])
@login_required
@student_required
def dashboard():
    """Get student dashboard data"""
    try:
        student = Student.get_by_user_id(current_user.id)
        if not student:
            return jsonify({'error': 'Student profile not found'}), 404

        # Get recent marks (last 5)
        recent_marks = Marks.get_student_recent_marks(student.id, limit=5)

        # Get attendance percentage for current month
        now = datetime.utcnow()
        attendance_percentage = Attendance.get_attendance_percentage(
            student.id,
            start_date=date(now.year, now.month, 1),
            end_date=now.date()
        )

        # Get today's pomodoro stats
        today_pomodoro = PomodoroSession.get_today_sessions(student.id)
        work_sessions_today = len([s for s in today_pomodoro if s.session_type == 'work' and s.completed])

        # Get weekly pomodoro stats
        weekly_stats = PomodoroSession.get_weekly_stats(student.id)

        # Format recent marks
        marks_data = []
        for mark in recent_marks:
            if hasattr(mark, 'test_info'):
                marks_data.append({
                    'test_name': mark.test_info['test_name'],
                    'subject': mark.test_info['subject'],
                    'marks_obtained': mark.marks_obtained,
                    'total_marks': mark.test_info['total_marks'],
                    'percentage': (mark.marks_obtained / mark.test_info['total_marks'] * 100) if mark.test_info[
                                                                                                     'total_marks'] > 0 else 0,
                    'date': mark.test_info['date_conducted'].isoformat() if mark.test_info.get(
                        'date_conducted') else None
                })

        return jsonify({
            'student': {
                'id': student.id,
                'student_id': student.student_id,
                'name': f"{current_user.first_name} {current_user.last_name}",
                'class': student.class_name,
                'section': student.section
            },
            'stats': {
                'attendance_percentage': round(attendance_percentage, 2),
                'work_sessions_today': work_sessions_today,
                'total_work_sessions_week': weekly_stats['work']['count']
            },
            'recent_marks': marks_data,
            'pomodoro_settings': student.pomodoro_settings
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@student_bp.route('/marks', methods=['GET'])
@login_required
@student_required
def get_marks():
    """Get student marks with optional filtering"""
    try:
        student = Student.get_by_user_id(current_user.id)
        if not student:
            return jsonify({'error': 'Student profile not found'}), 404

        # Get query parameters
        subject = request.args.get('subject')
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')

        # Get all marks for student
        all_marks = Marks.get_student_marks(student.id)

        # Filter marks if parameters provided
        filtered_marks = []
        for mark in all_marks:
            if hasattr(mark, 'test_info'):
                test_info = mark.test_info

                # Filter by subject
                if subject and test_info.get('subject') != subject:
                    continue

                # Filter by date range
                test_date = test_info.get('date_conducted')
                if test_date:
                    if start_date:
                        start = datetime.strptime(start_date, '%Y-%m-%d').date()
                        if test_date < start:
                            continue
                    if end_date:
                        end = datetime.strptime(end_date, '%Y-%m-%d').date()
                        if test_date > end:
                            continue

                filtered_marks.append(mark)

        # Format marks data
        marks_data = []
        subjects = set()

        for mark in filtered_marks:
            test_info = mark.test_info
            subject_name = test_info.get('subject', '')
            subjects.add(subject_name)

            marks_data.append({
                'id': mark.id,
                'test_name': test_info['test_name'],
                'subject': subject_name,
                'marks_obtained': mark.marks_obtained,
                'total_marks': test_info['total_marks'],
                'percentage': (mark.marks_obtained / test_info['total_marks'] * 100) if test_info[
                                                                                            'total_marks'] > 0 else 0,
                'date_conducted': test_info['date_conducted'].isoformat() if test_info.get('date_conducted') else None,
                'remarks': mark.remarks,
                'updated_at': mark.updated_at.isoformat() if mark.updated_at else None
            })

        # Calculate subject-wise statistics
        subject_stats = {}
        for subject_name in subjects:
            subject_marks = [m for m in marks_data if m['subject'] == subject_name]
            if subject_marks:
                percentages = [m['percentage'] for m in subject_marks]
                subject_stats[subject_name] = {
                    'count': len(subject_marks),
                    'average': round(sum(percentages) / len(percentages), 2),
                    'highest': max(percentages),
                    'lowest': min(percentages)
                }

        return jsonify({
            'marks': marks_data,
            'subjects': list(subjects),
            'subject_stats': subject_stats,
            'total_tests': len(marks_data)
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@student_bp.route('/attendance', methods=['GET'])
@login_required
@student_required
def get_attendance():
    """Get student attendance with optional filtering"""
    try:
        student = Student.get_by_user_id(current_user.id)
        if not student:
            return jsonify({'error': 'Student profile not found'}), 404

        # Get query parameters
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        month = request.args.get('month')  # Format: YYYY-MM

        if month:
            # Parse month parameter
            year, month_num = map(int, month.split('-'))
            start_date = date(year, month_num, 1)
            if month_num == 12:
                end_date = date(year + 1, 1, 1) - timedelta(days=1)
            else:
                end_date = date(year, month_num + 1, 1) - timedelta(days=1)

        # Get attendance records
        attendance_records = Attendance.get_student_attendance(
            student.id,
            start_date=start_date,
            end_date=end_date
        )

        # Format attendance data
        attendance_data = []
        for record in attendance_records:
            attendance_data.append({
                'date': record.date_marked.isoformat(),
                'status': record.status,
                'marked_at': record.marked_at.isoformat() if record.marked_at else None
            })

        # Calculate statistics
        total_days = len(attendance_records)
        present_days = len([r for r in attendance_records if r.status in ['present', 'late']])
        absent_days = len([r for r in attendance_records if r.status == 'absent'])
        late_days = len([r for r in attendance_records if r.status == 'late'])

        percentage = (present_days / total_days * 100) if total_days > 0 else 0

        return jsonify({
            'attendance': attendance_data,
            'statistics': {
                'total_days': total_days,
                'present_days': present_days,
                'absent_days': absent_days,
                'late_days': late_days,
                'percentage': round(percentage, 2)
            }
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@student_bp.route('/pomodoro/start', methods=['POST'])
@login_required
@student_required
def start_pomodoro():
    """Start a new pomodoro session"""
    try:
        student = Student.get_by_user_id(current_user.id)
        if not student:
            return jsonify({'error': 'Student profile not found'}), 404

        data = request.get_json()
        session_type = data.get('session_type', 'work')

        if session_type not in ['work', 'short_break', 'long_break']:
            return jsonify({'error': 'Invalid session type'}), 400

        # Check if there's already an active session
        active_session = PomodoroSession.get_active_session(student.id)
        if active_session:
            return jsonify({'error': 'There is already an active pomodoro session'}), 409

        # Create new session
        session = PomodoroSession(
            student_id=student.id,
            session_type=session_type,
            start_time=datetime.utcnow()
        )
        session.save()

        return jsonify({
            'message': 'Pomodoro session started',
            'session': {
                'id': session.id,
                'session_type': session.session_type,
                'start_time': session.start_time.isoformat(),
                'completed': session.completed
            }
        }), 201

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@student_bp.route('/pomodoro/complete', methods=['PUT'])
@login_required
@student_required
def complete_pomodoro():
    """Complete current pomodoro session"""
    try:
        student = Student.get_by_user_id(current_user.id)
        if not student:
            return jsonify({'error': 'Student profile not found'}), 404

        data = request.get_json()
        notes = data.get('notes', '')

        # Get active session
        active_session = PomodoroSession.get_active_session(student.id)
        if not active_session:
            return jsonify({'error': 'No active pomodoro session found'}), 404

        # Complete session
        active_session.complete_session(notes)

        return jsonify({
            'message': 'Pomodoro session completed',
            'session': {
                'id': active_session.id,
                'session_type': active_session.session_type,
                'start_time': active_session.start_time.isoformat(),
                'end_time': active_session.end_time.isoformat(),
                'duration': active_session.get_duration(),
                'completed': active_session.completed,
                'notes': active_session.notes
            }
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@student_bp.route('/pomodoro/active', methods=['GET'])
@login_required
@student_required
def get_active_pomodoro():
    """Get current active pomodoro session"""
    try:
        student = Student.get_by_user_id(current_user.id)
        if not student:
            return jsonify({'error': 'Student profile not found'}), 404

        active_session = PomodoroSession.get_active_session(student.id)

        if not active_session:
            return jsonify({'active_session': None}), 200

        return jsonify({
            'active_session': {
                'id': active_session.id,
                'session_type': active_session.session_type,
                'start_time': active_session.start_time.isoformat(),
                'completed': active_session.completed
            }
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@student_bp.route('/pomodoro/history', methods=['GET'])
@login_required
@student_required
def get_pomodoro_history():
    """Get pomodoro session history"""
    try:
        student = Student.get_by_user_id(current_user.id)
        if not student:
            return jsonify({'error': 'Student profile not found'}), 404

        # Get query parameters
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        limit = int(request.args.get('limit', 50))

        sessions = PomodoroSession.get_student_sessions(
            student.id,
            start_date=start_date,
            end_date=end_date,
            limit=limit
        )

        # Format session data
        sessions_data = []
        for session in sessions:
            sessions_data.append({
                'id': session.id,
                'session_type': session.session_type,
                'start_time': session.start_time.isoformat(),
                'end_time': session.end_time.isoformat() if session.end_time else None,
                'duration': session.get_duration() if session.completed else 0,
                'completed': session.completed,
                'notes': session.notes
            })

        # Get statistics
        stats = PomodoroSession.get_session_stats(
            student.id,
            start_date=start_date,
            end_date=end_date
        )

        return jsonify({
            'sessions': sessions_data,
            'statistics': stats
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@student_bp.route('/pomodoro/settings', methods=['GET'])
@login_required
@student_required
def get_pomodoro_settings():
    """Get student pomodoro settings"""
    try:
        student = Student.get_by_user_id(current_user.id)
        if not student:
            return jsonify({'error': 'Student profile not found'}), 404

        return jsonify({'settings': student.pomodoro_settings}), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@student_bp.route('/pomodoro/settings', methods=['PUT'])
@login_required
@student_required
def update_pomodoro_settings():
    """Update student pomodoro settings"""
    try:
        student = Student.get_by_user_id(current_user.id)
        if not student:
            return jsonify({'error': 'Student profile not found'}), 404

        data = request.get_json()

        # Validate settings
        valid_keys = ['work_duration', 'break_duration', 'long_break_duration', 'sessions_before_long_break']
        settings = {}

        for key, value in data.items():
            if key in valid_keys and isinstance(value, int) and value > 0:
                settings[key] = value

        if not settings:
            return jsonify({'error': 'No valid settings provided'}), 400

        # Update settings
        student.update_pomodoro_settings(settings)

        return jsonify({
            'message': 'Pomodoro settings updated',
            'settings': student.pomodoro_settings
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500