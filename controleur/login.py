from flask import render_template, request, flash, redirect, url_for
from . import routes
from ..modeles import Utilisateur
from werkzeug.security import check_password_hash, generate_password_hash
from flask_login import login_user, current_user
from ..utils import log_action
from ..extensions import db


# 🔐 LOGIN
@routes.route('/', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('routes.dashboard'))

    if request.method == 'POST':
        telephone = request.form.get('telephone')
        mot_de_passe = request.form.get('mot_de_passe')

        if not telephone or not mot_de_passe:
            flash("Veuillez remplir tous les champs ❗", "error")
            return redirect(url_for('routes.login'))

        user = Utilisateur.query.filter_by(telephone=telephone).first()

        if user and check_password_hash(user.mot_de_passe, mot_de_passe):
            if not user.actif:
                flash("Ce compte est désactivé. Veuillez contacter l'administrateur ❌", "error")
                return redirect(url_for('routes.login'))

            login_user(user)
            log_action("Connexion", f"{user.nom_user} s'est connecté")
            db.session.commit()
            flash("Connexion réussie ✅", "success")
            return redirect(url_for('routes.dashboard'))
        else:
            flash("Numéro ou mot de passe incorrect ❌", "error")

    return render_template("login.html")


# ================= CREATION DE COMPTE =================
@routes.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('routes.dashboard'))

    if request.method == 'POST':
        nom_user = request.form.get('nom_user')
        telephone = request.form.get('telephone')
        mot_de_passe = request.form.get('mot_de_passe')
        confirmation = request.form.get('confirmation')

        if not nom_user or not telephone or not mot_de_passe:
            flash("Veuillez remplir tous les champs ❗", "error")
            return redirect(url_for('routes.register'))

        if mot_de_passe != confirmation:
            flash("Les mots de passe ne correspondent pas ❌", "error")
            return redirect(url_for('routes.register'))

        if len(mot_de_passe) < 6:
            flash("Le mot de passe doit contenir au moins 6 caractères ❗", "error")
            return redirect(url_for('routes.register'))

        if Utilisateur.query.filter_by(telephone=telephone).first():
            flash("Ce numéro de téléphone est déjà utilisé ❌", "error")
            return redirect(url_for('routes.register'))

        premier_compte = Utilisateur.query.count() == 0
        role = "Administrateur" if premier_compte else "Vendeur"

        nouvel_utilisateur = Utilisateur(
            nom_user=nom_user,
            telephone=telephone,
            mot_de_passe=generate_password_hash(mot_de_passe),
            role=role
        )
        db.session.add(nouvel_utilisateur)
        db.session.commit()

        if premier_compte:
            flash("Compte administrateur créé avec succès ✅ Vous pouvez vous connecter.", "success")
        else:
            flash("Compte créé avec succès ✅ Vous pouvez vous connecter.", "success")

        return redirect(url_for('routes.login'))

    return render_template("register.html")


# ================= MOT DE PASSE OUBLIÉ =================
# ⚠️ Version simplifiée (téléphone + nom) en attendant un vrai envoi de code par SMS.
@routes.route('/mot-de-passe-oublie', methods=['GET', 'POST'])
def mot_de_passe_oublie():
    if current_user.is_authenticated:
        return redirect(url_for('routes.dashboard'))

    if request.method == 'POST':
        telephone = request.form.get('telephone')
        nom_user = request.form.get('nom_user')
        nouveau_mdp = request.form.get('nouveau_mot_de_passe')
        confirmation = request.form.get('confirmation')

        if not telephone or not nom_user or not nouveau_mdp:
            flash("Veuillez remplir tous les champs ❗", "error")
            return redirect(url_for('routes.mot_de_passe_oublie'))

        if nouveau_mdp != confirmation:
            flash("Les mots de passe ne correspondent pas ❌", "error")
            return redirect(url_for('routes.mot_de_passe_oublie'))

        if len(nouveau_mdp) < 6:
            flash("Le mot de passe doit contenir au moins 6 caractères ❗", "error")
            return redirect(url_for('routes.mot_de_passe_oublie'))

        user = Utilisateur.query.filter_by(telephone=telephone, nom_user=nom_user).first()

        if not user:
            flash("Aucun compte ne correspond à ce téléphone et à ce nom ❌", "error")
            return redirect(url_for('routes.mot_de_passe_oublie'))

        user.mot_de_passe = generate_password_hash(nouveau_mdp)
        log_action("Réinitialisation mot de passe", f"{user.nom_user} a réinitialisé son mot de passe")
        db.session.commit()

        flash("Mot de passe réinitialisé avec succès ✅ Vous pouvez vous connecter.", "success")
        return redirect(url_for('routes.login'))

    return render_template("mot_de_passe_oublie.html")