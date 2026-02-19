"""Создание БД и начальных данных."""
from sqlalchemy import text
from app import create_app, db
from app.models import User, RequestType, RequestStatus


def init_db():
    """Создание таблиц и заполнение справочников."""
    app = create_app()
    with app.app_context():
        db.create_all()
        # Добавить колонку password_hash, если её нет (миграция)
        try:
            db.session.execute(text(
                'ALTER TABLE users ADD COLUMN IF NOT EXISTS password_hash VARCHAR(256)'
            ))
            db.session.commit()
        except Exception:
            db.session.rollback()
        if RequestType.query.count() == 0:
            types = [
                RequestType(name='Справка', description='Заявка на получение справки'),
                RequestType(name='Пересдача', description='Заявка на пересдачу экзамена/зачёта'),
                RequestType(name='Материалы', description='Заявка на получение учебных материалов'),
                RequestType(name='Академический отпуск', description='Оформление академического отпуска'),
                RequestType(name='Перенос экзамена', description='Перенос даты экзамена'),
                RequestType(name='Дубликат документа', description='Получение дубликата документа'),
                RequestType(name='Зачёт книжка', description='Выдача или замена зачётной книжки'),
                RequestType(name='Другое', description='Прочие обращения'),
            ]
            for t in types:
                db.session.add(t)

        # Добавить «Пересдача» и «Материалы», если их нет
        for name, desc in [('Пересдача', 'Заявка на пересдачу'), ('Материалы', 'Учебные материалы')]:
            if not RequestType.query.filter_by(name=name).first():
                db.session.add(RequestType(name=name, description=desc))

        if RequestStatus.query.count() == 0:
            statuses = [
                RequestStatus(name='Новая'),
                RequestStatus(name='В работе'),
                RequestStatus(name='Выполнена'),
                RequestStatus(name='Отклонена'),
            ]
            for s in statuses:
                db.session.add(s)

        # Обновить «В обработке» → «В работе»
        old_status = RequestStatus.query.filter_by(name='В обработке').first()
        if old_status:
            old_status.name = 'В работе'

        # Добавить колонку priority, если её нет
        try:
            db.session.execute(text(
                'ALTER TABLE requests ADD COLUMN IF NOT EXISTS priority VARCHAR(20) DEFAULT \'medium\''
            ))
            db.session.commit()
        except Exception:
            db.session.rollback()

        if User.query.count() == 0:
            users = [
                User(full_name='Иванов Иван Иванович', email='ivanov@edu.ru', role='student', department='ИС-21'),
                User(full_name='Петрова Мария Сергеевна', email='petrova@edu.ru', role='student', department='ИС-22'),
                User(full_name='Сидоров Алексей', email='sidorov@edu.ru', role='teacher', department='Кафедра ИТ'),
                User(full_name='Козлова Анна', email='kozlova@edu.ru', role='staff', department='Учебный отдел'),
            ]
            for u in users:
                db.session.add(u)

        # Админ и пользователь для входа (создаются, если ещё нет)
        if not User.query.filter_by(email='admin@edu.ru').first():
            admin = User(full_name='Администратор', email='admin@edu.ru', role='admin', department='Учебный отдел')
            admin.set_password('admin123')
            db.session.add(admin)

        if not User.query.filter_by(email='user@edu.ru').first():
            user = User(full_name='Студент Петров', email='user@edu.ru', role='student', department='ИС-21')
            user.set_password('user123')
            db.session.add(user)

        db.session.commit()
        print('База данных инициализирована успешно.')


if __name__ == '__main__':
    init_db()
