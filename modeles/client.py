from flask_login import UserMixin
from datetime import datetime
from ..extensions import db
from flask_wtf import FlaskForm
from wtforms import StringField,SubmitField,EmailField
from wtforms.validators import Optional,Email

class Client(db.Model):
    __tablename__ = "client"

    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(20),nullable=False)
    prenom = db.Column(db.String(80),nullable=False)
    telephone = db.Column(db.String(20),nullable=False)
    adresse = db.Column(db.String(255),nullable=False)
    create_at= db.Column(db.DateTime,default=datetime.utcnow,nullable=False)
    credit = db.relationship("Credit", back_populates="client")
