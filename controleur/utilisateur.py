from flask import render_template, request, flash, redirect, url_for
from . import routes
from ..modeles import Utilisateur
from ..extensions import db
from werkzeug.security import generate_password_hash
from flask_login import login_required
from ..utils import log_action, admin_required


# ================= UTILISATEUR =================
@routes.route('/addutilisateur', methods=['GET', 'POST'])
@login_required
@admin_required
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
        elif Utilisateur.query.filter_by(telephone=telephone).first():
            flash("Ce numéro de téléphone est déjà utilisé par un autre utilisateur ❌", "error")
        else:
            mot_de_passe_hash = generate_password_hash(mot_de_passe)

            new_utilisateur = Utilisateur(
                nom_user=nom_user,
                mot_de_passe=mot_de_passe_hash,
                telephone=telephone,
                role=role
            )

            db.session.add(new_utilisateur)
            log_action("Ajout utilisateur", f"{nom_user} ({role})")
            db.session.commit()
            flash("utilisateur ajouté !", "success")
            return redirect(url_for('routes.utilisateur'))

    return render_template("addutilisateur.html")


@routes.route('/utilisateur')
@login_required
@admin_required
def utilisateur():
    utilisateurs = Utilisateur.query.all()
    return render_template("utilisateur.html", utilisateurs=utilisateurs)


@routes.route('/modifutilisateurAffichage')
@login_required
@admin_required
def modifutilisateurAffiche():
    utilisateurs = Utilisateur.query.all()
    return render_template("modifutilisateurAffiche.html", utilisateurs=utilisateurs)


@routes.route('/modifutilisateur/<int:id>', methods=['POST'])
@login_required
@admin_required
def modifutilisateur(id):
    utilisateur = Utilisateur.query.get_or_404(id)

    utilisateur.nom_user = request.form.get('nom_user')
    utilisateur.telephone = request.form.get('telephone')
    utilisateur.role = request.form.get('role')

    if request.form.get('mot_de_passe'):
        utilisateur.mot_de_passe = generate_password_hash(request.form.get('mot_de_passe'))

    log_action("Modification utilisateur", f"{utilisateur.nom_user} (ID {utilisateur.id})")
    db.session.commit()
    flash("utilisateur modifié !", "success")
    return redirect(url_for('routes.utilisateur'))


@routes.route('/modifutilisateur/<int:id>', methods=['GET'])
@login_required
@admin_required
def utilisateur_update(id):
    utilisateur = Utilisateur.query.get_or_404(id)
    return render_template('modifutilisateur.html', utilisateur=utilisateur)


@routes.route('/supprimutilisateurAffichage')
@login_required
@admin_required
def supprimutilisateurAffiche():
    utilisateurs = Utilisateur.query.all()
    return render_template("supprimutilisateurAffiche.html", utilisateurs=utilisateurs)


@routes.route('/supprimutilisateur/<int:id>')
@login_required
@admin_required
def supprimutilisateur(id):
    delete_utilisateur = Utilisateur.query.get_or_404(id)

    db.session.delete(delete_utilisateur)
    log_action("Suppression utilisateur", f"{delete_utilisateur.nom_user}")
    db.session.commit()

    flash("utilisateur supprimé !", "success")
    return redirect(url_for('routes.supprimutilisateurAffiche'))


