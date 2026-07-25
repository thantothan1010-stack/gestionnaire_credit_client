from flask import Blueprint,render_template,request,flash,redirect,url_for
from ..modeles import Client, Article, Vente, LigneVente, Credit, Detail_credit, Utilisateur, Paiement
from ..extensions import db
from werkzeug.security import generate_password_hash,check_password_hash
from flask_login import login_user, login_required, logout_user, current_user
from sqlalchemy import func, extract
from datetime import datetime,timedelta
routes = Blueprint("routes",__name__)
# 🚪 LOGOUT
@routes.route('/logout')
@login_required
def logout():
    logout_user()
    flash("Déconnexion réussie 👋", "success")
    return redirect(url_for('routes.login'))

