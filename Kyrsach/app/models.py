"""Модели базы данных."""
from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from app import db


class User(UserMixin, db.Model):
    """Пользователь системы."""
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(256))  # None = нет доступа к входу
    role = db.Column(db.String(30), nullable=False)  # admin, staff, teacher, student
    department = db.Column(db.String(100))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    requests = db.relationship('Request', backref='author', lazy='dynamic', foreign_keys='Request.author_id')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return self.password_hash and check_password_hash(self.password_hash, password)

    @property
    def is_admin(self):
        return self.role == 'admin'

    def __repr__(self):
        return f'<User {self.full_name}>'


class RequestType(db.Model):
    """Тип заявки."""
    __tablename__ = 'request_types'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    requests = db.relationship('Request', backref='type', lazy='dynamic')

    def __repr__(self):
        return f'<RequestType {self.name}>'


class RequestStatus(db.Model):
    """Статус заявки."""
    __tablename__ = 'request_statuses'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False)
    requests = db.relationship('Request', backref='status', lazy='dynamic')

    def __repr__(self):
        return f'<RequestStatus {self.name}>'


class Request(db.Model):
    """Заявка в учебный отдел."""
    __tablename__ = 'requests'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    author_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    type_id = db.Column(db.Integer, db.ForeignKey('request_types.id'), nullable=False)
    status_id = db.Column(db.Integer, db.ForeignKey('request_statuses.id'), default=1)
    priority = db.Column(db.String(20), default='medium')  # high, medium, low
    comment = db.Column(db.Text)  # комментарий администратора
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    @property
    def can_user_edit(self):
        """Заявку можно редактировать/отменить, пока статус «Новая»."""
        return self.status.name == 'Новая'

    def __repr__(self):
        return f'<Request {self.title}>'
