from flask import render_template, request, flash, redirect, url_for, send_file
from . import routes
from ..modeles import Client, Vente, Paiement
from ..extensions import db
from flask_login import login_required
from sqlalchemy import func
from io import BytesIO
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import cm


# ================= CLIENT =================
@routes.route('/addclient', methods=['GET', 'POST'])
@login_required
def addclient():
    if request.method == 'POST':
        nom = request.form.get('nom')
        prenom = request.form.get('prenom')
        telephone = request.form.get('telephone')
        adresse = request.form.get('adresse')

        if Client.query.filter_by(telephone=telephone).first():
            flash("Ce numéro de téléphone est déjà utilisé par un autre client ❌", "error")
            return redirect(url_for('routes.addclient'))

        new_client = Client(nom=nom, prenom=prenom, telephone=telephone, adresse=adresse)
        db.session.add(new_client)
        db.session.commit()

        flash("Client ajouté !", "success")
        return redirect(url_for('routes.client'))

    return render_template("addclient.html")


@routes.route('/client')
@login_required
def client():
    clients = Client.query.all()

    credits_en_cours = {}
    for c in clients:
        total_reste = db.session.query(func.sum(Vente.reste)).filter(
            Vente.id_client == c.id,
            Vente.statut.in_(['credit', 'precompte'])
        ).scalar() or 0
        credits_en_cours[c.id] = float(total_reste)

    return render_template("client.html", clients=clients, credits_en_cours=credits_en_cours)


@routes.route('/modifclientAffichage')
@login_required
def modifclientAffiche():
    clients = Client.query.all()
    return render_template("modifclientAffiche.html", clients=clients)


@routes.route('/modifclient/<int:id>', methods=['POST'])
@login_required
def modifclient(id):
    client = Client.query.get_or_404(id)

    nouveau_telephone = request.form.get('telephone')
    existant = Client.query.filter_by(telephone=nouveau_telephone).first()
    if existant and existant.id != client.id:
        flash("Ce numéro de téléphone est déjà utilisé par un autre client ❌", "error")
        return redirect(url_for('routes.show_update_form', id=id))

    client.nom = request.form.get('nom')
    client.prenom = request.form.get('prenom')
    client.telephone = nouveau_telephone
    client.adresse = request.form.get('adresse')

    db.session.commit()
    flash("Client modifié !", "success")
    return redirect(url_for('routes.client'))


@routes.route('/modifclient/<int:id>', methods=['GET'])
@login_required
def show_update_form(id):
    client = Client.query.get_or_404(id)
    return render_template('modifclient.html', client=client)


@routes.route('/client/<int:id>/historique')
@login_required
def historique_client(id):
    client = Client.query.get_or_404(id)

    ventes = Vente.query.filter_by(id_client=id).order_by(Vente.date.desc()).all()

    total_reste = sum(
        float(v.reste) for v in ventes if v.statut in ['credit', 'precompte']
    )
    total_achete = sum(float(v.montant_total) for v in ventes)
    total_paye = sum(float(v.montant_paye) for v in ventes)

    vente_ids = [v.id for v in ventes]
    paiements = (
        Paiement.query.filter(Paiement.id_vente.in_(vente_ids))
        .order_by(Paiement.date.desc())
        .all()
        if vente_ids else []
    )

    return render_template(
        "historique_client.html",
        client=client,
        ventes=ventes,
        total_reste=total_reste,
        total_achete=total_achete,
        total_paye=total_paye,
        paiements=paiements
    )


@routes.route('/supprimclientAffichage')
@login_required
def supprimclientAffiche():
    flash("La suppression d'un client n'est pas autorisée pour préserver l'historique des ventes et crédits.", "error")
    return redirect(url_for('routes.client'))


@routes.route('/supprimclient/<int:id>')
@login_required
def supprimclient(id):
    flash("La suppression d'un client n'est pas autorisée pour préserver l'historique des ventes et crédits.", "error")
    return redirect(url_for('routes.client'))


# ================= EXPORT EXCEL DES CLIENTS =================
@routes.route('/client/export')
@login_required
def export_client_excel():
    clients = Client.query.all()

    wb = Workbook()
    ws = wb.active
    ws.title = "Clients"

    headers = ["ID", "Nom", "Prénom", "Téléphone", "Adresse", "Date création", "Crédit en cours (FCFA)"]
    ws.append(headers)

    header_font = Font(name="Arial", bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="2563EB", end_color="2563EB", fill_type="solid")
    for col_num, _ in enumerate(headers, start=1):
        cell = ws.cell(row=1, column=col_num)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center")

    for c in clients:
        total_reste = db.session.query(func.sum(Vente.reste)).filter(
            Vente.id_client == c.id,
            Vente.statut.in_(['credit', 'precompte'])
        ).scalar() or 0

        ws.append([
            c.id,
            c.nom,
            c.prenom,
            c.telephone,
            c.adresse,
            c.create_at.strftime("%d/%m/%Y") if c.create_at else "",
            float(total_reste)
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
        download_name="rapport_clients.xlsx",
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )


# ================= EXPORT PDF DES CLIENTS =================
@routes.route('/client/export/pdf')
@login_required
def export_client_pdf():
    clients = Client.query.all()

    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=1.5*cm, bottomMargin=1.5*cm)
    styles = getSampleStyleSheet()
    elements = []

    elements.append(Paragraph("Rapport des clients", styles["Title"]))
    elements.append(Spacer(1, 12))

    data = [["ID", "Nom", "Téléphone", "Adresse", "Crédit en cours"]]

    for c in clients:
        total_reste = db.session.query(func.sum(Vente.reste)).filter(
            Vente.id_client == c.id,
            Vente.statut.in_(['credit', 'precompte'])
        ).scalar() or 0

        data.append([
            str(c.id),
            f"{c.nom} {c.prenom}",
            c.telephone,
            c.adresse,
            f"{float(total_reste):.0f} FCFA"
        ])

    table = Table(data, repeatRows=1)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#2563eb")),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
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
        download_name="rapport_clients.pdf",
        mimetype="application/pdf"
    )