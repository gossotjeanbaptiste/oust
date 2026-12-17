import os
import subprocess
import sys
import tempfile
import unittest
from datetime import date, timedelta
from unittest.mock import patch

import app as m
from letters import generate

ME = {"name": "Jeanne Test", "email": "jeanne@example.com", "address": "1 rue Test, Nancy"}
H = {"Sec-Fetch-Site": "same-origin"}


class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        m.app.config["DATABASE"] = os.path.join(self.tmp.name, "t.db")
        self.c = m.app.test_client()

    def test_letters_keep_legal_core(self):
        for lang, art, month in (("fr", "article", "un mois"), ("en", "Article", "one month")):
            seen = set()
            for i in range(200):
                first = date(2026, 1, 2) if i % 2 else None
                subject, body = generate(ME, lang, first)
                seen.add(body)
                for needle in [*ME.values(), month, *(f"{art} {n}" for n in (12, 15, 17, 19, 21))]:
                    self.assertIn(needle, body)
                self.assertEqual("CNIL" in body, bool(first))
                self.assertNotIn("{", subject + body)
            self.assertGreater(len(seen), 50)
        self.assertNotIn("Adresse", generate({**ME, "address": ""}, "fr")[1])

    def test_overdue(self):
        self.assertFalse(m.is_overdue("envoyé", "2026-01-01", date(2026, 2, 1)))
        self.assertTrue(m.is_overdue("envoyé", "2026-01-01", date(2026, 2, 2)))
        self.assertFalse(m.is_overdue("supprimé", "2026-01-01", date(2026, 3, 1)))

    def test_flow(self):
        self.assertEqual(self.c.get("/broker/kaspr").location, "/profil")
        self.assertEqual(self.c.post("/profil", data=ME).status_code, 403)
        self.assertEqual(self.c.post("/profil", data={**ME, "email": "x"}, headers=H).status_code, 400)
        self.assertEqual(self.c.post("/profil", data=ME, headers=H).status_code, 302)
        self.assertEqual(self.c.get("/", headers={"Host": "evil.example"}).status_code, 400)
        for slug in m.BROKERS:
            self.assertEqual(self.c.get(f"/broker/{slug}").status_code, 200)

        form = {"subject": "Objet", "body": "Lettre modifiée", "count": "0", "action": "send"}
        with patch.object(m, "send_email", side_effect=OSError("panne")):
            r = self.c.post("/broker/kaspr", data=form, headers=H)
            self.assertEqual(r.status_code, 502)
            self.assertIn("Lettre modifiée", r.text)
        with patch.object(m, "send_email") as send:
            self.assertEqual(self.c.post("/broker/kaspr", data=form, headers=H).status_code, 302)
            self.assertEqual(self.c.post("/broker/kaspr", data=form, headers=H).status_code, 409)
            send.assert_called_once_with("privacy@kaspr.io", "Objet", "Lettre modifiée")
        self.assertIn("attends cette date", self.c.get("/broker/kaspr").text)
        self.assertNotIn(">Relancer<", self.c.get("/").text)

        old = (date.today() - timedelta(days=40)).isoformat()
        with m.app.app_context():
            m.db().execute("UPDATE letters SET sent_at = ?", (old,))
            m.db().commit()
        self.assertIn("En retard", self.c.get("/").text)
        self.assertIn(">Relancer<", self.c.get("/").text)
        self.assertNotIn("attends cette date", self.c.get("/broker/kaspr").text)
        self.assertEqual(self.c.post("/broker/kaspr/statut", data={"status": "supprimé"}, headers=H).status_code, 302)
        self.assertNotIn("En retard", self.c.get("/").text)
        self.assertEqual(self.c.post("/broker/kaspr/statut", data={"status": "?"}, headers=H).status_code, 400)

    def test_data_survives_restart(self):
        self.c.post("/profil", data=ME, headers=H)
        code = "import sys, app; app.app.config['DATABASE'] = sys.argv[1]; print(ascii(app.app.test_client().get('/profil').text))"
        out = subprocess.run([sys.executable, "-c", code, m.app.config["DATABASE"]], capture_output=True, text=True, check=True,
                             cwd=m.ROOT).stdout
        self.assertIn(ME["name"], out)

    def test_smtp_message(self):
        with patch.dict(os.environ, {"SMTP_USER": "moi@example.com", "SMTP_PASSWORD": "x"}), patch("app.smtplib.SMTP_SSL") as ssl:
            m.send_email("dpo@example.com", "Été", "Données")
        msg = ssl.return_value.__enter__.return_value.send_message.call_args.args[0]
        self.assertEqual((msg["From"], msg["To"], msg["Subject"]), ("moi@example.com", "dpo@example.com", "Été"))
        self.assertEqual(msg.get_content().strip(), "Données")


if __name__ == "__main__":
    unittest.main()
