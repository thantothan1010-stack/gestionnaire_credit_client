from flask_login import UserMixin
from ..extensions import db


class Utilisateur(UserMixin, db.Model):
    __tablename__ = "utilisateur"
    id = db.Column(db.Integer, primary_key=True)
    nom_user = db.Column(db.String(100), nullable=False)
    mot_de_passe = db.Column(db.String(255), nullable=False)
    telephone = db.Column(db.String(20), nullable=False, unique=True)
    role = db.Column(db.String(80), nullable=False)
    actif = db.Column(db.Boolean, nullable=False, default=True)
