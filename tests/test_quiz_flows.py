from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from tests.support import QuizTestCase, events


class QuizFlows(QuizTestCase):
    def test_activation_of_already_active_quiz_keeps_it_active(self):
        self.activate_quiz()
        active = self.host_http.get("/api/aktivni_kviz").json
        self.assertEqual(active["kviz_id"], self.quiz_id)

    def test_http_pages_and_game_order(self):
        public = self.app.test_client()
        for route in ("/", "/monitor", "/igrac/login", "/kreator/login"):
            with self.subTest(route=route):
                self.assertEqual(public.get(route).status_code, 200)
        self.assertEqual(public.get("/api/aktivni_kviz").json["kviz_id"], self.quiz_id)
        dashboard = self.host_http.get("/kreator/dashboard")
        presenter = self.host_http.get(f"/kreator/voditelj/{self.quiz_id}")
        self.assertIn("Probni kviz", dashboard.get_data(as_text=True))
        html = presenter.get_data(as_text=True)
        self.assertLess(html.index("Opšta kultura"), html.index("Godišnja doba"))

    def test_wrong_answer_passes_turn_and_scores_are_persisted(self):
        ana_id, ana, _ = self.player("Ana")
        ivo_id, ivo, _ = self.player("Ivo")
        self.kzz_question()
        self.buzz(ana, ana_id)
        self.buzz(ivo, ivo_id)
        self.assertEqual([event["igrac_id"] for event in events(self.host, "igrac_kliknuo")], [ana_id, ivo_id])

        self.validate(ana_id, False)
        [result] = events(self.monitor, "validacija_odgovora")
        self.assertEqual(result["sledeci_igrac"]["igrac_id"], ivo_id)
        self.validate(ivo_id, True)
        [result] = events(self.monitor, "validacija_odgovora")
        self.assertEqual(result["ukupno_poena"], 10)
        self.assertEqual(self.points(), {"Ana": -5, "Ivo": 10})
        self.host.emit("prikazi_bodove", {"kviz_id": self.quiz_id})
        [table] = events(self.monitor, "bodovna_tabela")
        self.assertEqual([row["ime"] for row in table["igraci"]], ["Ivo", "Ana"])

    def test_rejoining_monitor_receives_current_question_and_revealed_options(self):
        self.kzz_question(index=1)
        monitor = self.connect()
        received = monitor.get_received()
        names = [event["name"] for event in received]
        self.assertIn("ko_zna_zna_pitanje", names)
        self.assertEqual(names.count("ko_zna_zna_odgovor"), 4)
        self.assertIn("ko_zna_zna_start", names)

    def test_one_winner_for_two_concurrent_guesses_of_same_column(self):
        ana_id, ana, _ = self.player("Ana")
        ivo_id, ivo, _ = self.player("Ivo")
        self.associations("A1")
        self.concurrent_guesses((ana, ana_id, "A", "Proleće"), (ivo, ivo_id, "A", "proleće"))
        [winner] = events(self.monitor, "kolona_pogodjena")
        self.assertEqual(len(winner["sva_polja"]), 4)
        self.assertEqual(sorted(self.points().values()), [0, 6])

    def test_both_players_score_for_concurrent_guesses_of_different_columns(self):
        ana_id, ana, _ = self.player("Ana")
        ivo_id, ivo, _ = self.player("Ivo")
        self.associations("A1", "B1", "B2")
        self.concurrent_guesses((ana, ana_id, "A", "Proleće"), (ivo, ivo_id, "B", "Leto"))
        winners = events(self.monitor, "kolona_pogodjena")
        self.assertCountEqual([winner["kolona"] for winner in winners], ["A", "B"])
        self.assertEqual(self.points(), {"Ana": 6, "Ivo": 5})

    def concurrent_guesses(self, first, second):
        barrier = Barrier(2)

        def guess(args):
            barrier.wait(timeout=5)
            self.guess(*args)

        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(guess, args) for args in (first, second)]
            for future in futures:
                future.result(timeout=10)
