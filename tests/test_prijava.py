"""Prijava preko monitora: QR kod linka, naziv Wi-Fi mreže i prikaz na zahtev voditelja."""

from unittest.mock import patch

from tests.support import QuizTestCase, events


class PrijavaNaMonitoru(QuizTestCase):
    def test_qr_svg_for_existing_quiz(self):
        odgovor = self.app.test_client().get(f"/qr/prijava/{self.quiz_id}.svg")
        self.assertEqual(odgovor.status_code, 200)
        self.assertEqual(odgovor.mimetype, "image/svg+xml")
        self.assertIn(b"<svg", odgovor.data)
        self.assertEqual(self.app.test_client().get("/qr/prijava/99999.svg").status_code, 404)

    def test_monitor_join_returns_login_info(self):
        with patch.object(self.module, "WIFI_NAZIV", "KvizNet"):
            monitor = self.connect()
            ack = monitor.emit("join_kviz", {"kviz_id": self.quiz_id, "uloga": "monitor"}, callback=True)
        self.assertTrue(ack["ok"])
        prijava = ack["prijava"]
        self.assertEqual(prijava["wifi"], "KvizNet")
        self.assertIn(f"/igrac/login?kviz={self.quiz_id}", prijava["link"])
        self.assertEqual(prijava["qr"], f"/qr/prijava/{self.quiz_id}.svg")
        self.assertIsNone(prijava["wifi_qr"])

    def test_player_join_has_no_login_info(self):
        _, igrac, _ = self.player("Ana")
        ack = igrac.emit("join_kviz", {"kviz_id": self.quiz_id, "uloga": "igrac"}, callback=True)
        self.assertNotIn("prijava", ack)

    def test_host_shows_login_screen_and_monitor_restores_it(self):
        ack = self.host.emit("prikazi_prijavu", {}, callback=True)
        self.assertTrue(ack["ok"])
        [prikaz] = events(self.monitor, "prikazi_prijavu")
        self.assertIn("link", prikaz)
        # Monitor koji se ponovo poveže dobija isti prikaz.
        novi = self.connect()
        self.assertEqual(len(events(novi, "prikazi_prijavu")), 1)
        self.assertTrue(self.host.emit("vrati_prikaz", {}, callback=True)["ok"])
        self.assertNotIn(self.quiz_id, self.module.prikaz_monitora)

    def test_only_host_can_show_login_screen(self):
        ack = self.monitor.emit("prikazi_prijavu", {}, callback=True)
        self.assertFalse(ack["ok"])

    def test_wifi_qr_only_with_password(self):
        klijent = self.app.test_client()
        with patch.object(self.module, "WIFI_NAZIV", "KvizNet"), patch.object(self.module, "WIFI_LOZINKA", None):
            self.assertEqual(klijent.get("/qr/wifi.svg").status_code, 404)
        with patch.object(self.module, "WIFI_NAZIV", "KvizNet"), patch.object(self.module, "WIFI_LOZINKA", "tajna123"):
            self.assertEqual(klijent.get("/qr/wifi.svg").status_code, 200)

    def test_wifi_name_parsing(self):
        p = self.module.parsiraj_wifi
        self.assertEqual(p("nmcli", "no:Komsija\nyes:KvizNet\n"), "KvizNet")
        self.assertEqual(p("nmcli", "yes:Moja\\:mreza\n"), "Moja:mreza")
        self.assertIsNone(p("nmcli", "no:Komsija\n"))
        self.assertEqual(p("iwgetid", "KvizNet\n"), "KvizNet")
        self.assertEqual(p("netsh", "    Name : Wi-Fi\n    SSID                   : KvizNet\n    BSSID : aa:bb\n"), "KvizNet")
        self.assertEqual(p("networksetup", "Current Wi-Fi Network: KvizNet\n"), "KvizNet")
