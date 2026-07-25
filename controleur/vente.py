from flask import Blueprint,render_template,request,flash,redirect,url_for
from ..modeles import Client, Article, Vente, LigneVente, Credit, Detail_credit, Utilisateur, Paiement
from ..extensions import db
from werkzeug.security import generate_password_hash,check_password_hash
from flask_login import login_user, login_required, logout_user, current_user
from sqlalchemy import func, extract
from datetime import datetime,timedelta

routes = Blueprint("routes",__name__)
@routes.route.route('/addvente', methods=['GET','POST'])
@login_required
def addvente():
    if request.method == 'POST':

        id_client = int(request.form.get('client_id'))
        montant_paye = float(request.form.get('montant_paye') or 0)

        articles = request.form.getlist('article_id[]')
        quantites = request.form.getlist('quantite[]')
        prixs = request.form.getlist('prix_unitaire[]')

        # ✅ VERIFICATION DU STOCK AVANT TOUTE CREATION
        lignes_valides = []
        for article_id, quantite, prix in zip(articles, quantites, prixs):
            if not article_id or not quantite or not prix:
                continue

            article_obj = Article.query.get(int(article_id))
            quantite = int(quantite)

            if not article_obj:
                flash(f"Article introuvable", "error")
                return redirect(url_for('routes.addvente'))

            if article_obj.stock < quantite:
                flash(f"Stock insuffisant pour {article_obj.nom_art} (disponible: {article_obj.stock})", "error")
                return redirect(url_for('routes.addvente'))

            lignes_valides.append((article_obj, quantite, float(prix)))

        if not lignes_valides:
            flash("Ajoutez au moins un article", "error")
            return redirect(url_for('routes.addvente'))

        # ✅ CREATION VENTE
        vente = Vente(
            id_client=id_client,
            montant_paye=montant_paye,
            montant_total=0,
            reste=0,
            statut="en cours"
        )

        db.session.add(vente)
        db.session.flush()

        total = 0

        for article_obj, quantite, prix in lignes_valides:
            montant = quantite * prix

            ligne = LigneVente(
                id_vente=vente.id,
                id_article=article_obj.id,
                quantite=quantite,
                prix_unitaire=prix,
                montant=montant
            )

            # ✅ DECREMENT DU STOCK
            article_obj.stock -= quantite

            total += montant
            db.session.add(ligne)

        # ✅ Mise à jour vente
        vente.montant_total = total
        vente.reste = total - vente.montant_paye

        # ✅ Statut automatique
        if vente.montant_paye == 0:
            vente.statut = "credit"
        elif vente.montant_paye < total:
            vente.statut = "precompte"
        else:
            vente.statut = "complet"

        # ================= CREDIT AUTO =================
        if vente.statut in ["credit", "precompte"]:

            credit = Credit(
                montant_total=vente.montant_total,
                statut=vente.statut,
                id_client=vente.id_client
            )

            db.session.add(credit)
            db.session.flush()

            vente.id_credit = credit.id

            for ligne in vente.lignes:
                detail = Detail_credit(
                    quantite=ligne.quantite,
                    prix_unitaire=ligne.prix_unitaire,
                    montant=ligne.montant,
                    montant_payer=vente.montant_paye,
                    rest_a_payer=vente.reste,
                    credit=credit.id,
                    article=ligne.id_article
                )
                db.session.add(detail)

        db.session.commit()

        flash("✅ Vente ajoutée avec succès", "success")
        return redirect(url_for('routes.vente'))

    clients = Client.query.all()
    articles = Article.query.all()
    return render_template("addvente.html", clients=clients, articles=articles)


@routes.route.route('/vente')
@login_required
def vente():
    ventes = Vente.query.order_by(Vente.id.desc()).all()

    en_retard = {}
    for v in ventes:
        en_retard[v.id] = (
            v.statut in ['credit', 'precompte'] and
            v.date and (datetime.utcnow() - v.date) > timedelta(days=30)
        )

    return render_template("vente.html", ventes=ventes, en_retard=en_retard)


# ================= DETAIL VENTE =================

@routes.route('/vente/<int:id>')
@login_required
def detail_vente(id):
    vente = Vente.query.get_or_404(id)
    paiements = Paiement.query.filter_by(id_vente=vente.id).order_by(Paiement.date.asc()).all()
    return render_template("detail_vente.html", vente=vente, paiements=paiements)


# ================= SUPPRESSION VENTE =================

@routes.route.route('/suprimvente/<int:id>')
@login_required
def supprimvente(id):

    
    vente = Vente.query.get_or_404(id)

    # 🔥 supprimer lignes
    for ligne in vente.lignes:
        db.session.delete(ligne)

    # 🔥 supprimer crédit lié (IMPORTANT)
    if hasattr(vente, 'id_credit') and vente.id_credit:
        credit = Credit.query.get(vente.id_credit)

        if credit:
            for d in credit.details:
                db.session.delete(d)
            db.session.delete(credit)

    db.session.delete(vente)
    db.session.commit()

    flash("Vente supprimée", "success")
    return redirect(url_for('routes.vente'))


# ================= ANNULATION VENTE (soft) =================
@routes.route.route('/annulervente/<int:id>')
@login_required
def annulervente(id):
    vente = Vente.query.get_or_404(id)

    if vente.statut == "annulee":
        flash("Cette vente est déjà annulée", "error")
        return redirect(url_for('routes.vente'))

    # ✅ REMISE EN STOCK
    for ligne in vente.lignes:
        if ligne.article:
            ligne.article.stock += ligne.quantite

    # ✅ ANNULATION DU CREDIT LIE (soft aussi)
    if vente.id_credit:
        credit = Credit.query.get(vente.id_credit)
        if credit:
            credit.statut = "annulee"

    # ✅ PASSAGE EN STATUT ANNULEE (pas de suppression physique)
    vente.statut = "annulee"

    db.session.commit()

    flash("Vente annulée, stock remis à jour", "success")
    return redirect(url_for('routes.vente'))