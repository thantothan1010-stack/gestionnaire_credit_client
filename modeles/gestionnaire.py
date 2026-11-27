from ..extensions import db


class Gestionnaire(db.Model):
    __tablename__ = "gestionnaire"

    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(50), nullable=False)
    prenom = db.Column(db.String(80), nullable=False)
    telephone = db.Column(db.String(20), nullable=False, unique=True)
    adresse = db.Column(db.String(255), nullable=False)
    email = db.Column(db.String(120), nullable=True)