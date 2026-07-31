from flask import render_template, send_file
from . import routes
from ..modeles import Credit, Vente
from flask_login import login_required
from datetime import datetime, timedelta
from io import BytesIO
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import cm


# ================= LISTE CREDIT =================
@routes.route('/credit')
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


# ================= EXPORT EXCEL DES CREDITS =================
@routes.route('/credit/export')
@login_required
def export_credit_excel():
    credits = Credit.query.order_by(Credit.date.desc()).all()

    wb = Workbook()
    ws = wb.active
    ws.title = "Crédits"

    headers = ["ID", "Client", "Date", "Montant total", "Reste à payer", "Statut"]
    ws.append(headers)

    header_font = Font(name="Arial", bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="2563EB", end_color="2563EB", fill_type="solid")
    for col_num, _ in enumerate(headers, start=1):
        cell = ws.cell(row=1, column=col_num)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center")

    for c in credits:
        vente_liee = Vente.query.filter_by(id_credit=c.id).first()
        reste = float(vente_liee.reste) if vente_liee else 0

        ws.append([
            c.id,
            f"{c.client.nom} {c.client.prenom}" if c.client else "N/A",
            c.date.strftime("%d/%m/%Y %H:%M") if c.date else "",
            float(c.montant_total),
            reste,
            c.statut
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
        download_name="rapport_credits.xlsx",
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )


# ================= EXPORT PDF DES CREDITS =================
@routes.route('/credit/export/pdf')
@login_required
def export_credit_pdf():
    credits = Credit.query.order_by(Credit.date.desc()).all()

    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=1.5*cm, bottomMargin=1.5*cm)
    styles = getSampleStyleSheet()
    elements = []

    elements.append(Paragraph("Rapport des crédits clients", styles["Title"]))
    elements.append(Spacer(1, 12))

    data = [["ID", "Client", "Date", "Montant total", "Reste à payer", "Statut"]]

    for c in credits:
        vente_liee = Vente.query.filter_by(id_credit=c.id).first()
        reste = float(vente_liee.reste) if vente_liee else 0

        data.append([
            str(c.id),
            f"{c.client.nom} {c.client.prenom}" if c.client else "N/A",
            c.date.strftime("%d/%m/%Y") if c.date else "",
            f"{float(c.montant_total):.0f} FCFA",
            f"{reste:.0f} FCFA",
            c.statut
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
        download_name="rapport_credits.pdf",
        mimetype="application/pdf"
    )