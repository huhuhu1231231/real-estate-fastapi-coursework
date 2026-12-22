from datetime import datetime, timezone
from flask_login import UserMixin
from .extensions import db

def utcnow():
    return datetime.now(timezone.utc)

class User(UserMixin, db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="client")
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    requests = db.relationship("ViewingRequest", back_populates="client", foreign_keys="ViewingRequest.client_id")

    def get_id(self):
        return str(self.id)

    @property
    def is_authenticated(self):
        return True

class Realtor(db.Model):
    __tablename__ = "realtors"
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    phone_encrypted = db.Column(db.Text)
    email_encrypted = db.Column(db.Text)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    properties = db.relationship("Property", back_populates="realtor")

class Property(db.Model):
    __tablename__ = "properties"
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(180), nullable=False)
    description = db.Column(db.Text, nullable=False, default="")
    city = db.Column(db.String(100), nullable=False, index=True)
    address = db.Column(db.String(255), nullable=False)
    price = db.Column(db.Numeric(14, 2), nullable=False)
    rooms = db.Column(db.Integer, nullable=False, default=1)
    area = db.Column(db.Numeric(8, 2), nullable=False, default=0)
    property_type = db.Column(db.String(40), nullable=False, default="Квартира")
    status = db.Column(db.String(20), nullable=False, default="available")
    owner_name_encrypted = db.Column(db.Text)
    owner_phone_encrypted = db.Column(db.Text)
    realtor_id = db.Column(db.Integer, db.ForeignKey("realtors.id"))
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    realtor = db.relationship("Realtor", back_populates="properties")
    viewing_requests = db.relationship("ViewingRequest", back_populates="property")

class ViewingRequest(db.Model):
    __tablename__ = "viewing_requests"
    id = db.Column(db.Integer, primary_key=True)
    property_id = db.Column(db.Integer, db.ForeignKey("properties.id"), nullable=False)
    client_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    preferred_datetime = db.Column(db.DateTime, nullable=False)
    message = db.Column(db.Text, default="")
    status = db.Column(db.String(20), nullable=False, default="new")
    assigned_employee_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    property = db.relationship("Property", back_populates="viewing_requests")
    client = db.relationship("User", back_populates="requests", foreign_keys=[client_id])
    assigned_employee = db.relationship("User", foreign_keys=[assigned_employee_id])

class AuditLog(db.Model):
    __tablename__ = "audit_logs"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    action = db.Column(db.String(100), nullable=False)
    entity_type = db.Column(db.String(60), nullable=False)
    entity_id = db.Column(db.Integer)
    ip_address = db.Column(db.String(64))
    user_agent = db.Column(db.String(255))
    details = db.Column(db.JSON)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False, index=True)

class UserSession(db.Model):
    __tablename__ = "user_sessions"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    session_token_hash = db.Column(db.String(64), unique=True, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    expires_at = db.Column(db.DateTime(timezone=True), nullable=False)
    revoked = db.Column(db.Boolean, nullable=False, default=False)
