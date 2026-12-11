# Provere aplikacije

Iz korena repozitorijuma, u Python okruženju sa instaliranim `requirements.txt`:

```bash
python -m unittest discover -v
python -m tests.browser_review
```

Treća komanda zahteva Chrome i prihvata putanju do drugog Chrome/Chromium binara kao prvi argument.

| Provera | Sadržaj |
| --- | --- |
| [Uobičajeni tokovi](test_quiz_flows.py) | Stranice, raspored igara, ponovna aktivacija, red i bodovi Ko Zna Zna, reconnect monitora i dva slučaja simultanih pogodaka. |
| [Regresije nalaza](test_regresije.py) | Osam scenarija iz [tehničkog pregleda](../docs/review.md) koji su padali na reviziji `299b699` (dupli Start, dupla ocena, reconnect voditelja/monitora/igrača, bodovi posle konačnog, validacija, duplo otvaranje polja). |
| [Pristup i stanje](test_pristup_i_stanje.py) | Provera vlasnika za HTTP i Socket.IO, identitet igrača iz sesije, privatnost reda i odgovora, pauza i nastavak, faze runde, osvežavanje bodova, greške validacije i čista pravila bodovanja. |
| [Chrome merenja](browser_review.py) | Ispisuje JSON za mobilnog igrača, voditelja i monitor: dimenzije, forma i žive regije, povratak sa bodova, jedno dugme za ocenu, izbor kod izjednačenih glasova. |

[Fixture](support.py) zadaje Flask instance putanju pre učitavanja `app.py` kako import ne bi došao do lokalne baze. Flask-SocketIO test klijent radi bez mrežnih soketa. U testu je prilagođen samo put prijema emitovanih paketa zbog kombinacije Flask-SocketIO 5.3.5 i python-socketio 5.10. To ostavlja aplikacione handlere i upise u SQLite stvarnim. Chrome proba takođe renderuje podatke iz privremene baze, lokalno učitava statički kod i koristi podrazumevane fontove umesto spoljnog CDN-a.

Ove provere ne mere WebSocket transport, stvarno kašnjenje, dugotrajno opterećenje, performanse CDN-a ni ponašanje na fizičkom telefonu. Nijedna komanda ne pokreće aplikaciju nad postojećom bazom.
