from datetime import datetime
from ..extensions import db


class Client(db.Model):
    __tablename__ = "client"

    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(20), nullable=False)
    prenom = db.Column(db.String(80), nullable=False)
    telephone = db.Column(db.String(20), nullable=False, unique=True)
    adresse = db.Column(db.String(255), nullable=False)
    create_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    credit = db.relationship("Credit", back_populates="client")