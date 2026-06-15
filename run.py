from app import create_app, db
from app.models import Role, User, Genre

app = create_app()

@app.cli.command('seed')
def seed():
    """Заполнить БД начальными данными."""
    with app.app_context():
        db.create_all()
        # Roles
        roles_data = [
            ('Администратор', 'Суперпользователь, имеет полный доступ к системе'),
            ('Модератор', 'Может редактировать данные книг и производить модерацию'),
            ('Пользователь', 'Может оставлять рецензии и создавать подборки'),
        ]
        for name, desc in roles_data:
            if not Role.query.filter_by(name=name).first():
                db.session.add(Role(name=name, description=desc))
        db.session.commit()

        # Genres
        genres = ['Роман', 'Детектив', 'Фантастика', 'Фэнтези', 'Исторический',
                  'Биография', 'Наука', 'Поэзия', 'Приключения', 'Психология']
        for g in genres:
            if not Genre.query.filter_by(name=g).first():
                db.session.add(Genre(name=g))
        db.session.commit()

        # Admin user
        admin_role = Role.query.filter_by(name='Администратор').first()
        if not User.query.filter_by(login='admin').first():
            admin = User(login='admin', first_name='Администратор', last_name='Системный',
                         role_id=admin_role.id)
            admin.set_password('admin123')
            db.session.add(admin)

        # Moderator
        mod_role = Role.query.filter_by(name='Модератор').first()
        if not User.query.filter_by(login='moderator').first():
            mod = User(login='moderator', first_name='Модератор', last_name='Системный',
                       role_id=mod_role.id)
            mod.set_password('mod123')
            db.session.add(mod)

        # Regular user
        user_role = Role.query.filter_by(name='Пользователь').first()
        if not User.query.filter_by(login='user').first():
            usr = User(login='user', first_name='Иван', last_name='Пользователев',
                       role_id=user_role.id)
            usr.set_password('user123')
            db.session.add(usr)

        db.session.commit()
        print('✅ База данных заполнена начальными данными!')
        print('   Логины: admin/admin123, moderator/mod123, user/user123')

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)
