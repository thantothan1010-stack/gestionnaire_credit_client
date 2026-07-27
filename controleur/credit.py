from flask import render_template, send_file
from . import routes
from ..modeles import Credit, Vente
from flask_login import login_required
from datetime import datetime, timedelta
from io import BytesIO
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment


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