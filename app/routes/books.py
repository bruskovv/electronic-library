import hashlib
import os
from flask import Blueprint, render_template, redirect, url_for, request, flash, current_app, abort
from flask_login import login_required, current_user
from functools import wraps
from ..models import Book, Genre, Cover, db
import bleach
import markdown

bp = Blueprint('books', __name__, url_prefix='/books')

ALLOWED_TAGS = list(bleach.sanitizer.ALLOWED_TAGS) + [
    'p', 'br', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6',
    'pre', 'code', 'blockquote', 'ul', 'ol', 'li',
    'strong', 'em', 'a', 'img'
]
ALLOWED_ATTRS = {**bleach.sanitizer.ALLOWED_ATTRIBUTES, 'a': ['href', 'title'], 'img': ['src', 'alt']}

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated:
            flash('Для выполнения данного действия необходимо пройти процедуру аутентификации', 'warning')
            return redirect(url_for('auth.login', next=request.url))
        if not current_user.is_admin():
            flash('У вас недостаточно прав для выполнения данного действия', 'danger')
            return redirect(url_for('main.index'))
        return f(*args, **kwargs)
    return decorated

def admin_or_moderator_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated:
            flash('Для выполнения данного действия необходимо пройти процедуру аутентификации', 'warning')
            return redirect(url_for('auth.login', next=request.url))
        if not (current_user.is_admin() or current_user.is_moderator()):
            flash('У вас недостаточно прав для выполнения данного действия', 'danger')
            return redirect(url_for('main.index'))
        return f(*args, **kwargs)
    return decorated

@bp.route('/<int:book_id>')
def view(book_id):
    book = Book.query.get_or_404(book_id)
    description_html = bleach.clean(
        markdown.markdown(book.description, extensions=['fenced_code', 'tables']),
        tags=ALLOWED_TAGS, attributes=ALLOWED_ATTRS
    )
    user_review = None
    if current_user.is_authenticated:
        from ..models import Review
        user_review = Review.query.filter_by(book_id=book_id, user_id=current_user.id).first()
    user_collections = []
    if current_user.is_authenticated:
        from ..models import Collection
        user_collections = Collection.query.filter_by(user_id=current_user.id).all()
    return render_template('books/view.html', book=book, description_html=description_html,
                           user_review=user_review, user_collections=user_collections)

@bp.route('/add', methods=['GET', 'POST'])
@admin_required
def add():
    genres = Genre.query.order_by(Genre.name).all()
    if request.method == 'POST':
        try:
            title = request.form.get('title', '').strip()
            description = bleach.clean(request.form.get('description', ''), tags=ALLOWED_TAGS, attributes=ALLOWED_ATTRS)
            year = int(request.form.get('year', 0))
            publisher = request.form.get('publisher', '').strip()
            author = request.form.get('author', '').strip()
            pages = int(request.form.get('pages', 0))
            genre_ids = request.form.getlist('genres')
            cover_file = request.files.get('cover')

            if not all([title, description, year, publisher, author, pages]):
                raise ValueError('Заполните все обязательные поля')
            if not cover_file or cover_file.filename == '':
                raise ValueError('Загрузите обложку книги')

            book = Book(title=title, description=description, year=year,
                        publisher=publisher, author=author, pages=pages)
            for gid in genre_ids:
                g = Genre.query.get(int(gid))
                if g:
                    book.genres.append(g)

            db.session.add(book)
            db.session.flush()

            file_data = cover_file.read()
            md5 = hashlib.md5(file_data).hexdigest()
            existing_cover = Cover.query.filter_by(md5_hash=md5).first()
            if existing_cover:
                new_cover = Cover(filename=existing_cover.filename, mime_type=existing_cover.mime_type,
                                  md5_hash=md5, book_id=book.id)
                db.session.add(new_cover)
            else:
                ext = os.path.splitext(cover_file.filename)[1].lower()
                db.session.flush()
                filename = f"{book.id}{ext}"
                filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
                with open(filepath, 'wb') as f:
                    f.write(file_data)
                new_cover = Cover(filename=filename, mime_type=cover_file.mimetype,
                                  md5_hash=md5, book_id=book.id)
                db.session.add(new_cover)

            db.session.commit()
            flash('Книга успешно добавлена!', 'success')
            return redirect(url_for('books.view', book_id=book.id))
        except Exception as e:
            db.session.rollback()
            flash(f'При сохранении данных возникла ошибка. Проверьте корректность введённых данных.', 'danger')
    return render_template('books/form.html', genres=genres, book=None, is_edit=False)

@bp.route('/<int:book_id>/edit', methods=['GET', 'POST'])
@admin_or_moderator_required
def edit(book_id):
    book = Book.query.get_or_404(book_id)
    genres = Genre.query.order_by(Genre.name).all()
    if request.method == 'POST':
        try:
            book.title = request.form.get('title', '').strip()
            book.description = bleach.clean(request.form.get('description', ''), tags=ALLOWED_TAGS, attributes=ALLOWED_ATTRS)
            book.year = int(request.form.get('year', 0))
            book.publisher = request.form.get('publisher', '').strip()
            book.author = request.form.get('author', '').strip()
            book.pages = int(request.form.get('pages', 0))
            genre_ids = request.form.getlist('genres')
            book.genres = []
            for gid in genre_ids:
                g = Genre.query.get(int(gid))
                if g:
                    book.genres.append(g)
            db.session.commit()
            flash('Книга успешно обновлена!', 'success')
            return redirect(url_for('books.view', book_id=book.id))
        except Exception as e:
            db.session.rollback()
            flash('При сохранении данных возникла ошибка. Проверьте корректность введённых данных.', 'danger')
    return render_template('books/form.html', genres=genres, book=book, is_edit=True)

@bp.route('/<int:book_id>/delete', methods=['POST'])
@admin_required
def delete(book_id):
    book = Book.query.get_or_404(book_id)
    try:
        cover = book.cover
        if cover:
            filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], cover.filename)
            if os.path.exists(filepath):
                other_cover = Cover.query.filter(Cover.md5_hash == cover.md5_hash, Cover.id != cover.id).first()
                if not other_cover:
                    os.remove(filepath)
        title = book.title
        db.session.delete(book)
        db.session.commit()
        flash(f'Книга «{title}» успешно удалена.', 'success')
    except Exception as e:
        db.session.rollback()
        flash('Ошибка при удалении книги.', 'danger')
    return redirect(url_for('main.index'))
