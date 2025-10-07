# models/test.py - Test model
from bson import ObjectId
from datetime import datetime
from database import get_db


class Test:
    def __init__(self, test_name, subject, class_name, section, total_marks, created_by, date_conducted=None, _id=None):
        self.id = str(_id) if _id else None
        self.test_name = test_name
        self.subject = subject
        self.class_name = class_name
        self.section = section
        self.total_marks = total_marks
        self.date_conducted = date_conducted or datetime.utcnow().date()
        self.created_by = str(created_by)  # Teacher ID
        self.created_at = datetime.utcnow()

    def to_dict(self):
        """Convert test object to dictionary"""
        return None

    @staticmethod
    def get_student_marks(student_id):
        """Get all marks for a student"""
        db = get_db()
        pipeline = [
            {'$match': {'student_id': ObjectId(student_id)}},
            {'$lookup': {
                'from': 'tests',
                'localField': 'test_id',
                'foreignField': '_id',
                'as': 'test_info'
            }},
            {'$unwind': '$test_info'},
            {'$sort': {'test_info.date_conducted': -1}}
        ]
        marks = db.marks.aggregate(pipeline)
        return [Marks.from_dict_with_test(mark) for mark in marks]

    @staticmethod
    def get_student_recent_marks(student_id, limit=5):
        """Get recent marks for a student"""
        db = get_db()
        pipeline = [
            {'$match': {'student_id': ObjectId(student_id)}},
            {'$lookup': {
                'from': 'tests',
                'localField': 'test_id',
                'foreignField': '_id',
                'as': 'test_info'
            }},
            {'$unwind': '$test_info'},
            {'$sort': {'test_info.date_conducted': -1}},
            {'$limit': limit}
        ]
        marks = db.marks.aggregate(pipeline)
        return [Marks.from_dict_with_test(mark) for mark in marks]

    @staticmethod
    def get_test_marks(test_id):
        """Get all marks for a specific test"""
        db = get_db()
        pipeline = [
            {'$match': {'test_id': ObjectId(test_id)}},
            {'$lookup': {
                'from': 'students',
                'localField': 'student_id',
                'foreignField': '_id',
                'as': 'student_info'
            }},
            {'$unwind': '$student_info'},
            {'$lookup': {
                'from': 'users',
                'localField': 'student_info.user_id',
                'foreignField': '_id',
                'as': 'user_info'
            }},
            {'$unwind': '$user_info'}
        ]
        marks = db.marks.aggregate(pipeline)
        return [Marks.from_dict_with_student(mark) for mark in marks]

    @staticmethod
    def from_dict(data):
        """Create Marks object from dictionary"""
        marks = Marks(
            student_id=data['student_id'],
            test_id=data['test_id'],
            marks_obtained=data['marks_obtained'],
            remarks=data.get('remarks', ''),
            updated_by=data.get('updated_by'),
            _id=data['_id']
        )
        marks.updated_at = data.get('updated_at', datetime.utcnow())
        return marks

    @staticmethod
    def from_dict_with_test(data):
        """Create Marks object from dictionary with test info"""
        marks = Marks.from_dict(data)
        marks.test_info = data.get('test_info')
        return marks

    @staticmethod
    def from_dict_with_student(data):
        """Create Marks object from dictionary with student info"""
        marks = Marks.from_dict(data)
        marks.student_info = data.get('student_info')
        marks.user_info = data.get('user_info')
        return marks

    def get_percentage(self):
        """Calculate percentage if test info is available"""
        if hasattr(self, 'test_info') and self.test_info:
            total_marks = self.test_info.get('total_marks', 0)
            if total_marks > 0:
                return (self.marks_obtained / total_marks) * 100
        return 0

    def delete(self):
        """Delete marks from database"""
        if self.id:
            db = get_db()
            db.marks.delete_one({'_id': ObjectId(self.id)})
            return True
        else:
            return False
        {
            '_id': ObjectId(self.id) if self.id else None,
            'test_name': self.test_name,
            'subject': self.subject,
            'class': self.class_name,
            'section': self.section,
            'total_marks': self.total_marks,
            'date_conducted': self.date_conducted,
            'created_by': ObjectId(self.created_by),
            'created_at': self.created_at
        }

    def save(self):
        """Save test to database"""
        db = get_db()
        test_data = self.to_dict()

        if self.id:
            test_data.pop('_id')
            db.tests.update_one(
                {'_id': ObjectId(self.id)},
                {'$set': test_data}
            )
        else:
            test_data.pop('_id')
            result = db.tests.insert_one(test_data)
            self.id = str(result.inserted_id)

        return self

    @staticmethod
    def get_by_id(test_id):
        """Get test by ID"""
        db = get_db()
        test_data = db.tests.find_one({'_id': ObjectId(test_id)})
        if test_data:
            return Test.from_dict(test_data)
        return None

    @staticmethod
    def get_by_class_section(class_name, section):
        """Get all tests for a class and section"""
        db = get_db()
        tests = db.tests.find({'class': class_name, 'section': section}).sort('date_conducted', -1)
        return [Test.from_dict(test) for test in tests]

    @staticmethod
    def get_by_teacher(teacher_id):
        """Get all tests created by a teacher"""
        db = get_db()
        tests = db.tests.find({'created_by': ObjectId(teacher_id)}).sort('date_conducted', -1)
        return [Test.from_dict(test) for test in tests]

    @staticmethod
    def from_dict(data):
        """Create Test object from dictionary"""
        test = Test(
            test_name=data['test_name'],
            subject=data['subject'],
            class_name=data['class'],
            section=data['section'],
            total_marks=data['total_marks'],
            created_by=data['created_by'],
            date_conducted=data.get('date_conducted'),
            _id=data['_id']
        )
        test.created_at = data.get('created_at', datetime.utcnow())
        return test


