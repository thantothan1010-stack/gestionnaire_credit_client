from flask import Blueprint,render_template,request,flash,redirect,url_for
from ..modeles import Client, Article, Vente, LigneVente, Credit, Detail_credit, Utilisateur, Paiement
from ..extensions import db
from werkzeug.security import generate_password_hash,check_password_hash
from flask_login import login_user, login_required, logout_user, current_user
from sqlalchemy import func, extract
from datetime import datetime,timedelta
 


routes = Blueprint("routes",__name__)


# 🔥 DASHBOARD
@routes.route('/dashboard')
@login_required
def dashboard():

    # 📊 STATISTIQUES GLOBALES (hors ventes annulées)
    total_clients = Client.query.count()
    total_articles = Article.query.count()
    total_ventes = Vente.query.filter(Vente.statut != 'annulee').count()
    total_credits = Credit.query.filter(Credit.statut != 'annulee').count()

    # 💰 CHIFFRES GLOBAUX (hors ventes annulées)
    total_chiffre = db.session.query(func.sum(Vente.montant_total)).filter(
        Vente.statut != 'annulee'
    ).scalar() or 0

    total_paiements = db.session.query(func.sum(Vente.montant_paye)).filter(
        Vente.statut != 'annulee'
    ).scalar() or 0

    total_reste_credit = db.session.query(func.sum(Vente.reste)).filter(
        Vente.statut.in_(["credit", "precompte"])
    ).scalar() or 0

    total_prix_articles = db.session.query(
        func.sum(Article.prix_unitaire * Article.stock)
    ).scalar() or 0

    total_montant_ventes = total_chiffre

    # 📅 LABELS DES 6 DERNIERS MOIS
    mois_noms = ["Jan","Fév","Mars","Avr","Mai","Juin",
                 "Juil","Aoû","Sep","Oct","Nov","Déc"]

    mois_actuel = datetime.now().month
    mois_indices = [((mois_actuel - i - 1) % 12) + 1 for i in range(5, -1, -1)]
    labels = [mois_noms[m - 1] for m in mois_indices]

    # 📊 MONTANT ENCAISSÉ PAR MOIS (hors ventes annulées)
    data = []
    for m in mois_indices:
        montant = db.session.query(func.sum(Vente.montant_paye)).filter(
            extract('month', Vente.date) == m,
            Vente.statut != 'annulee'
        ).scalar() or 0
        data.append(float(montant))

    # 📊 MONTANT EN CREDIT PAR MOIS (hors ventes annulées)
    data_credits = []
    for m in mois_indices:
        montant = db.session.query(func.sum(Vente.reste)).filter(
            extract('month', Vente.date) == m,
            Vente.statut.in_(["credit", "precompte"])
        ).scalar() or 0
        data_credits.append(float(montant))

    # 🔥 VENTES RECENTES (tableau historique, hors annulées)
    ventes_recentes = Vente.query.filter(
        Vente.statut != 'annulee'
    ).order_by(Vente.id.desc()).limit(5).all()

    return render_template(
        "dashboard.html",
        total_clients=total_clients,
        total_articles=total_articles,
        total_ventes=total_ventes,
        total_credits=total_credits,
        total_chiffre=total_chiffre,
        total_paiements=total_paiements,
        total_reste_credit=total_reste_credit,
        total_prix_articles=total_prix_articles,
        total_montant_ventes=total_montant_ventes,
        labels=labels,
        data=data,
        data_credits=data_credits,
        ventes_recentes=ventes_recentes
    )

