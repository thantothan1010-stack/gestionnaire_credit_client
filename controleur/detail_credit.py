from flask import render_template
from . import routes
from ..modeles import Credit, Vente, Paiement
from flask_login import login_required


# ================= DETAIL CREDIT =================
@routes.route('/detail_credit/<int:id>')
@login_required
def detail_credit(id):
    credit = Credit.query.get_or_404(id)
    vente = Vente.query.filter_by(id_credit=credit.id).first()
    paiements = Paiement.query.filter_by(id_vente=vente.id).order_by(Paiement.date.asc()).all() if vente else []
    return render_template(
        "detail_credit.html",
        detail_credits=credit.details,
        vente=vente,
        paiements=paiements
    )