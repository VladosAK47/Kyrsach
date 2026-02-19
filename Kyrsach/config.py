"""Конфигурация приложения."""
import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    """Базовая конфигурация."""
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_DATABASE_URI = os.getenv(
        'DATABASE_URL',
        'postgresql://postgres:postgres@localhost:5432/edu_requests_db'
    )
