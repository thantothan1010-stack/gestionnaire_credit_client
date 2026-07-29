from flask import render_template, send_file
from . import routes
from ..modeles import Credit, Vente, Paiement
from flask_login import login_required
from io import BytesIO
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment


# ================= DETAIL CREDIT =================
@routes.route('/detail_credit/<int:id>')
@login_required
def detail_credit(id):
    credit = Credit.query.get_or_404(id)
    vente = Vente.query.filter_by(id_credit=credit.id).first()
    paiements = Paiement.query.filter_by(id_vente=vente.id).order_by(Paiement.date.asc()).all() if vente else []
    return render_template(
        "detail_credit.html",
        credit=credit,
        detail_credits=credit.details,
        vente=vente,
        paiements=paiements
    )

# ================= EXPORT EXCEL D'UN DETAIL CREDIT =================
@routes.route('/detail_credit/<int:id>/export')
@login_required
def export_detail_credit_excel(id):
    credit = Credit.query.get_or_404(id)
    vente = Vente.query.filter_by(id_credit=credit.id).first()
    paiements = Paiement.query.filter_by(id_vente=vente.id).order_by(Paiement.date.asc()).all() if vente else []

    wb = Workbook()

    header_font = Font(name="Arial", bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="2563EB", end_color="2563EB", fill_type="solid")

    # ---- Feuille 1 : Détail des articles du crédit ----
    ws1 = wb.active
    ws1.title = "Détail crédit"

    headers1 = ["ID", "Client", "Article", "Quantité", "Prix unitaire", "Montant", "Date", "Montant payé", "Reste à payer"]
    ws1.append(headers1)
    for col_num, _ in enumerate(headers1, start=1):
        cell = ws1.cell(row=1, column=col_num)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center")

    for d in credit.details:
        ws1.append([
            d.id,
            f"{d.credit_rel.client.nom} {d.credit_rel.client.prenom}" if d.credit_rel and d.credit_rel.client else "N/A",
            d.article_rel.nom_art if d.article_rel else "N/A",
            d.quantite,
            float(d.prix_unitaire),
            float(d.montant),
            d.date.strftime("%d/%m/%Y") if d.date else "",
            float(d.montant_payer),
            float(d.rest_a_payer)
        ])

    for col_cells in ws1.columns:
        length = max(len(str(cell.value)) if cell.value is not None else 0 for cell in col_cells)
        ws1.column_dimensions[col_cells[0].column_letter].width = length + 4

    for row in ws1.iter_rows(min_row=2):
        for cell in row:
            cell.font = Font(name="Arial")

    # ---- Feuille 2 : Détails des versements ----
    ws2 = wb.create_sheet("Versements")

    headers2 = ["Date", "Heure", "Type", "Montant"]
    ws2.append(headers2)
    for col_num, _ in enumerate(headers2, start=1):
        cell = ws2.cell(row=1, column=col_num)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center")

    if vente:
        ws2.append([
            vente.date.strftime("%d/%m/%Y") if vente.date else "",
            vente.date.strftime("%H:%M") if vente.date else "",
            "Vente à crédit (acompte initial)",
            float(vente.montant_paye)
        ])

    for p in paiements:
        ws2.append([
            p.date.strftime("%d/%m/%Y"),
            p.date.strftime("%H:%M"),
            "Avance / versement",
            float(p.montant)
        ])

    for col_cells in ws2.columns:
        length = max(len(str(cell.value)) if cell.value is not None else 0 for cell in col_cells)
        ws2.column_dimensions[col_cells[0].column_letter].width = length + 4

    for row in ws2.iter_rows(min_row=2):
        for cell in row:
            cell.font = Font(name="Arial")

    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)

    return send_file(
        buffer,
        as_attachment=True,
        download_name=f"detail_credit_{credit.id}.xlsx",
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )