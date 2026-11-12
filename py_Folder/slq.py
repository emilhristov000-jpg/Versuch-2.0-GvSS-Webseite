import uuid
from flask import session
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class User(db.Model):
    __tablename__ = "User"

    id = db.Column(
        db.String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4())
    )

    rolle = db.Column(
       db.String(12),
       nullable=True
    )

    position = db.Column(
        db.String(12),
        nullable=True
    )

    mail = db.Column(
        db.String(50),
        nullable=False
    )

    Bestanden = db.Column(
        db.Boolean,
        nullable=True
    )

    password = db.Column(
        db.String(255),
        nullable=False
    )

    topt = db.Column(
        db.String(6),
        nullable=True
    )

    name = db.Column(
        db.String(20),
        nullable=False
    )

    nachname = db.Column(
        db.String(30),
        nullable=False
    )

    Klassen = db.Column(
        db.String(20),
        nullable=True
    )




class Fach(db.Model):
    __tablename__ = "Fach"

    id = db.Column(
        db.String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4())
    )

    fachname = db.Column(
        db.String(25),
        nullable=False
    )

    schülerid = db.Column(
        db.String(30),
        db.ForeignKey("User.id")
    )

    zugesagt = db.Column(
        db.Integer
    )


class Termin(db.Model):
    __tablename__ = "Termin"

    id = db.Column(
        db.String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4())
    )

    Helfer = db.Column(
        db.String(36),
        db.ForeignKey("User.id"),
        nullable=False
    )

    erhalter = db.Column(
        db.String(36),
        db.ForeignKey("User.id"),
        nullable=False
    )

    date = db.Column(
        db.Date,
        nullable=False
    )

    standpunkt = db.Column(
        db.String(15),
        nullable=False
    )
class Erreichbarkeit(db.Model):
    __tablename__ = "Erreichbarkeit"

    id = db.Column(
        db.String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4())
    )

    schülerid = db.Column(
        db.String(36),
        db.ForeignKey("User.id"),
        nullable=False
    )

    schueler = db.relationship("User", 
        foreign_keys=[schülerid])

    erreichbarkeitstage = db.Column(
        db.String(15),
        nullable=True
    )


def erstellung(mail, password, name, nachname, klasse=None, rolle="Schüler", position=None,Bestanden=None):
    user = User(
        mail=mail,
        password=password,
        name=name,
        nachname=nachname,
        Klassen=klasse,
        rolle=rolle,
        position=position,
        Bestanden=Bestanden
    )
    db.session.add(user)
    db.session.commit()
    return user
def Erreichbarkeit_erstellung(schülerid, erreichbarkeitstage):
    erreichbarkeit = Erreichbarkeit(
        schülerid=schülerid,
        erreichbarkeitstage=erreichbarkeitstage
    )
    db.session.add(erreichbarkeit)
    db.session.commit()
    return erreichbarkeit

def fach_erstellung(fachname,schülerid):
    fach = Fach(
    fachname=fachname,
    schülerid=schülerid,
    zugesagt=0)
    db.session.add(fach)
    db.session.commit()
    return fach


def termin_erstellung(beuzugsdaten, date, standpunkt):
    termin = Termin(
        beuzugsdaten=beuzugsdaten,
        date=date,
        standpunkt=standpunkt,
    )
    db.session.add(termin)
    db.session.commit()
    return termin


def suche(tabelle,Suchkritik,wow):
    email_clean = str(wow or "").strip()
    return tabelle.query.filter_by(**{Suchkritik: email_clean}).first()

def allesuchen(tabelle, suchkriterium, eingabe, suchantwort,clean=False):

    filters = dict(zip(suchkriterium, eingabe))
    feld = [getattr(tabelle, name) for name in suchantwort] 

    if not clean:
        rückgabe=(
            db.session.query(*feld)
            .filter_by(**filters)
            .all()
        )
    elif clean:
        rückgabe=(
            db.session.query(feld)
            .filter_by(**filters)
            .all()
        )

    return rückgabe


def idsuche(wow):
    return User.query.filter_by(name=wow).scalar()
