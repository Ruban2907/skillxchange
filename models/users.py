from extension import db
from flask_login import UserMixin

class User(db.Model, UserMixin):
    __tablename__ = 'users'

    id              = db.Column(db.Integer, primary_key=True)
    name            = db.Column(db.String(100), nullable=False)
    username        = db.Column(db.String(100), unique=True, nullable=False)
    email           = db.Column(db.String(150), unique=True, nullable=False)
    password_hash   = db.Column(db.String(200), nullable=False)
    profile_picture = db.Column(db.String(200))  # filename or URL
    points          = db.Column(db.Integer, default=50, nullable=False)
    reset_token     = db.Column(db.String(100), unique=True, name='uq_user_reset_token')  # For password reset

    # Relationships
    courses_published = db.relationship('Course', backref='author', cascade='all, delete-orphan')
    purchases         = db.relationship('Purchase', backref='buyer', cascade='all, delete-orphan')
    reviews           = db.relationship('Review', backref='reviewer', cascade='all, delete-orphan')
