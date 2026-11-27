from flask import render_template, request, flash, redirect, url_for
from . import routes
from ..modeles import Utilisateur, AuditLog
from ..extensions import db
from werkzeug.security import generate_password_hash
from flask_login import login_required, current_user
from ..utils import log_action, admin_required, email_valide, nom_user_valide, nom_user_pris

ROLES_EMPLOYE = ["Gérant", "Consultant"]


def mon_utilisateur(id):
    """Un utilisateur de MA boutique uniquement (404 sinon)."""
    return Utilisateur.query.filter_by(id=id, id_gestionnaire=current_user.id_gestionnaire).first_or_404()


@routes.route('/utilisateur')
@login_required
@admin_required
def utilisateur():
    utilisateurs = (Utilisateur.query.filter_by(id_gestionnaire=current_user.id_gestionnaire)
                    .order_by(Utilisateur.id.asc()).all())
    return render_template("utilisateur.html", utilisateurs=utilisateurs)


@routes.route('/addutilisateur', methods=['GET', 'POST'])
@login_required
@admin_required
def addutilisateur():
    if request.method == 'POST':
        nom_user = (request.form.get('nom_user') or '').strip()
        email = (request.form.get('email') or '').strip().lower()
        mot_de_passe = request.form.get('mot_de_passe') or ''
        role = request.form.get('role')

        if not nom_user_valide(nom_user):
            flash("Nom d'utilisateur invalide : 3 à 50 caractères, lettres, chiffres, point, tiret ou underscore ❌", "error")
        elif nom_user_pris(nom_user):
            flash("Ce nom d'utilisateur existe déjà ❌", "error")
        elif email and not email_valide(email):
            flash("Adresse email invalide ❌", "error")
        elif len(mot_de_passe) < 6:
            flash("Le mot de passe doit contenir au moins 6 caractères ❗", "error")
        elif role not in ROLES_EMPLOYE:
            flash("Rôle invalide ❌", "error")
        else:
            nouveau = Utilisateur(
                nom_user=nom_user,
                mot_de_passe=generate_password_hash(mot_de_passe),
                email=email or None,
                role=role,
                id_gestionnaire=current_user.id_gestionnaire
            )
            db.session.add(nouveau)
            log_action("Ajout utilisateur", f"{nom_user} ({role})")
            db.session.commit()
            flash("Utilisateur ajouté ✅", "success")
            return redirect(url_for('routes.utilisateur'))

    return render_template("addutilisateur.html")


@routes.route('/modifutilisateur/<int:id>', methods=['GET', 'POST'])
@login_required
@admin_required
def modifutilisateur(id):
    u = mon_utilisateur(id)

    if request.method == 'POST':
        nom_user = (request.form.get('nom_user') or '').strip()
        email = (request.form.get('email') or '').strip().lower()
        mot_de_passe = request.form.get('mot_de_passe') or ''
        role = request.form.get('role')

        if not nom_user_valide(nom_user):
            flash("Nom d'utilisateur invalide ❌", "error")
        elif nom_user_pris(nom_user, sauf_id=u.id):
            flash("Ce nom d'utilisateur existe déjà ❌", "error")
        elif email and not email_valide(email):
            flash("Adresse email invalide ❌", "error")
        elif mot_de_passe and len(mot_de_passe) < 6:
            flash("Le mot de passe doit contenir au moins 6 caractères ❗", "error")
        elif not u.est_proprietaire and role not in ROLES_EMPLOYE:
            flash("Rôle invalide ❌", "error")
        else:
            u.nom_user = nom_user
            u.email = email or None
            if not u.est_proprietaire:
                u.role = role
            if mot_de_passe:
                u.mot_de_passe = generate_password_hash(mot_de_passe)

            log_action("Modification utilisateur", f"{u.nom_user} (ID {u.id})")
            db.session.commit()
            flash("Utilisateur modifié ✅", "success")
            return redirect(url_for('routes.utilisateur'))

    return render_template("modifutilisateur.html", utilisateur=u)


# ================= ACTIVER / DESACTIVER UN COMPTE =================
@routes.route('/activation-utilisateur/<int:id>')
@login_required
@admin_required
def toggle_utilisateur(id):
    u = mon_utilisateur(id)

    if u.id == current_user.id:
        flash("Vous ne pouvez pas désactiver votre propre compte ❌", "error")
        return redirect(url_for('routes.utilisateur'))

    u.actif = not u.actif
    etat = "activé" if u.actif else "désactivé"
    log_action(f"Compte {etat}", f"{u.nom_user} (ID {u.id})")
    db.session.commit()

    flash(f"Compte {etat} ✅", "success")
    return redirect(url_for('routes.utilisateur'))


# ================= SUPPRESSION (uniquement si le compte est désactivé) =================
@routes.route('/supprimutilisateur/<int:id>')
@login_required
@admin_required
def supprimutilisateur(id):
    u = mon_utilisateur(id)

    if u.id == current_user.id:
        flash("Vous ne pouvez pas supprimer votre propre compte ❌", "error")
        return redirect(url_for('routes.utilisateur'))

    if u.actif:
        flash("Désactivez d'abord ce compte avant de pouvoir le supprimer ❌", "error")
        return redirect(url_for('routes.utilisateur'))

    AuditLog.query.filter_by(id_utilisateur=id).update({"id_utilisateur": None})
    log_action("Suppression utilisateur", f"{u.nom_user}")
    db.session.delete(u)
    db.session.commit()

    flash("Utilisateur supprimé ✅", "success")
    return redirect(url_for('routes.utilisateur'))