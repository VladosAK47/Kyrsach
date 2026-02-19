"""Маршруты приложения."""
from datetime import datetime, timedelta
from functools import wraps
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, logout_user, login_user, current_user
from app import db
from app.models import User, Request, RequestType, RequestStatus

bp = Blueprint('main', __name__)


def admin_required(f):
    """Доступ только для администратора."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin:
            flash('Доступ запрещён. Требуются права администратора.', 'error')
            return redirect(url_for('main.index'))
        return f(*args, **kwargs)
    return decorated


@bp.route('/login', methods=['GET', 'POST'])
def login():
    """Вход в систему."""
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        user = User.query.filter_by(email=email).first()
        if user and user.check_password(password):
            login_user(user)
            flash(f'Добро пожаловать, {user.full_name}!', 'success')
            next_page = request.args.get('next') or url_for('main.index')
            return redirect(next_page)
        flash('Неверный email или пароль', 'error')
    return render_template('login.html')


@bp.route('/logout')
@login_required
def logout():
    """Выход из системы."""
    logout_user()
    flash('Вы вышли из системы', 'info')
    return redirect(url_for('main.index'))


@bp.route('/')
def index():
    """Главная страница."""
    return render_template('index.html')


@bp.route('/requests')
@login_required
def requests_list():
    """Список заявок: для пользователя — только свои, для админа — все."""
    status_filter = request.args.get('status')
    type_filter = request.args.get('type')
    author_filter = request.args.get('author')
    date_from = request.args.get('date_from')
    date_to = request.args.get('date_to')

    query = Request.query.order_by(Request.created_at.desc())

    if not current_user.is_admin:
        query = query.filter(Request.author_id == current_user.id)
    else:
        if author_filter:
            query = query.filter(Request.author_id == author_filter)
        if date_from:
            try:
                d_from = datetime.strptime(date_from, '%Y-%m-%d')
                query = query.filter(Request.created_at >= d_from)
            except ValueError:
                pass
        if date_to:
            try:
                d_to = datetime.strptime(date_to, '%Y-%m-%d')
                query = query.filter(Request.created_at < d_to + timedelta(days=1))
            except ValueError:
                pass

    if status_filter:
        query = query.filter(Request.status_id == status_filter)
    if type_filter:
        query = query.filter(Request.type_id == type_filter)

    requests = query.all()
    types = RequestType.query.all()
    statuses = RequestStatus.query.all()
    users = User.query.order_by(User.full_name).all() if current_user.is_admin else []
    return render_template('requests.html', requests=requests, types=types, statuses=statuses, users=users)


@bp.route('/requests/<int:id>')
@login_required
def request_detail(id):
    """Детальная информация о заявке."""
    req = Request.query.get_or_404(id)
    if not current_user.is_admin and req.author_id != current_user.id:
        flash('Доступ запрещён', 'error')
        return redirect(url_for('main.requests_list'))
    return render_template('request_detail.html', request=req)


@bp.route('/requests/new', methods=['GET', 'POST'])
@login_required
def request_create():
    """Создание новой заявки."""
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        description = request.form.get('description', '').strip()
        type_id = request.form.get('type_id', type=int)
        priority = request.form.get('priority', 'medium')
        author_id = request.form.get('author_id', type=int) if current_user.is_admin else current_user.id

        if not title or not description:
            flash('Заполните заголовок и описание', 'error')
            return redirect(url_for('main.request_create'))

        author = User.query.get(author_id) if author_id else current_user
        if not author:
            flash('Ошибка: автор не найден', 'error')
            return redirect(url_for('main.request_create'))

        req = Request(title=title, description=description, author_id=author.id, type_id=type_id, priority=priority)
        db.session.add(req)
        db.session.commit()
        flash('Заявка успешно создана', 'success')
        return redirect(url_for('main.request_detail', id=req.id))

    users = User.query.order_by(User.full_name).all()
    types = RequestType.query.all()
    return render_template('request_form.html', users=users, types=types, is_admin=current_user.is_admin)


@bp.route('/requests/<int:id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def request_edit(id):
    """Редактирование заявки (для сотрудников)."""
    req = Request.query.get_or_404(id)
    if request.method == 'POST':
        new_status_id = request.form.get('status_id', type=int)
        comment = request.form.get('comment', '').strip()

        if new_status_id:
            req.status_id = new_status_id
        if comment:
            req.comment = comment

        db.session.commit()
        flash('Заявка обновлена', 'success')
        return redirect(url_for('main.request_detail', id=req.id))

    statuses = RequestStatus.query.all()
    return render_template('request_edit.html', request=req, statuses=statuses)


@bp.route('/requests/<int:id>/edit-user', methods=['GET', 'POST'])
@login_required
def request_user_edit(id):
    """Редактирование своей заявки (только если статус «Новая»)."""
    req = Request.query.get_or_404(id)
    if req.author_id != current_user.id:
        flash('Доступ запрещён', 'error')
        return redirect(url_for('main.requests_list'))
    if not req.can_user_edit:
        flash('Редактирование возможно только для заявок со статусом «Новая»', 'error')
        return redirect(url_for('main.request_detail', id=req.id))

    if request.method == 'POST':
        req.title = request.form.get('title', '').strip()
        req.description = request.form.get('description', '').strip()
        req.type_id = request.form.get('type_id', type=int)
        req.priority = request.form.get('priority', 'medium')
        if req.title and req.description:
            db.session.commit()
            flash('Заявка обновлена', 'success')
            return redirect(url_for('main.request_detail', id=req.id))
        flash('Заполните заголовок и описание', 'error')

    types = RequestType.query.all()
    return render_template('request_user_edit.html', request=req, types=types)


@bp.route('/requests/<int:id>/cancel', methods=['POST'])
@login_required
def request_cancel(id):
    """Отмена своей заявки (только если статус «Новая»)."""
    req = Request.query.get_or_404(id)
    if req.author_id != current_user.id:
        flash('Доступ запрещён', 'error')
        return redirect(url_for('main.requests_list'))
    if not req.can_user_edit:
        flash('Отменить можно только заявку со статусом «Новая»', 'error')
        return redirect(url_for('main.request_detail', id=req.id))
    db.session.delete(req)
    db.session.commit()
    flash('Заявка отменена', 'info')
    return redirect(url_for('main.requests_list'))


@bp.route('/requests/<int:id>/delete', methods=['POST'])
@login_required
def request_delete(id):
    """Удаление заявки (админ — любую, пользователь — только свою со статусом «Новая»)."""
    req = Request.query.get_or_404(id)
    if current_user.is_admin:
        db.session.delete(req)
        db.session.commit()
        flash('Заявка удалена', 'info')
    elif req.author_id == current_user.id and req.can_user_edit:
        db.session.delete(req)
        db.session.commit()
        flash('Заявка отменена', 'info')
    else:
        flash('Доступ запрещён', 'error')
    return redirect(url_for('main.requests_list'))


@bp.route('/users')
@login_required
@admin_required
def users_list():
    """Список пользователей."""
    users = User.query.order_by(User.full_name).all()
    return render_template('users.html', users=users)


@bp.route('/users/<int:id>/delete', methods=['POST'])
@login_required
@admin_required
def user_delete(id):
    """Удаление пользователя (только админ, нельзя удалить себя)."""
    user = User.query.get_or_404(id)
    if user.id == current_user.id:
        flash('Нельзя удалить свою учётную запись', 'error')
        return redirect(url_for('main.users_list'))
    Request.query.filter_by(author_id=user.id).delete()
    db.session.delete(user)
    db.session.commit()
    flash('Пользователь удалён', 'info')
    return redirect(url_for('main.users_list'))


@bp.route('/users/new', methods=['GET', 'POST'])
@login_required
@admin_required
def user_create():
    """Добавление пользователя."""
    if request.method == 'POST':
        full_name = request.form.get('full_name', '').strip()
        email = request.form.get('email', '').strip()
        role = request.form.get('role', 'student')
        department = request.form.get('department', '').strip()

        if not full_name or not email:
            flash('Заполните имя и email', 'error')
            return redirect(url_for('main.user_create'))

        if User.query.filter_by(email=email).first():
            flash('Пользователь с таким email уже существует', 'error')
            return redirect(url_for('main.user_create'))

        user = User(full_name=full_name, email=email, role=role, department=department)
        password = request.form.get('password', '').strip()
        if password:
            user.set_password(password)
        db.session.add(user)
        db.session.commit()
        flash('Пользователь добавлен', 'success')
        return redirect(url_for('main.users_list'))

    return render_template('user_form.html')


@bp.route('/reports')
@login_required
def reports():
    """Страница отчётов."""
    from sqlalchemy import func
    by_status = db.session.query(
        RequestStatus.name,
        func.count(Request.id).label('count')
    ).join(Request).group_by(RequestStatus.name).all()
    by_type = db.session.query(
        RequestType.name,
        func.count(Request.id).label('count')
    ).join(Request).group_by(RequestType.name).all()
    total = Request.query.count()

    # Заявки за текущий месяц
    now = datetime.utcnow()
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    per_month = Request.query.filter(Request.created_at >= month_start).count()

    # Список выполненных заявок (для пользователя — только свои)
    done_status = RequestStatus.query.filter_by(name='Выполнена').first()
    completed_requests = []
    if done_status:
        q = Request.query.filter_by(status_id=done_status.id)
        if not current_user.is_admin:
            q = q.filter(Request.author_id == current_user.id)
        completed_requests = q.order_by(Request.updated_at.desc()).all()

    return render_template('reports.html',
        by_status=by_status, by_type=by_type, total=total,
        per_month=per_month, completed_requests=completed_requests)
