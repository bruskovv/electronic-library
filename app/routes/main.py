from flask import Blueprint, render_template, request
from ..models import Book

bp = Blueprint('main', __name__)

@bp.route('/')
def index():
    page = request.args.get('page', 1, type=int)
    books = Book.query.order_by(Book.year.desc()).paginate(page=page, per_page=10, error_out=False)
    return render_template('index.html', books=books)
