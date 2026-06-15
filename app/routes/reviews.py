import bleach
import markdown
from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_required, current_user
from ..models import Review, Book, db

bp = Blueprint('reviews', __name__, url_prefix='/reviews')

ALLOWED_TAGS = list(bleach.sanitizer.ALLOWED_TAGS) + [
    'p', 'br', 'h1', 'h2', 'h3', 'ul', 'ol', 'li', 'strong', 'em', 'code', 'pre', 'blockquote'
]

RATING_LABELS = {5: 'Отлично', 4: 'Хорошо', 3: 'Удовлетворительно', 2: 'Неудовлетворительно', 1: 'Плохо', 0: 'Ужасно'}

@bp.route('/add/<int:book_id>', methods=['GET', 'POST'])
@login_required
def add(book_id):
    book = Book.query.get_or_404(book_id)
    existing = Review.query.filter_by(book_id=book_id, user_id=current_user.id).first()
    if existing:
        flash('Вы уже оставляли рецензию на эту книгу.', 'info')
        return redirect(url_for('books.view', book_id=book_id))
    if request.method == 'POST':
        try:
            rating = int(request.form.get('rating', 5))
            text = bleach.clean(request.form.get('text', ''), tags=ALLOWED_TAGS, attributes=bleach.sanitizer.ALLOWED_ATTRIBUTES)
            if not text.strip():
                raise ValueError('Текст рецензии не может быть пустым')
            review = Review(book_id=book_id, user_id=current_user.id, rating=rating, text=text)
            db.session.add(review)
            db.session.commit()
            flash('Рецензия успешно добавлена!', 'success')
            return redirect(url_for('books.view', book_id=book_id))
        except Exception as e:
            db.session.rollback()
            flash('Ошибка при сохранении рецензии.', 'danger')
    return render_template('reviews/add.html', book=book, rating_labels=RATING_LABELS)
