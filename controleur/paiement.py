from flask import render_template, request, flash, redirect, url_for, send_file
from . import routes
from ..modeles import Vente, Credit, Paiement
from ..extensions import db
from flask_login import login_required
from io import BytesIO
from reportlab.lib.pagesizes import A5
from reportlab.pdfgen import canvas
from ..utils import log_action


# ================= VERSER UN PAIEMENT =================
@routes.route('/vente/<int:id>/payer', methods=['GET', 'POST'])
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

        paiement = Paiement(id_vente=vente.id, montant=montant)
        db.session.add(paiement)

        vente.montant_paye = float(vente.montant_paye) + montant
        vente.reste = float(vente.montant_total) - vente.montant_paye

        if vente.reste <= 0:
            vente.statut = "complet"
        else:
            vente.statut = "precompte"

        if vente.id_credit:
            credit = Credit.query.get(vente.id_credit)
            if credit:
                credit.statut = vente.statut

                for detail in credit.details:
                    detail.montant_payer = vente.montant_paye
                    detail.rest_a_payer = vente.reste
                    log_action("Paiement enregistré", f"Vente #{vente.id} - {montant} FCFA")

        db.session.commit()

        flash(f"✅ Paiement de {montant} FCFA enregistré", "success")
        return redirect(url_for('routes.detail_vente', id=vente.id))

    return render_template("payer_vente.html", vente=vente)


# ================= REÇU PDF =================
@routes.route('/paiement/<int:id>/recu')
@login_required
def recu_paiement(id):
    paiement = Paiement.query.get_or_404(id)
    vente = paiement.vente
    client = vente.client if vente else None

    buffer = BytesIO()
    c = canvas.Canvas(buffer, pagesize=A5)
    width, height = A5

    y = height - 50
    c.setFont("Helvetica-Bold", 16)
    c.drawCentredString(width / 2, y, "REÇU DE PAIEMENT")
    y -= 30

    c.setFont("Helvetica", 11)
    c.drawString(40, y, f"Reçu N° : {paiement.id}")
    y -= 20
    c.drawString(40, y, f"Date : {paiement.date.strftime('%d/%m/%Y')}")
    y -= 20
    c.drawString(40, y, f"Heure : {paiement.date.strftime('%H:%M')}")
    y -= 30

    c.line(40, y, width - 40, y)
    y -= 25

    nom_client = f"{client.nom} {client.prenom}" if client else "N/A"
    c.drawString(40, y, f"Client : {nom_client}")
    y -= 20
    c.drawString(40, y, f"Vente concernée : #{vente.id}" if vente else "Vente : N/A")
    y -= 30

    c.setFont("Helvetica-Bold", 13)
    c.drawString(40, y, f"Montant versé : {paiement.montant} FCFA")
    y -= 25

    c.setFont("Helvetica", 11)
    if vente:
        c.drawString(40, y, f"Reste à payer : {vente.reste} FCFA")
    y -= 40

    c.setFont("Helvetica-Oblique", 9)
    c.drawCentredString(width / 2, y, "Merci pour votre paiement.")

    c.showPage()
    c.save()
    buffer.seek(0)

    return send_file(
        buffer,
        as_attachment=True,
        download_name=f"recu_paiement_{paiement.id}.pdf",
        mimetype='application/pdf'
    )