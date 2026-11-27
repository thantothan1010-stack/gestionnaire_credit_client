from flask import render_template, request, flash, redirect, url_for
from sqlalchemy.exc import IntegrityError
from . import routes
from ..modeles import Utilisateur, Gestionnaire, AuditLog
from werkzeug.security import check_password_hash, generate_password_hash
from flask_login import login_user, current_user
from ..utils import log_action, email_valide, nom_user_valide, telephone_valide, nom_user_pris
from ..emails import envoyer_email, creer_token, lire_token
from ..extensions import db


# 🔐 LOGIN (nom d'utilisateur + mot de passe)
@routes.route('/', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('routes.dashboard'))

    if request.method == 'POST':
        nom = (request.form.get('nom_user') or '').strip()
        mot_de_passe = request.form.get('mot_de_passe')

        if not nom or not mot_de_passe:
            flash("Veuillez remplir tous les champs ❗", "error")
            return redirect(url_for('routes.login'))

        user = Utilisateur.query.filter(db.func.lower(Utilisateur.nom_user) == nom.lower()).first()

        if user and check_password_hash(user.mot_de_passe, mot_de_passe):
            if not user.actif:
                flash("Ce compte est désactivé. Veuillez contacter le propriétaire de la boutique ❌", "error")
                return redirect(url_for('routes.login'))

            login_user(user)
            log_action("Connexion", f"{user.nom_user} s'est connecté")
            db.session.commit()
            flash("Connexion réussie ✅", "success")
            return redirect(url_for('routes.dashboard'))
        else:
            flash("Nom d'utilisateur ou mot de passe incorrect ❌", "error")

    return render_template("login.html")


# ================= CREATION DE COMPTE (le gestionnaire crée sa boutique) =================
@routes.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('routes.dashboard'))

    if request.method == 'POST':
        nom = (request.form.get('nom') or '').strip()
        prenom = (request.form.get('prenom') or '').strip()
        telephone = (request.form.get('telephone') or '').replace(' ', '')
        adresse = (request.form.get('adresse') or '').strip()
        email = (request.form.get('email') or '').strip().lower()
        nom_user = (request.form.get('nom_user') or '').strip()
        mot_de_passe = request.form.get('mot_de_passe')
        confirmation = request.form.get('confirmation')

        if not nom or not prenom or not telephone or not adresse or not email or not nom_user or not mot_de_passe:
            flash("Veuillez remplir tous les champs ❗", "error")
        elif not telephone_valide(telephone):
            flash("Numéro de téléphone invalide (chiffres uniquement, avec ou sans +) ❌", "error")
        elif Gestionnaire.query.filter_by(telephone=telephone).first():
            flash("Ce numéro de téléphone est déjà utilisé ❌", "error")
        elif not email_valide(email):
            flash("Adresse email invalide ❌", "error")
        elif not nom_user_valide(nom_user):
            flash("Nom d'utilisateur invalide : 3 à 50 caractères, lettres, chiffres, point, tiret ou underscore ❌", "error")
        elif nom_user_pris(nom_user):
            flash("Ce nom d'utilisateur existe déjà ❌", "error")
        elif mot_de_passe != confirmation:
            flash("Les mots de passe ne correspondent pas ❌", "error")
        elif len(mot_de_passe) < 6:
            flash("Le mot de passe doit contenir au moins 6 caractères ❗", "error")
        else:
            try:
                gestionnaire = Gestionnaire(nom=nom, prenom=prenom, telephone=telephone,
                                            adresse=adresse, email=email)
                db.session.add(gestionnaire)
                db.session.flush()

                proprietaire = Utilisateur(
                    nom_user=nom_user,
                    mot_de_passe=generate_password_hash(mot_de_passe),
                    email=email,
                    role="Propriétaire",
                    id_gestionnaire=gestionnaire.id
                )
                db.session.add(proprietaire)
                db.session.commit()
            except IntegrityError:
                db.session.rollback()
                flash("Ce numéro de téléphone ou ce nom d'utilisateur est déjà utilisé ❌", "error")
                return render_template("register.html")

            flash("Votre boutique est créée ✅ Connectez-vous avec votre nom d'utilisateur.", "success")
            return redirect(url_for('routes.login'))

    return render_template("register.html")


# ================= MOT DE PASSE OUBLIÉ : email au propriétaire de la boutique =================
@routes.route('/mot-de-passe-oublie', methods=['GET', 'POST'])
def mot_de_passe_oublie():
    if current_user.is_authenticated:
        return redirect(url_for('routes.dashboard'))

    if request.method == 'POST':
        nom = (request.form.get('nom_user') or '').strip()

        if not nom:
            flash("Veuillez saisir votre nom d'utilisateur ❗", "error")
            return redirect(url_for('routes.mot_de_passe_oublie'))

        user = Utilisateur.query.filter(db.func.lower(Utilisateur.nom_user) == nom.lower()).first()
        g = user.gestionnaire if user else None

        if user and user.actif and g and g.email:
            lien = url_for('routes.reinitialiser_mot_de_passe', token=creer_token(user), _external=True)
            texte = (
                f"Bonjour {g.prenom},\n\n"
                f"L'utilisateur « {user.nom_user} » de votre boutique a demandé à réinitialiser son mot de passe.\n\n"
                f"Si vous êtes d'accord, ouvrez ce lien pour définir un nouveau mot de passe (valable 1 heure) :\n"
                f"{lien}\n\n"
                f"Vous pouvez le faire vous-même ou transmettre ce lien à la personne concernée.\n"
                f"Si vous n'êtes pas à l'origine de cette demande, ignorez ce message : "
                f"le mot de passe actuel reste inchangé.\n\n"
                f"Important : ne partagez ce lien qu'avec la personne concernée."
            )
            envoyer_email(g.email, "Demande de réinitialisation de mot de passe", texte)

            db.session.add(AuditLog(
                id_utilisateur=user.id, utilisateur_nom=user.nom_user, id_gestionnaire=g.id,
                action="Demande de réinitialisation du mot de passe",
                details="Email envoyé au propriétaire de la boutique"
            ))
            db.session.commit()

        # Même message dans tous les cas, pour ne pas révéler quels comptes existent
        flash("Si ce compte existe, un email a été envoyé au propriétaire de la boutique ✅", "success")
        return redirect(url_for('routes.login'))

    return render_template("mot_de_passe_oublie.html")


@routes.route('/reinitialiser/<token>', methods=['GET', 'POST'])
def reinitialiser_mot_de_passe(token):
    user = lire_token(token)
    if not user:
        flash("Ce lien est invalide ou a expiré ❌ Refaites une demande.", "error")
        return redirect(url_for('routes.mot_de_passe_oublie'))

    if request.method == 'POST':
        nouveau = request.form.get('nouveau_mot_de_passe') or ''
        confirmation = request.form.get('confirmation')

        if nouveau != confirmation:
            flash("Les mots de passe ne correspondent pas ❌", "error")
        elif len(nouveau) < 6:
            flash("Le mot de passe doit contenir au moins 6 caractères ❗", "error")
        else:
            user.mot_de_passe = generate_password_hash(nouveau)
            db.session.add(AuditLog(
                id_utilisateur=user.id, utilisateur_nom=user.nom_user, id_gestionnaire=user.id_gestionnaire,
                action="Mot de passe réinitialisé", details="Via le lien envoyé au propriétaire"
            ))
            db.session.commit()
            flash("Nouveau mot de passe enregistré ✅ Vous pouvez vous connecter.", "success")
            return redirect(url_for('routes.login'))

    return render_template("reinitialiser_mot_de_passe.html", nom_user=user.nom_user)