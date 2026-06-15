from flask import Blueprint, render_template, redirect, url_for, request, flash, jsonify
from flask_login import login_required, current_user
from ..models import Collection, Book, db
from functools import wraps

bp = Blueprint('collections', __name__, url_prefix='/collections')

def user_role_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated:
            flash('Для выполнения данного действия необходимо пройти процедуру аутентификации', 'warning')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated

@bp.route('/')
@login_required
def index():
    collections = Collection.query.filter_by(user_id=current_user.id).all()
    return render_template('collections/index.html', collections=collections)

@bp.route('/create', methods=['POST'])
@login_required
def create():
    name = request.form.get('name', '').strip()
    if not name:
        flash('Название подборки не может быть пустым.', 'danger')
        return redirect(url_for('collections.index'))
    try:
        col = Collection(name=name, user_id=current_user.id)
        db.session.add(col)
        db.session.commit()
        flash(f'Подборка «{name}» успешно создана!', 'success')
    except Exception:
        db.session.rollback()
        flash('Ошибка при создании подборки.', 'danger')
    return redirect(url_for('collections.index'))

@bp.route('/<int:col_id>')
@login_required
def view(col_id):
    col = Collection.query.filter_by(id=col_id, user_id=current_user.id).first_or_404()
    return render_template('collections/view.html', collection=col)

@bp.route('/add_book', methods=['POST'])
@login_required
def add_book():
    book_id = request.form.get('book_id', type=int)
    col_id = request.form.get('collection_id', type=int)
    book = Book.query.get_or_404(book_id)
    col = Collection.query.filter_by(id=col_id, user_id=current_user.id).first_or_404()
    try:
        if book not in col.books:
            col.books.append(book)
            db.session.commit()
            flash(f'Книга «{book.title}» добавлена в подборку «{col.name}»!', 'success')
        else:
            flash('Эта книга уже есть в выбранной подборке.', 'info')
    except Exception:
        db.session.rollback()
        flash('Ошибка при добавлении книги в подборку.', 'danger')
    return redirect(url_for('books.view', book_id=book_id))
