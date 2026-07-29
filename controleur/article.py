from flask import render_template, request, flash, redirect, url_for, send_file
from . import routes
from ..modeles import Article, LigneVente, Detail_credit
from ..extensions import db
from flask_login import login_required
from io import BytesIO
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment


# ================= ARTICLE =================
@routes.route('/addarticle', methods=['GET', 'POST'])
@login_required
def addarticle():
    if request.method == 'POST':
        article = Article(
            nom_art=request.form.get('nom_art'),
            prix_unitaire=request.form.get('prix_unitaire'),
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

    article.nom_art = request.form.get('nom_art')
    article.prix_unitaire = request.form.get('prix_unitaire')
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
def supprimarticleAffiche():
    articles = Article.query.all()
    return render_template("supprimarticleAffiche.html", articles=articles)


@routes.route('/supprimarticle/<int:id>')
@login_required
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


# ================= EXPORT EXCEL DES ARTICLES =================
@routes.route('/article/export')
@login_required
def export_article_excel():
    articles = Article.query.all()

    wb = Workbook()
    ws = wb.active
    ws.title = "Articles"

    headers = ["ID", "Nom", "Prix unitaire", "Stock", "Description", "Ventes"]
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