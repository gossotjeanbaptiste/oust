import json
import os
import smtplib
import sqlite3
from datetime import date, timedelta
from email.message import EmailMessage
from pathlib import Path

from flask import Flask, abort, flash, g, redirect, render_template, request, url_for

from letters import generate

ROOT = Path(__file__).parent
BROKERS = {b["slug"]: b for b in json.loads((ROOT / "brokers.json").read_text(encoding="utf-8"))}
STATUSES = ["à envoyer", "envoyé", "réponse reçue", "supprimé", "refusé"]
# shortcut: 31 jours couvrent toujours le mois légal, à affiner si un broker annonce une prolongation (art. 12.3)
DEADLINE = timedelta(days=31)

app = Flask(__name__)
app.config.update(DATABASE=ROOT / "data.db", SECRET_KEY=os.urandom(16), TRUSTED_HOSTS=["127.0.0.1", "localhost"])


@app.before_request
def block_cross_site():
    # Sans ça, n'importe quel site ouvert dans le navigateur pourrait déclencher un envoi.
    if request.method == "POST" and request.headers.get("Sec-Fetch-Site") != "same-origin":
        abort(403)


def db():
    if "db" not in g:
        g.db = sqlite3.connect(app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.executescript("""
            CREATE TABLE IF NOT EXISTS profile (id INTEGER PRIMARY KEY CHECK (id = 1), name TEXT, email TEXT, address TEXT);
            CREATE TABLE IF NOT EXISTS status (slug TEXT PRIMARY KEY, status TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS letters (id INTEGER PRIMARY KEY, slug TEXT NOT NULL, sent_at TEXT NOT NULL,
                                                subject TEXT NOT NULL, body TEXT NOT NULL);
        """)
    return g.db


@app.teardown_appcontext
def close_db(_):
    if "db" in g:
        g.pop("db").close()


def get_profile():
    return db().execute("SELECT * FROM profile").fetchone()


def get_letters(slug):
    return db().execute("SELECT * FROM letters WHERE slug = ? ORDER BY id", (slug,)).fetchall()


def get_broker(slug):
    return BROKERS.get(slug) or abort(404)


def set_status(slug, status):
    db().execute("INSERT INTO status VALUES (?, ?) ON CONFLICT (slug) DO UPDATE SET status = excluded.status", (slug, status))


def is_overdue(status, last_sent, today):
    return status == "envoyé" and last_sent is not None and today > date.fromisoformat(last_sent) + DEADLINE


def send_email(to, subject, body):
    user, password = os.environ["SMTP_USER"], os.environ["SMTP_PASSWORD"]
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = user, to, subject
    msg.set_content(body)
    with smtplib.SMTP_SSL(os.environ.get("SMTP_HOST", "smtp.gmail.com"), int(os.environ.get("SMTP_PORT", 465)), timeout=30) as smtp:
        smtp.login(user, password)
        smtp.send_message(msg)


@app.get("/")
def index():
    statuses = dict(db().execute("SELECT slug, status FROM status").fetchall())
    sent = {r["slug"]: r for r in db().execute("SELECT slug, MAX(sent_at) AS last, COUNT(*) AS n FROM letters GROUP BY slug")}
    rows = []
    for slug, broker in BROKERS.items():
        status, s = statuses.get(slug, STATUSES[0]), sent.get(slug)
        overdue = is_overdue(status, s and s["last"], date.today())
        rows.append({**broker, "status": status, "last": s and s["last"], "overdue": overdue,
                     "cnil": status == "refusé" or (overdue and s["n"] > 1)})
    rows.sort(key=lambda r: not r["overdue"])
    counts = {s: sum(r["status"] == s for r in rows) for s in STATUSES}
    return render_template("index.html", rows=rows, counts=counts, statuses=STATUSES, profile=get_profile())


@app.route("/profil", methods=["GET", "POST"])
def profile():
    if request.method == "POST":
        name, email, address = (" ".join(request.form.get(k, "").split()) for k in ("name", "email", "address"))
        if not name or "@" not in email:
            flash("Le nom et un e-mail valide sont obligatoires.")
            return render_template("profile.html", profile={"name": name, "email": email, "address": address}), 400
        db().execute("INSERT OR REPLACE INTO profile VALUES (1, ?, ?, ?)", (name, email, address))
        db().commit()
        return redirect(url_for("index"))
    return render_template("profile.html", profile=get_profile())


@app.post("/broker/<slug>/statut")
def update_status(slug):
    get_broker(slug)
    if request.form.get("status") not in STATUSES:
        abort(400)
    set_status(slug, request.form["status"])
    db().commit()
    return redirect(url_for("index"))


@app.route("/broker/<slug>", methods=["GET", "POST"])
def letter(slug):
    broker, me, history = get_broker(slug), get_profile(), get_letters(slug)
    if not me:
        flash("Remplis d'abord ton profil.")
        return redirect(url_for("profile"))

    def page(subject, body, code=200):
        return render_template("letter.html", broker=broker, subject=subject, body=body, history=history,
                               smtp_ready=bool(os.environ.get("SMTP_USER") and os.environ.get("SMTP_PASSWORD"))), code

    if request.method == "GET":
        first = date.fromisoformat(history[0]["sent_at"]) if history else None
        if first and date.today() <= first + DEADLINE:
            flash(f"Le délai légal court jusqu'au {first + DEADLINE:%d/%m/%Y} : attends cette date avant d'envoyer la relance.")
        return page(*generate(me, broker["lang"], first))

    # Un double envoi ou un onglet resté ouvert ne doit pas renvoyer la même lettre.
    if request.form.get("count") != str(len(history)):
        abort(409, "Cette lettre a déjà été envoyée. Reviens au tableau de bord.")
    subject = " ".join(request.form.get("subject", "").split())
    body = request.form.get("body", "").replace("\r\n", "\n").strip()
    if not subject or not body:
        flash("L'objet et la lettre ne peuvent pas être vides.")
        return page(subject, body, 400)
    if request.form.get("action") == "send":
        try:
            send_email(broker["email"], subject, body)
        except KeyError:
            flash("SMTP_USER et SMTP_PASSWORD ne sont pas configurés : voir le README.")
            return page(subject, body, 400)
        except (OSError, smtplib.SMTPException) as e:
            flash(f"Échec de l'envoi, rien n'a été enregistré : {e}")
            return page(subject, body, 502)
    db().execute("INSERT INTO letters (slug, sent_at, subject, body) VALUES (?, ?, ?, ?)",
                 (slug, date.today().isoformat(), subject, body))
    set_status(slug, "envoyé")
    db().commit()
    flash(f"Demande à {broker['name']} enregistrée comme envoyée.")
    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
