from flask import render_template, request, flash, redirect, url_for
from . import routes
from ..modeles import Client, Vente, Paiement
from ..extensions import db
from flask_login import login_required
from sqlalchemy import func
from ..utils import log_action 

# ================= CLIENT =================
@routes.route('/addclient', methods=['GET', 'POST'])
@login_required
def addclient():
    if request.method == 'POST':
        nom = request.form.get('nom')
        prenom = request.form.get('prenom')
        telephone = request.form.get('telephone')
        adresse = request.form.get('adresse')

        new_client = Client(nom=nom, prenom=prenom, telephone=telephone, adresse=adresse)
        db.session.add(new_client)
        log_action("Ajout client", f"{nom} {prenom}")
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

    client.nom = request.form.get('nom')
    client.prenom = request.form.get('prenom')
    client.telephone = request.form.get('telephone')
    client.adresse = request.form.get('adresse')
    log_action("Modification client", f"{client.nom} {client.prenom} (ID {client.id})")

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
    clients = Client.query.all()
    return render_template("supprimclientAffiche.html", clients=clients)


@routes.route('/supprimclient/<int:id>')
@login_required
def supprimclient(id):
    client = Client.query.get_or_404(id)
    log_action("Suppression client", f"{client.nom} {client.prenom} (ID {client.id})")

    try:
        db.session.delete(client)
        db.session.commit()
        flash("Client supprimé !", "success")
    except:
        flash("Erreur suppression", "error")

    return redirect(url_for('routes.supprimclientAffiche'))