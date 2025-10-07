# teacher/routes.py - Teacher-specific routes
from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from models.teacher import Teacher
from models.student import Student
from models.user import User
from models.attendance import Attendance
from models.marks import Marks
from models.test import Test
from datetime import datetime, date, timedelta
from functools import wraps
import traceback

teacher_bp = Blueprint('teacher', __name__)


def teacher_required(f):
    """Decorator to ensure user is a teacher"""

    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'teacher':
            return jsonify({'error': 'Teacher access required'}), 403
        return f(*args, **kwargs)

    return decorated_function


@teacher_bp.route('/dashboard', methods=['GET'])
@login_required
@teacher_required
def dashboard():
    """Get teacher dashboard data"""
    try:
        teacher = Teacher.get_by_user_id(current_user.id)
        print("Teacher", teacher)
        if not teacher:
            return jsonify({'error': 'Teacher profile not found'}), 404

        # Get assigned students (method now defensive)
        assigned_students = teacher.get_assigned_students() or []
        total_students = len(assigned_students)

        # Get recent tests created by teacher (ensure it's a list before slicing)
        recent_tests = list(Test.get_by_teacher(teacher.id) or [])[:5]

        # Get today's attendance stats for assigned classes
        today = date.today()
        attendance_stats = {}

        for class_section in (teacher.classes_assigned or []):
            if not isinstance(class_section, str):
                print(f"Skipping non-string class_section: {class_section}")
                continue

            parts = class_section.split('-', 1)
            if len(parts) != 2:
                print(f"Skipping invalid class_section in dashboard: {class_section}")
                continue

            class_name, section = parts[0].strip(), parts[1].strip()
            if not class_name or not section:
                continue

            class_attendance = Attendance.get_class_attendance(class_name, section, today) or []

            present = len([a for a in class_attendance if getattr(a, 'status', None) in ['present', 'late']])
            total = len(class_attendance)

            attendance_stats[class_section] = {
                'present': present,
                'total': total,
                'percentage': (present / total * 100) if total > 0 else 0
            }

        # Format recent tests
        tests_data = []
        for test in recent_tests:
            tests_data.append({
                'id': test.id,
                'test_name': test.test_name,
                'subject': test.subject,
                'class': test.class_name,
                'section': test.section,
                'date_conducted': test.date_conducted.isoformat() if test.date_conducted else None,
                'total_marks': test.total_marks
            })

        return jsonify({
            'teacher': {
                'id': teacher.id,
                'teacher_id': teacher.teacher_id,
                'name': f"{current_user.first_name} {current_user.last_name}",
                'subjects': teacher.subjects or [],
                'classes_assigned': teacher.classes_assigned or []
            },
            'stats': {
                'total_students': total_students,
                'total_classes': len(teacher.classes_assigned or []),
                'total_subjects': len(teacher.subjects or [])
            },
            'recent_tests': tests_data,
            'today_attendance': attendance_stats
        }), 200

    except Exception as e:
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500



@teacher_bp.route('/students', methods=['GET'])
@login_required
@teacher_required
def get_students():
    """Get students assigned to teacher"""
    try:
        teacher = Teacher.get_by_user_id(current_user.id)
        if not teacher:
            return jsonify({'error': 'Teacher profile not found'}), 404

        # Get query parameters
        class_name = request.args.get('class')
        section = request.args.get('section')

        if class_name and section:
            # Check if teacher can manage this class
            if not teacher.can_manage_class(class_name, section):
                return jsonify({'error': 'Access denied for this class'}), 403

            students = Student.get_by_class_section(class_name, section)
        else:
            students = teacher.get_assigned_students()

        # Format student data with user information
        students_data = []
        for student in students:
            user = student.get_user()
            if user:
                # Get recent attendance percentage
                attendance_percentage = student.get_attendance_percentage()

                students_data.append({
                    'id': student.id,
                    'student_id': student.student_id,
                    'name': f"{user.first_name} {user.last_name}",
                    'email': user.email,
                    'class': student.class_name,
                    'section': student.section,
                    'attendance_percentage': round(attendance_percentage, 2),
                    'admission_date': student.admission_date.isoformat() if student.admission_date else None
                })

        return jsonify({
            'students': students_data,
            'total_students': len(students_data)
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@teacher_bp.route('/attendance/mark', methods=['POST'])
@login_required
@teacher_required
def mark_attendance():
    """Mark attendance for students"""
    try:
        teacher = Teacher.get_by_user_id(current_user.id)
        if not teacher:
            return jsonify({'error': 'Teacher profile not found'}), 404

        data = request.get_json()
        required_fields = ['class', 'section', 'date', 'attendance']

        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'{field} is required'}), 400

        class_name = data['class']
        section = data['section']
        date_marked = data['date']
        attendance_data = data['attendance']  # {student_id: status}

        # Check if teacher can manage this class
        if not teacher.can_manage_class(class_name, section):
            return jsonify({'error': 'Access denied for this class'}), 403

        # Validate date format
        try:
            datetime.strptime(date_marked, '%Y-%m-%d')
        except ValueError:
            return jsonify({'error': 'Invalid date format. Use YYYY-MM-DD'}), 400

        # Validate attendance data
        valid_statuses = ['present', 'absent', 'late']
        for student_id, status in attendance_data.items():
            if status not in valid_statuses:
                return jsonify({'error': f'Invalid status: {status}'}), 400

        # Mark attendance
        success = Attendance.mark_class_attendance(
            class_name, section, date_marked, attendance_data, teacher.id
        )

        if success:
            return jsonify({'message': 'Attendance marked successfully'}), 200
        else:
            return jsonify({'error': 'Failed to mark attendance'}), 500

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@teacher_bp.route('/attendance/view', methods=['GET'])
@login_required
@teacher_required
def view_attendance():
    """View attendance for a class"""
    try:
        teacher = Teacher.get_by_user_id(current_user.id)
        if not teacher:
            return jsonify({'error': 'Teacher profile not found'}), 404

        # Get query parameters
        class_name = request.args.get('class', required=True)
        section = request.args.get('section', required=True)
        date_param = request.args.get('date')
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')

        # Check if teacher can manage this class
        if not teacher.can_manage_class(class_name, section):
            return jsonify({'error': 'Access denied for this class'}), 403

        if date_param:
            # Get attendance for specific date
            attendance_records = Attendance.get_class_attendance(class_name, section, date_param)

            attendance_data = []
            for record in attendance_records:
                if hasattr(record, 'user_info'):
                    attendance_data.append({
                        'student_id': str(record.student_id),
                        'name': f"{record.user_info['first_name']} {record.user_info['last_name']}",
                        'status': record.status,
                        'marked_at': record.marked_at.isoformat() if record.marked_at else None
                    })

            return jsonify({
                'date': date_param,
                'class': class_name,
                'section': section,
                'attendance': attendance_data
            }), 200

        else:
            # Get attendance for date range or all students in class
            students = Student.get_by_class_section(class_name, section)

            students_attendance = []
            for student in students:
                user = student.get_user()
                if user:
                    attendance_records = Attendance.get_student_attendance(
                        student.id, start_date=start_date, end_date=end_date
                    )

                    # Calculate statistics
                    total_days = len(attendance_records)
                    present_days = len([r for r in attendance_records if r.status in ['present', 'late']])

                    students_attendance.append({
                        'student_id': student.id,
                        'name': f"{user.first_name} {user.last_name}",
                        'total_days': total_days,
                        'present_days': present_days,
                        'attendance_percentage': (present_days / total_days * 100) if total_days > 0 else 0,
                        'records': [{
                            'date': r.date_marked.isoformat(),
                            'status': r.status
                        } for r in attendance_records]
                    })

            return jsonify({
                'class': class_name,
                'section': section,
                'start_date': start_date,
                'end_date': end_date,
                'students_attendance': students_attendance
            }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@teacher_bp.route('/test/create', methods=['POST'])
@login_required
@teacher_required
def create_test():
    """Create a new test"""
    try:
        teacher = Teacher.get_by_user_id(current_user.id)
        if not teacher:
            return jsonify({'error': 'Teacher profile not found'}), 404

        data = request.get_json()
        required_fields = ['test_name', 'subject', 'class', 'section', 'total_marks']

        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'{field} is required'}), 400

        class_name = data['class']
        section = data['section']

        # Check if teacher can manage this class
        if not teacher.can_manage_class(class_name, section):
            return jsonify({'error': 'Access denied for this class'}), 403

        # Validate total marks
        try:
            total_marks = int(data['total_marks'])
            if total_marks <= 0:
                raise ValueError()
        except ValueError:
            return jsonify({'error': 'Total marks must be a positive integer'}), 400

        # Parse date if provided
        date_conducted = data.get('date_conducted')
        if date_conducted:
            try:
                date_conducted = datetime.strptime(date_conducted, '%Y-%m-%d').date()
            except ValueError:
                return jsonify({'error': 'Invalid date format. Use YYYY-MM-DD'}), 400

        # Create test
        test = Test(
            test_name=data['test_name'],
            subject=data['subject'],
            class_name=class_name,
            section=section,
            total_marks=total_marks,
            created_by=teacher.id,
            date_conducted=date_conducted
        )
        test.save()

        return jsonify({
            'message': 'Test created successfully',
            'test': {
                'id': test.id,
                'test_name': test.test_name,
                'subject': test.subject,
                'class': test.class_name,
                'section': test.section,
                'total_marks': test.total_marks,
                'date_conducted': test.date_conducted.isoformat() if test.date_conducted else None,
                'created_at': test.created_at.isoformat() if test.created_at else None
            }
        }), 201

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@teacher_bp.route('/tests', methods=['GET'])
@login_required
@teacher_required
def get_tests():
    """Get tests created by teacher"""
    try:
        teacher = Teacher.get_by_user_id(current_user.id)
        if not teacher:
            return jsonify({'error': 'Teacher profile not found'}), 404

        # Get query parameters
        class_name = request.args.get('class')
        section = request.args.get('section')
        subject = request.args.get('subject')

        if class_name and section:
            # Check if teacher can manage this class
            if not teacher.can_manage_class(class_name, section):
                return jsonify({'error': 'Access denied for this class'}), 403
            tests = Test.get_by_class_section(class_name, section)
        else:
            tests = Test.get_by_teacher(teacher.id)

        # Filter by subject if provided
        if subject:
            tests = [t for t in tests if t.subject == subject]

        # Format test data
        tests_data = []
        for test in tests:
            tests_data.append({
                'id': test.id,
                'test_name': test.test_name,
                'subject': test.subject,
                'class': test.class_name,
                'section': test.section,
                'total_marks': test.total_marks,
                'date_conducted': test.date_conducted.isoformat() if test.date_conducted else None,
                'created_at': test.created_at.isoformat() if test.created_at else None
            })

        return jsonify({
            'tests': tests_data,
            'total_tests': len(tests_data)
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@teacher_bp.route('/marks/update', methods=['POST'])
@login_required
@teacher_required
def update_marks():
    """Update marks for students"""
    try:
        teacher = Teacher.get_by_user_id(current_user.id)
        if not teacher:
            return jsonify({'error': 'Teacher profile not found'}), 404

        data = request.get_json()
        required_fields = ['test_id', 'marks_data']

        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'{field} is required'}), 400

        test_id = data['test_id']
        marks_data = data['marks_data']  # [{student_id, marks_obtained, remarks}]

        # Get test and verify teacher created it
        test = Test.get_by_id(test_id)
        if not test:
            return jsonify({'error': 'Test not found'}), 404

        if test.created_by != teacher.id:
            return jsonify({'error': 'Access denied for this test'}), 403

        # Validate and save marks
        updated_marks = []
        for mark_data in marks_data:
            if 'student_id' not in mark_data or 'marks_obtained' not in mark_data:
                continue

            try:
                marks_obtained = float(mark_data['marks_obtained'])
                if marks_obtained < 0 or marks_obtained > test.total_marks:
                    return jsonify({
                        'error': f'Marks must be between 0 and {test.total_marks}'
                    }), 400
            except ValueError:
                return jsonify({'error': 'Invalid marks value'}), 400

            # Create or update marks
            marks = Marks(
                student_id=mark_data['student_id'],
                test_id=test_id,
                marks_obtained=marks_obtained,
                remarks=mark_data.get('remarks', ''),
                updated_by=teacher.id
            )
            marks.save()
            updated_marks.append(marks)

        return jsonify({
            'message': f'Marks updated for {len(updated_marks)} students',
            'updated_count': len(updated_marks)
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@teacher_bp.route('/marks/view', methods=['GET'])
@login_required
@teacher_required
def view_marks():
    """View marks for a test or student"""
    try:
        teacher = Teacher.get_by_user_id(current_user.id)
        if not teacher:
            return jsonify({'error': 'Teacher profile not found'}), 404

        test_id = request.args.get('test_id')
        student_id = request.args.get('student_id')

        if test_id:
            # Get marks for a specific test
            test = Test.get_by_id(test_id)
            if not test:
                return jsonify({'error': 'Test not found'}), 404

            if test.created_by != teacher.id:
                return jsonify({'error': 'Access denied for this test'}), 403

            marks = Marks.get_test_marks(test_id)

            marks_data = []
            for mark in marks:
                if hasattr(mark, 'user_info'):
                    marks_data.append({
                        'student_id': str(mark.student_id),
                        'name': f"{mark.user_info['first_name']} {mark.user_info['last_name']}",
                        'marks_obtained': mark.marks_obtained,
                        'total_marks': test.total_marks,
                        'percentage': (mark.marks_obtained / test.total_marks * 100) if test.total_marks > 0 else 0,
                        'remarks': mark.remarks,
                        'updated_at': mark.updated_at.isoformat() if mark.updated_at else None
                    })

            return jsonify({
                'test': {
                    'id': test.id,
                    'test_name': test.test_name,
                    'subject': test.subject,
                    'class': test.class_name,
                    'section': test.section,
                    'total_marks': test.total_marks,
                    'date_conducted': test.date_conducted.isoformat() if test.date_conducted else None
                },
                'marks': marks_data,
                'statistics': {
                    'total_students': len(marks_data),
                    'average': round(sum(m['percentage'] for m in marks_data) / len(marks_data),
                                     2) if marks_data else 0,
                    'highest': max((m['percentage'] for m in marks_data), default=0),
                    'lowest': min((m['percentage'] for m in marks_data), default=0)
                }
            }), 200

        elif student_id:
            # Get marks for a specific student
            student = Student.get_by_id(student_id)
            if not student:
                return jsonify({'error': 'Student not found'}), 404

            # Check if teacher can access this student
            if not teacher.can_manage_class(student.class_name, student.section):
                return jsonify({'error': 'Access denied for this student'}), 403

            marks = Marks.get_student_marks(student_id)

            # Filter marks for tests created by this teacher
            teacher_marks = []
            for mark in marks:
                if hasattr(mark, 'test_info'):
                    test_info = mark.test_info
                    if str(test_info.get('created_by')) == teacher.id:
                        teacher_marks.append({
                            'test_name': test_info['test_name'],
                            'subject': test_info['subject'],
                            'marks_obtained': mark.marks_obtained,
                            'total_marks': test_info['total_marks'],
                            'percentage': (mark.marks_obtained / test_info['total_marks'] * 100) if test_info[
                                                                                                        'total_marks'] > 0 else 0,
                            'date_conducted': test_info['date_conducted'].isoformat() if test_info.get(
                                'date_conducted') else None,
                            'remarks': mark.remarks
                        })

            user = student.get_user()
            return jsonify({
                'student': {
                    'id': student.id,
                    'name': f"{user.first_name} {user.last_name}" if user else 'Unknown',
                    'class': student.class_name,
                    'section': student.section
                },
                'marks': teacher_marks,
                'total_tests': len(teacher_marks)
            }), 200

        else:
            return jsonify({'error': 'Either test_id or student_id is required'}), 400

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@teacher_bp.route('/classes', methods=['GET'])
@login_required
@teacher_required
def get_classes():
    """Get classes assigned to teacher"""
    try:
        teacher = Teacher.get_by_user_id(current_user.id)
        if not teacher:
            return jsonify({'error': 'Teacher profile not found'}), 404

        classes_info = []
        for class_section in teacher.classes_assigned:
            class_name, section = class_section.split('-')
            students = Student.get_by_class_section(class_name, section)

            classes_info.append({
                'class': class_name,
                'section': section,
                'student_count': len(students)
            })

        return jsonify({
            'classes': classes_info,
            'subjects': teacher.subjects
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@teacher_bp.route('/analytics', methods=['GET'])
@login_required
@teacher_required
def get_analytics():
    """Get analytics data for teacher"""
    try:
        teacher = Teacher.get_by_user_id(current_user.id)
        if not teacher:
            return jsonify({'error': 'Teacher profile not found'}), 404

        # Get all students assigned to teacher
        all_students = teacher.get_assigned_students()

        # Calculate attendance statistics
        attendance_stats = []
        for student in all_students[:10]:  # Limit to avoid performance issues
            percentage = student.get_attendance_percentage()
            user = student.get_user()
            if user:
                attendance_stats.append({
                    'name': f"{user.first_name} {user.last_name}",
                    'class': f"{student.class_name}-{student.section}",
                    'percentage': round(percentage, 2)
                })

        # Get recent test statistics
        recent_tests = Test.get_by_teacher(teacher.id)[:5]
        test_stats = []

        for test in recent_tests:
            marks = Marks.get_test_marks(test.id)
            if marks:
                percentages = [(m.marks_obtained / test.total_marks * 100) for m in marks]
                test_stats.append({
                    'test_name': test.test_name,
                    'subject': test.subject,
                    'class': f"{test.class_name}-{test.section}",
                    'average': round(sum(percentages) / len(percentages), 2),
                    'student_count': len(marks)
                })

        return jsonify({
            'attendance_stats': attendance_stats,
            'test_stats': test_stats,
            'summary': {
                'total_students': len(all_students),
                'total_classes': len(teacher.classes_assigned),
                'total_tests': len(Test.get_by_teacher(teacher.id))
            }
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500