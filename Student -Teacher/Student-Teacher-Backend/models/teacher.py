# models/teacher.py - Teacher model
from bson import ObjectId
from datetime import datetime
from database import get_db
from models.user import User
from models.student import Student


class Teacher:
    def __init__(self, user_id, teacher_id, subjects=None, classes_assigned=None, _id=None):
        self.id = str(_id) if _id else None
        self.user_id = str(user_id)
        self.teacher_id = teacher_id
        self.subjects = subjects or []
        self.classes_assigned = classes_assigned or []  # Format: ["10-A", "11-B"]

    def to_dict(self):
        """Convert teacher object to dictionary"""
        return {
            '_id': ObjectId(self.id) if self.id else None,
            'user_id': ObjectId(self.user_id),
            'teacher_id': self.teacher_id,
            'subjects': self.subjects,
            'classes_assigned': self.classes_assigned
        }

    def save(self):
        """Save teacher to database"""
        db = get_db()
        teacher_data = self.to_dict()

        if self.id:
            # Update existing teacher
            teacher_data.pop('_id')
            db.teachers.update_one(
                {'_id': ObjectId(self.id)},
                {'$set': teacher_data}
            )
        else:
            # Create new teacher
            teacher_data.pop('_id')
            result = db.teachers.insert_one(teacher_data)
            self.id = str(result.inserted_id)

        return self

    @staticmethod
    def get_by_id(teacher_id):
        """Get teacher by ID"""
        db = get_db()
        teacher_data = db.teachers.find_one({'_id': ObjectId(teacher_id)})
        if teacher_data:
            return Teacher.from_dict(teacher_data)
        return None

    @staticmethod
    def get_by_user_id(user_id):
        db = get_db()
        # handle both string and ObjectId
        if not isinstance(user_id, ObjectId):
            try:
                user_id = ObjectId(user_id)
            except Exception:
                return None
        teacher_data = db.teachers.find_one({'user_id': user_id})
        if teacher_data:
            return Teacher.from_dict(teacher_data)
        return None

    @staticmethod
    def get_by_teacher_id(teacher_id):
        """Get teacher by teacher ID"""
        db = get_db()
        teacher_data = db.teachers.find_one({'teacher_id': teacher_id})
        if teacher_data:
            return Teacher.from_dict(teacher_data)
        return None

    @staticmethod
    def from_dict(data):
        """Create Teacher object from dictionary"""
        teacher = Teacher(
            user_id=data['user_id'],
            teacher_id=data['teacher_id'],
            subjects=data.get('subjects', []),
            classes_assigned=data.get('classes_assigned', []),
            _id=data['_id']
        )
        return teacher

    def get_user(self):
        """Get associated user object"""
        return User.get_by_id(self.user_id)

    def get_assigned_students(self):
        """
        Return list of Student objects from this teacher's classes_assigned.
        Defensive: skip non-string or malformed entries like 'Class10' (no '-').
        """
        students = []

        # Ensure classes_assigned is iterable
        for class_section in (self.classes_assigned or []):
            # skip non-string entries
            if not isinstance(class_section, str):
                print(
                    f"Skipping non-string class_section value for teacher {getattr(self, 'id', None)}: {class_section}")
                continue

            # split only once (in case class names contain '-')
            parts = class_section.split('-', 1)
            if len(parts) != 2:
                print(f"Skipping invalid class_section value for teacher {getattr(self, 'id', None)}: {class_section}")
                continue

            class_name, section = parts[0].strip(), parts[1].strip()
            if not class_name or not section:
                print(f"Skipping empty part in class_section: {class_section}")
                continue

            try:
                # Student.get_by_class_section should return a list; if it returns None, treat as []
                students_in_class = Student.get_by_class_section(class_name, section) or []
                students.extend(students_in_class)
            except Exception as e:
                # don't crash: log and skip problematic class_section
                print(f"Error fetching students for {class_section}: {e}")
                continue

        return students

    def can_manage_class(self, class_name, section):
        """Check if teacher can manage specific class"""
        class_section = f"{class_name.strip()}-{section.strip()}"
        # Normalize stored values too
        normalized = [c.strip().replace(" ", "") for c in (self.classes_assigned or [])]
        return class_section.replace(" ", "") in normalized

    def add_class_assignment(self, class_name, section):
        """Add a new class assignment"""
        class_section = f"{class_name.strip()}-{section.strip()}"
        if class_section not in [c.strip() for c in self.classes_assigned]:
            self.classes_assigned.append(class_section)
            self.save()

    def remove_class_assignment(self, class_name, section):
        """Remove a class assignment"""
        class_section = f"{class_name}-{section}"
        if class_section in self.classes_assigned:
            self.classes_assigned.remove(class_section)
            self.save()

    def add_subject(self, subject):
        """Add a new subject"""
        if subject not in self.subjects:
            self.subjects.append(subject)
            self.save()

    def remove_subject(self, subject):
        """Remove a subject"""
        if subject in self.subjects:
            self.subjects.remove(subject)
            self.save()

    def delete(self):
        """Delete teacher from database"""
        if self.id:
            db = get_db()
            db.teachers.delete_one({'_id': ObjectId(self.id)})
            return True
        return False