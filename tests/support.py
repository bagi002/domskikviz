"""Izolovani Flask i Socket.IO klijenti za testiranje sa privremenom SQLite bazom."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from flask import Flask
from flask_socketio.test_client import SocketIOTestClient


def sample_quiz():
    return {
        "naziv": "Probni kviz",
        "igre": [
            {
                "tip_igre": "ko_zna_zna",
                "naziv_runde": "Opšta kultura",
                "podaci": {"pitanja": [
                    {"tekst": "Koliko je 2 + 2?", "odgovori": ["1", "2", "3", "4"], "tacan": 3},
                    {"tekst": "Koliko je 3 + 3?", "odgovori": ["3", "4", "5", "6"], "tacan": 3},
                ]},
            },
            {
                "tip_igre": "asocijacije",
                "naziv_runde": "Godišnja doba",
                "podaci": {
                    "polja": {
                        f"{column}{number}": f"Trag {column}{number}"
                        for column in "ABCD" for number in range(1, 5)
                    },
                    "kolone": dict(zip("ABCD", ("Proleće", "Leto", "Jesen", "Zima"))),
                    "konacno": "Godišnja doba",
                },
            },
        ],
    }


class QuizTestCase(TestCase):
    @classmethod
    def setUpClass(cls):
        temporary = TemporaryDirectory(prefix="domski-kviz-tests-")
        cls.addClassCleanup(temporary.cleanup)
        # app.py otvara bazu pri importu. Izoluj je pre izvršavanja tog koda.
        source = Path(__file__).resolve().parents[1] / "app.py"
        spec = spec_from_file_location("app", source)
        cls.module = module_from_spec(spec)
        with patch("flask.Flask", side_effect=lambda name: Flask(name, instance_path=temporary.name)):
            spec.loader.exec_module(cls.module)
        cls.app = cls.module.app
        cls.db = cls.module.db
        cls.app.config.update(TESTING=True, SECRET_KEY="local-test-key")
        with cls.app.app_context():
            cls.addClassCleanup(cls.db.engine.dispose)

        # Flask-SocketIO 5.3.5 presreće _send_packet. python-socketio 5.10
        # šalje događaje bez ACK-a preko _send_eio_packet, pa ih rutiramo
        # do istog testnog prijemnika umesto mrežnog transporta.
        server = cls.module.socketio.server

        def receive_event(eio_sid, packet):
            server._send_packet(eio_sid, server.packet_class(encoded_packet=packet.data))

        server._send_eio_packet = receive_event

    def setUp(self):
        with self.app.app_context():
            for table in reversed(self.db.metadata.sorted_tables):
                self.db.session.execute(table.delete())
            self.db.session.commit()
        self.module.trenutna_igra_state.clear()
        self.module.veze.clear()
        self.module.prikaz_monitora.clear()
        self.host_http = self.app.test_client()
        response = self.host_http.post("/kreator/login", data={"lozinka": "voditelj test"})
        self.assertEqual(response.status_code, 302)
        response = self.host_http.post("/kreator/kreiraj_kviz", json=sample_quiz())
        self.assertTrue(response.json["success"])
        self.quiz_id = response.json["kviz_id"]
        with self.app.app_context():
            quiz = self.db.session.get(self.module.Kviz, self.quiz_id)
            self.kzz_id, self.association_id = [game.id for game in quiz.igre]
        self.activate_quiz()
        self.host_http.get(f"/kreator/voditelj/{self.quiz_id}")
        self.host = self.connect(self.host_http, host=True)
        self.monitor = self.connect()

    def activate_quiz(self):
        response = self.host_http.post(f"/api/pokreni_kviz/{self.quiz_id}")
        self.assertTrue(response.json["success"])

    def connect(self, http=None, host=False):
        client = self.module.socketio.test_client(self.app, flask_test_client=http)

        def disconnect():
            if client.is_connected():
                client.disconnect()
            SocketIOTestClient.clients.pop(client.eio_sid, None)

        self.addCleanup(disconnect)
        client.emit("join_kviz", {"kviz_id": self.quiz_id, "je_voditelj": host})
        return client

    def player(self, name):
        http = self.app.test_client()
        response = http.post("/igrac/login", data={"korisnicko_ime": name})
        self.assertEqual(response.status_code, 302)
        with http.session_transaction() as session:
            player_id = session["igrac_id"]
        return player_id, self.connect(http), http

    def kzz_question(self, index=0):
        self.host.emit("pokreni_igru", {"igra_id": self.kzz_id})
        self.host.emit("prikazi_pitanje", {"igra_id": self.kzz_id, "pitanje_index": index})
        for option in range(4):
            self.host.emit("prikazi_odgovor", {
                "igra_id": self.kzz_id, "pitanje_index": index, "odgovor_index": option,
            })
        self.host.emit("start_odgovaranje", {"igra_id": self.kzz_id})

    def buzz(self, client, player_id):
        client.emit("igrac_odgovorio", {"igra_id": self.kzz_id, "igrac_id": player_id})

    def validate(self, player_id, correct):
        self.host.emit("validacija_odgovora", {
            "igra_id": self.kzz_id, "igrac_id": player_id, "tacan": correct, "odgovor_tekst": "4",
        })

    def associations(self, *open_fields):
        self.host.emit("pokreni_igru", {"igra_id": self.association_id})
        self.host.emit("asocijacije_glasanje_start", {"igra_id": self.association_id})
        for field in open_fields:
            self.open_field(field)
        self.host.emit("asocijacije_pogodjanje_start", {"igra_id": self.association_id})

    def open_field(self, field):
        self.host.emit("otvori_polje", {"igra_id": self.association_id, "polje": field})

    def vote(self, client, player_id, field):
        client.emit("glas_za_polje", {
            "igra_id": self.association_id, "igrac_id": player_id, "polje": field,
        })

    def guess(self, client, player_id, column, answer):
        client.emit("odgovor_asocijacija", {
            "igra_id": self.association_id, "igrac_id": player_id, "kolona": column, "odgovor": answer,
        })

    def points(self):
        response = self.host_http.get(f"/api/kviz/{self.quiz_id}/igraci")
        return {player["ime"]: player["poeni"] for player in response.json}


def events(client, name):
    return [
        event["args"][0] for event in client.get_received() if event["name"] == name
    ]
