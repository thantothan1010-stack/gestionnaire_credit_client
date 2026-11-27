from flask_login import UserMixin
from ..extensions import db


class Utilisateur(UserMixin, db.Model):
    __tablename__ = "utilisateur"

    id = db.Column(db.Integer, primary_key=True)
    nom_user = db.Column(db.String(100), nullable=False)
    mot_de_passe = db.Column(db.String(255), nullable=False)
    email = db.Column(db.String(120), nullable=True)
    role = db.Column(db.String(80), nullable=False)
    actif = db.Column(db.Boolean, nullable=False, default=True)

    id_gestionnaire = db.Column(db.Integer, db.ForeignKey('gestionnaire.id'), nullable=True)
    gestionnaire = db.relationship("Gestionnaire")

    @property
    def est_proprietaire(self):
        return self.role == "Propriétaire"

    @property
    def peut_modifier(self):
        return self.role in ("Propriétaire", "Gérant")


# Nom d'utilisateur unique, sans distinction majuscules/minuscules
db.Index("utilisateur_nom_user_lower_idx", db.func.lower(Utilisateur.nom_user), unique=True)