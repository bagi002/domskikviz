# Domaći Kviz - Web Aplikacija

Flask web aplikacija za kreiranje i organizovanje kviz igara sa podrškom za više učesnika i različite tipove igara.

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
   - Idite na početnu stranicu
   - Kliknite "Kreator/Voditelj Kviza"
   - Unesite lozinku (ako je lozinka nova, automatski se kreira novi kreator)

2. **Kreiranje Kviza:**
   - Kliknite "Kreiraj novi kviz"
   - Unesite naziv kviza
   - Dodajte igre (Ko Zna Zna ili Asocijacije)
   - Za Ko Zna Zna: dodajte pitanja sa 4 odgovora
   - Za Asocijacije: popunite 16 polja, 4 rešenja kolona i konačno rešenje
   - Sačuvajte kviz

3. **Vođenje Kviza:**
   - Iz dashboarda kliknite "Upravljaj Kvizom"
   - Kliknite "Pokreni Kviz" da aktivirate kviz
   - Igrači se mogu pridružiti
   - Pokrenite igre redom
   - Upravljajte tokom igre (prikazivanje pitanja, validacija odgovora)
   - Prikazujte bodovnu tabelu

### Monitor/Prikaz

1. Otvorite aplikaciju na računaru koji će biti prikazan svima
2. Kliknite "Monitor - Prikaz na Ekranu"
3. Monitor automatski prikazuje:
   - Trenutno pitanje ili asocijacije
   - Odgovore
   - Bodovnu tabelu

### Igrač

1. **Prijava (sa mobilnog telefona):**
   - Idite na početnu stranicu
   - Kliknite "Igrač"
   - Unesite svoje ime
   - Pridružite se aktivnom kvizu

2. **Ko Zna Zna:**
   - Videćete pitanje
   - Kada voditelj prikaže sve odgovore i klikne "Start"
   - Kliknite "ODGOVORI!" što brže
   - Prvi koji klikne dobija priliku da odgovori

3. **Asocijacije:**
   - **Faza Glasanja:** Izaberite polje koje želite da se otvori (npr. A1, B2...)
   - **Faza Pogađanja:** 
     - Izaberite kolonu (A, B, C, D) ili KONAČNO
     - Unesite odgovor
     - Pošaljite

## 🎮 Bodovanje

### Ko Zna Zna
- Tačan odgovor: **+10 poena**
- Netačan odgovor: **-5 poena**

### Asocijacije
- Kolona sa 1 otvorenim poljem: **6 poena**
- Kolona sa 2 otvorena polja: **5 poena**
- Kolona sa 3 otvorena polja: **4 poena**
- Kolona sa 4 otvorena polja: **3 poena**
- Konačno rešenje: **(broj rešenih kolona) × 2 × odgovarajući broj poena**

## 🏗️ Struktura Projekta

```
domskikviz/
├── app.py                  # Flask aplikacija
├── database.py             # SQLAlchemy modeli
├── requirements.txt        # Python zavisnosti
├── domski_kviz.db         # SQLite baza (kreira se automatski)
├── static/
│   ├── css/
│   │   ├── style.css      # Opšti stilovi
│   │   ├── kreator.css    # Kreator stilovi
│   │   ├── monitor.css    # Monitor stilovi
│   │   └── igrac.css      # Igrač stilovi (mobile)
│   └── js/
│       ├── kreator.js     # Kreiranje kviza
│       ├── voditelj.js    # Upravljanje igrom
│       ├── monitor.js     # Monitor prikaz
│       └── igrac.js       # Igrač interfejs
└── templates/
    ├── index.html         # Početna stranica
    ├── kreator/
    │   ├── login.html
    │   ├── dashboard.html
    │   ├── kreiraj_kviz.html
    │   └── voditelj.html
    ├── monitor/
    │   └── prikaz.html
    └── igrac/
        ├── login.html
        └── igra.html
```

## 🔧 Tehnologije

- **Backend:** Flask, Flask-SocketIO, SQLAlchemy
- **Frontend:** HTML5, CSS3, Vanilla JavaScript
- **Database:** SQLite
- **Real-time:** WebSocket (Socket.IO)

## 🐛 Rešavanje Problema

### Problem: Port 5000 je zauzet

```bash
# Promenite port u app.py (poslednja linija):
socketio.run(app, debug=True, host='0.0.0.0', port=5001)
```

### Problem: Baza podataka ne postoji

```bash
# Obrišite staru bazu i ponovo pokrenite:
rm domski_kviz.db
python app.py
```

### Problem: WebSocket ne radi

- Proverite da li ste instalirali sve zavisnosti
- Proverite firewall postavke
- Koristite moderan browser (Chrome, Firefox, Edge)

## 📱 Mobilni Pristup

Za pristup sa mobilnih uređaja, pronađite IP adresu računara:

```bash
# Linux/Mac
ifconfig | grep "inet "

# Windows
ipconfig
```

Zatim pristupite sa mobilnog: `http://IP_ADRESA:5000`

Primer: `http://192.168.1.100:5000`

## 👥 Višestruki Kreatori

- Svaka lozinka predstavlja jedinstvenog kreatora
- Kreatori vide samo svoje kvizove
- Nema limita na broj kreatora

## 📄 Licenca

Ova aplikacija je kreirana za privatnu upotrebu.

## 🤝 Podrška

Za pitanja ili probleme, kontaktirajte developera.

---

**Uživajte u kvizu! 🎉**
