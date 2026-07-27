from flask import Blueprint

routes = Blueprint("routes", __name__)

# Chaque import déclenche l'enregistrement des routes définies dans le fichier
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