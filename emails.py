import smtplib
from email.message import EmailMessage
from flask import current_app
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired

DUREE_LIEN = 3600  # 1 heure


def envoyer_email(destinataire, sujet, texte):
    """Envoie un email. Sans identifiants configurés, le message s'affiche dans le terminal (mode test)."""
    cfg = current_app.config
    utilisateur = cfg.get("MAIL_USERNAME")
    mot_de_passe = cfg.get("MAIL_PASSWORD")

    if not utilisateur or not mot_de_passe:
        print("\n========== EMAIL (mode test, non envoyé) ==========")
        print("À      :", destinataire)
        print("Sujet  :", sujet)
        print(texte)
        print("===================================================\n")
        return True

    msg = EmailMessage()
    msg["Subject"] = sujet
    msg["From"] = cfg.get("MAIL_FROM") or utilisateur
    msg["To"] = destinataire
    msg.set_content(texte)

    try:
        with smtplib.SMTP(cfg.get("MAIL_SERVER"), int(cfg.get("MAIL_PORT", 587)), timeout=15) as serveur:
            serveur.starttls()
            serveur.login(utilisateur, mot_de_passe)
            serveur.send_message(msg)
        return True
    except Exception as e:
        print(f"[EMAIL] Échec de l'envoi : {e}")
        return False


def _serializer():
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt="reinit-mot-de-passe")


def creer_token(user):
    # La fin du mot de passe haché est incluse : dès que le mot de passe change, le lien devient invalide
    return _serializer().dumps({"uid": user.id, "h": user.mot_de_passe[-12:]})


def lire_token(token):
    """Retourne l'utilisateur si le lien est valide, sinon None."""
    from .modeles import Utilisateur
    try:
        data = _serializer().loads(token, max_age=DUREE_LIEN)
    except (BadSignature, SignatureExpired):
        return None
    user = Utilisateur.query.get(data.get("uid"))
    if not user or not user.actif or user.mot_de_passe[-12:] != data.get("h"):
        return None
    return user