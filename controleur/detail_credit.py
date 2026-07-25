from flask import Blueprint,render_template,request,flash,redirect,url_for
from ..modeles import Client, Article, Vente, LigneVente, Credit, Detail_credit, Utilisateur, Paiement
from ..extensions import db
from werkzeug.security import generate_password_hash,check_password_hash
from flask_login import login_user, login_required, logout_user, current_user
from sqlalchemy import func, extract
from datetime import datetime,timedelta

routes = Blueprint("routes",__name__)
# ================= DETAIL CREDIT =================

@routes.route('/detail_credit/<int:id>')
@login_required
def detail_credit(id):
    credit = Credit.query.get_or_404(id)
    vente = Vente.query.filter_by(id_credit=credit.id).first()
    paiements = Paiement.query.filter_by(id_vente=vente.id).order_by(Paiement.date.asc()).all() if vente else []
    return render_template(
        "detail_credit.html",
        detail_credits=credit.details,
        vente=vente,
        paiements=paiements
    )