# models/attendance.py - Attendance model
from bson import ObjectId
from datetime import datetime, date
from database import get_db


class Attendance:
    def __init__(self, student_id, date_marked, status, marked_by, class_name, section, _id=None):
        self.id = str(_id) if _id else None
        self.student_id = str(student_id)
        self.date_marked = date_marked if isinstance(date_marked, date) else datetime.strptime(date_marked,
                                                                                               '%Y-%m-%d').date()
        self.status = status  # 'present', 'absent', 'late'
        self.marked_by = str(marked_by)  # Teacher ID
        self.marked_at = datetime.utcnow()
        self.class_name = class_name
        self.section = section

    def to_dict(self):
        """Convert attendance object to dictionary"""
        return {
            '_id': ObjectId(self.id) if self.id else None,
            'student_id': ObjectId(self.student_id),
            'date': self.date_marked,
            'status': self.status,
            'marked_by': ObjectId(self.marked_by),
            'marked_at': self.marked_at,
            'class': self.class_name,
            'section': self.section
        }

    def save(self):
        """Save attendance to database"""
        db = get_db()
        attendance_data = self.to_dict()

        if self.id:
            attendance_data.pop('_id')
            db.attendance.update_one(
                {'_id': ObjectId(self.id)},
                {'$set': attendance_data}
            )
        else:
            attendance_data.pop('_id')
            # Use upsert to handle duplicate student-date combinations
            result = db.attendance.update_one(
                {
                    'student_id': ObjectId(self.student_id),
                    'date': self.date_marked
                },
                {'$set': attendance_data},
                upsert=True
            )
            if result.upserted_id:
                self.id = str(result.upserted_id)

        return self

    @staticmethod
    def get_by_student_date(student_id, date_marked):
        """Get attendance for a specific student and date"""
        db = get_db()
        if isinstance(date_marked, str):
            date_marked = datetime.strptime(date_marked, '%Y-%m-%d').date()

        attendance_data = db.attendance.find_one({
            'student_id': ObjectId(student_id),
            'date': date_marked
        })
        if attendance_data:
            return Attendance.from_dict(attendance_data)
        return None

    @staticmethod
    def get_student_attendance(student_id, start_date=None, end_date=None):
        """Get attendance records for a student within date range"""
        db = get_db()
        query = {'student_id': ObjectId(student_id)}

        if start_date or end_date:
            date_query = {}
            if start_date:
                if isinstance(start_date, str):
                    start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
                date_query['$gte'] = start_date
            if end_date:
                if isinstance(end_date, str):
                    end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
                date_query['$lte'] = end_date
            query['date'] = date_query

        attendance = db.attendance.find(query).sort('date', -1)
        return [Attendance.from_dict(record) for record in attendance]

    @staticmethod
    def get_class_attendance(class_name, section, date_marked):
        """Get attendance for entire class on a specific date"""
        db = get_db()
        if isinstance(date_marked, str):
            date_marked = datetime.strptime(date_marked, '%Y-%m-%d').date()

        pipeline = [
            {
                '$match': {
                    'class': class_name,
                    'section': section,
                    'date': date_marked
                }
            },
            {
                '$lookup': {
                    'from': 'students',
                    'localField': 'student_id',
                    'foreignField': '_id',
                    'as': 'student_info'
                }
            },
            {
                '$unwind': '$student_info'
            },
            {
                '$lookup': {
                    'from': 'users',
                    'localField': 'student_info.user_id',
                    'foreignField': '_id',
                    'as': 'user_info'
                }
            },
            {
                '$unwind': '$user_info'
            }
        ]

        attendance = db.attendance.aggregate(pipeline)
        return [Attendance.from_dict_with_student(record) for record in attendance]

    @staticmethod
    def get_attendance_percentage(student_id, start_date=None, end_date=None):
        """Calculate attendance percentage for a student"""
        db = get_db()
        query = {'student_id': ObjectId(student_id)}

        if start_date or end_date:
            date_query = {}
            if start_date:
                if isinstance(start_date, str):
                    start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
                date_query['$gte'] = start_date
            if end_date:
                if isinstance(end_date, str):
                    end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
                date_query['$lte'] = end_date
            query['date'] = date_query

        total_days = db.attendance.count_documents(query)
        present_days = db.attendance.count_documents({**query, 'status': {'$in': ['present', 'late']}})

        if total_days == 0:
            return 0

        return (present_days / total_days) * 100

    @staticmethod
    def mark_class_attendance(class_name, section, date_marked, attendance_data, marked_by):
        """Mark attendance for entire class"""
        db = get_db()
        if isinstance(date_marked, str):
            date_marked = datetime.strptime(date_marked, '%Y-%m-%d').date()

        operations = []
        for student_id, status in attendance_data.items():
            operations.append({
                'updateOne': {
                    'filter': {
                        'student_id': ObjectId(student_id),
                        'date': date_marked
                    },
                    'update': {
                        '$set': {
                            'student_id': ObjectId(student_id),
                            'date': date_marked,
                            'status': status,
                            'marked_by': ObjectId(marked_by),
                            'marked_at': datetime.utcnow(),
                            'class': class_name,
                            'section': section
                        }
                    },
                    'upsert': True
                }
            })

        if operations:
            db.attendance.bulk_write(operations)

        return True

    @staticmethod
    def from_dict(data):
        """Create Attendance object from dictionary"""
        attendance = Attendance(
            student_id=data['student_id'],
            date_marked=data['date'],
            status=data['status'],
            marked_by=data['marked_by'],
            class_name=data['class'],
            section=data['section'],
            _id=data['_id']
        )
        attendance.marked_at = data.get('marked_at', datetime.utcnow())
        return attendance

    @staticmethod
    def from_dict_with_student(data):
        """Create Attendance object from dictionary with student info"""
        attendance = Attendance.from_dict(data)
        attendance.student_info = data.get('student_info')
        attendance.user_info = data.get('user_info')
        return attendance

    @staticmethod
    def get_monthly_stats(student_id, year, month):
        """Get monthly attendance statistics"""
        db = get_db()
        start_date = date(year, month, 1)
        if month == 12:
            end_date = date(year + 1, 1, 1)
        else:
            end_date = date(year, month + 1, 1)

        pipeline = [
            {
                '$match': {
                    'student_id': ObjectId(student_id),
                    'date': {'$gte': start_date, '$lt': end_date}
                }
            },
            {
                '$group': {
                    '_id': '$status',
                    'count': {'$sum': 1}
                }
            }
        ]

        stats = db.attendance.aggregate(pipeline)
        result = {'present': 0, 'absent': 0, 'late': 0}

        for stat in stats:
            result[stat['_id']] = stat['count']

        total = sum(result.values())
        if total > 0:
            result['percentage'] = ((result['present'] + result['late']) / total) * 100
        else:
            result['percentage'] = 0

        return result

    def delete(self):
        """Delete attendance record from database"""
        if self.id:
            db = get_db()
            db.attendance.delete_one({'_id': ObjectId(self.id)})
            return True
        return False