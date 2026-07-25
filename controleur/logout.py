from flask import flash, redirect, url_for
from . import routes
from flask_login import login_required, logout_user


# 🚪 LOGOUT
@routes.route('/logout')
@login_required
def logout():
    logout_user()
    flash("Déconnexion réussie 👋", "success")
    return redirect(url_for('routes.login'))

