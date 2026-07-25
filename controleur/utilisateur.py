from flask import Blueprint,render_template,request,flash,redirect,url_for
from ..modeles import Client, Article, Vente, LigneVente, Credit, Detail_credit, Utilisateur, Paiement
from ..extensions import db
from werkzeug.security import generate_password_hash,check_password_hash
from flask_login import login_user, login_required, logout_user, current_user
from sqlalchemy import func, extract
from datetime import datetime,timedelta

routes = Blueprint("routes",__name__)
# ================= UTILISATEUR =================

@routes.route.route('/addutilisateur', methods=['GET','POST'])
#@login_required
def addutilisateur():
    if request.method == 'POST':
        nom_user = request.form.get('nom_user')
        mot_de_passe = request.form.get('mot_de_passe')
        telephone = request.form.get('telephone')
        role = request.form.get('role')

        if len(nom_user) < 1:
            flash("nom trop court", "error")
        elif len(mot_de_passe) < 1:
            flash("mot de passe trop court", "error")
        elif len(telephone) < 1:
            flash("telephone invalide", "error")
        elif len(role) < 2:
            flash("role invalide", "error")
        else:
            # HASHAGE ICI ✅
            mot_de_passe_hash = generate_password_hash(mot_de_passe)

            new_utilisateur = Utilisateur(
                nom_user=nom_user,
                mot_de_passe=mot_de_passe_hash,
                telephone=telephone,
                role=role
            )

            db.session.add(new_utilisateur)
            db.session.commit()
            flash("utilisateur ajouté !", "success")
            return redirect(url_for('routes.utilisateur'))

    return render_template("addutilisateur.html")


@routes.route.route('/utilisateur')
@login_required
def utilisateur():
    utilisateurs = Utilisateur.query.all()
    return render_template("utilisateur.html", utilisateurs=utilisateurs)


@routes.route.route('/modifutilisateurAffichage')
@login_required
def modifutilisateurAffiche():
    utilisateurs = Utilisateur.query.all()
    return render_template("modifutilisateurAffiche.html", utilisateurs=utilisateurs)


# CORRECTION ROUTE ❌ -> <int:id>
@routes.route.route('/modifutilisateur/<int:id>', methods=['POST'])
@login_required
def modifutilisateur(id):
    utilisateur = Utilisateur.query.get_or_404(id)

    utilisateur.nom_user = request.form.get('nom_user')
    utilisateur.telephone = request.form.get('telephone')
    utilisateur.role = request.form.get('role')

    # HASHAGE SI MODIFIÉ ✅
    if request.form.get('mot_de_passe'):
        utilisateur.mot_de_passe = generate_password_hash(request.form.get('mot_de_passe'))

    db.session.commit()
    flash("utilisateur modifié !", "success")
    return redirect(url_for('routes.modifutilisateurAffiche'))


@routes.route.route('/modifutilisateur/<int:id>', methods=['GET'])
@login_required
def utilisateur_update(id):
    utilisateur = Utilisateur.query.get_or_404(id)
    return render_template('modifutilisateur.html', utilisateur=utilisateur)


@routes.route.route('/supprimutilisateurAffichage')
@login_required
def supprimutilisateurAffiche():
    utilisateurs = Utilisateur.query.all()
    return render_template("supprimutilisateurAffiche.html", utilisateurs=utilisateurs)


# CORRECTION ROUTE ❌ -> <int:id>
@routes.route.route('/supprimutilisateur/<int:id>')
@login_required
def supprimutilisateur(id):
    delete_utilisateur = Utilisateur.query.get_or_404(id)

    db.session.delete(delete_utilisateur)
    db.session.commit()

    flash("utilisateur supprimé !", "success")
    return redirect(url_for('routes.supprimutilisateurAffiche'))




