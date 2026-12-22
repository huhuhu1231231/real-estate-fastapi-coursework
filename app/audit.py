from flask import request
from flask_login import current_user
from .extensions import db
from .models import AuditLog

def log_action(action, entity_type, entity_id=None, details=None):
    uid = current_user.id if getattr(current_user, "is_authenticated", False) else None
    entry = AuditLog(
        user_id=uid, action=action, entity_type=entity_type, entity_id=entity_id,
        ip_address=request.remote_addr,
        user_agent=(request.user_agent.string or "")[:255],
        details=details or {},
    )
    db.session.add(entry)
