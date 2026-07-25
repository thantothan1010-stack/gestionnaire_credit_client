from flask_login import UserMixin
from datetime import datetime
from ..extensions import db
from flask_wtf import FlaskForm
from wtforms import StringField,SubmitField,EmailField
from wtforms.validators import Optional,Email
class Article(db.Model):
    __tablename__ = "article"

    id = db.Column(db.Integer, primary_key=True)
    nom_art = db.Column(db.String(20),nullable=False)
    prix_unitaire = db.Column(db.Numeric(10, 2), nullable=False)
    stock = db.Column(db.Integer, nullable=False)
    description = db.Column(db.String(255), nullable=False)
    details = db.relationship("Detail_credit", back_populates="article_rel")
