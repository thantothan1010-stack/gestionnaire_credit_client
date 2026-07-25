from flask_login import UserMixin
from datetime import datetime
from ..extensions import db
from flask_wtf import FlaskForm
from wtforms import StringField,SubmitField,EmailField
from wtforms.validators import Optional,Email

class Credit(db.Model):
    __tablename__ = "credit"

    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.DateTime, nullable=False,default=datetime.utcnow)
    montant_total = db.Column(db.Numeric(10,2),nullable=False)
    statut = db.Column(db.String(255), nullable=False)
    id_client = db.Column(db.Integer, db.ForeignKey('client.id'),nullable=False)
    client = db.relationship("Client", back_populates="credit")
    details = db.relationship("Detail_credit", back_populates="credit_rel")
