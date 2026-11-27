from datetime import datetime
from ..extensions import db


class AuditLog(db.Model):
    __tablename__ = "audit_log"

    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    id_utilisateur = db.Column(db.Integer, db.ForeignKey('utilisateur.id'), nullable=True)
    utilisateur_nom = db.Column(db.String(100), nullable=False)
    action = db.Column(db.String(255), nullable=False)
    details = db.Column(db.String(500), nullable=True)

    id_gestionnaire = db.Column(db.Integer, db.ForeignKey('gestionnaire.id'), nullable=True)

    utilisateur = db.relationship("Utilisateur")
