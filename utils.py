from flask_login import current_user
from functools import wraps
from flask import redirect, url_for, flash
from .extensions import db


def log_action(action, details=""):
    """Enregistre une action dans le journal d'activité (audit log)."""
    from .modeles import AuditLog

    entry = AuditLog(
        id_utilisateur=current_user.id if current_user.is_authenticated else None,
        utilisateur_nom=current_user.nom_user if current_user.is_authenticated else "Système",
        action=action,
        details=details
    )
    db.session.add(entry)


def admin_required(f):
    """Restreint l'accès à une route aux utilisateurs ayant le rôle 'admin'."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != "Administrateur":
            flash("Accès réservé à l'administrateur ❌", "error")
            return redirect(url_for('routes.dashboard'))
        return f(*args, **kwargs)
    return decorated