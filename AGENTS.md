# AGENTS.md - Domaći Kviz Aplikacija - Kompletna Specifikacija

> **NAPOMENA:** Ovo je uputstvo za implementaciju CELE aplikacije odjednom. Sve komponente treba implementirati kao jednu celinu.

## Pregled Projekta

**Naziv:** Domski Kviz  
**Backend:** Flask/Python  
**Frontend:** HTML/CSS/JavaScript (Native)  
**Baza podataka:** SQLite  
**Cilj:** Kreiranje i organizovanje kviz igara sa podrškom za više učesnika i različite tipove igara

---

## Uloge/Role u Aplikaciji

### 1. **Kreator/Voditelj Kviza** (Desktop)
- Kreiranje i upravljanje kvizovima
- Dodavanje i konfiguracija igara
- Pokretanje kviza uživo
- Upravljanje tokom igre (prikazivanje pitanja, validacija odgovora, dodela poena)
- Zaštićeno lozinkom
- **VAŽNO:** Aplikaciju može koristiti više kreatora. Lozinka služi kao identifikator:
  - Ako je lozinka uneta prvi put, kreira se novi kreator
  - Svaki kreator ima pristup samo svojim kvizovima

### 2. **Monitor/Prikaz na Ekranu** (Desktop - Public Display)
- Prikazivanje trenutnog stanja kviza svim učesnicima
- Prikazivanje pitanja i opcija
- Prikazivanje bodovne tabele
- Prikazivanje otvorenih polja u asocijacijama
- Bez autentifikacije (automatski pristup)

### 3. **Igrač/Učesnik** (Mobile-Optimized)
- Prijava sa korisničkim imenom (bez lozinke)
- Odgovaranje na pitanja
- Biranje polja u asocijacijama
- Unos odgovora
- Prilagođeno za mobilne uređaje

---

## Struktura Kviza

**Jedan kviz može sadržati više igara različitih tipova.**

Primer:
- Kviz može imati 8 igara ukupno
- 5 igara tipa "Ko Zna Zna" (npr. sa po 8 pitanja iz različitih oblasti)
- 3 igre tipa "Asocijacije"
- Redosled igara određuje kreator prilikom kreiranja kviza

---

## Vrste Igara

### Igra 1: Ko Zna Zna
**Tip:** Kviz sa višestrukim izborom  
**Struktura:**
- N pitanja po rundi
- Svako pitanje ima 4 ponuđena odgovora
- Jedan tačan odgovor

**Tok igre:**
1. Voditelj prikaže pitanje
2. Igrači vide dugme "Odgovori"
3. Voditelj prikazuje 4 odgovora jedan po jedan
4. Voditelj klikne "Start"
5. Igrači kliknu "Odgovori" kada znaju odgovor
6. Voditelj vidi redosled igrača
7. Prvi igrač daje odgovor
8. Voditelj označava da li je odgovor tačan ili netačan

**Bodovanje:**
- Tačan odgovor: +10 poena
- Netačan odgovor: -5 poena
- Ako prvi igrač pogriješi, sledeći u redu pokušava

### Igra 2: Asocijacije
**Tip:** Asocijativna igra (kao na RTS-u)  
**Struktura:**
- 4 kolone (A, B, C, D)
- 4 polja po koloni (A1-A4, B1-B4, C1-C4, D1-D4)
- Svaka kolona ima pojam koji treba otkriti
- Konačan pojam koji povezuje sve kolone

**Tok igre - Faza 1: Otvaranje polja**
1. Igrači glasaju za polje koje žele da otvore (A1, A2, ..., D4)
2. Voditelj otvara polje za koje je najviše glasova
3. Ako je izjednačeno, voditelj bira

**Tok igre - Faza 2: Pogađanje**
1. Voditelj klikne "Start"
2. Igrači biraju kolonu (A, B, C, D) ili konačno rešenje
3. Igrači unose odgovor
4. Sistem proverava odgovore

**Bodovanje:**
- Kolona sa 1 otvorenim poljem: 6 poena
- Kolona sa 2 otvorena polja: 5 poena
- Kolona sa 3 otvorena polja: 4 poena
- Kolona sa 4 otvorena polja: 3 poena
- Konačno rešenje: (broj rešenih kolona) × 2 × odgovarajući broj poena

**Specijalna pravila:**
- Ako dva igrača tačno odgovore na istu kolonu, poene dobija onaj ko je prvi uneo
- Igrači mogu odgovarati na različite kolone istovremeno i oba dobijaju poene
- Kada se kolona pogodi, sva polja te kolone se automatski otkrivaju

---

## IMPLEMENTACIJA - Kompletna Aplikacija

### Korak 1: Inicijalizacija Projekta i Baza Podataka
1. **Kreiranje folder strukture:**
   ```
   /domskikviz
   ├── app.py (Flask aplikacija)
   ├── requirements.txt
   ├── database.py (SQLite setup i modeli)
   ├── static/
   │   ├── css/
   │   ├── js/
   │   └── images/
   ├── templates/
   │   ├── index.html (izbor uloge)
   │   ├── kreator/
   │   │   ├── login.html
   │   │   ├── dashboard.html
   │   │   ├── kreiraj_kviz.html
   │   │   └── voditelj.html
   │   ├── monitor/
   │   │   └── prikaz.html
   │   └── igrac/
   │       ├── login.html
   │       └── igra.html
   └── models/
       ├── kviz.py
       ├── igra.py
       └── korisnik.py
   ```

2. **Definisati bazu podataka (SQLite):**

   **Tabela: kreatori**
   - id (PRIMARY KEY)
   - korisnicko_ime (VARCHAR, UNIQUE)
   - lozinka_hash (VARCHAR)
   - datum_kreiranja (TIMESTAMP)

   **Tabela: kvizovi**
   - id (PRIMARY KEY)
   - naziv (VARCHAR)
   - kreator_id (FOREIGN KEY -> kreatori)
   - aktivan (BOOLEAN)
   - datum_kreiranja (TIMESTAMP)

   **Tabela: igre**
   - id (PRIMARY KEY)
   - kviz_id (FOREIGN KEY -> kvizovi)
   - tip_igre (VARCHAR: 'ko_zna_zna' ili 'asocijacije')
   - naziv_runde (VARCHAR)
   - redosled (INTEGER)
   - podaci_json (TEXT - JSON sa pitanjima/asocijacijama)

   **Tabela: igraci**
   - id (PRIMARY KEY)
   - kviz_id (FOREIGN KEY -> kvizovi)
   - korisnicko_ime (VARCHAR)
   - poeni (INTEGER, DEFAULT 0)
   - aktivan (BOOLEAN)
   - datum_prijavljivanja (TIMESTAMP)

   **Tabela: akcije_igre**
   - id (PRIMARY KEY)
   - igra_id (FOREIGN KEY -> igre)
   - igrac_id (FOREIGN KEY -> igraci)
   - tip_akcije (VARCHAR: 'odgovor', 'glasanje', 'pogadjanje')
   - sadrzaj (TEXT)
   - vreme (TIMESTAMP)
   - poeni_dobijeni (INTEGER)

3. **Instalirati zavisnosti:**
   ```
   Flask
   Flask-SocketIO
   Flask-SQLAlchemy
   python-dotenv
   bcrypt (za hash lozinki)
   ```

---

### Korak 2: Autentifikacija i Upravljanje Sesijama
1. **Početna stranica (index.html):**
   - 3 dugmeta: "Kreator/Voditelj", "Monitor", "Igrač"
   - Rutiranje na odgovarajuće stranice

2. **Kreator login:**
   - Forma za unos lozinke
   - Provera da li lozinka postoji u bazi:
     - Ako postoji: autentifikuj postojećeg kreatora
     - Ako NE postoji: kreiraj novog kreatora sa tom lozinkom (hash)
   - Kreiranje sesije nakon uspešne prijave

3. **Monitor prikaz:**
   - Automatski pristup bez autentifikacije
   - WebSocket konekcija za real-time ažuriranje

4. **Igrač login:**
   - Forma za unos korisničkog imena
   - Provera aktivnog kviza
   - Dodavanje igrača u kviz
   - Kreiranje sesije

5. **Implementirati Flask sesije i WebSocket konekcije**

---

### Korak 3: Kreator/Voditelj - Kreiranje Kviza
1. **Dashboard kreatora:**
   - Prikaz postojećih kvizova
   - Dugme "Kreiraj novi kviz"
   - Opcija za pokretanje kviza

2. **Forma za kreiranje kviza:**
   - Unos naziva kviza
   - Dinamičko dodavanje igara (može dodati koliko god želi):
     - Izbor tipa igre (Ko Zna Zna / Asocijacije)
     - Unos naziva runde/igre
     - Određivanje redosleda igara (drag & drop ili numerički)

3. **Forma za "Ko Zna Zna" igru:**
   - Dinamičko dodavanje pitanja
   - Za svako pitanje:
     - Tekst pitanja
     - 4 odgovora
     - Označavanje tačnog odgovora
   - Sačuvaj u JSON format

4. **Forma za "Asocijacije" igru:**
   - Unos 16 polja (A1-A4, B1-B4, C1-C4, D1-D4)
   - Unos pojma za svaku kolonu (A, B, C, D)
   - Unos konačnog pojma
   - Sačuvaj u JSON format

5. **Čuvanje kviza u bazu:**
   - INSERT u tabelu kvizovi
   - INSERT u tabelu igre za svaku dodatu igru

---

### Korak 4: Monitor - Prikaz na Ekranu
1. **Implementirati real-time prikaz putem WebSocket-a**

2. **Prikaz stanja:**
   - **Čekanje:** Prikaže naziv kviza i čeka da voditelj pokrene igru
   - **Ko Zna Zna - Pitanje:** Prikaže pitanje
   - **Ko Zna Zna - Odgovori:** Prikaže 4 odgovora postepeno
   - **Asocijacije - Tabla:** Prikaže 4x4 tablu sa otvorenim/zatvorenim poljima
   - **Bodovna tabela:** Prikaže sve igrače i njihove poene

3. **CSS dizajn:**
   - Veliki fontovi za čitljivost
   - Responsivan dizajn
   - Animacije za prikazivanje odgovora/polja

---

### Korak 5: Igrač - Mobilni Interfejs
1. **Login stranica:**
   - Mobile-optimized forma
   - Unos korisničkog imena
   - Pridruživanje aktivnom kvizu

2. **Čekanje:**
   - Prikaže poruku "Čekaj da voditelj pokrene igru"

3. **Ko Zna Zna - Interfejs:**
   - Dugme "Odgovori" (pojavljuje se kad voditelj prikaže pitanje)
   - Tracking vremena klika
   - Potvrda da je odgovor primljen

4. **Asocijacije - Glasanje za polje:**
   - Prikaz 4x4 grid dugmadi (A1-A4, B1-B4, ...)
   - Odabir polja za glasanje
   - Slanje glasa na server

5. **Asocijacije - Pogađanje:**
   - 5 dugmadi: A, B, C, D, KONAČNO
   - Input polje za unos odgovora
   - Submit dugme
   - Feedback da li je odgovor tačan

6. **Prikaz trenutnih poena igrača**

---

### Korak 6: Voditelj - Upravljanje Igrom (Ko Zna Zna)
1. **Pokretanje kviza:**
   - Dugme "Pokreni kviz"
   - Ažuriranje statusa kviza u bazi
   - WebSocket broadcast svim učesnicima

2. **Lista igara:**
   - Prikaz svih igara u kvizu po redosledu
   - Dugme "Pokreni igru" za svaku

3. **Ko Zna Zna - Kontrole:**
   - **Prikaži pitanje:** Šalje pitanje monitoru i igračima
   - **Prikaži odgovor 1-4:** Šalje odgovore jedan po jedan
   - **Start dugme:** Aktivira odgovore kod igrača
   - **Lista igrača:** Prikazuje redosled kliktanja
   - **Validacija:** Dugme ✓ (tačan) ili ✗ (netačan) pored svakog igrača
   - **Automatski update poena:** Šalje updated poene svima
   - **Sledeće pitanje:** Prelazi na sledeće pitanje

4. **Prikaz bodovne tabele:**
   - Dugme "Prikaži bodove"
   - Šalje bodovnu tabelu monitoru

---

### Korak 7: Voditelj - Upravljanje Igrom (Asocijacije)
1. **Pokretanje asocijacija igre:**
   - Prikaže praznu 4x4 tablu na monitoru
   - Aktivira glasanje kod igrača

2. **Faza glasanja:**
   - Prikaz glasova po poljima voditelju
   - Dugme "Otvori polje [XX]" za polje sa najviše glasova
   - Ručno biranje polja ako je izjednačeno
   - Šalje otvoreno polje monitoru

3. **Faza pogađanja:**
   - **Start dugme:** Aktivira unos odgovora kod igrača
   - **Real-time prikaz odgovora:** Voditelj vidi ko šta odgovara
   - **Automatska validacija:**
     - Provera tačnosti odgovora
     - Dodela poena prema pravilima
     - Provera ko je prvi tačno odgovorio na istu kolonu
   - **Otvaranje kolone:** Kada neko pogodi kolonu, otvori sva polja
   - **Update tabele:** Ažuriraj prikaz na monitoru

4. **Poeni:**
   - Automatski izračunaj poene prema broju otvorenih polja
   - Dupli poeni za konačno rešenje
   - Update bodovne tabele

---

### Korak 8: WebSocket Event Sistem

Implementirati Flask-SocketIO za real-time komunikaciju između svih komponenti.

**Eventi za emitovanje:**

1. **kviz_pokrenut**
   - Data: kviz_id, naziv
   - Target: svi (monitor, igrači)

2. **igra_pokrenuta**
   - Data: tip_igre, naziv_runde
   - Target: svi

3. **ko_zna_zna_pitanje**
   - Data: tekst_pitanja
   - Target: monitor, igrači

4. **ko_zna_zna_odgovori**
   - Data: lista_odgovora, redni_broj
   - Target: monitor

5. **ko_zna_zna_start**
   - Data: aktiviraj_dugme
   - Target: igrači

6. **igrac_odgovorio**
   - Data: igrac_id, ime, vreme
   - Target: voditelj

7. **validacija_odgovora**
   - Data: igrac_id, tacan (boolean), poeni
   - Target: svi

8. **asocijacije_tabla**
   - Data: otvorena_polja (array)
   - Target: monitor

9. **asocijacije_glasanje_start**
   - Target: igrači

10. **glas_za_polje**
    - Data: igrac_id, polje
    - Target: voditelj

11. **polje_otvoreno**
    - Data: polje, tekst
    - Target: svi

12. **asocijacije_pogodjanje_start**
    - Target: igrači

13. **odgovor_asocijacija**
    - Data: igrac_id, kolona, odgovor, tacan, poeni
    - Target: voditelj

14. **kolona_pogodjena**
    - Data: kolona, sva_polja, poeni, igrac_id
    - Target: svi

15. **bodovna_tabela**
    - Data: lista_igraca_sa_poenima
    - Target: monitor

---

### Korak 9: Testiranje i Optimizacija
1. **Testiranje konkurentnosti:**
   - Simulacija više igrača istovremeno
   - Provera race conditions kod odgovaranja

2. **Testiranje mobilnog interfejsa:**
   - Responsiveness na različitim veličinama ekrana
   - Touch event handling

3. **Performance optimization:**
   - Optimizacija WebSocket payloads
   - Database query optimization
   - Frontend rendering optimization

4. **Error handling:**
   - Disconnect scenarios
   - Network latency
   - Invalid input validation

---

### Korak 10: Dokumentacija i Deployment
1. **README.md:**
   - Instalacija i setup
   - Pokretanje aplikacije
   - Uputstvo za korišćenje

2. **Deployment:**
   - Konfiguracija za production
   - Environment variables
   - Database migration script

3. **User manual:**
   - Vodič za kreatora
   - Vodič za voditelja igre
   - Vodič za igrače

---

## Tehnički Zahtevi

### Backend (Flask)
- Flask app sa Blueprint strukturom
- SQLAlchemy za ORM
- Flask-SocketIO za WebSocket
- Bcrypt za hash lozinki
- JSON serializacija za podatke igara

### Frontend
- Vanilla JavaScript (bez frameworks)
- CSS3 sa Flexbox/Grid
- WebSocket klijent (socket.io-client)
- Mobile-first design za igrače
- Desktop-optimized za kreatora i monitor

### Database
- SQLite za development i production
- Proper indexes na foreign keys
- JSON column za fleksibilne podatke igara

### Real-time Communication
- Flask-SocketIO rooms za izolaciju kvizova
- Event-driven arhitektura
- Optimizovane payloads

---

## Redosled Implementacije

**Implementirati sve komponente redom:**

1. **Korak 1:** Setup projekta i baze podataka
2. **Korak 2:** Autentifikacija (3 tipa korisnika)
3. **Korak 3:** Kreiranje kvizova sa više igara
4. **Korak 8:** WebSocket sistem (potreban za sve komunikacije)
5. **Korak 4:** Monitor prikaz (prikazivanje stanja)
6. **Korak 5:** Igrač interfejs (mobilni)
7. **Korak 6:** Ko Zna Zna logika (kompletna)
8. **Korak 7:** Asocijacije logika (kompletna)
9. **Korak 9:** Testiranje i optimizacija
10. **Korak 10:** Dokumentacija

**VAŽNO:** Implementirati SVE korake kao jednu celinu.

---

## Dodatne Napomene

### Autentifikacija i Korisnici:
- **Više kreatora može koristiti aplikaciju**
- **Lozinka = identifikator kreatora** (prva upotreba nove lozinke kreira novog kreatora)
- Voditelj i kreator su ista osoba (isti login)
- Monitor ne zahteva autentifikaciju (automatski pristup)
- Igrači se prijavljuju samo sa korisničkim imenom (bez lozinke)

### Struktura Kviza:
- **Jedan kviz može imati više igara različitih tipova**
- Primer: 5 igara "Ko Zna Zna" + 3 "Asocijacije" = 8 igara ukupno
- Svaka igra "Ko Zna Zna" može imati proizvoljan broj pitanja (npr. 8 pitanja)
- Kreator određuje redosled igara

### Tehnička Ograničenja:
- Jedan kviz može biti aktivan u isto vreme (po kreatoru)
- Sva komunikacija real-time preko WebSockets
- Mobile-first za igrače, desktop za ostale role
- Bodovi se automatski računaju i prikazuju

### Kreator ima pristup:
- Samo svojim kvizovima
- Kreiranje novih kvizova
- Pokretanje i vođenje svojih kvizova
