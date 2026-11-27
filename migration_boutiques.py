from sqlalchemy import text, inspect
from gestionnaire_credit_client.extensions import db

cols_user = [c["name"] for c in inspect(db.engine).get_columns("utilisateur")]

try:
    if "telephone" in cols_user:
        print("Téléphones actuels (id, nom, téléphone) :",
              db.session.execute(text("SELECT id, nom_user, telephone FROM utilisateur ORDER BY id")).all())

    # 1. Table gestionnaire
    db.session.execute(text("""CREATE TABLE IF NOT EXISTS gestionnaire (
        id SERIAL PRIMARY KEY,
        nom VARCHAR(50) NOT NULL,
        prenom VARCHAR(80) NOT NULL,
        telephone VARCHAR(20) NOT NULL UNIQUE,
        adresse VARCHAR(255) NOT NULL,
        email VARCHAR(120)
    )"""))

    # 2. Colonne id_gestionnaire partout où il en faut
    TABLES = ["utilisateur", "client", "article", "vente", "audit_log"]
    for t in TABLES:
        db.session.execute(text(f"ALTER TABLE {t} ADD COLUMN IF NOT EXISTS id_gestionnaire INTEGER REFERENCES gestionnaire(id)"))

    # 3. Un premier gestionnaire si aucun n'existe (créé à partir de ton compte propriétaire)
    nb = db.session.execute(text("SELECT COUNT(*) FROM gestionnaire")).scalar()
    if nb == 0:
        tel = "telephone" if "telephone" in cols_user else "'A-COMPLETER'"
        db.session.execute(text(f"""INSERT INTO gestionnaire (nom, prenom, telephone, adresse)
            SELECT nom_user, '', {tel}, '' FROM utilisateur
            WHERE role IN ('Administrateur', 'Propriétaire') ORDER BY id LIMIT 1"""))

    # 4. Rattacher les données existantes à ce gestionnaire
    for t in TABLES:
        db.session.execute(text(f"UPDATE {t} SET id_gestionnaire = (SELECT MIN(id) FROM gestionnaire) WHERE id_gestionnaire IS NULL"))

    # 5. Nouveaux noms de rôles
    db.session.execute(text("UPDATE utilisateur SET role = 'Propriétaire' WHERE role = 'Administrateur'"))
    db.session.execute(text("UPDATE utilisateur SET role = 'Gérant' WHERE role = 'Vendeur'"))

    # 6. Email facultatif, plus de téléphone dans utilisateur
    db.session.execute(text("ALTER TABLE utilisateur ADD COLUMN IF NOT EXISTS email VARCHAR(120)"))
    db.session.execute(text("ALTER TABLE utilisateur ALTER COLUMN email DROP NOT NULL"))
    db.session.execute(text("ALTER TABLE utilisateur DROP CONSTRAINT IF EXISTS utilisateur_email_unique"))
    db.session.execute(text("ALTER TABLE utilisateur DROP COLUMN IF EXISTS telephone"))

    # 7. Nom d'utilisateur unique (sans distinction majuscules/minuscules)
    doublons = db.session.execute(text(
        "SELECT LOWER(nom_user), COUNT(*) FROM utilisateur GROUP BY LOWER(nom_user) HAVING COUNT(*) > 1")).all()
    if doublons:
        raise Exception(f"Noms d'utilisateur en double : {doublons}. Renomme-les puis relance.")
    db.session.execute(text(
        "CREATE UNIQUE INDEX IF NOT EXISTS utilisateur_nom_user_lower_idx ON utilisateur (LOWER(nom_user))"))

    # 8. Téléphone d'un client : unique par boutique
    for c in ["client_telephone_unique", "client_telephone_key", "client_telephone_gest_unique"]:
        db.session.execute(text(f"ALTER TABLE client DROP CONSTRAINT IF EXISTS {c}"))
    db.session.execute(text("ALTER TABLE client ADD CONSTRAINT client_telephone_gest_unique UNIQUE (id_gestionnaire, telephone)"))

    db.session.commit()
    print("Migration terminée ✅")
    print("Gestionnaires :", db.session.execute(text("SELECT id, nom, telephone FROM gestionnaire")).all())
    print("Utilisateurs (id, nom d'utilisateur, rôle, gestionnaire) :",
          db.session.execute(text("SELECT id, nom_user, role, id_gestionnaire FROM utilisateur ORDER BY id")).all())
except Exception as e:
    db.session.rollback()
    print("ERREUR, rien n'a été modifié :", e)