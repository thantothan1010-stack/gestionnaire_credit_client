import os

class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY") or "b7f3e9d2a145c8f0e6b2d9a4c7f1e8b3d5a0c9f2e7b4d1a8c3f6e0b9d2a5c8f1"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    MAIL_SERVER = os.environ.get("MAIL_SERVER") or "smtp.gmail.com"
    MAIL_PORT = int(os.environ.get("MAIL_PORT") or 587)
    MAIL_USERNAME = os.environ.get("MAIL_USERNAME") or ""
    MAIL_PASSWORD = os.environ.get("MAIL_PASSWORD") or ""
    MAIL_FROM = os.environ.get("MAIL_FROM") or ""
    

class DevelopementConfig(Config):
    DEBUG = True
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL")

class ProductionConfig(Config):
    DEBUG = False
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL") or ''

config = {
    "developement": DevelopementConfig,
    "production": ProductionConfig,
    "default": DevelopementConfig
}