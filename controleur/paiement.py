from flask import Blueprint,render_template,request,flash,redirect,url_for
from ..modeles import Client, Article, Vente, LigneVente, Credit, Detail_credit, Utilisateur, Paiement
from ..extensions import db
from werkzeug.security import generate_password_hash,check_password_hash
from flask_login import login_user, login_required, logout_user, current_user
from sqlalchemy import func, extract
from datetime import datetime,timedelta

routes = Blueprint("routes",__name__)

# ================= VERSER UN PAIEMENT =================
@routes.route.route('/vente/<int:id>/payer', methods=['GET', 'POST'])
@login_required
def payer_vente(id):
    vente = Vente.query.get_or_404(id)

    if vente.statut == "annulee":
        flash("Impossible de payer une vente annulée", "error")
        return redirect(url_for('routes.detail_vente', id=vente.id))

    if vente.statut == "complet":
        flash("Cette vente est déjà entièrement payée", "error")
        return redirect(url_for('routes.detail_vente', id=vente.id))

    if request.method == 'POST':
        montant = float(request.form.get('montant') or 0)

        if montant <= 0:
            flash("Le montant doit être supérieur à 0", "error")
            return redirect(url_for('routes.payer_vente', id=id))

        if montant > float(vente.reste):
            flash(f"Le montant dépasse le reste à payer ({vente.reste} FCFA)", "error")
            return redirect(url_for('routes.payer_vente', id=id))

        # ✅ ENREGISTREMENT DU PAIEMENT
        paiement = Paiement(id_vente=vente.id, montant=montant)
        db.session.add(paiement)

        # ✅ MISE A JOUR DE LA VENTE
        vente.montant_paye = float(vente.montant_paye) + montant
        vente.reste = float(vente.montant_total) - vente.montant_paye

        if vente.reste <= 0:
            vente.statut = "complet"
        else:
            vente.statut = "precompte"

        # ✅ MISE A JOUR DU CREDIT LIE + DE SES DETAILS (❗ CE QUI MANQUAIT)
        if vente.id_credit:
            credit = Credit.query.get(vente.id_credit)
            if credit:
                credit.statut = vente.statut

                for detail in credit.details:
                    detail.montant_payer = vente.montant_paye
                    detail.rest_a_payer = vente.reste

        db.session.commit()

        flash(f"✅ Paiement de {montant} FCFA enregistré", "success")
        return redirect(url_for('routes.detail_vente', id=vente.id))

    return render_template("payer_vente.html", vente=vente)