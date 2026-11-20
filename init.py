import json
import os
import secrets
from flask import Flask, redirect, render_template, request, session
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


class AdminProbe(AdminAuthenticationMixin, AdminIndexView):
    pass


class AdminModelView(AdminAuthenticationMixin, ModelView):
    pass


admin = Admin(
    app,
    url="/admin",
    theme=Bootstrap4Theme(swatch="darkly"),
    index_view=AdminProbe(),
)


class adminprobe(AdminAuthenticationMixin, BaseView):
    @expose('/')
    def neue_custom_seite(self):
        fach_statistiken = db.session.query(
            Fach.fachname,
            db.func.count(Fach.id),
        ).group_by(Fach.fachname).order_by(Fach.fachname).all()

        return self.render(
            'admin/index.html',
            fach_statistiken=[
                {"fachname": fachname, "anzahl": anzahl}
                for fachname, anzahl in fach_statistiken
            ],
        )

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
    app.run(host="0.0.0.0", port=8080, debug=True)