from flask import Blueprint,render_template,request,flash,redirect,url_for
from ..modeles import Client, Article, Vente, LigneVente, Credit, Detail_credit, Utilisateur, Paiement
from ..extensions import db
from werkzeug.security import generate_password_hash,check_password_hash
from flask_login import login_user, login_required, logout_user, current_user
from sqlalchemy import func, extract
from datetime import datetime,timedelta

routes = Blueprint("routes",__name__)
@routes.route.route('/addclient', methods=['GET','POST'])
@login_required
def addclient():
    if request.method == 'POST':
        nom = request.form.get('nom')
        prenom = request.form.get('prenom')
        telephone = request.form.get('telephone')
        adresse = request.form.get('adresse')

        new_client = Client(nom=nom, prenom=prenom, telephone=telephone, adresse=adresse)
        db.session.add(new_client)
        db.session.commit()

        flash("Client ajouté !", "success")
        return redirect(url_for('routes.client'))

    return render_template("addclient.html")


@routes.route.route('/client')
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

@routes.route.route('/modifclientAffichage')
@login_required
def modifclientAffiche():
    clients = Client.query.all()
    return render_template("modifclientAffiche.html", clients=clients)


# ✅ correction route
@routes.route.route('/modifclient/<int:id>', methods=['POST'])
@login_required
def modifclient(id):
    client = Client.query.get_or_404(id)

    client.nom = request.form.get('nom')
    client.prenom = request.form.get('prenom')
    client.telephone = request.form.get('telephone')
    client.adresse = request.form.get('adresse')

    db.session.commit()
    flash("Client modifié !", "success")
    return redirect(url_for('routes.modifclientAffiche'))


# ✅ correction route
@routes.route.route('/modifclient/<int:id>', methods=['GET'])
@login_required
def show_update_form(id):
    client = Client.query.get_or_404(id)
    return render_template('modifclient.html', client=client)

@routes.route.route('/client/<int:id>/historique')
@login_required
def historique_client(id):
    client = Client.query.get_or_404(id)

    ventes = Vente.query.filter_by(id_client=id).order_by(Vente.date.desc()).all()

    total_reste = sum(
        float(v.reste) for v in ventes if v.statut in ['credit', 'precompte']
    )
    total_achete = sum(float(v.montant_total) for v in ventes)
    total_paye = sum(float(v.montant_paye) for v in ventes)

    return render_template(
        "historique_client.html",
        client=client,
        ventes=ventes,
        total_reste=total_reste,
        total_achete=total_achete,
        total_paye=total_paye
    )


# 🔹 SUPPRESSION CLIENT
@routes.route.route('/supprimclientAffichage')
@login_required
def supprimclientAffiche():
    clients = Client.query.all()
    return render_template("supprimclientAffiche.html", clients=clients)


# ✅ correction route + indentation try
@routes.route.route('/supprimclient/<int:id>')
@login_required
def supprimclient(id):
    client = Client.query.get_or_404(id)

    try:
        db.session.delete(client)
        db.session.commit()
        flash("Client supprimé !", "success")
    except:
        flash("Erreur suppression", "error")

    return redirect(url_for('routes.supprimclientAffiche'))
