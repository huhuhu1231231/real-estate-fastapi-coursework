import pytest
from app import create_app
from app.extensions import db
from app.models import User, Property
from app.security import hash_password

@pytest.fixture()
def app():
    app = create_app({
        "TESTING": True,
        "WTF_CSRF_ENABLED": False,
        "SQLALCHEMY_DATABASE_URI": "sqlite://",
        "SECRET_KEY": "test-secret",
        "FERNET_KEY": "",
    })
    with app.app_context():
        db.drop_all()
        db.create_all()
        user = User(full_name="Тестовый клиент", email="client@example.com",
                    password_hash=hash_password("StrongPass123!"), role="client")
        admin = User(full_name="Администратор", email="admin@example.com",
                     password_hash=hash_password("StrongPass123!"), role="admin")
        prop = Property(title="Тестовая квартира", description="Описание", city="Казань",
                        address="Тестовая, 1", price=5000000, rooms=2, area=55,
                        property_type="Квартира")
        db.session.add_all([user, admin, prop])
        db.session.commit()
    yield app
    with app.app_context():
        db.session.remove()
        db.drop_all()

@pytest.fixture()
def client(app):
    return app.test_client()
