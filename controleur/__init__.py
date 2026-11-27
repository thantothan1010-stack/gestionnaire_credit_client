from flask import Blueprint, request, flash, redirect, url_for
from flask_login import current_user

routes = Blueprint("routes", __name__)

# Pages qu'un consultant a le droit d'ouvrir (lecture seule)
ENDPOINTS_CONSULTANT = {
    "routes.dashboard", "routes.client", "routes.historique_client", "routes.article",
    "routes.credit", "routes.detail_credit", "routes.vente", "routes.detail_vente",
    "routes.recu_vente", "routes.recu_paiement",
    "routes.export_client_excel", "routes.export_article_excel", "routes.export_vente_excel",
    "routes.export_credit_excel", "routes.export_detail_credit_excel",
    "routes.login", "routes.logout", "routes.register", "routes.mot_de_passe_oublie",
    "routes.parametre",
}

# Pages réservées au propriétaire en plus de celles protégées par @admin_required
ENDPOINTS_PROPRIETAIRE = {"routes.benefice"}


@routes.before_request
def verifier_droits():
    if not current_user.is_authenticated:
        return None

    if current_user.role == "Consultant" and request.endpoint not in ENDPOINTS_CONSULTANT:
        flash("Votre compte est en lecture seule ❌", "error")
        return redirect(url_for('routes.dashboard'))

    if current_user.role != "Propriétaire" and request.endpoint in ENDPOINTS_PROPRIETAIRE:
        flash("Accès réservé au propriétaire de la boutique ❌", "error")
        return redirect(url_for('routes.dashboard'))

    return None


from . import login
from . import logout
from . import dashbord
from . import client
from . import article
from . import vente
from . import credit
from . import detail_credit
from . import utilisateur
from . import parametre
from . import paiement
from . import journal