# auth/routes.py - Authentication routes
from flask import Blueprint, request, jsonify
from flask_login import login_user, logout_user, login_required, current_user
from flask_bcrypt import generate_password_hash
from models.user import User
from models.student import Student
from models.teacher import Teacher
import re

auth_bp = Blueprint('auth', __name__)


def validate_email(email):
    """Validate email format"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None


def validate_password(password):
    """Validate password strength"""
    if len(password) < 6:
        return False, "Password must be at least 6 characters long"
    return True, ""


@auth_bp.route('/register', methods=['POST'])
def register():
    """Register a new user"""
    try:
        data = request.get_json()

        # Validate required fields
        required_fields = ['username', 'email', 'password', 'role', 'first_name', 'last_name']
        for field in required_fields:
            if not data.get(field):
                return jsonify({'error': f'{field} is required'}), 400

        # Validate email format
        if not validate_email(data['email']):
            return jsonify({'error': 'Invalid email format'}), 400

        # Validate password
        is_valid, message = validate_password(data['password'])
        if not is_valid:
            return jsonify({'error': message}), 400

        # Validate role
        if data['role'] not in ['student', 'teacher']:
            return jsonify({'error': 'Role must be either student or teacher'}), 400

        # Check if user already exists
        if User.get_by_username(data['username']):
            return jsonify({'error': 'Username already exists'}), 409
        if User.get_by_email(data['email']):
            return jsonify({'error': 'Email already exists'}), 409

        # Hash password before saving (if not handled in model)
        password_hash = generate_password_hash(data['password']).decode('utf-8')

        # Create user
        user = User(
            username=data['username'],
            email=data['email'].lower(),
            password=password_hash,
            role=data['role'],
            first_name=data['first_name'],
            last_name=data['last_name']
        )
        user.save()

        # Create role-specific record
        if data['role'] == 'student':
            student_data = data.get('student_data', {})
            student = Student(
                user_id=user.id,
                student_id=student_data.get('student_id', f"STU{str(user.id)[:6]}"),
                class_name=student_data.get('class', ''),
                section=student_data.get('section', '')
            )
            student.save()

        elif data['role'] == 'teacher':
            teacher_data = data.get('teacher_data', {})
            teacher = Teacher(
                user_id=user.id,
                teacher_id=teacher_data.get('teacher_id', f"TCH{str(user.id)[:6]}"),
                subjects=teacher_data.get('subjects', []),
                classes_assigned=teacher_data.get('classes_assigned', [])
            )
            teacher.save()

        return jsonify({
            'message': 'User registered successfully',
            'user': {
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'role': user.role,
                'first_name': user.first_name,
                'last_name': user.last_name
            }
        }), 201

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@auth_bp.route('/login', methods=['POST'])
def login():
    """Login user"""
    try:
        data = request.get_json()

        if not data.get('username') or not data.get('password'):
            return jsonify({'error': 'Username and password are required'}), 400

        user = User.get_by_username(data['username'])
        if not user or not user.check_password(data['password']):
            print(user.check_password(data['password']))
            return jsonify({'error': 'Invalid username or password'}), 401

        if not user.is_active:
            return jsonify({'error': 'Account is deactivated'}), 401

        login_user(user, remember=data.get('remember', False))
        user.update_last_login()

        # Get role-specific data
        role_data = {}
        if user.role == 'student':
            student = Student.get_by_user_id(user.id)
            if student:
                role_data = {
                    'student_id': student.student_id,
                    'class': student.class_name,
                    'section': student.section,
                    'pomodoro_settings': student.pomodoro_settings
                }
        elif user.role == 'teacher':
            teacher = Teacher.get_by_user_id(user.id)
            if teacher:
                role_data = {
                    'teacher_id': teacher.teacher_id,
                    'subjects': teacher.subjects,
                    'classes_assigned': teacher.classes_assigned
                }

        return jsonify({
            'user': {
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'role': user.role,
                'first_name': user.first_name,
                'last_name': user.last_name,
                'created_at': user.created_at.isoformat() if user.created_at else None,
                'last_login': user.last_login.isoformat() if user.last_login else None,
                **role_data
            }
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@auth_bp.route('/profile', methods=['PUT'])
@login_required
def update_profile():
    """Update current user profile"""
    try:
        data = request.get_json()
        user = current_user

        if 'first_name' in data:
            user.first_name = data['first_name']
        if 'last_name' in data:
            user.last_name = data['last_name']
        if 'email' in data:
            if not validate_email(data['email']):
                return jsonify({'error': 'Invalid email format'}), 400
            existing_user = User.get_by_email(data['email'])
            if existing_user and existing_user.id != user.id:
                return jsonify({'error': 'Email already exists'}), 409
            user.email = data['email'].lower()

        user.save()

        if user.role == 'student' and 'student_data' in data:
            student = Student.get_by_user_id(user.id)
            if student:
                student_data = data['student_data']
                if 'class' in student_data:
                    student.class_name = student_data['class']
                if 'section' in student_data:
                    student.section = student_data['section']
                if 'pomodoro_settings' in student_data:
                    student.update_pomodoro_settings(student_data['pomodoro_settings'])
                student.save()

        elif user.role == 'teacher' and 'teacher_data' in data:
            teacher = Teacher.get_by_user_id(user.id)
            if teacher:
                teacher_data = data['teacher_data']
                if 'subjects' in teacher_data:
                    teacher.subjects = teacher_data['subjects']
                if 'classes_assigned' in teacher_data:
                    teacher.classes_assigned = teacher_data['classes_assigned']
                teacher.save()

        return jsonify({'message': 'Profile updated successfully'}), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@auth_bp.route('/change-password', methods=['PUT'])
@login_required
def change_password():
    """Change user password"""
    try:
        data = request.get_json()

        if not data.get('current_password') or not data.get('new_password'):
            return jsonify({'error': 'Current password and new password are required'}), 400

        user = current_user

        if not user.check_password(data['current_password']):
            return jsonify({'error': 'Current password is incorrect'}), 401

        is_valid, message = validate_password(data['new_password'])
        if not is_valid:
            return jsonify({'error': message}), 400

        user.password_hash = generate_password_hash(data['new_password']).decode('utf-8')
        user.save()

        return jsonify({'message': 'Password changed successfully'}), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@auth_bp.route('/check-auth', methods=['GET'])
def check_auth():
    """Check if user is authenticated"""
    try:
        if current_user.is_authenticated:
            return jsonify({
                'authenticated': True,
                'user': {
                    'id': current_user.id,
                    'username': current_user.username,
                    'role': current_user.role,
                    'first_name': current_user.first_name,
                    'last_name': current_user.last_name
                }
            }), 200
        else:
            return jsonify({'authenticated': False}), 401
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@auth_bp.route('/logout', methods=['POST'])
@login_required
def logout():
    """Logout user"""
    try:
        logout_user()
        return jsonify({'message': 'Logout successful'}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@auth_bp.route('/profile', methods=['GET'])
@login_required
def get_profile():
    """Get current user profile"""
    try:
        user = current_user

        role_data = {}
        if user.role == 'student':
            student = Student.get_by_user_id(user.id)
            if student:
                role_data = {
                    'student_id': student.student_id,
                    'class': student.class_name,
                    'section': student.section,
                    'pomodoro_settings': student.pomodoro_settings,
                    'admission_date': student.admission_date.isoformat() if student.admission_date else None
                }
        elif user.role == 'teacher':
            teacher = Teacher.get_by_user_id(user.id)
            if teacher:
                role_data = {
                    'teacher_id': teacher.teacher_id,
                    'subjects': teacher.subjects,
                    'classes_assigned': teacher.classes_assigned
                }

        return jsonify({
            'user': {
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'role': user.role,
                'first_name': user.first_name,
                'last_name': user.last_name,
                'created_at': user.created_at.isoformat() if user.created_at else None,
                'last_login': user.last_login.isoformat() if user.last_login else None,
                **role_data
            }
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500
