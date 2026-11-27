from flask import render_template, request, flash, redirect, url_for
from . import routes
from ..extensions import db
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import login_required, current_user
from ..utils import email_valide, nom_user_valide, nom_user_pris, log_action
from ..emails import envoyer_email


# ================= PARAMETRES (mon propre compte) =================
@routes.route('/parametre', methods=['GET', 'POST'])
@login_required
def parametre():

    if request.method == 'POST':
        nouveau_nom = (request.form.get('nom_user') or '').strip()
        nouvel_email = (request.form.get('email') or '').strip().lower()
        email_boutique = (request.form.get('email_boutique') or '').strip().lower()
        ancien_mdp = request.form.get('ancien_mot_de_passe')
        nouveau_mdp = request.form.get('nouveau_mot_de_passe')
        gest = current_user.gestionnaire

        if not nom_user_valide(nouveau_nom):
            flash("Nom d'utilisateur invalide : 3 à 50 caractères, lettres, chiffres, point, tiret ou underscore ❌", "error")
            return redirect(url_for('routes.parametre'))

        if nom_user_pris(nouveau_nom, sauf_id=current_user.id):
            flash("Ce nom d'utilisateur existe déjà ❌", "error")
            return redirect(url_for('routes.parametre'))

        if nouvel_email and not email_valide(nouvel_email):
            flash("Adresse email invalide ❌", "error")
            return redirect(url_for('routes.parametre'))

        if current_user.est_proprietaire and gest and not email_valide(email_boutique):
            flash("L'email de la boutique est obligatoire et doit être valide ❌", "error")
            return redirect(url_for('routes.parametre'))

        mdp_change = False
        if ancien_mdp or nouveau_mdp:
            if not (ancien_mdp and nouveau_mdp):
                flash("Pour changer le mot de passe, remplissez l'ancien et le nouveau ❗", "error")
                return redirect(url_for('routes.parametre'))
            if len(nouveau_mdp) < 6:
                flash("Le nouveau mot de passe doit contenir au moins 6 caractères ❗", "error")
                return redirect(url_for('routes.parametre'))
            if not check_password_hash(current_user.mot_de_passe, ancien_mdp):
                flash("Ancien mot de passe incorrect ❌", "error")
                return redirect(url_for('routes.parametre'))
            mdp_change = True

        current_user.nom_user = nouveau_nom
        current_user.email = nouvel_email or None
        if current_user.est_proprietaire and gest:
            gest.email = email_boutique

        if mdp_change:
            current_user.mot_de_passe = generate_password_hash(nouveau_mdp)
            log_action("Changement de mot de passe", f"{current_user.nom_user} a changé son mot de passe")

        db.session.commit()

        # Un employé change son mot de passe : le propriétaire est prévenu par email
        if mdp_change and not current_user.est_proprietaire and gest and gest.email:
            envoyer_email(
                gest.email,
                "Un mot de passe a été modifié",
                f"Bonjour {gest.prenom},\n\n"
                f"L'utilisateur « {current_user.nom_user} » vient de modifier son mot de passe depuis son compte.\n\n"
                f"Si ce n'est pas normal, désactivez son compte dans la page « Utilisateurs »."
            )

        flash("Profil et mot de passe mis à jour ✅" if mdp_change else "Profil mis à jour ✅", "success")
        return redirect(url_for('routes.parametre'))

    return render_template("parametre.html")