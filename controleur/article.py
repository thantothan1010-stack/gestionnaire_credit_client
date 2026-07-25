from flask import Blueprint,render_template,request,flash,redirect,url_for
from ..modeles import Client, Article, Vente, LigneVente, Credit, Detail_credit, Utilisateur, Paiement
from ..extensions import db
from werkzeug.security import generate_password_hash,check_password_hash
from flask_login import login_user, login_required, logout_user, current_user
from sqlalchemy import func, extract
from datetime import datetime,timedelta

routes = Blueprint("routes",__name__)
@routes.route.route('/addarticle', methods=['GET','POST'])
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


@routes.route.route('/article')
@login_required
def article():
    articles = Article.query.all()

    ventes_par_article = {}
    for a in articles:
        nb_ventes = LigneVente.query.filter_by(id_article=a.id).count()
        ventes_par_article[a.id] = nb_ventes

    return render_template("article.html", articles=articles, ventes_par_article=ventes_par_article)

@routes.route.route('/modifarticleAffichage')
@login_required
def modifarticleAffiche():
    articles = Article.query.all()
    return render_template("modifarticleAffiche.html", articles=articles)


# ✅ correction route
@routes.route.route('/modifarticle/<int:id>', methods=['POST'])
@login_required
def modifarticle(id):
    article = Article.query.get(id)

    article.nom_art = request.form.get('nom_art')
    article.prix_unitaire = request.form.get('prix_unitaire')
    article.stock = request.form.get('stock')
    article.description = request.form.get('description')

    db.session.commit()
    return redirect(url_for('routes.modifarticleAffiche'))


# ✅ correction route
@routes.route.route('/modifarticle/<int:id>', methods=['GET'])
@login_required
def mise_a_jour(id):
    article = Article.query.get(id)
    return render_template('modifarticle.html', article=article)


@routes.route.route('/supprimarticleAffichage')
@login_required
def supprimarticleAffiche():
    articles = Article.query.all()
    return render_template("supprimarticleAffiche.html", articles=articles)


# ✅ correction route
@routes.route.route('/supprimarticle/<int:id>')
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