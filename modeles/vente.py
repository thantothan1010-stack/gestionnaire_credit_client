from flask_login import UserMixin
from datetime import datetime
from ..extensions import db
from flask_wtf import FlaskForm
from wtforms import StringField,SubmitField,EmailField
from wtforms.validators import Optional,Email

class Vente(db.Model):
    __tablename__ = "vente"

    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.DateTime, default=datetime.utcnow)

    id_client = db.Column(db.Integer, db.ForeignKey('client.id'), nullable=False)
    client = db.relationship("Client")

    montant_total = db.Column(db.Numeric(10,2), nullable=False)
    montant_paye = db.Column(db.Numeric(10,2), default=0)
    reste = db.Column(db.Numeric(10,2), nullable=False)

    statut = db.Column(db.String(20), nullable=False)  # complet / precompte / credit
    id_credit = db.Column(db.Integer, db.ForeignKey('credit.id'), nullable=True)
    credit_rel = db.relationship("Credit")
    paiements = db.relationship("Paiement", back_populates="vente", order_by="Paiement.date")
