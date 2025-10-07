# database.py - Database connection and initialization
from pymongo import MongoClient
from flask import current_app
from config import Config
import os

# Global MongoDB client and database instances
client = None
db = None


def init_db():
    """Initialize MongoDB connection"""
    global client, db

    try:
        mongo_uri = Config.MONGO_URI
        client = MongoClient(mongo_uri)

        # Extract database name from URI or use default
        db_name = 'student-teacher'
        db = client[db_name]

        # Test connection
        client.admin.command('ismaster')
        print(f"Connected to MongoDB: {db_name}")

        # Create indexes for better performance
        create_indexes()

    except Exception as e:
        print(f"Error connecting to MongoDB: {e}")
        raise


def create_indexes():
    """Create database indexes for better performance"""
    try:
        # Users collection indexes
        db.users.create_index("username", unique=True)
        db.users.create_index("email", unique=True)
        db.users.create_index([("role", 1)])

        # Students collection indexes
        db.students.create_index("student_id", unique=True)
        db.students.create_index([("user_id", 1)])
        db.students.create_index([("class", 1), ("section", 1)])

        # Teachers collection indexes
        db.teachers.create_index("teacher_id", unique=True)
        db.teachers.create_index([("user_id", 1)])

        # Tests collection indexes
        db.tests.create_index([("class", 1), ("section", 1), ("subject", 1)])
        db.tests.create_index([("created_by", 1)])
        db.tests.create_index([("date_conducted", -1)])

        # Marks collection indexes
        db.marks.create_index([("student_id", 1), ("test_id", 1)], unique=True)
        db.marks.create_index([("student_id", 1)])
        db.marks.create_index([("test_id", 1)])

        # Attendance collection indexes
        db.attendance.create_index([("student_id", 1), ("date", 1)], unique=True)
        db.attendance.create_index([("student_id", 1), ("date", -1)])
        db.attendance.create_index([("date", -1)])
        db.attendance.create_index([("class", 1), ("section", 1), ("date", -1)])

        # Pomodoro sessions collection indexes
        db.pomodoro_sessions.create_index([("student_id", 1), ("start_time", -1)])
        db.pomodoro_sessions.create_index([("student_id", 1), ("session_type", 1)])

        print("Database indexes created successfully")

    except Exception as e:
        print(f"Error creating indexes: {e}")


def get_db():
    """Get database instance"""
    global db
    if db is None:
        raise RuntimeError("Database not initialized")
    return db


def close_db():
    """Close database connection"""
    global client
    if client:
        client.close()
        print("MongoDB connection closed")