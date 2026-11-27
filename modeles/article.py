from ..extensions import db


class Article(db.Model):
    __tablename__ = "article"

    id = db.Column(db.Integer, primary_key=True)
    nom_art = db.Column(db.String(20), nullable=False)
    prix_achat = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    prix_unitaire = db.Column(db.Numeric(10, 2), nullable=False)
    stock = db.Column(db.Integer, nullable=False)
    description = db.Column(db.String(255), nullable=False)
    details = db.relationship("Detail_credit", back_populates="article_rel")

    id_gestionnaire = db.Column(db.Integer, db.ForeignKey('gestionnaire.id'), nullable=True)