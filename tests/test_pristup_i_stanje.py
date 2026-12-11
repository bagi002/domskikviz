"""Pristup po ulogama, privatnost poruka, pauza/nastavak i pravila igre."""

from unittest import TestCase

import igra_logika as logika
from tests.support import QuizTestCase, events, sample_quiz


class PristupPoUlogama(QuizTestCase):
    def stranac(self):
        http = self.app.test_client()
        http.post("/kreator/login", data={"lozinka": "neki drugi kreator"})
        return http

    def test_lifecycle_requires_owner(self):
        stranac = self.stranac()
        anonim = self.app.test_client()
        for putanja in ("pokreni_kviz", "zaustavi_kviz", "restartuj_kviz"):
            with self.subTest(putanja=putanja):
                self.assertEqual(stranac.post(f"/api/{putanja}/{self.quiz_id}").status_code, 403)
                self.assertEqual(anonim.post(f"/api/{putanja}/{self.quiz_id}").status_code, 401)
        self.assertEqual(stranac.get(f"/api/kviz/{self.quiz_id}/igraci").status_code, 403)
        self.assertEqual(anonim.get(f"/api/kviz/{self.quiz_id}/igraci").status_code, 401)
        # Kviz je ostao aktivan, a igrači nisu obrisani.
        self.assertEqual(self.host_http.get("/api/aktivni_kviz").json["kviz_id"], self.quiz_id)

    def test_stranger_cannot_join_as_host(self):
        klijent = self.module.socketio.test_client(self.app, flask_test_client=self.stranac())
        self.addCleanup(klijent.disconnect)
        ack = klijent.emit("join_kviz", {"kviz_id": self.quiz_id, "uloga": "voditelj"}, callback=True)
        self.assertFalse(ack["ok"])

    def test_monitor_and_player_cannot_run_host_commands(self):
        _, igrac, _ = self.player("Ana")
        for klijent in (self.monitor, igrac):
            ack = klijent.emit("pokreni_igru", {"igra_id": self.kzz_id}, callback=True)
            self.assertFalse(ack["ok"])
        self.assertNotIn(self.quiz_id, self.module.trenutna_igra_state)

    def test_player_identity_comes_from_session(self):
        ana_id, ana, _ = self.player("Ana")
        ivo_id, _, _ = self.player("Ivo")
        self.kzz_question()
        # Ana pokušava da se predstavi kao Ivo.
        ack = ana.emit("igrac_odgovorio", {"igra_id": self.kzz_id, "igrac_id": ivo_id}, callback=True)
        self.assertTrue(ack["ok"])
        [klik] = events(self.host, "igrac_kliknuo")
        self.assertEqual(klik["igrac_id"], ana_id)

    def test_taken_name_is_rejected_while_connected(self):
        self.player("Ana")
        drugi = self.app.test_client()
        odgovor = drugi.post("/igrac/login", data={"korisnicko_ime": "ana"})
        self.assertEqual(odgovor.status_code, 200)
        self.assertIn("zauzeto", odgovor.get_data(as_text=True))

    def test_stale_player_session_after_reset_redirects_to_login(self):
        _, _, http = self.player("Ana")
        self.host_http.post(f"/api/restartuj_kviz/{self.quiz_id}")
        odgovor = http.get("/igrac/igra")
        self.assertEqual(odgovor.status_code, 302)
        self.assertIn("/igrac/login", odgovor.headers["Location"])


class PrivatnostPoruka(QuizTestCase):
    def test_queue_and_wrong_answers_reach_only_host(self):
        ana_id, ana, _ = self.player("Ana")
        ivo_id, ivo, _ = self.player("Ivo")
        self.kzz_question()
        self.buzz(ana, ana_id)
        self.validate(ana_id, False)
        self.assertEqual(events(ivo, "igrac_kliknuo"), [])
        [rezultat] = events(self.monitor, "validacija_odgovora")
        self.assertIsNone(rezultat["odgovor_tekst"])

        self.associations("A1")
        ack = ana.emit("odgovor_asocijacija", {
            "igra_id": self.association_id, "kolona": "A", "odgovor": "pogrešno"}, callback=True)
        self.assertFalse(ack["tacan"])
        self.assertEqual(events(ivo, "odgovor_asocijacija_rezultat"), [])
        self.assertEqual(len(events(self.host, "odgovor_asocijacija_rezultat")), 1)

    def test_board_restore_does_not_leak_unsolved_solutions(self):
        self.associations("A1")
        self.host.emit("prikazi_bodove", {})
        self.monitor.get_received()
        self.host.emit("vrati_prikaz", {})
        primljeno = self.monitor.get_received()
        tekst = repr(primljeno)
        self.assertIn("Trag A1", tekst)
        for tajna in ("Proleće", "Leto", "Zima", "Trag B1"):
            self.assertNotIn(tajna, tekst)


class TokIgre(QuizTestCase):
    def test_pause_keeps_round_and_rejects_player_actions(self):
        ana_id, ana, _ = self.player("Ana")
        self.kzz_question()
        self.host_http.post(f"/api/zaustavi_kviz/{self.quiz_id}")
        ack = ana.emit("igrac_odgovorio", {"igra_id": self.kzz_id}, callback=True)
        self.assertFalse(ack["ok"])

        self.activate_quiz()
        monitor = self.connect()
        imena = [e["name"] for e in monitor.get_received()]
        self.assertIn("ko_zna_zna_pitanje", imena)
        ack = ana.emit("igrac_odgovorio", {"igra_id": self.kzz_id}, callback=True)
        self.assertTrue(ack["ok"])

    def test_repeated_start_keeps_queue(self):
        ana_id, ana, _ = self.player("Ana")
        self.kzz_question()
        self.buzz(ana, ana_id)
        self.host.emit("start_odgovaranje", {"igra_id": self.kzz_id})
        self.assertEqual([u["igrac_id"] for u in self.module.trenutna_igra_state[self.quiz_id]["red"]], [ana_id])

    def test_buzzer_rejected_before_start(self):
        _, ana, _ = self.player("Ana")
        self.host.emit("pokreni_igru", {"igra_id": self.kzz_id})
        self.host.emit("prikazi_pitanje", {"igra_id": self.kzz_id, "pitanje_index": 0})
        ack = ana.emit("igrac_odgovorio", {"igra_id": self.kzz_id}, callback=True)
        self.assertFalse(ack["ok"])

    def test_only_head_of_queue_can_be_graded(self):
        ana_id, ana, _ = self.player("Ana")
        ivo_id, ivo, _ = self.player("Ivo")
        self.kzz_question()
        self.buzz(ana, ana_id)
        self.buzz(ivo, ivo_id)
        ack = self.host.emit("validacija_odgovora", {
            "igra_id": self.kzz_id, "igrac_id": ivo_id, "tacan": True}, callback=True)
        self.assertFalse(ack["ok"])
        self.assertEqual(self.points(), {"Ana": 0, "Ivo": 0})

    def test_close_question_reveals_answer_and_blocks_grading(self):
        ana_id, ana, _ = self.player("Ana")
        self.kzz_question()
        self.buzz(ana, ana_id)
        self.host.emit("zatvori_pitanje", {"igra_id": self.kzz_id})
        [zatvoreno] = events(self.monitor, "pitanje_zatvoreno")
        self.assertEqual(zatvoreno["odgovor_tekst"], "4")
        ack = self.host.emit("validacija_odgovora", {
            "igra_id": self.kzz_id, "igrac_id": ana_id, "tacan": True}, callback=True)
        self.assertFalse(ack["ok"])

    def test_guess_rejected_outside_guessing_phase(self):
        _, ana, _ = self.player("Ana")
        self.host.emit("pokreni_igru", {"igra_id": self.association_id})
        self.host.emit("asocijacije_glasanje_start", {"igra_id": self.association_id})
        self.open_field("A1")
        ack = ana.emit("odgovor_asocijacija", {
            "igra_id": self.association_id, "kolona": "A", "odgovor": "Proleće"}, callback=True)
        self.assertFalse(ack["ok"])

    def test_scoreboard_refreshes_while_shown(self):
        ana_id, ana, _ = self.player("Ana")
        self.kzz_question()
        self.buzz(ana, ana_id)
        self.host.emit("prikazi_bodove", {})
        self.monitor.get_received()
        self.validate(ana_id, True)
        [tabela] = events(self.monitor, "bodovna_tabela")
        self.assertEqual(tabela["igraci"][0]["poeni"], 10)

    def test_invalid_quiz_returns_field_errors(self):
        kviz = sample_quiz()
        del kviz["igre"][1]["podaci"]["polja"]["C3"]
        odgovor = self.host_http.post("/kreator/kreiraj_kviz", json=kviz)
        self.assertEqual(odgovor.status_code, 400)
        self.assertTrue(any("C3" in g for g in odgovor.json["greske"]))


class PravilaIgre(TestCase):
    def test_column_points(self):
        self.assertEqual([logika.poeni_kolone(n) for n in range(1, 5)], [6, 5, 4, 3])

    def test_final_points(self):
        self.assertEqual([logika.poeni_konacno(n) for n in range(1, 5)], [12, 10, 8, 6])

    def test_answer_normalization(self):
        self.assertTrue(logika.odgovor_tacan("  godišnja   DOBA ", "Godišnja doba"))
        self.assertFalse(logika.odgovor_tacan("", ""))
