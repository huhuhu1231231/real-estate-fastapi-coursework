from datetime import datetime, timezone, timedelta
from flask import Blueprint, render_template, redirect, url_for, flash, request, abort, session
from flask_login import login_user, logout_user, login_required, current_user
from sqlalchemy import or_
from .extensions import db
from .models import User, Property, Realtor, ViewingRequest, AuditLog, UserSession
from .forms import RegisterForm, LoginForm, PropertyForm, ViewingRequestForm, StatusForm, UserRoleForm
from .security import hash_password, verify_password, encrypt_value, decrypt_value
from .audit import log_action
from .permissions import roles_required

bp = Blueprint("main", __name__)

@bp.app_errorhandler(403)
def forbidden(_):
    return render_template("error.html", code=403, message="Недостаточно прав для выполнения операции."), 403

@bp.app_errorhandler(404)
def not_found(_):
    return render_template("error.html", code=404, message="Запрошенная страница не найдена."), 404

@bp.route("/")
def index():
    query = Property.query.filter_by(status="available")
    city = request.args.get("city", "").strip()
    ptype = request.args.get("type", "").strip()
    search = request.args.get("q", "").strip()
    if city:
        query = query.filter(Property.city.ilike(f"%{city}%"))
    if ptype:
        query = query.filter_by(property_type=ptype)
    if search:
        query = query.filter(or_(Property.title.ilike(f"%{search}%"), Property.description.ilike(f"%{search}%")))
    page = request.args.get("page", 1, type=int)
    pagination = query.order_by(Property.created_at.desc()).paginate(page=page, per_page=12, error_out=False)
    return render_template("index.html", properties=pagination.items, pagination=pagination, city=city, ptype=ptype, search=search)

@bp.route("/properties/<int:property_id>")
def property_detail(property_id):
    prop = db.get_or_404(Property, property_id)
    realtor_contact = None
    if prop.realtor and prop.realtor.is_active:
        realtor_contact = {
            "phone": decrypt_value(prop.realtor.phone_encrypted),
            "email": decrypt_value(prop.realtor.email_encrypted),
        }
    return render_template("property_detail.html", prop=prop, realtor_contact=realtor_contact)

@bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("main.index"))
    form = RegisterForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        if User.query.filter_by(email=email).first():
            flash("Этот email уже зарегистрирован.", "danger")
        else:
            user = User(full_name=form.full_name.data.strip(), email=email,
                        password_hash=hash_password(form.password.data), role="client")
            db.session.add(user)
            db.session.flush()
            log_action("user.register", "user", user.id)
            db.session.commit()
            flash("Регистрация завершена. Войдите в систему.", "success")
            return redirect(url_for("main.login"))
    return render_template("form.html", title="Регистрация", form=form)


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.index"))

    form = LoginForm()

    if form.validate_on_submit():
        user = User.query.filter_by(
            email=form.email.data.strip().lower()
        ).first()

        if user and user.is_active and verify_password(
            user.password_hash, form.password.data
        ):
            login_user(user, remember=False, fresh=True)

            # Делаем сессию постоянной — срок берётся из конфигурации Flask
            session.permanent = True

            log_action("auth.login", "user", user.id)

            db.session.add(UserSession(
                user_id=user.id,
                session_token_hash=__import__("hashlib").sha256(
                    f"{user.id}:{datetime.now(timezone.utc).isoformat()}".encode()
                ).hexdigest(),
                expires_at=datetime.now(timezone.utc) + timedelta(hours=8)
            ))

            db.session.commit()

            flash("Вы вошли в систему.", "success")
            return redirect(
                request.args.get("next") or url_for("main.account")
            )

        flash("Неверный email или пароль.", "danger")

    return render_template("form.html", title="Вход", form=form)


@bp.route("/logout", methods=["POST"])
@login_required
def logout():
    log_action("auth.logout", "user", current_user.id)
    logout_user()
    db.session.commit()
    flash("Вы вышли из системы.", "info")
    return redirect(url_for("main.index"))

@bp.route("/account")
@login_required
def account():
    requests_list = ViewingRequest.query.filter_by(client_id=current_user.id).order_by(ViewingRequest.created_at.desc()).all()
    return render_template("account.html", requests_list=requests_list)

@bp.route("/properties/<int:property_id>/request", methods=["GET", "POST"])
@roles_required("client", "employee", "admin")
def create_request(property_id):
    prop = db.get_or_404(Property, property_id)
    form = ViewingRequestForm()
    if form.validate_on_submit():
        # Повторная серверная проверка: клиентский календарь нельзя считать защитой.
        if form.preferred_datetime.data < datetime.now() + timedelta(minutes=1):
            form.preferred_datetime.errors.append("Нельзя отправить заявку на прошедшую дату или время.")
            return render_template("form.html", title=f"Заявка: {prop.title}", form=form)
        item = ViewingRequest(property_id=prop.id, client_id=current_user.id,
                              preferred_datetime=form.preferred_datetime.data,
                              message=form.message.data or "")
        db.session.add(item)
        db.session.flush()
        log_action("viewing_request.create", "viewing_request", item.id)
        db.session.commit()
        flash("Заявка на просмотр отправлена.", "success")
        return redirect(url_for("main.account"))
    return render_template("form.html", title=f"Заявка: {prop.title}", form=form)

@bp.route("/requests")
@roles_required("employee", "admin")
def requests_list():
    items = ViewingRequest.query.order_by(ViewingRequest.created_at.desc()).all()
    return render_template("requests.html", items=items)

@bp.route("/requests/<int:request_id>/status", methods=["POST"])
@roles_required("employee", "admin")
def update_request_status(request_id):
    item = db.get_or_404(ViewingRequest, request_id)
    form = StatusForm()
    if form.validate_on_submit():
        item.status = form.status.data
        item.assigned_employee_id = current_user.id
        log_action("viewing_request.status", "viewing_request", item.id, {"status": item.status})
        db.session.commit()
        flash("Статус заявки обновлён.", "success")
    else:
        flash("Не удалось обновить статус.", "danger")
    return redirect(url_for("main.requests_list"))

@bp.route("/admin")
@roles_required("admin")
def admin():
    return render_template("admin.html",
        users_count=User.query.count(), properties_count=Property.query.count(),
        requests_count=ViewingRequest.query.count(), logs_count=AuditLog.query.count())

@bp.route("/admin/users")
@roles_required("admin")
def admin_users():
    users = User.query.order_by(User.created_at.desc()).all()
    return render_template("admin_users.html", users=users)

@bp.route("/admin/users/<int:user_id>/role", methods=["POST"])
@roles_required("admin")
def update_user_role(user_id):
    user = db.get_or_404(User, user_id)
    form = UserRoleForm()
    if user.id == current_user.id:
        flash("Нельзя изменить собственную роль из этой панели.", "danger")
        return redirect(url_for("main.admin_users"))
    if form.validate_on_submit():
        new_role = form.role.data
        if user.role == "admin" and new_role != "admin" and User.query.filter_by(role="admin", is_active=True).count() <= 1:
            flash("Нельзя снять роль у последнего активного администратора.", "danger")
        else:
            old_role = user.role
            user.role = new_role
            log_action("user.role.update", "user", user.id, {"old_role": old_role, "new_role": new_role})
            db.session.commit()
            flash(f"Роль пользователя {user.full_name} изменена.", "success")
    else:
        flash("Не удалось изменить роль пользователя.", "danger")
    return redirect(url_for("main.admin_users"))

@bp.route("/admin/properties/new", methods=["GET", "POST"])
@roles_required("admin", "employee")
def new_property():
    form = PropertyForm()
    if form.validate_on_submit():
        prop = Property(title=form.title.data, city=form.city.data, address=form.address.data,
            price=form.price.data, rooms=form.rooms.data, area=form.area.data,
            property_type=form.property_type.data, description=form.description.data or "",
            owner_name_encrypted=encrypt_value(form.owner_name.data),
            owner_phone_encrypted=encrypt_value(form.owner_phone.data))
        db.session.add(prop)
        db.session.flush()
        log_action("property.create", "property", prop.id)
        db.session.commit()
        flash("Объект добавлен.", "success")
        return redirect(url_for("main.property_detail", property_id=prop.id))
    return render_template("form.html", title="Новый объект", form=form)

@bp.route("/admin/properties/<int:property_id>/edit", methods=["GET", "POST"])
@roles_required("admin", "employee")
def edit_property(property_id):
    prop = db.get_or_404(Property, property_id)
    form = PropertyForm(obj=prop)
    if request.method == "GET":
        form.owner_name.data = decrypt_value(prop.owner_name_encrypted)
        form.owner_phone.data = decrypt_value(prop.owner_phone_encrypted)
    if form.validate_on_submit():
        for field in ("title", "city", "address", "price", "rooms", "area", "property_type", "description"):
            setattr(prop, field, getattr(form, field).data)
        prop.owner_name_encrypted = encrypt_value(form.owner_name.data)
        prop.owner_phone_encrypted = encrypt_value(form.owner_phone.data)
        log_action("property.update", "property", prop.id)
        db.session.commit()
        flash("Объект обновлён.", "success")
        return redirect(url_for("main.property_detail", property_id=prop.id))
    return render_template("form.html", title="Редактирование объекта", form=form)

@bp.route("/admin/properties/<int:property_id>/delete", methods=["POST"])
@roles_required("admin")
def delete_property(property_id):
    prop = db.get_or_404(Property, property_id)
    log_action("property.delete", "property", prop.id)
    db.session.delete(prop)
    db.session.commit()
    flash("Объект удалён.", "info")
    return redirect(url_for("main.index"))

@bp.route("/admin/owner-contacts/<int:property_id>")
@roles_required("admin", "employee")
def owner_contacts(property_id):
    prop = db.get_or_404(Property, property_id)
    log_action("owner_contacts.view", "property", prop.id)
    db.session.commit()
    return render_template("owner_contacts.html", prop=prop,
        owner_name=decrypt_value(prop.owner_name_encrypted),
        owner_phone=decrypt_value(prop.owner_phone_encrypted))

@bp.route("/admin/logs")
@roles_required("admin")
def audit_logs():
    logs = AuditLog.query.order_by(AuditLog.created_at.desc()).limit(300).all()
    return render_template("logs.html", logs=logs)
