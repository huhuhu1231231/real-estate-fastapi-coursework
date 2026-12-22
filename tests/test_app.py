from app.models import Property

def login(client, email="client@example.com"):
    return client.post("/login", data={"email": email, "password": "StrongPass123!"}, follow_redirects=True)

def test_catalog_is_public(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "Тестовая квартира".encode() in response.data

def test_login_and_account(client):
    response = login(client)
    assert response.status_code == 200
    assert "Личный кабинет".encode() in response.data

def test_client_cannot_open_admin(client):
    login(client)
    response = client.get("/admin")
    assert response.status_code == 403

def test_owner_contacts_not_in_public_detail(client):
    response = client.get("/properties/1")
    assert response.status_code == 200
    assert b"owner_phone_encrypted" not in response.data

def test_registration_rejects_digits_in_full_name(client):
    from datetime import datetime
    response = client.post("/register", data={
        "full_name": "Иванов Иван123",
        "email": "digits@example.com",
        "password": "StrongPass123!",
    })
    assert response.status_code == 200
    assert "ФИО может содержать только буквы".encode() in response.data


def test_viewing_request_in_past_is_rejected(client):
    from datetime import datetime, timedelta
    login(client)
    past = (datetime.now() - timedelta(days=365)).strftime("%Y-%m-%dT%H:%M")
    response = client.post("/properties/1/request", data={
        "preferred_datetime": past,
        "message": "Тестовый комментарий",
    })
    assert response.status_code == 200
    assert "Заявки задним числом запрещены".encode() in response.data


def test_admin_can_change_user_role(client):
    client.post("/login", data={"email": "admin@example.com", "password": "StrongPass123!"})
    response = client.post("/admin/users/1/role", data={"role": "employee"}, follow_redirects=True)
    assert response.status_code == 200
    assert "изменена".encode() in response.data


def test_client_cannot_open_user_management(client):
    login(client)
    response = client.get("/admin/users")
    assert response.status_code == 403


def test_employee_can_see_client_comment_in_requests(client, app):
    from datetime import datetime, timedelta
    from app.extensions import db
    from app.models import User, ViewingRequest
    from app.security import hash_password
    with app.app_context():
        employee = User(full_name="Сотрудник Тестовый", email="employee@example.com",
                        password_hash=hash_password("StrongPass123!"), role="employee")
        db.session.add(employee)
        db.session.flush()
        item = ViewingRequest(property_id=1, client_id=1,
                              preferred_datetime=datetime.now() + timedelta(days=1),
                              message="Прошу перезвонить после 18:00")
        db.session.add(item)
        db.session.commit()
    client.post("/login", data={"email": "employee@example.com", "password": "StrongPass123!"})
    response = client.get("/requests")
    assert response.status_code == 200
    assert "Прошу перезвонить после 18:00".encode() in response.data
