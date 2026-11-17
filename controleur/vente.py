from flask import render_template, request, flash, redirect, url_for, send_file
from . import routes
from ..modeles import Client, Article, Vente, LigneVente, Credit, Detail_credit, Paiement
from ..extensions import db
from flask_login import login_required
from datetime import datetime, timedelta
from io import BytesIO
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from reportlab.lib.pagesizes import A4, A5
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.pdfgen import canvas
from flask import request as flask_request
from sqlalchemy import extract
from ..utils import log_action, admin_required


# ================= AJOUT VENTE =================
@routes.route('/addvente', methods=['GET', 'POST'])
@login_required
def addvente():
    if request.method == 'POST':

        id_client = int(request.form.get('client_id'))
        montant_paye = float(request.form.get('montant_paye') or 0)

        articles = request.form.getlist('article_id[]')
        quantites = request.form.getlist('quantite[]')
        prixs = request.form.getlist('prix_unitaire[]')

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

            article_obj.stock -= quantite

            total += montant
            db.session.add(ligne)

        vente.montant_total = total
        vente.reste = total - vente.montant_paye

        if vente.montant_paye == 0:
            vente.statut = "credit"
        elif vente.montant_paye < total:
            vente.statut = "precompte"
        else:
            vente.statut = "complet"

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


@routes.route('/vente')
@login_required
def vente():
    statut_filtre = flask_request.args.get('statut', '')
    mois_filtre = flask_request.args.get('mois', '')

    query = Vente.query

    if statut_filtre:
        query = query.filter(Vente.statut == statut_filtre)

    if mois_filtre:
        query = query.filter(extract('month', Vente.date) == int(mois_filtre))

    page = flask_request.args.get('page', 1, type=int)
    pagination = query.order_by(Vente.id.desc()).paginate(page=page, per_page=15, error_out=False)
    ventes = pagination.items

    en_retard = {}
    for v in ventes:
        en_retard[v.id] = (
            v.statut in ['credit', 'precompte'] and
            v.date and (datetime.utcnow() - v.date) > timedelta(days=30)
        )

    return render_template(
        "vente.html",
        ventes=ventes,
        en_retard=en_retard,
        statut_filtre=statut_filtre,
        mois_filtre=mois_filtre,
        pagination=pagination
    )


# ================= DETAIL VENTE =================
@routes.route('/vente/<int:id>')
@login_required
def detail_vente(id):
    vente = Vente.query.get_or_404(id)
    paiements = Paiement.query.filter_by(id_vente=vente.id).order_by(Paiement.date.asc()).all()
    return render_template("detail_vente.html", vente=vente, paiements=paiements)


# ================= SUPPRESSION D'UNE VENTE (uniquement si annulée) =================
@routes.route('/suprimvente/<int:id>')
@login_required
@admin_required
def supprimvente(id):
    vente = Vente.query.get_or_404(id)

    if vente.statut != "annulee":
        flash("Seule une vente annulée peut être supprimée. Annulez-la d'abord ❌", "error")
        return redirect(url_for('routes.vente'))

    nom_client = f"{vente.client.nom} {vente.client.prenom}" if vente.client else "N/A"
    details_log = f"Vente #{vente.id} - {nom_client} - {vente.montant_total} FCFA"

    credit = Credit.query.get(vente.id_credit) if vente.id_credit else None

    # Versements et lignes d'articles de cette vente
    Paiement.query.filter_by(id_vente=vente.id).delete()
    LigneVente.query.filter_by(id_vente=vente.id).delete()

    db.session.delete(vente)
    db.session.flush()

    # Crédit lié et ses détails
    if credit:
        Detail_credit.query.filter_by(credit=credit.id).delete()
        db.session.delete(credit)

    log_action("Suppression vente annulée", details_log)
    db.session.commit()

    flash("Vente annulée supprimée définitivement ✅", "success")
    return redirect(url_for('routes.vente'))


# ================= ANNULATION VENTE (soft) =================
@routes.route('/annulervente/<int:id>')
@login_required
def annulervente(id):
    vente = Vente.query.get_or_404(id)

    if vente.statut == "annulee":
        flash("Cette vente est déjà annulée", "error")
        return redirect(url_for('routes.vente'))

    for ligne in vente.lignes:
        if ligne.article:
            ligne.article.stock += ligne.quantite

    if vente.id_credit:
        credit = Credit.query.get(vente.id_credit)
        if credit:
            credit.statut = "annulee"

    vente.statut = "annulee"

    db.session.commit()

    flash("Vente annulée, stock remis à jour", "success")
    return redirect(url_for('routes.vente'))


# ================= REÇU DU PAIEMENT INITIAL (comptant ou acompte) =================
@routes.route('/vente/<int:id>/recu')
@login_required
def recu_vente(id):
    vente = Vente.query.get_or_404(id)
    client = vente.client

    buffer = BytesIO()
    c = canvas.Canvas(buffer, pagesize=A5)
    width, height = A5

    y = height - 50
    c.setFont("Helvetica-Bold", 16)
    c.drawCentredString(width / 2, y, "REÇU DE PAIEMENT")
    y -= 30

    c.setFont("Helvetica", 11)
    c.drawString(40, y, f"Vente N° : {vente.id}")
    y -= 20
    c.drawString(40, y, f"Date : {vente.date.strftime('%d/%m/%Y') if vente.date else ''}")
    y -= 20
    c.drawString(40, y, f"Heure : {vente.date.strftime('%H:%M') if vente.date else ''}")
    y -= 30

    c.line(40, y, width - 40, y)
    y -= 25

    nom_client = f"{client.nom} {client.prenom}" if client else "N/A"
    c.drawString(40, y, f"Client : {nom_client}")
    y -= 20
    c.drawString(40, y, f"Montant total de la vente : {vente.montant_total} FCFA")
    y -= 30

    c.setFont("Helvetica-Bold", 13)
    c.drawString(40, y, f"Montant payé (comptant) : {vente.montant_paye} FCFA")
    y -= 25

    c.setFont("Helvetica", 11)
    if float(vente.reste) > 0:
        c.drawString(40, y, f"Reste à payer : {vente.reste} FCFA")
    else:
        c.drawString(40, y, "Statut : Payé intégralement ✅")
    y -= 40

    c.setFont("Helvetica-Oblique", 9)
    c.drawCentredString(width / 2, y, "Merci pour votre achat.")

    c.showPage()
    c.save()
    buffer.seek(0)

    return send_file(
        buffer,
        as_attachment=True,
        download_name=f"recu_vente_{vente.id}.pdf",
        mimetype="application/pdf"
    )


# ================= EXPORT EXCEL DES VENTES =================
@routes.route('/vente/export')
@login_required
def export_vente_excel():
    ventes = Vente.query.order_by(Vente.id.desc()).all()

    wb = Workbook()
    ws = wb.active
    ws.title = "Ventes"

    headers = ["ID", "Client", "Date", "Heure", "Total", "Payé", "Reste", "Statut"]
    ws.append(headers)

    header_font = Font(name="Arial", bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="2563EB", end_color="2563EB", fill_type="solid")
    for col_num, _ in enumerate(headers, start=1):
        cell = ws.cell(row=1, column=col_num)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center")

    for v in ventes:
        ws.append([
            v.id,
            f"{v.client.nom} {v.client.prenom}" if v.client else "N/A",
            v.date.strftime("%d/%m/%Y") if v.date else "",
            v.date.strftime("%H:%M") if v.date else "",
            float(v.montant_total),
            float(v.montant_paye),
            float(v.reste),
            v.statut
        ])

    for col_cells in ws.columns:
        length = max(len(str(cell.value)) if cell.value is not None else 0 for cell in col_cells)
        ws.column_dimensions[col_cells[0].column_letter].width = length + 4

    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.font = Font(name="Arial")

    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)

    return send_file(
        buffer,
        as_attachment=True,
        download_name="rapport_ventes.xlsx",
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )


# ================= EXPORT PDF DES VENTES =================
@routes.route('/vente/export/pdf')
@login_required
def export_vente_pdf():
    ventes = Vente.query.order_by(Vente.id.desc()).all()

    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=1.5*cm, bottomMargin=1.5*cm)
    styles = getSampleStyleSheet()
    elements = []

    elements.append(Paragraph("Rapport des ventes", styles["Title"]))
    elements.append(Spacer(1, 12))

    data = [["ID", "Client", "Date", "Total", "Payé", "Reste", "Statut"]]

    for v in ventes:
        data.append([
            str(v.id),
            f"{v.client.nom} {v.client.prenom}" if v.client else "N/A",
            v.date.strftime("%d/%m/%Y") if v.date else "",
            f"{float(v.montant_total):.0f} FCFA",
            f"{float(v.montant_paye):.0f} FCFA",
            f"{float(v.reste):.0f} FCFA",
            v.statut
        ])

    table = Table(data, repeatRows=1)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#2563eb")),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 8),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
    ]))

    elements.append(table)
    doc.build(elements)
    buffer.seek(0)

    return send_file(
        buffer,
        as_attachment=True,
        download_name="rapport_ventes.pdf",
        mimetype="application/pdf"
    )