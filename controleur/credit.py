from flask import Blueprint,render_template,request,flash,redirect,url_for
from ..modeles import Client, Article, Vente, LigneVente, Credit, Detail_credit, Utilisateur, Paiement
from ..extensions import db
from werkzeug.security import generate_password_hash,check_password_hash
from flask_login import login_user, login_required, logout_user, current_user
from sqlalchemy import func, extract
from datetime import datetime,timedelta

routes = Blueprint("routes",__name__)
@routes.route.route('/credit')
@login_required
def credit():
    credits = Credit.query.order_by(Credit.date.desc()).all()

    total_en_cours = 0
    total_solde = 0
    infos_credit = {}

    for c in credits:
        vente_liee = Vente.query.filter_by(id_credit=c.id).first()
        reste = float(vente_liee.reste) if vente_liee else 0

        en_retard = (
            c.statut in ['credit', 'precompte'] and
            (datetime.utcnow() - c.date) > timedelta(days=30)
        )

        infos_credit[c.id] = {'reste': reste, 'en_retard': en_retard}

        if c.statut == 'complet':
            total_solde += float(c.montant_total)
        elif c.statut != 'annulee':
            total_en_cours += reste

    return render_template(
        "credit.html",
        credits=credits,
        infos_credit=infos_credit,
        total_en_cours=total_en_cours,
        total_solde=total_solde
    )


