from flask import Blueprint,render_template,request,flash,redirect,url_for
from ..modeles import Client, Article, Vente, LigneVente, Credit, Detail_credit, Utilisateur, Paiement
from ..extensions import db
from werkzeug.security import generate_password_hash,check_password_hash
from flask_login import login_user, login_required, logout_user, current_user
from sqlalchemy import func, extract
from datetime import datetime,timedelta
 


routes = Blueprint("routes",__name__)
# 🔐 LOGIN
@routes.route('/', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('routes.dashboard'))

    if request.method == 'POST':
        telephone = request.form.get('telephone')
        mot_de_passe = request.form.get('mot_de_passe')

        # ✅ Vérification champs vides
        if not telephone or not mot_de_passe:
            flash("Veuillez remplir tous les champs ❗", "error")
            return redirect(url_for('routes.login'))

        user = Utilisateur.query.filter_by(telephone=telephone).first()

        # ✅ Vérification sécurisée
        if user and check_password_hash(user.mot_de_passe, mot_de_passe):
            login_user(user)

            flash("Connexion réussie ✅", "success")
            return redirect(url_for('routes.dashboard'))
        else:
            flash("Numéro ou mot de passe incorrect ❌", "error")

    return render_template("login.html")


