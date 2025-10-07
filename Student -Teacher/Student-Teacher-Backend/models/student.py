# models/student.py - Student model
from bson import ObjectId
from datetime import datetime
from database import get_db
from models.user import User


class Student:
    def __init__(self, user_id, student_id, class_name, section, admission_date=None, pomodoro_settings=None, _id=None):
        self.id = str(_id) if _id else None
        self.user_id = str(user_id)
        self.student_id = student_id
        self.class_name = class_name  # 'class' is a reserved keyword in Python
        self.section = section
        self.admission_date = admission_date or datetime.utcnow()
        self.pomodoro_settings = pomodoro_settings or {
            'work_duration': 25,  # minutes
            'break_duration': 5,
            'long_break_duration': 15,
            'sessions_before_long_break': 4
        }

    def to_dict(self):
        """Convert student object to dictionary"""
        return {
            '_id': ObjectId(self.id) if self.id else None,
            'user_id': ObjectId(self.user_id),
            'student_id': self.student_id,
            'class': self.class_name,
            'section': self.section,
            'admission_date': self.admission_date,
            'pomodoro_settings': self.pomodoro_settings
        }

    def save(self):
        """Save student to database"""
        db = get_db()
        student_data = self.to_dict()

        if self.id:
            # Update existing student
            student_data.pop('_id')
            db.students.update_one(
                {'_id': ObjectId(self.id)},
                {'$set': student_data}
            )
        else:
            # Create new student
            student_data.pop('_id')
            result = db.students.insert_one(student_data)
            self.id = str(result.inserted_id)

        return self

    @staticmethod
    def get_by_id(student_id):
        """Get student by ID"""
        db = get_db()
        student_data = db.students.find_one({'_id': ObjectId(student_id)})
        if student_data:
            return Student.from_dict(student_data)
        return None

    @staticmethod
    def get_by_user_id(user_id):
        """Get student by user ID"""
        db = get_db()
        student_data = db.students.find_one({'user_id': ObjectId(user_id)})
        if student_data:
            return Student.from_dict(student_data)
        return None

    @staticmethod
    def get_by_student_id(student_id):
        """Get student by student ID"""
        db = get_db()
        student_data = db.students.find_one({'student_id': student_id})
        if student_data:
            return Student.from_dict(student_data)
        return None

    @staticmethod
    def get_by_class_section(class_name, section):
        """Get all students by class and section"""
        db = get_db()
        students = db.students.find({'class': class_name, 'section': section})
        return [Student.from_dict(student) for student in students]

    @staticmethod
    def from_dict(data):
        """Create Student object from dictionary"""
        student = Student(
            user_id=data['user_id'],
            student_id=data['student_id'],
            class_name=data['class'],
            section=data['section'],
            admission_date=data.get('admission_date', datetime.utcnow()),
            pomodoro_settings=data.get('pomodoro_settings'),
            _id=data['_id']
        )
        return student

    def get_user(self):
        """Get associated user object"""
        return User.get_by_id(self.user_id)

    def update_pomodoro_settings(self, settings):
        """Update pomodoro settings"""
        self.pomodoro_settings.update(settings)
        self.save()

    def get_attendance_percentage(self, start_date=None, end_date=None):
        """Calculate attendance percentage"""
        from models.attendance import Attendance
        return Attendance.get_attendance_percentage(self.id, start_date, end_date)

    def get_recent_marks(self, limit=5):
        """Get recent test marks"""
        from models.marks import Marks
        return Marks.get_student_recent_marks(self.id, limit)

    def delete(self):
        """Delete student from database"""
        if self.id:
            db = get_db()
            db.students.delete_one({'_id': ObjectId(self.id)})
            return True
        return False