from flask import flash, redirect, url_for
from . import routes
from flask_login import login_required, logout_user,current_user
from ..utils import log_action 
from ..extensions import db



# 🚪 LOGOUT
@routes.route('/logout')
@login_required
def logout():
    log_action("Déconnexion", f"{current_user.nom_user} s'est déconnecté")
    db.session.commit()
    logout_user()
    flash("Déconnexion réussie 👋", "success")
    return redirect(url_for('routes.login'))

