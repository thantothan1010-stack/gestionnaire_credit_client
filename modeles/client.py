from datetime import datetime
from ..extensions import db


class Client(db.Model):
    __tablename__ = "client"
    __table_args__ = (
        db.UniqueConstraint("id_gestionnaire", "telephone", name="client_telephone_gest_unique"),
    )

    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(20), nullable=False)
    prenom = db.Column(db.String(80), nullable=False)
    telephone = db.Column(db.String(20), nullable=False)
    adresse = db.Column(db.String(255), nullable=False)
    create_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    credit = db.relationship("Credit", back_populates="client")

    id_gestionnaire = db.Column(db.Integer, db.ForeignKey('gestionnaire.id'), nullable=True)