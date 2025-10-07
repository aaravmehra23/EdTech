class Marks:
    def __init__(self, student_id, test_id, marks_obtained, remarks='', updated_by=None, _id=None):
        self.id = str(_id) if _id else None
        self.student_id = str(student_id)
        self.test_id = str(test_id)
        self.marks_obtained = marks_obtained
        self.remarks = remarks
        self.updated_by = str(updated_by) if updated_by else None
        self.updated_at = datetime.utcnow()

    def to_dict(self):
        """Convert marks object to dictionary"""
        return {
            '_id': ObjectId(self.id) if self.id else None,
            'student_id': ObjectId(self.student_id),
            'test_id': ObjectId(self.test_id),
            'marks_obtained': self.marks_obtained,
            'remarks': self.remarks,
            'updated_by': ObjectId(self.updated_by) if self.updated_by else None,
            'updated_at': self.updated_at
        }

    def save(self):
        """Save marks to database"""
        db = get_db()
        marks_data = self.to_dict()

        if self.id:
            marks_data.pop('_id')
            db.marks.update_one(
                {'_id': ObjectId(self.id)},
                {'$set': marks_data}
            )
        else:
            marks_data.pop('_id')
            # Use upsert to handle duplicate student-test combinations
            result = db.marks.update_one(
                {'student_id': ObjectId(self.student_id), 'test_id': ObjectId(self.test_id)},
                {'$set': marks_data},
                upsert=True
            )
            if result.upserted_id:
                self.id = str(result.upserted_id)

        return self

    @staticmethod
    def get_by_student_test(student_id, test_id):
        """Get marks for a specific student and test"""
        db = get_db()
        marks_data = db.marks.find_one({
            'student_id': ObjectId(student_id),
            'test_id': ObjectId(test_id)
        })
        if marks_data:
            return Marks.from_dict(marks_data)
        return