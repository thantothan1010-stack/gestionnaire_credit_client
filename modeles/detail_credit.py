from flask_login import UserMixin
from datetime import datetime
from ..extensions import db
from flask_wtf import FlaskForm
from wtforms import StringField,SubmitField,EmailField
from wtforms.validators import Optional,Email

class Detail_credit(db.Model):
    __tablename__ = "detail_credit"

    id = db.Column(db.Integer, primary_key=True)
    quantite = db.Column(db.Integer, nullable=False)
    prix_unitaire = db.Column(db.Numeric(10, 2), nullable=False)
    montant = db.Column(db.Numeric(10, 2), nullable=False)
    date = db.Column(db.DateTime, nullable=False,default=datetime.utcnow)
    montant_payer = db.Column(db.Numeric(10,2),nullable=False)
    rest_a_payer = db.Column(db.Numeric(10,2),nullable=False)
    credit = db.Column(db.Integer,db.ForeignKey('credit.id'),nullable=False)
    article = db.Column(db.Integer,db.ForeignKey('article.id'),nullable=False)
    credit_rel = db.relationship("Credit", back_populates="details")
    article_rel = db.relationship("Article", back_populates="details")
