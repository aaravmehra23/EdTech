# models/user.py - User model with Flask-Login integration
from flask_login import UserMixin
from flask_bcrypt import generate_password_hash, check_password_hash
from bson import ObjectId
from datetime import datetime
from database import get_db

class User(UserMixin):
    def __init__(self, username, email, password, role, first_name, last_name, _id=None):
        self.id = str(_id) if _id else None
        self.username = username
        self.email = email
        self.password_hash = generate_password_hash(password).decode('utf-8') if password else None
        self.role = role  # 'student' or 'teacher'
        self.first_name = first_name
        self.last_name = last_name
        self.created_at = datetime.utcnow()
        self.last_login = None
        self.active = 'active'

    @property
    def is_active(self):
        return self.active == 'active'

    def get_id(self):
        """Required by Flask-Login"""
        return str(self.id)

    def check_password(self, password):
        """Check if provided password matches the hash"""
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        """Convert user object to dictionary"""
        return {
            '_id': ObjectId(self.id) if self.id else None,
            'username': self.username,
            'email': self.email,
            'password_hash': self.password_hash,
            'role': self.role,
            'first_name': self.first_name,
            'last_name': self.last_name,
            'created_at': self.created_at,
            'last_login': self.last_login,
            'active': self.active
        }

    def save(self):
        """Save user to database"""
        db = get_db()
        user_data = self.to_dict()

        if self.id:
            # Update existing user
            user_data.pop('_id')
            db.users.update_one(
                {'_id': ObjectId(self.id)},
                {'$set': user_data}
            )
        else:
            # Create new user
            user_data.pop('_id')
            result = db.users.insert_one(user_data)
            self.id = str(result.inserted_id)

        return self

    def update_last_login(self):
        """Update last login timestamp"""
        db = get_db()
        self.last_login = datetime.utcnow()
        db.users.update_one(
            {'_id': ObjectId(self.id)},
            {'$set': {'last_login': self.last_login}}
        )

    @staticmethod
    def get_by_id(user_id):
        """Get user by ID"""
        try:
            db = get_db()
            user_data = db.users.find_one({'_id': ObjectId(user_id)})
            if user_data:
                return User.from_dict(user_data)
            return None
        except:
            return None

    @staticmethod
    def get_by_username(username):
        """Get user by username"""
        db = get_db()
        user_data = db.users.find_one({'username': username})
        if user_data:
            return User.from_dict(user_data)
        return None

    @staticmethod
    def get_by_email(email):
        """Get user by email"""
        db = get_db()
        user_data = db.users.find_one({'email': email})
        if user_data:
            return User.from_dict(user_data)
        return None

    @staticmethod
    def from_dict(data):
        """Create User object from dictionary"""
        user = User(
            username=data['username'],
            email=data['email'],
            password=None,  # Don't pass password, use existing hash
            role=data['role'],
            first_name=data['first_name'],
            last_name=data['last_name'],
            _id=data['_id']
        )
        # user.password_hash = data['password_hash']
        user.password_hash = data.get('password_hash') or data.get('password')
        user.created_at = data.get('created_at', datetime.utcnow())
        user.last_login = data.get('last_login')
        user.active = data.get('active', True)
        return user

    @staticmethod
    def get_all_by_role(role, page=1, per_page=20):
        """Get all users by role with pagination"""
        db = get_db()
        skip = (page - 1) * per_page
        users = db.users.find({'role': role}).skip(skip).limit(per_page)
        return [User.from_dict(user) for user in users]

    def delete(self):
        """Delete user from database"""
        if self.id:
            db = get_db()
            db.users.delete_one({'_id': ObjectId(self.id)})
            return True
        return False


