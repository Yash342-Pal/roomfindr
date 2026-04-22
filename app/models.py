from app import db, login_manager
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id            = db.Column(db.Integer, primary_key=True)
    name          = db.Column(db.String(100), nullable=False)
    email         = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role          = db.Column(db.String(20), nullable=False)  # 'owner' or 'seeker'
    created_at    = db.Column(db.DateTime, default=datetime.utcnow)

    rooms         = db.relationship('Room', backref='owner', lazy=True)
    favorites     = db.relationship('Favorite', backref='user', lazy=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Room(db.Model):
    __tablename__ = 'rooms'
    id           = db.Column(db.Integer, primary_key=True)
    owner_id     = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    title        = db.Column(db.String(200), nullable=False)
    description  = db.Column(db.Text, nullable=False)
    price        = db.Column(db.Float, nullable=False)
    city         = db.Column(db.String(100), nullable=False)
    area         = db.Column(db.String(100), nullable=False)
    address      = db.Column(db.String(300), nullable=False)
    pincode      = db.Column(db.String(10), nullable=False)
    room_type    = db.Column(db.String(20), nullable=False)  # 'single' or 'shared'
    contact      = db.Column(db.String(50), nullable=False)
    image_path   = db.Column(db.String(300), default='default_room.jpg')
    is_available = db.Column(db.Boolean, default=True)
    lat          = db.Column(db.Float, nullable=True)
    lng          = db.Column(db.Float, nullable=True)
    created_at   = db.Column(db.DateTime, default=datetime.utcnow)

    favorites    = db.relationship('Favorite', backref='room', lazy=True)


class Favorite(db.Model):
    __tablename__ = 'favorites'
    id      = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    room_id = db.Column(db.Integer, db.ForeignKey('rooms.id'), nullable=False)
    __table_args__ = (db.UniqueConstraint('user_id', 'room_id'),)