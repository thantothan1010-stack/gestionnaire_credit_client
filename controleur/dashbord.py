from flask import render_template
from . import routes
from ..modeles import Client, Article, Vente, Credit, Paiement, LigneVente
from ..extensions import db
from flask_login import login_required
from sqlalchemy import func, extract
from datetime import datetime, timedelta


# 🔥 DASHBOARD
@routes.route('/dashboard')
@login_required
def dashboard():

    total_clients = Client.query.count()
    total_articles = Article.query.count()
    total_ventes = Vente.query.filter(Vente.statut != 'annulee').count()
    total_credits = Credit.query.filter(Credit.statut != 'annulee').count()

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

    # 🆕 PANIER MOYEN
    panier_moyen = (float(total_chiffre) / total_ventes) if total_ventes else 0

    # 🆕 CLIENT LE PLUS FIDÈLE (le plus grand nombre de ventes)
    client_fidele_row = db.session.query(
        Client.nom, Client.prenom, func.count(Vente.id).label('nb')
    ).join(Vente, Vente.id_client == Client.id).filter(
        Vente.statut != 'annulee'
    ).group_by(Client.id, Client.nom, Client.prenom).order_by(func.count(Vente.id).desc()).first()

    if client_fidele_row:
        client_fidele_nom = f"{client_fidele_row[0]} {client_fidele_row[1]}"
        client_fidele_nb = client_fidele_row[2]
    else:
        client_fidele_nom = "Aucun"
        client_fidele_nb = 0

    # 🆕 ARTICLE LE PLUS VENDU (quantité cumulée)
    article_top_row = db.session.query(
        Article.nom_art, func.sum(LigneVente.quantite).label('qte')
    ).join(LigneVente, LigneVente.id_article == Article.id).group_by(
        Article.id, Article.nom_art
    ).order_by(func.sum(LigneVente.quantite).desc()).first()

    if article_top_row:
        article_top_nom = article_top_row[0]
        article_top_qte = article_top_row[1]
    else:
        article_top_nom = "Aucun"
        article_top_qte = 0

    mois_noms = ["Jan", "Fév", "Mars", "Avr", "Mai", "Juin",
                 "Juil", "Aoû", "Sep", "Oct", "Nov", "Déc"]

    mois_actuel = datetime.now().month
    mois_indices = [((mois_actuel - i - 1) % 12) + 1 for i in range(5, -1, -1)]
    labels = [mois_noms[m - 1] for m in mois_indices]

    data = []
    for m in mois_indices:
        montant = db.session.query(func.sum(Vente.montant_paye)).filter(
            extract('month', Vente.date) == m,
            Vente.statut != 'annulee'
        ).scalar() or 0
        data.append(float(montant))

    data_credits = []
    for m in mois_indices:
        montant = db.session.query(func.sum(Vente.reste)).filter(
            extract('month', Vente.date) == m,
            Vente.statut.in_(["credit", "precompte"])
        ).scalar() or 0
        data_credits.append(float(montant))

    ventes_recentes = Vente.query.filter(
        Vente.statut != 'annulee'
    ).order_by(Vente.id.desc()).limit(5).all()

    # 💰 DERNIERS VERSEMENTS (tous clients confondus)
    derniers_versements = Paiement.query.order_by(Paiement.date.desc()).limit(5).all()
    # 🆕 CLIENTS EN RETARD (crédit non soldé depuis plus de 30 jours)
    seuil_retard = datetime.utcnow() - timedelta(days=30)
    nb_clients_en_retard = db.session.query(Vente.id_client).filter(
        Vente.statut.in_(['credit', 'precompte']),
        Vente.date < seuil_retard
    ).distinct().count()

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
        panier_moyen=panier_moyen,
        client_fidele_nom=client_fidele_nom,
        client_fidele_nb=client_fidele_nb,
        article_top_nom=article_top_nom,
        article_top_qte=article_top_qte,
        labels=labels,
        data=data,
        data_credits=data_credits,
        ventes_recentes=ventes_recentes,
        derniers_versements=derniers_versements,
        nb_clients_en_retard=nb_clients_en_retard
    )
