import getpass
import click
from flask.cli import with_appcontext
from .extensions import db
from .models import User, Realtor, Property
from .security import hash_password, encrypt_value
from .forms import validate_full_name

def register_commands(app):
    @app.cli.command("create-admin")
    def create_admin():
        """Создать администратора интерактивно."""
        name = click.prompt("ФИО")
        email = click.prompt("Email").strip().lower()
        password = getpass.getpass("Пароль (не менее 12 символов): ")
        if len(password) < 12:
            raise click.ClickException("Пароль должен содержать минимум 12 символов.")
        if User.query.filter_by(email=email).first():
            raise click.ClickException("Пользователь с таким email уже существует.")
        user = User(full_name=name, email=email, password_hash=hash_password(password), role="admin")
        db.session.add(user)
        db.session.commit()
        click.echo(f"Администратор создан: {email}")

    @app.cli.command("create-employee")
    def create_employee():
        """Создать отдельную учётную запись сотрудника."""
        name = click.prompt("ФИО сотрудника").strip()
        # Используем ту же проверку ФИО, что и в форме регистрации.
        class NameField:
            data = name
        class NameForm:
            pass
        try:
            validate_full_name(NameForm(), NameField())
        except Exception as exc:
            raise click.ClickException(str(exc))
        email = click.prompt("Email сотрудника").strip().lower()
        password = getpass.getpass("Пароль (не менее 12 символов): ")
        if len(password) < 12:
            raise click.ClickException("Пароль должен содержать минимум 12 символов.")
        if User.query.filter_by(email=email).first():
            raise click.ClickException("Пользователь с таким email уже существует.")
        user = User(full_name=name, email=email, password_hash=hash_password(password), role="employee")
        db.session.add(user)
        db.session.commit()
        click.echo(f"Учётная запись сотрудника создана: {email}")

    @app.cli.command("seed-properties")
    @click.option("--count", default=5000, show_default=True, type=click.IntRange(1, 100000))
    def seed_properties(count):
        """Добавить синтетические записи объектов недвижимости."""
        if Property.query.count() >= count:
            click.echo(f"В БД уже есть {Property.query.count()} объектов; заполнение не требуется.")
            return
        cities = ["Москва", "Санкт-Петербург", "Казань", "Екатеринбург", "Новосибирск", "Рига"]
        types = ["Квартира", "Дом", "Студия", "Таунхаус"]
        batch = []
        existing = Property.query.count()
        for i in range(existing, count):
            city = cities[i % len(cities)]
            batch.append(Property(
                title=f"{types[i % len(types)]} №{i+1} в городе {city}",
                description="Демонстрационное описание объекта. Данные сгенерированы для учебного наполнения каталога.",
                city=city, address=f"Учебная улица, дом {(i % 150) + 1}",
                price=2500000 + (i % 90) * 125000,
                rooms=(i % 5) + 1, area=25 + (i % 150) * 0.7,
                property_type=types[i % len(types)], status="available",
            ))
            if len(batch) >= 500:
                db.session.add_all(batch)
                db.session.commit()
                batch.clear()
        if batch:
            db.session.add_all(batch)
            db.session.commit()
        click.echo(f"В каталоге объектов: {Property.query.count()}")

    @app.cli.command("init-db")
    def init_db():
        db.create_all()
        click.echo("Таблицы созданы.")
