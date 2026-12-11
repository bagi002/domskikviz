"""Izvoz kviza u JSON fajl i uvoz tog fajla kao novog kviza."""

import io
import json

from tests.support import QuizTestCase, sample_quiz


class IzvozUvoz(QuizTestCase):
    def izvezi(self, http=None):
        return (http or self.host_http).get(f"/kreator/kviz/{self.quiz_id}/izvoz")

    def uvezi(self, sadrzaj, http=None, ime="kviz.json"):
        if not isinstance(sadrzaj, bytes):
            sadrzaj = json.dumps(sadrzaj, ensure_ascii=False).encode("utf-8")
        return (http or self.host_http).post(
            "/kreator/uvoz", data={"fajl": (io.BytesIO(sadrzaj), ime)}, content_type="multipart/form-data")

    def broj_kvizova(self):
        with self.app.app_context():
            return self.db.session.query(self.module.Kviz).count()

    def test_export_contains_games_in_order_without_players(self):
        self.player("Ana")
        odgovor = self.izvezi()
        self.assertEqual(odgovor.status_code, 200)
        self.assertIn("attachment", odgovor.headers["Content-Disposition"])
        podaci = odgovor.get_json(force=True)
        self.assertEqual(podaci["format"], "domski-kviz")
        self.assertEqual(podaci["naziv"], "Probni kviz")
        self.assertEqual([i["tip_igre"] for i in podaci["igre"]], ["ko_zna_zna", "asocijacije"])
        self.assertEqual(podaci["igre"][0]["podaci"], sample_quiz()["igre"][0]["podaci"])
        self.assertNotIn("Ana", odgovor.get_data(as_text=True))

    def test_export_requires_owner(self):
        self.assertEqual(self.izvezi(self.app.test_client()).status_code, 401)
        stranac = self.app.test_client()
        stranac.post("/kreator/login", data={"lozinka": "drugi kreator"})
        self.assertEqual(self.izvezi(stranac).status_code, 403)

    def test_import_roundtrip_creates_new_quiz_for_current_creator(self):
        izvezeno = self.izvezi().data
        drugi = self.app.test_client()
        drugi.post("/kreator/login", data={"lozinka": "drugi kreator"})
        odgovor = self.uvezi(izvezeno, drugi)
        self.assertEqual(odgovor.status_code, 302)
        self.assertIn("poruka=", odgovor.headers["Location"])
        self.assertEqual(self.broj_kvizova(), 2)
        with self.app.app_context():
            novi = self.db.session.query(self.module.Kviz).order_by(self.module.Kviz.id.desc()).first()
            self.assertNotEqual(novi.id, self.quiz_id)
            self.assertFalse(novi.aktivan)
            self.assertEqual([i.redosled for i in novi.igre], [1, 2])
            self.assertEqual(novi.igre[1].get_podaci()["konacno"], "Godišnja doba")
            stari = self.db.session.get(self.module.Kviz, self.quiz_id)
            self.assertNotEqual(novi.kreator_id, stari.kreator_id)

    def test_import_rejects_invalid_files(self):
        losi = [
            b"ovo nije json",
            {"format": "nesto-drugo", "naziv": "X", "igre": []},
            {"format": "domski-kviz", "verzija": 99, **sample_quiz()},
            {"naziv": "Bez igara", "igre": []},
        ]
        for sadrzaj in losi:
            with self.subTest(sadrzaj=str(sadrzaj)[:40]):
                odgovor = self.uvezi(sadrzaj)
                self.assertEqual(odgovor.status_code, 302)
                self.assertIn("greska=", odgovor.headers["Location"])
        self.assertEqual(self.broj_kvizova(), 1)

    def test_import_accepts_plain_quiz_json(self):
        odgovor = self.uvezi(sample_quiz())
        self.assertIn("poruka=", odgovor.headers["Location"])
        self.assertEqual(self.broj_kvizova(), 2)

    def test_import_requires_login(self):
        odgovor = self.uvezi(sample_quiz(), self.app.test_client())
        self.assertIn("/kreator/login", odgovor.headers["Location"])
        self.assertEqual(self.broj_kvizova(), 1)
