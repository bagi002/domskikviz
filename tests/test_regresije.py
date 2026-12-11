"""Regresije za nalaze iz docs/review.md (padale su na reviziji 299b699)."""

from tests.support import QuizTestCase, events, sample_quiz


class ReviewReproductions(QuizTestCase):
    def test_start_opens_buzzer_once(self):
        _, player, _ = self.player("Ana")
        self.kzz_question()
        self.assertEqual(len(events(player, "ko_zna_zna_start")), 1)

    def test_correct_answer_closes_question_for_queued_players(self):
        ana_id, ana, _ = self.player("Ana")
        ivo_id, ivo, _ = self.player("Ivo")
        self.kzz_question()
        self.buzz(ana, ana_id)
        self.buzz(ivo, ivo_id)
        # Voditelj i dalje vidi aktivna dugmad za oba igrača.
        self.validate(ana_id, True)
        self.validate(ivo_id, True)
        self.assertEqual(self.points(), {"Ana": 10, "Ivo": 0})

    def test_reconnecting_host_regains_the_answer_queue(self):
        ana_id, ana, _ = self.player("Ana")
        self.kzz_question()
        self.buzz(ana, ana_id)
        self.host.disconnect()
        reconnected = self.connect(self.host_http, host=True)
        queue = events(reconnected, "igrac_kliknuo")
        self.assertEqual([item["igrac_id"] for item in queue], [ana_id])

    def test_reconnecting_monitor_regains_revealed_association_clues(self):
        self.associations("A1")
        self.monitor.disconnect()
        reconnected = self.connect()
        clues = events(reconnected, "polje_otvoreno")
        self.assertIn("A1", [item["polje"] for item in clues])

    def test_reconnecting_player_can_vote_in_current_phase(self):
        self.host.emit("pokreni_igru", {"igra_id": self.association_id})
        self.host.emit("asocijacije_glasanje_start", {"igra_id": self.association_id})
        _, player, http = self.player("Ana")
        player.disconnect()
        reconnected = self.connect(http)
        self.assertTrue(events(reconnected, "asocijacije_glasanje_start"))

    def test_outstanding_guess_cannot_score_after_final_solution(self):
        ana_id, ana, _ = self.player("Ana")
        ivo_id, ivo, _ = self.player("Ivo")
        self.associations("A1", "B1")
        self.guess(ana, ana_id, "A", "Proleće")
        # Ivo već ima otvorenu formu za B dok Ana završava rundu.
        self.guess(ana, ana_id, "KONACNO", "Godišnja doba")
        self.guess(ivo, ivo_id, "B", "Leto")
        self.assertEqual(self.points(), {"Ana": 18, "Ivo": 0})

    def test_incomplete_round_fails_before_saving_quiz(self):
        quiz = sample_quiz()
        quiz["igre"][0]["podaci"]["pitanja"] = []
        response = self.host_http.post("/kreator/kreiraj_kviz", json=quiz)
        self.assertIn(response.status_code, (400, 422))
        with self.app.app_context():
            self.assertEqual(self.module.Kviz.query.count(), 1)

    def test_duplicate_open_does_not_reduce_association_points(self):
        ana_id, ana, _ = self.player("Ana")
        self.associations("A1", "A1")
        self.guess(ana, ana_id, "A", "Proleće")
        self.assertEqual(self.points(), {"Ana": 6})
