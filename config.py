import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or  'my-secret-key-123'
    SQLALCHEMY_DATABASE_URI = 'sqlite:///roomfindr.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'app', 'static', 'uploads')
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # 5MB max upload
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp'}