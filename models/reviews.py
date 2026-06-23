from extension import db
from datetime import datetime

class Review(db.Model):
    __tablename__ = 'reviews'

    id          = db.Column(db.Integer, primary_key=True)
    purchase_id = db.Column(db.Integer, db.ForeignKey('purchases.id'), nullable=False)
    user_id     = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    course_id   = db.Column(db.Integer, db.ForeignKey('courses.id'), nullable=False)
    rating      = db.Column(db.Integer, nullable=False)  # 1-5 stars
    text        = db.Column(db.Text)  # optional review
    created_at  = db.Column(db.DateTime, default=datetime.utcnow)

    # Backrefs handled in User and Course
