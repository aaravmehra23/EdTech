# models/pomodoro.py - Pomodoro session model
from bson import ObjectId
from datetime import datetime, timedelta
from database import get_db


class PomodoroSession:
    def __init__(self, student_id, session_type, start_time=None, end_time=None, completed=False, notes='', _id=None):
        self.id = str(_id) if _id else None
        self.student_id = str(student_id)
        self.start_time = start_time or datetime.utcnow()
        self.end_time = end_time
        self.session_type = session_type  # 'work', 'short_break', 'long_break'
        self.completed = completed
        self.notes = notes

    def to_dict(self):
        """Convert pomodoro session object to dictionary"""
        return {
            '_id': ObjectId(self.id) if self.id else None,
            'student_id': ObjectId(self.student_id),
            'start_time': self.start_time,
            'end_time': self.end_time,
            'session_type': self.session_type,
            'completed': self.completed,
            'notes': self.notes
        }

    def save(self):
        """Save pomodoro session to database"""
        db = get_db()
        session_data = self.to_dict()

        if self.id:
            session_data.pop('_id')
            db.pomodoro_sessions.update_one(
                {'_id': ObjectId(self.id)},
                {'$set': session_data}
            )
        else:
            session_data.pop('_id')
            result = db.pomodoro_sessions.insert_one(session_data)
            self.id = str(result.inserted_id)

        return self

    def complete_session(self, notes=''):
        """Mark session as completed"""
        self.end_time = datetime.utcnow()
        self.completed = True
        if notes:
            self.notes = notes
        self.save()

    def get_duration(self):
        """Get session duration in minutes"""
        if self.end_time and self.start_time:
            duration = self.end_time - self.start_time
            return duration.total_seconds() / 60
        return 0

    @staticmethod
    def get_by_id(session_id):
        """Get pomodoro session by ID"""
        db = get_db()
        session_data = db.pomodoro_sessions.find_one({'_id': ObjectId(session_id)})
        if session_data:
            return PomodoroSession.from_dict(session_data)
        return None

    @staticmethod
    def get_active_session(student_id):
        """Get active (incomplete) session for student"""
        db = get_db()
        session_data = db.pomodoro_sessions.find_one({
            'student_id': ObjectId(student_id),
            'completed': False
        })
        if session_data:
            return PomodoroSession.from_dict(session_data)
        return None

    @staticmethod
    def get_student_sessions(student_id, start_date=None, end_date=None, limit=None):
        """Get pomodoro sessions for a student"""
        db = get_db()
        query = {'student_id': ObjectId(student_id)}

        if start_date or end_date:
            time_query = {}
            if start_date:
                if isinstance(start_date, str):
                    start_date = datetime.strptime(start_date, '%Y-%m-%d')
                time_query['$gte'] = start_date
            if end_date:
                if isinstance(end_date, str):
                    end_date = datetime.strptime(end_date, '%Y-%m-%d') + timedelta(days=1)
                time_query['$lt'] = end_date
            query['start_time'] = time_query

        cursor = db.pomodoro_sessions.find(query).sort('start_time', -1)
        if limit:
            cursor = cursor.limit(limit)

        return [PomodoroSession.from_dict(session) for session in cursor]

    @staticmethod
    def get_today_sessions(student_id):
        """Get today's pomodoro sessions for student"""
        today = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        tomorrow = today + timedelta(days=1)

        return PomodoroSession.get_student_sessions(
            student_id,
            start_date=today,
            end_date=tomorrow
        )

    @staticmethod
    def get_session_stats(student_id, start_date=None, end_date=None):
        """Get pomodoro session statistics for student"""
        db = get_db()
        match_query = {
            'student_id': ObjectId(student_id),
            'completed': True
        }

        if start_date or end_date:
            time_query = {}
            if start_date:
                if isinstance(start_date, str):
                    start_date = datetime.strptime(start_date, '%Y-%m-%d')
                time_query['$gte'] = start_date
            if end_date:
                if isinstance(end_date, str):
                    end_date = datetime.strptime(end_date, '%Y-%m-%d') + timedelta(days=1)
                time_query['$lt'] = end_date
            match_query['start_time'] = time_query

        pipeline = [
            {'$match': match_query},
            {
                '$group': {
                    '_id': '$session_type',
                    'count': {'$sum': 1},
                    'total_duration': {
                        '$sum': {
                            '$divide': [
                                {'$subtract': ['$end_time', '$start_time']},
                                1000 * 60  # Convert to minutes
                            ]
                        }
                    }
                }
            }
        ]

        stats = db.pomodoro_sessions.aggregate(pipeline)
        result = {
            'work': {'count': 0, 'duration': 0},
            'short_break': {'count': 0, 'duration': 0},
            'long_break': {'count': 0, 'duration': 0}
        }

        for stat in stats:
            session_type = stat['_id']
            if session_type in result:
                result[session_type] = {
                    'count': stat['count'],
                    'duration': round(stat['total_duration'], 2)
                }

        # Calculate totals
        result['total_sessions'] = sum(s['count'] for s in result.values())
        result['total_duration'] = sum(s['duration'] for s in result.values())

        return result

    @staticmethod
    def get_weekly_stats(student_id):
        """Get weekly pomodoro statistics"""
        today = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        week_start = today - timedelta(days=today.weekday())  # Monday

        return PomodoroSession.get_session_stats(
            student_id,
            start_date=week_start,
            end_date=today + timedelta(days=1)
        )

    @staticmethod
    def get_monthly_stats(student_id, year=None, month=None):
        """Get monthly pomodoro statistics"""
        if not year or not month:
            now = datetime.utcnow()
            year = now.year
            month = now.month

        start_date = datetime(year, month, 1)
        if month == 12:
            end_date = datetime(year + 1, 1, 1)
        else:
            end_date = datetime(year, month + 1, 1)

        return PomodoroSession.get_session_stats(
            student_id,
            start_date=start_date,
            end_date=end_date
        )

    @staticmethod
    def from_dict(data):
        """Create PomodoroSession object from dictionary"""
        session = PomodoroSession(
            student_id=data['student_id'],
            session_type=data['session_type'],
            start_time=data['start_time'],
            end_time=data.get('end_time'),
            completed=data.get('completed', False),
            notes=data.get('notes', ''),
            _id=data['_id']
        )
        return session

    def delete(self):
        """Delete pomodoro session from database"""
        if self.id:
            db = get_db()
            db.pomodoro_sessions.delete_one({'_id': ObjectId(self.id)})
            return True
        return False