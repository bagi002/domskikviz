# Domaći Kviz - Web Aplikacija

Flask web aplikacija za kreiranje i organizovanje kviz igara sa podrškom za više učesnika i različite tipove igara.

Za rad na kodu pogledajte [arhitekturu, protokol, nalaze pregleda i testove](docs/README.md).

## 🎬 Demo video

[![Domski Kviz — demo video](docs/demo/domski-kviz-demo.jpg)](docs/demo/domski-kviz-demo.mp4)

**[▶️ Pogledaj demo video (7:20)](docs/demo/domski-kviz-demo.mp4)**: mreža za kviz bez interneta, prijava ekipa preko QR koda, kreiranje kviza sa tri igre, cela partija Ko Zna Zna i Asocijacija i kratak pregled pravila na kraju.

## 🎯 Funkcionalnosti

- **3 Uloge Korisnika:**
  - Kreator/Voditelj Kviza (Desktop)
  - Monitor/Prikaz na Ekranu (Desktop - Public Display)
  - Igrač (Mobile-Optimized)

- **2 Tipa Igara:**
  - **Ko Zna Zna** - Kviz sa višestrukim izborom (4 odgovora)
  - **Asocijacije** - Asocijativna igra sa 4x4 tablom (kao na RTS-u)

- **Real-time Komunikacija** putem WebSocket-a
- **Automatsko bodovanje**
- **Podrška za više kreatora** (lozinka = identifikator)

## 📋 Zahtevi

- Python 3.8+
- SQLite (uključen u Python)

## 🚀 Instalacija

### Brza instalacija (Linux/Mac)

```bash
cd /home/bagi/domskikviz
./start.sh
```

Skripta će automatski instalirati sve potrebne zavisnosti i pokrenuti aplikaciju!

### Ručna instalacija

#### 1. Kloniranje/Preuzimanje projekta

```bash
cd /home/bagi/domskikviz
```

#### 2. Kreiranje virtuelnog okruženja

```bash
python3 -m venv venv
source venv/bin/activate  # Na Linux/Mac
# ili
venv\Scripts\activate  # Na Windows
```

#### 3. Instalacija zavisnosti

```bash
pip install -r requirements.txt
```

### Gotov program za Windows i Linux

Bez instaliranja Pythona: sa stranice **[Releases](https://github.com/bagi002/domskikviz/releases/latest)** preuzmi `DomskiKviz-windows.exe` ili `DomskiKviz-linux`.

1. Pokreni program (Linux: `chmod +x DomskiKviz-linux && ./DomskiKviz-linux`). Na Windowsu pri prvom pokretanju izaberi **Da** u prozoru „Kontrola korisničkog naloga”: program u zaštitnom zidu otvara portove 5000–5010, da bi telefoni sa iste Wi-Fi mreže mogli da se povežu. Ako Windows prikaže „Windows je zaštitio računar”, izaberi **Više informacija → Pokreni svejedno** (program nije digitalno potpisan).
2. Otvara se prozor sa **linkom za pristup** (i QR kodom), nazivom Wi-Fi mreže i dugmadima **Kopiraj link**, **Otvori**, **Podaci** i **Zaustavi**. Browser se sam otvara na početnoj stranici.
3. **Zaustavi** (ili zatvaranje prozora) gasi server. Baza, kvizovi i bodovi ostaju za sledeće pokretanje: Windows `%APPDATA%\DomskiKviz`, Linux `~/.local/share/DomskiKviz`. U tom folderu (ili pored programa) može stajati i `.env` (npr. `WIFI_NAZIV`, `WIFI_LOZINKA`).

**Pravljenje programa:** `pokretac\build.bat` na Windowsu ili `pokretac/build.sh` na Linuxu (gotov fajl je u `dist/`). Novi release se pravi sam kad se na GitHub pošalje tag, npr. `git tag v1.2.0 && git push origin v1.2.0`.

## ▶️ Pokretanje Aplikacije

### Automatsko pokretanje (Preporučeno)

Koristite start.sh skriptu koja automatski:
- Kreira virtuelno okruženje (ako ne postoji)
- Instalira sve zavisnosti
- Pokreće aplikaciju

```bash
./start.sh
```

Aplikacija će biti dostupna na: **http://localhost:5000**

### Ručno pokretanje

```bash
# Kreiraj virtuelno okruženje
python3 -m venv venv

# Aktiviraj virtuelno okruženje
source venv/bin/activate

# Instaliraj zavisnosti
pip install -r requirements.txt

# Pokreni aplikaciju
python app.py
```

### Zaustavljanje aplikacije

Za zaustavljanje aplikacije:
- Pritisnite `CTRL+C` u terminalu
- Ili koristite: `./stop.sh`

## 📖 Uputstvo za Korišćenje

### Kreator/Voditelj

1. **Prijava:**
   - Kliknite "Kreator/Voditelj Kviza" i unesite lozinku.
   - Lozinka je ujedno i identifikator: nova lozinka (najmanje 8 znakova) otvara novi nalog, postojeća vas vraća na vaše kvizove. Izaberite lozinku koju niko drugi neće slučajno uneti.

2. **Kreiranje Kviza:**
   - Kliknite "Kreiraj novi kviz", unesite naziv i dodajte igre (Ko Zna Zna ili Asocijacije).
   - Ko Zna Zna: pitanja sa tačno 4 odgovora i označenim tačnim.
   - Asocijacije: svih 16 polja, 4 rešenja kolona i konačno rešenje.
   - Server proverava ceo kviz pre upisa i ispisuje šta nedostaje; nepotpun kviz se ne čuva.

3. **Pre početka:**
   - Iz dashboarda otvorite "Upravljaj Kvizom" i kliknite "Pokreni Kviz".
   - Na panelu su linkovi **Monitor** (otvorite ga na projektoru) i **Igrači** (pošaljite ga igračima). Linkovi sadrže oznaku kviza, pa rade i kad više kreatora istovremeno ima aktivan kviz.

4. **Ko Zna Zna:**
   - Izaberite pitanje (tab), kliknite **Prikaži pitanje**, zatim otkrivajte odgovore redom, pa **START**.
   - U redu za odgovor ocenjuje se samo igrač koji je trenutno na redu (istaknut). Netačno (−5) prebacuje red na sledećeg, tačno (+10) zatvara pitanje.
   - **Niko ne zna** zatvara pitanje bez bodova i prikazuje tačan odgovor na monitoru. **Sledeće pitanje** prelazi na sledeći tab.

5. **Asocijacije:**
   - Pokretanje runde otvara glasanje. Panel prikazuje sve glasove; kod izjednačenja birate koje polje otvarate. Polja možete otvoriti i direktno iz table.
   - **Pogađanje** otvara unos odgovora kod igrača; server sam proverava odgovore i dodeljuje bodove. Konačno rešenje završava rundu.

6. **Prikazi i kontrole:**
   - **Bodovi** i **Pravila** su privremeni prikazi na monitoru; **Nazad na igru** vraća tačno stanje runde. Tabela bodova se sama osvežava dok je prikazana.
   - **Završi** završava rundu (bodovi ostaju), **Pauza** privremeno zaustavlja kviz (runda i bodovi ostaju, nastavak sa "Pokreni Kviz"), **Reset** trajno briše igrače i bodove.
   - Reload stranice voditelja, monitora ili igrača vraća trenutno stanje runde.

### Izvoz i uvoz kviza

- **⬇️ Izvezi** na kartici kviza preuzima kviz kao `.domski-kviz.json` fajl (pitanja, asocijacije i redosled igara, bez igrača i bodova). Koristi se za rezervnu kopiju ili prenos na drugi računar.
- **⬆️ Uvezi kviz** na dashboard-u učitava takav fajl kao **novi** kviz prijavljenog voditelja. Fajl se proverava istim pravilima kao pri kreiranju; neispravan fajl se odbija uz poruku.

### Monitor/Prikaz

- Otvorite link **Monitor** sa panela voditelja (`/monitor?kviz=ID`). Bez oznake, monitor sam pronalazi kviz ako je aktivan samo jedan, a inače nudi izbor.
- Monitor prikazuje pitanje, odgovore, tablu asocijacija, pravila i bodovnu tabelu, i upozorava kad se veza prekine.
- Dok se čeka početak igre, monitor prikazuje **QR kod za prijavu** (skenira se kamerom telefona i otvara link za igrače), sam link i **naziv Wi-Fi mreže** na koju treba povezati telefone. Voditelj isti ekran može da prikaže bilo kad dugmetom **📱 QR** (za ekipe koje kasne).

### Igrač

1. **Prijava (telefon):** povežite telefon na Wi-Fi mrežu kviza, skenirajte QR kod sa projektora (ili otvorite link koji je poslao voditelj, odnosno "Igrač" na početnoj) i unesite ime. Jedan telefon može biti jedan igrač ili cela ekipa. Ako je aktivno više kvizova, izaberite kviz. Ime koje već koristi povezan igrač nije dostupno.
2. **Ko Zna Zna:** pročitajte pitanje; dugme **ODGOVORI!** pojavljuje se na START. Ekran potvrđuje mesto u redu i javlja kad ste na redu.
3. **Asocijacije:** glasajte za polje, a u fazi pogađanja izaberite kolonu ili KONAČNO i pošaljite odgovor. Ekran prikazuje da li je odgovor tačan, netačan ili zakasneo.
4. Na vrhu ekrana su vaši poeni i status veze.

## 🎮 Bodovanje

### Ko Zna Zna
- Tačan odgovor: **+10 poena**
- Netačan odgovor: **−5 poena**, red prelazi na sledećeg igrača

### Asocijacije
- Kolona sa 1 / 2 / 3 / 4 otvorena polja: **6 / 5 / 4 / 3 poena**
- Konačno rešenje: **12 / 10 / 8 / 6 poena** kad je rešena 1 / 2 / 3 / 4 kolona (potrebna je bar jedna rešena kolona)
- Ako dva igrača tačno odgovore na istu kolonu, bodove dobija prvi.
- Odgovori se porede bez obzira na velika/mala slova i višak razmaka.

## ⚙️ Konfiguracija

Podešavanja se čitaju iz okruženja ili iz `.env` fajla (primer: [.env.example](.env.example)):

| Promenljiva | Značenje |
| --- | --- |
| `SECRET_KEY` | Ključ sesija. Bez njega se generiše i čuva u `instance/secret_key`. |
| `DOMSKI_KVIZ_PRODUCTION=1` | Start odbija rad bez zadatog `SECRET_KEY`. |
| `CORS_ORIGINS` | Dozvoljeni origin-i za Socket.IO (podrazumevano samo isti origin). |
| `HOST`, `PORT` | Mrežni interfejs i port (podrazumevano `0.0.0.0:5000`). |
| `FLASK_DEBUG=1` | Debug režim — samo za razvoj. |
| `WIFI_NAZIV` | Naziv Wi-Fi mreže koji monitor prikazuje igračima. Bez njega server sam čita mrežu na koju je povezan. |
| `WIFI_LOZINKA` | Ako je zadata, monitor prikazuje i QR kod za povezivanje na Wi-Fi (lozinka je tada javna za sve u prostoriji). |

Baza se nalazi u `instance/domski_kviz.db`. Stanje runde u toku čuva se u memoriji procesa: posle restarta servera kvizovi počinju kao pauzirani, a bodovi ostaju.

## 🏗️ Struktura Projekta

```
domskikviz/
├── app.py                  # Flask rute i Socket.IO komande
├── igra_logika.py          # Validacija kviza, bodovanje, poređenje odgovora
├── database.py             # SQLAlchemy modeli i indeksi
├── requirements.txt
├── instance/domski_kviz.db # SQLite baza (kreira se automatski)
├── static/
│   ├── css/
│   └── js/
│       ├── kreator.js      # Kreiranje kviza
│       ├── voditelj.js     # Upravljanje igrom
│       ├── monitor.js      # Javni prikaz
│       ├── igrac.js        # Igrač (mobilni)
│       └── vendor/socket.io.min.js  # Lokalni Socket.IO klijent (radi i bez interneta)
├── templates/
└── tests/                  # python -m unittest discover
```

## 🔧 Tehnologije

- **Backend:** Flask, Flask-SocketIO, SQLAlchemy
- **Frontend:** HTML5, CSS3, Vanilla JavaScript
- **Database:** SQLite
- **Real-time:** WebSocket (Socket.IO)

## 🐛 Rešavanje Problema

### Port 5000 je zauzet

```bash
PORT=5001 ./start.sh
```

### Backup i vraćanje baze

```bash
./stop.sh
cp instance/domski_kviz.db backup-$(date +%F).db        # backup
cp backup-2026-01-01.db instance/domski_kviz.db         # vraćanje
```

Ne brišite bazu da biste rešili problem — time se trajno gube svi kvizovi.

### WebSocket ne radi

- Proverite firewall (port 5000 mora biti dostupan u lokalnoj mreži).
- Ako aplikaciju otvarate preko drugog imena/porta (npr. proxy), dodajte ga u `CORS_ORIGINS`.

## 📱 Mobilni Pristup

Preporuka je poseban ruter za kviz, bez internet veze: računar sa serverom i telefoni igrača povezuju se na njega, pa telefoni mogu da pristupe samo kvizu (nema traženja odgovora na internetu), a kviz radi i tamo gde nema interneta.

Panel voditelja prikazuje link sa IP adresom računara u lokalnoj mreži i naziv Wi-Fi mreže; monitor prikazuje isti link kao QR kod. Ručno: `http://IP_ADRESA:5000` (IP pronađite sa `hostname -I` na Linuxu ili `ipconfig` na Windowsu).

## 👥 Višestruki Kreatori

- Svaka lozinka predstavlja jedinstvenog kreatora i vidi samo svoje kvizove.
- Svaki kreator može imati jedan aktivan kviz; više kreatora može voditi kvizove istovremeno.

## 📄 Licenca

Ova aplikacija je kreirana za privatnu upotrebu.

## 🤝 Podrška

Za pitanja ili probleme, kontaktirajte developera.

---

**Uživajte u kvizu! 🎉**
