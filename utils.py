import re
from functools import wraps
from flask import redirect, url_for, flash, current_app
from flask_login import current_user
from .extensions import db


def log_action(action, details=""):
    """Enregistre une action dans le journal d'activité."""
    from .modeles import AuditLog

    entry = AuditLog(
        id_utilisateur=current_user.id if current_user.is_authenticated else None,
        utilisateur_nom=current_user.nom_user if current_user.is_authenticated else "Système",
        action=action,
        details=details
    )
    db.session.add(entry)


def admin_required(f):
    """Réservé au propriétaire de la boutique."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.est_proprietaire:
            flash("Accès réservé au propriétaire de la boutique ❌", "error")
            return redirect(url_for('routes.dashboard'))
        return f(*args, **kwargs)
    return decorated


def email_valide(email):
    return bool(email) and "@" in email and "." in email.split("@")[-1]


def nom_user_valide(nom):
    return bool(re.fullmatch(r"[A-Za-z0-9._-]{3,50}", nom or ""))


def telephone_valide(tel):
    return bool(re.fullmatch(r"\+?\d{6,15}", tel or ""))


def nom_user_pris(nom, sauf_id=None):
    """Vrai si ce nom d'utilisateur existe déjà (majuscules ignorées)."""
    from .modeles import Utilisateur
    q = Utilisateur.query.filter(db.func.lower(Utilisateur.nom_user) == nom.strip().lower())
    if sauf_id:
        q = q.filter(Utilisateur.id != sauf_id)
    return q.first() is not None


def send_sms(numero, message):
    """Envoi de SMS via Africa's Talking (non utilisé pour l'instant)."""
    try:
        import africastalking
        africastalking.initialize(current_app.config.get("AT_USERNAME"), current_app.config.get("AT_API_KEY"))
        if not numero.startswith("+"):
            numero = "+227" + numero
        africastalking.SMS.send(message, [numero])
        return True
    except Exception as e:
        print(f"[SMS] Échec de l'envoi : {e}")
        return False