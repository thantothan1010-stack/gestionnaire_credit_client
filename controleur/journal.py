from flask import render_template
from . import routes
from ..modeles import AuditLog
from flask_login import login_required
from ..utils import admin_required


@routes.route('/journal')
@login_required
@admin_required
def journal():
    logs = AuditLog.query.order_by(AuditLog.date.desc()).limit(200).all()
    return render_template("journal.html", logs=logs)