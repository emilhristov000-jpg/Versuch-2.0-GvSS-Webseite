import json
import os
import secrets
from flask import Flask, abort, redirect, render_template, request, session, url_for
from flask_admin import Admin, AdminIndexView, BaseView, expose
from flask_admin.contrib.sqla import ModelView
from flask_admin.theme import Bootstrap4Theme
from py_Folder.slq import *



app = Flask(__name__)

app.config['PERMANENT_SESSION_LIFETIME'] = 1800
with open(os.path.join(os.path.dirname(__file__), "config.json"), encoding="utf-8") as config_file:
    config = json.load(config_file)
admin_password = config.get("admin_password")
if not isinstance(admin_password, str) or not admin_password:
    raise ValueError("config.json must contain a non-empty admin_password")
app.config["ADMIN_PASSWORD"] = admin_password

app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get(
    "DATABASE_URL",
    "sqlite:///Schüler_Helfen_Schüler.db",
)

db.init_app(app)

schluessel_datei = "geheim.key"
try:
    with open(schluessel_datei, "rb") as datei:
        schluessel = datei.read()
except FileNotFoundError:
    schluessel = secrets.token_bytes(32)
    with open(schluessel_datei, "wb") as datei:
        datei.write(schluessel)
app.config["SECRET_KEY"] = schluessel

@app.route("/", methods=["GET", "POST"])
def anmeldung():
    if request.method == "POST":
        email = request.form.get("mail", "").strip().lower()
        passwort = request.form.get("paso", "")

        benutzer = suche(User,"mail",email)

        if benutzer and benutzer.password == passwort:
            session.permanent = True
            session["id"] = benutzer.id
            session["class_id"] = benutzer.Klassen
            session["user_role"] = benutzer.rolle
            return redirect("/dashboard")

        return render_template("startseite.html", error="Fehlerhafter Versuch")

    return render_template("startseite.html")


@app.route("/dashboard", methods=["GET", "POST"])
def dashboard():
    fächer = ["Mathe","Deutsch","English","BWL","DVA","Physik"]
    nutzerid = session.get("id")
    benutzer = db.session.get(User, nutzerid) if nutzerid else None
    if benutzer is None:
        if request.method == "POST":
            return render_template(
                "startseite.html",
                error="Deine Anmeldung ist abgelaufen. Bitte melde dich nochmals an.",
            )
        return redirect("/")
    
    meldung = None
    suchergebnisse = []
    suchmeldung = None
    if request.method == "POST":
        suchfaecher = request.form.getlist("fach")
        sucherreichbarkeit = request.form.getlist("wochentag")
        if not suchfaecher:
            meldung = "Bitte wähle mindestens ein Fach aus."

        for fach in suchfaecher:
            if fach in fächer and not allesuchen(
                Fach, ["schülerid", "fachname"], [benutzer.id, fach],["fachname"]
            ):
                fach_erstellung(fach, benutzer.id)

        for tag in sucherreichbarkeit:
            if tag in ["montag", "dienstag", "mittwoch", "donnerstag", "freitag"] and not allesuchen(
                Erreichbarkeit,
                ["schülerid", "erreichbarkeitstage"],
                [benutzer.id, tag],
                ["erreichbarkeitstage"]
            ):
                Erreichbarkeit_erstellung(benutzer.id, tag)

    faechern = allesuchen(Fach,["schülerid"],[nutzerid],["fachname"])
    return render_template(
        "dashboard_fur_shs.html",
        fächer=fächer,
        faechern=faechern,
        meldung=meldung,
        suchergebnisse=suchergebnisse,
        suchmeldung=suchmeldung,
        user=benutzer,
        class_id=benutzer.Klassen,
    )

@app.route("/erreichbarkeit", methods=["GET", "POST"])
def erreichbarkeit():

    fächer = ["Mathe", "Deutsch", "English", "BWL", "DVA", "Physik"]
    nutzerid = session.get("id")
    benutzer = db.session.get(User, nutzerid) if nutzerid else None
    if benutzer is None:
        if request.method == "POST":
            return render_template(
                "startseite.html",
                error="Deine Anmeldung ist abgelaufen. Bitte melde dich nochmals an.",
            ), 401
        return redirect("/")

    

    

    return render_template("dashboard_fur_shs.html")
    

@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if session.get("admin_authenticated") is True:
        return redirect("/admin/")

    error = None
    if request.method == "POST":
        password = request.form.get("password", "")
        configured_password = app.config["ADMIN_PASSWORD"]
        if secrets.compare_digest(
            password.encode("utf-8"),
            configured_password.encode("utf-8"),
        ):
            session.permanent = True
            session["admin_authenticated"] = True
            return redirect("/admin/")
        error = "Falsches Passwort."

    return render_template("admin_login.html", error=error)


class AdminAuthenticationMixin:
    def is_accessible(self):
        return session.get("admin_authenticated") is True

    def inaccessible_callback(self, name, **kwargs):
        return redirect("/admin/login")


class AdminModelView(AdminAuthenticationMixin, ModelView):
    pass


def lade_schueler_angebote():
    angebote = {}
    fach_eintraege = (
        db.session.query(User, Fach)
        .join(Fach, Fach.schülerid == User.id)
        .order_by(User.name, User.nachname, Fach.fachname)
        .all()
    )
    for benutzer, fach in fach_eintraege:
        eintrag = angebote.setdefault(
            benutzer.id,
            {"user": benutzer, "faecher": [], "tage": set(), "status": []},
        )
        eintrag["faecher"].append(fach.fachname)
        eintrag["status"].append(fach.zugesagt)

    if angebote:
        erreichbarkeiten = (
            db.session.query(Erreichbarkeit.schülerid, Erreichbarkeit.erreichbarkeitstage)
            .filter(Erreichbarkeit.schülerid.in_(angebote.keys()))
            .all()
        )
        for schueler_id, tag in erreichbarkeiten:
            if tag:
                angebote[schueler_id]["tage"].add(tag)

    wochentage = ["montag", "dienstag", "mittwoch", "donnerstag", "freitag"]
    tag_reihenfolge = {tag: index for index, tag in enumerate(wochentage)}
    schueler_angebote = []
    for eintrag in angebote.values():
        status = set(eintrag["status"])
        if status == {1}:
            status_text = "Zugesagt"
        elif status == {-1}:
            status_text = "Abgelehnt"
        elif status.issubset({0, None}):
            status_text = "Offen"
        else:
            status_text = "Fehlerhaft (inkonsistente Statuswerte)"

        schueler_angebote.append(
            {
                "user": eintrag["user"],
                "faecher": sorted(set(eintrag["faecher"])),
                "tage": sorted(
                    eintrag["tage"],
                    key=lambda wert: (tag_reihenfolge.get(wert, len(wochentage)), wert),
                ),
                "status": status_text,
            }
        )
    return schueler_angebote


class AdminProbe(AdminAuthenticationMixin, AdminIndexView):
    @expose('/')
    def index(self):
        angenommene_angebote = [
            angebot
            for angebot in lade_schueler_angebote()
            if angebot["status"] == "Zugesagt"
        ]
        return self.render(
            "admin/index.html",
            schueler_angebote=angenommene_angebote,
        )


admin = Admin(
    app,
    url="/admin",
    theme=Bootstrap4Theme(swatch="darkly"),
    index_view=AdminProbe(),
)


class adminprobe(AdminAuthenticationMixin, BaseView):
    @expose('/')
    def neue_custom_seite(self):
        schueler_angebote = [
            angebot
            for angebot in lade_schueler_angebote()
            if angebot["status"] != "Zugesagt"
        ]
        schueler_angebote.sort(
            key=lambda angebot: (
                angebot["status"] == "Offen",
                angebot["user"].name.casefold(),
                angebot["user"].nachname.casefold(),
            )
        )
        csrf_token = session.setdefault("admin_csrf_token", secrets.token_urlsafe(32))
        return self.render(
            'admin/custom.html',
            schueler_angebote=schueler_angebote,
            csrf_token=csrf_token,
        )

    @expose('/<user_id>/entscheidung/<entscheidung>/', methods=['POST'])
    def entscheidung(self, user_id, entscheidung):
        status = {"1": 1, "-1": -1}.get(entscheidung)
        if status is None:
            abort(400)

        csrf_token = session.get("admin_csrf_token")
        submitted_token = request.form.get("csrf_token", "")
        if (
            not isinstance(csrf_token, str)
            or not secrets.compare_digest(
                submitted_token.encode("utf-8"),
                csrf_token.encode("utf-8"),
            )
        ):
            abort(400)

        faecher = Fach.query.filter_by(schülerid=user_id).all()
        if not faecher:
            abort(404)
        if not all(fach.zugesagt in (0, None) for fach in faecher):
            abort(409)

        for fach in faecher:
            fach.zugesagt = status
        db.session.commit()
        if status == 1:
            return redirect(url_for("admin.index"))
        return redirect(url_for("custom.neue_custom_seite"))

    @expose('/details/')
    def details(self):
        return self.render('admin/daten_details.html')

class ErreichbarkeitAdminView(AdminModelView):
    column_list = ("schueler", "erreichbarkeitstage")
    column_labels = {"schueler": "Schülername"}

    column_formatters = {
        "schueler": lambda view, context, model, name:
            f"{model.schueler.name} {model.schueler.nachname}"
            if model.schueler else "Unbekannt"
    }

admin.add_views(
    adminprobe(name="Versuch2", endpoint="custom"),
    AdminModelView(User, db, name="Benutzer"),
    AdminModelView(Fach, db, name="Fächer"),
    AdminModelView(Termin, db, name="Termine"),
    ErreichbarkeitAdminView(Erreichbarkeit, db, name="Erreichbarkeit")
)
# slq.erstellung("emo.He@gvss.de", "password", "emo", "emo2", "10A")

if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(host="0.0.0.0", port=80, debug=True)