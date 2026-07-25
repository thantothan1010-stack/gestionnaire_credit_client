from ..extensions import db


class LigneVente(db.Model):
    __tablename__ = "ligne_vente"

    id = db.Column(db.Integer, primary_key=True)

    id_vente = db.Column(db.Integer, db.ForeignKey('vente.id'))
    id_article = db.Column(db.Integer, db.ForeignKey('article.id'))

    quantite = db.Column(db.Integer, nullable=False)
    prix_unitaire = db.Column(db.Numeric(10, 2), nullable=False)
    montant = db.Column(db.Numeric(10, 2), nullable=False)

    vente = db.relationship("Vente", backref="lignes")
    article = db.relationship("Article")