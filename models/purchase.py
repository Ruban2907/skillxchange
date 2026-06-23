from extension import db
from datetime import datetime

class Purchase(db.Model):
    __tablename__ = 'purchases'

    id                 = db.Column(db.Integer, primary_key=True)
    buyer_id           = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    course_id          = db.Column(db.Integer, db.ForeignKey('courses.id'), nullable=False)
    timestamp          = db.Column(db.DateTime, default=datetime.utcnow)
    completed_lectures = db.Column(db.Integer, default=0, nullable=False)
    reviewed           = db.Column(db.Boolean, default=False, nullable=False)
  