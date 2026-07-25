from flask_login import UserMixin
from datetime import datetime
from ..extensions import db
from flask_wtf import FlaskForm
from wtforms import StringField,SubmitField,EmailField
from wtforms.validators import Optional,Email

class Paiement(db.Model):
    __tablename__ = "paiement"

    id = db.Column(db.Integer, primary_key=True)
    id_vente = db.Column(db.Integer, db.ForeignKey('vente.id'), nullable=False)
    montant = db.Column(db.Numeric(10, 2), nullable=False)
    date = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    vente = db.relationship("Vente", back_populates="paiements")
