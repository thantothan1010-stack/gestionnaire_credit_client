from flask import render_template, request, flash, redirect, url_for
from . import routes
from ..modeles import Utilisateur
from werkzeug.security import check_password_hash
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
            login_user(user)
            log_action("Connexion", f"{user.nom_user} s'est connecté")
            db.session.commit()
            flash("Connexion réussie ✅", "success")
            return redirect(url_for('routes.dashboard'))
        else:
            flash("Numéro ou mot de passe incorrect ❌", "error")

    return render_template("login.html")


