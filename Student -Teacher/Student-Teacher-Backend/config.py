# config.py - Configuration settings
import os
from datetime import timedelta
from dotenv import load_dotenv

load_dotenv()


class Config:
    # Flask Configuration
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'your-secret-key-change-this'

    # MongoDB Configuration
    MONGO_URI = os.environ.get('MONGO_URI') or 'mongodb+srv://kushduttsharma89_db_user:Hello123@cluster0.mrnymxj.mongodb.net/?retryWrites=true&w=majority&appName=Cluster0'

    # JWT Configuration
    JWT_SECRET_KEY = os.environ.get('JWT_SECRET_KEY') or 'jwt-secret-change-this'
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=1)
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(days=30)

    # Session Configuration
    PERMANENT_SESSION_LIFETIME = timedelta(hours=2)

    # Security
    SESSION_COOKIE_SECURE = False  # Set to True in production with HTTPS
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'

    # Application Settings
    BCRYPT_LOG_ROUNDS = 12

    # Pagination
    STUDENTS_PER_PAGE = 20
    MARKS_PER_PAGE = 50
    ATTENDANCE_PER_PAGE = 100


class DevelopmentConfig(Config):
    DEBUG = True
    MONGO_URI = os.environ.get('MONGO_URI')


class ProductionConfig(Config):
    DEBUG = False
    SESSION_COOKIE_SECURE = True
    MONGO_URI = os.environ.get('MONGO_URI')


class TestingConfig(Config):
    TESTING = True
    MONGO_URI = os.environ.get('MONGO_URI')


config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}