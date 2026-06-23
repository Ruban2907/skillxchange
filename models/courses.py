from extension import db
from datetime import datetime

class Course(db.Model):
    __tablename__ = 'courses'

    id               = db.Column(db.Integer, primary_key=True)
    title            = db.Column(db.String(150), nullable=False)
    description      = db.Column(db.Text, nullable=False)
    content          = db.Column(db.Text, nullable=False)
    thumbnail        = db.Column(db.String(200))  # filename or URL
    price            = db.Column(db.Integer, nullable=False)
    num_lectures     = db.Column(db.Integer)
    availability     = db.Column(db.Text, nullable=False)  # e.g., "Mon 2-4pm; Wed 5-6pm"
    meeting_platform = db.Column(db.String(50), default='zoom')  # zoom, jitsi, etc.
    meeting_link     = db.Column(db.String(300), nullable=False)  # live session URL
    created_at       = db.Column(db.DateTime, default=datetime.utcnow)
    is_active        = db.Column(db.Boolean, default=True, nullable=False)  # toggle visibility

    author_id        = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    purchases        = db.relationship('Purchase', backref='course', cascade='all, delete-orphan')
    reviews          = db.relationship('Review', backref='course', cascade='all, delete-orphan')

    @property
    def average_rating(self):
        """
        Returns average rating once there are 10 or more reviews. Else, returns None.
        """
        if len(self.reviews) < 10:
            return None
        total = sum(r.rating for r in self.reviews)
        return total / len(self.reviews)
