from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import bcrypt
import json

db = SQLAlchemy()

class Kreator(db.Model):
    __tablename__ = 'kreatori'
    
    id = db.Column(db.Integer, primary_key=True)
    lozinka_hash = db.Column(db.String(255), unique=True, nullable=False)
    datum_kreiranja = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relacije
    kvizovi = db.relationship('Kviz', backref='kreator', lazy=True, cascade='all, delete-orphan')
    
    @staticmethod
    def hash_lozinka(lozinka):
        return bcrypt.hashpw(lozinka.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
    
    def provjeri_lozinku(self, lozinka):
        return bcrypt.checkpw(lozinka.encode('utf-8'), self.lozinka_hash.encode('utf-8'))


class Kviz(db.Model):
    __tablename__ = 'kvizovi'
    
    id = db.Column(db.Integer, primary_key=True)
    naziv = db.Column(db.String(255), nullable=False)
    kreator_id = db.Column(db.Integer, db.ForeignKey('kreatori.id'), nullable=False)
    aktivan = db.Column(db.Boolean, default=False)
    datum_kreiranja = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relacije
    igre = db.relationship('Igra', backref='kviz', lazy=True, cascade='all, delete-orphan', order_by='Igra.redosled')
    igraci = db.relationship('Igrac', backref='kviz', lazy=True, cascade='all, delete-orphan')


class Igra(db.Model):
    __tablename__ = 'igre'
    
    id = db.Column(db.Integer, primary_key=True)
    kviz_id = db.Column(db.Integer, db.ForeignKey('kvizovi.id'), nullable=False)
    tip_igre = db.Column(db.String(50), nullable=False)  # 'ko_zna_zna' ili 'asocijacije'
    naziv_runde = db.Column(db.String(255), nullable=False)
    redosled = db.Column(db.Integer, nullable=False)
    podaci_json = db.Column(db.Text, nullable=False)  # JSON sa pitanjima/asocijacijama
    zavrsena = db.Column(db.Boolean, default=False)
    
    # Relacije
    akcije = db.relationship('AkcijaIgre', backref='igra', lazy=True, cascade='all, delete-orphan')
    
    def get_podaci(self):
        return json.loads(self.podaci_json)
    
    def set_podaci(self, podaci):
        self.podaci_json = json.dumps(podaci, ensure_ascii=False)


class Igrac(db.Model):
    __tablename__ = 'igraci'
    
    id = db.Column(db.Integer, primary_key=True)
    kviz_id = db.Column(db.Integer, db.ForeignKey('kvizovi.id'), nullable=False)
    korisnicko_ime = db.Column(db.String(100), nullable=False)
    poeni = db.Column(db.Integer, default=0)
    aktivan = db.Column(db.Boolean, default=True)
    datum_prijavljivanja = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relacije
    akcije = db.relationship('AkcijaIgre', backref='igrac', lazy=True, cascade='all, delete-orphan')


class AkcijaIgre(db.Model):
    __tablename__ = 'akcije_igre'
    
    id = db.Column(db.Integer, primary_key=True)
    igra_id = db.Column(db.Integer, db.ForeignKey('igre.id'), nullable=False)
    igrac_id = db.Column(db.Integer, db.ForeignKey('igraci.id'), nullable=False)
    tip_akcije = db.Column(db.String(50), nullable=False)  # 'odgovor', 'glasanje', 'pogadjanje'
    sadrzaj = db.Column(db.Text)
    vreme = db.Column(db.DateTime, default=datetime.utcnow)
    poeni_dobijeni = db.Column(db.Integer, default=0)


def init_db(app):
    db.init_app(app)
    with app.app_context():
        db.create_all()
