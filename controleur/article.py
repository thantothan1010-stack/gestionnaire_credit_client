from flask import render_template, request, flash, redirect, url_for, send_file
from . import routes
from ..modeles import Article, LigneVente, Detail_credit, Vente
from ..extensions import db
from flask_login import login_required
from ..utils import admin_required
from sqlalchemy import func, extract
from datetime import datetime
from io import BytesIO
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import cm


# ================= ARTICLE =================
@routes.route('/addarticle', methods=['GET', 'POST'])
@login_required
def addarticle():
    if request.method == 'POST':
        prix_achat = float(request.form.get('prix_achat') or 0)
        prix_unitaire = float(request.form.get('prix_unitaire') or 0)

        if prix_achat > prix_unitaire:
            flash("Le prix d'achat ne peut pas dépasser le prix de vente ❌", "error")
            return redirect(url_for('routes.addarticle'))

        article = Article(
            nom_art=request.form.get('nom_art'),
            prix_achat=prix_achat,
            prix_unitaire=prix_unitaire,
            stock=request.form.get('stock'),
            description=request.form.get('description')
        )
        db.session.add(article)
        db.session.commit()
        return redirect(url_for('routes.article'))

    return render_template("addarticle.html")


@routes.route('/article')
@login_required
def article():
    articles = Article.query.all()

    ventes_par_article = {}
    for a in articles:
        nb_ventes = LigneVente.query.filter_by(id_article=a.id).count()
        ventes_par_article[a.id] = nb_ventes

    return render_template("article.html", articles=articles, ventes_par_article=ventes_par_article)


@routes.route('/modifarticleAffichage')
@login_required
def modifarticleAffiche():
    articles = Article.query.all()
    return render_template("modifarticleAffiche.html", articles=articles)


@routes.route('/modifarticle/<int:id>', methods=['POST'])
@login_required
def modifarticle(id):
    article = Article.query.get(id)

    prix_achat = float(request.form.get('prix_achat') or 0)
    prix_unitaire = float(request.form.get('prix_unitaire') or 0)

    if prix_achat > prix_unitaire:
        flash("Le prix d'achat ne peut pas dépasser le prix de vente ❌", "error")
        return redirect(url_for('routes.mise_a_jour', id=id))

    article.nom_art = request.form.get('nom_art')
    article.prix_achat = prix_achat
    article.prix_unitaire = prix_unitaire
    article.stock = request.form.get('stock')
    article.description = request.form.get('description')

    db.session.commit()
    return redirect(url_for('routes.modifarticleAffiche'))


@routes.route('/modifarticle/<int:id>', methods=['GET'])
@login_required
def mise_a_jour(id):
    article = Article.query.get(id)
    return render_template('modifarticle.html', article=article)


@routes.route('/supprimarticleAffichage')
@login_required
@admin_required
def supprimarticleAffiche():
    articles = Article.query.all()
    return render_template("supprimarticleAffiche.html", articles=articles)


@routes.route('/supprimarticle/<int:id>')
@login_required
@admin_required
def supprimarticle(id):
    article_delete = Article.query.get_or_404(id)

    deja_vendu = LigneVente.query.filter_by(id_article=id).first() or \
                 Detail_credit.query.filter_by(article=id).first()

    if deja_vendu:
        flash("Impossible de supprimer : cet article a déjà été vendu (historique conservé)", "error")
        return redirect(url_for('routes.article'))

    db.session.delete(article_delete)
    db.session.commit()
    flash("Article supprimé !", "success")
    return redirect(url_for('routes.article'))


# ================= BENEFICE (RECETTE) =================
@routes.route('/benefice')
@login_required
def benefice():
    lignes = db.session.query(LigneVente).join(Vente).filter(Vente.statut != 'annulee').all()

    chiffre_affaires = 0
    cout_total = 0

    for ligne in lignes:
        chiffre_affaires += float(ligne.montant)
        if ligne.article:
            cout_total += float(ligne.article.prix_achat) * ligne.quantite

    benefice_net = chiffre_affaires - cout_total
    marge = (benefice_net / chiffre_affaires * 100) if chiffre_affaires else 0

    mois_noms = ["Jan", "Fév", "Mars", "Avr", "Mai", "Juin",
                 "Juil", "Aoû", "Sep", "Oct", "Nov", "Déc"]
    mois_actuel = datetime.now().month
    mois_indices = [((mois_actuel - i - 1) % 12) + 1 for i in range(5, -1, -1)]
    labels = [mois_noms[m - 1] for m in mois_indices]

    ca_mensuel = []
    cout_mensuel = []
    for m in mois_indices:
        lignes_mois = db.session.query(LigneVente).join(Vente).filter(
            Vente.statut != 'annulee',
            extract('month', Vente.date) == m
        ).all()
        ca_m = sum(float(l.montant) for l in lignes_mois)
        cout_m = sum(float(l.article.prix_achat) * l.quantite for l in lignes_mois if l.article)
        ca_mensuel.append(ca_m)
        cout_mensuel.append(ca_m - cout_m)

    return render_template(
        "benefice.html",
        chiffre_affaires=chiffre_affaires,
        cout_total=cout_total,
        benefice_net=benefice_net,
        marge=marge,
        labels=labels,
        ca_mensuel=ca_mensuel,
        benefice_mensuel=cout_mensuel
    )


# ================= EXPORT EXCEL DES ARTICLES =================
@routes.route('/article/export')
@login_required
def export_article_excel():
    articles = Article.query.all()

    wb = Workbook()
    ws = wb.active
    ws.title = "Articles"

    headers = ["ID", "Nom", "Prix d'achat", "Prix de vente", "Stock", "Description", "Ventes"]
    ws.append(headers)

    header_font = Font(name="Arial", bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="2563EB", end_color="2563EB", fill_type="solid")
    for col_num, _ in enumerate(headers, start=1):
        cell = ws.cell(row=1, column=col_num)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center")

    for a in articles:
        nb_ventes = LigneVente.query.filter_by(id_article=a.id).count()
        ws.append([
            a.id,
            a.nom_art,
            float(a.prix_achat),
            float(a.prix_unitaire),
            a.stock,
            a.description,
            nb_ventes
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
        download_name="rapport_articles.xlsx",
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )


# ================= EXPORT PDF DES ARTICLES =================
@routes.route('/article/export/pdf')
@login_required
def export_article_pdf():
    articles = Article.query.all()

    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=1.5*cm, bottomMargin=1.5*cm)
    styles = getSampleStyleSheet()
    elements = []

    elements.append(Paragraph("Rapport des articles", styles["Title"]))
    elements.append(Spacer(1, 12))

    data = [["ID", "Nom", "Prix d'achat", "Prix de vente", "Stock", "Ventes"]]

    for a in articles:
        nb_ventes = LigneVente.query.filter_by(id_article=a.id).count()
        data.append([
            str(a.id),
            a.nom_art,
            f"{float(a.prix_achat):.0f} FCFA",
            f"{float(a.prix_unitaire):.0f} FCFA",
            str(a.stock),
            str(nb_ventes)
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
        download_name="rapport_articles.pdf",
        mimetype="application/pdf"
    )