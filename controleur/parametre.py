from flask import render_template, request, flash, redirect, url_for
from . import routes
from ..extensions import db
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import login_required, current_user


# ================= PARAMETRES =================
@routes.route('/parametre', methods=['GET', 'POST'])
@login_required
def parametre():

    if request.method == 'POST':
        nouveau_nom = request.form.get('nom_user')
        nouveau_telephone = request.form.get('telephone')
        ancien_mdp = request.form.get('ancien_mot_de_passe')
        nouveau_mdp = request.form.get('nouveau_mot_de_passe')

        current_user.nom_user = nouveau_nom
        current_user.telephone = nouveau_telephone

        if ancien_mdp and nouveau_mdp:
            if check_password_hash(current_user.mot_de_passe, ancien_mdp):
                current_user.mot_de_passe = generate_password_hash(nouveau_mdp)
                flash("Profil et mot de passe mis à jour ✅", "success")
            else:
                flash("Ancien mot de passe incorrect ❌", "error")
                return redirect(url_for('routes.parametre'))
        else:
            flash("Profil mis à jour ✅", "success")

        db.session.commit()
        return redirect(url_for('routes.parametre'))

    return render_template("parametre.html")