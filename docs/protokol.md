# HTTP, Socket.IO i stanje igre

Tabele opisuju implementirani ugovor. [AGENTS.md](../AGENTS.md) koristi nekoliko drugih imena događaja.

## HTTP

| Metod i putanja | Ponašanje |
| --- | --- |
| `GET /` | Izbor uloge. |
| `GET/POST /kreator/login` | Forma sa `lozinka`. Server proverava postojeće bcrypt hash-eve i kreira novog kreatora kad nema podudaranja. |
| `GET /kreator/dashboard`, `GET /kreator/logout` | Lista kvizova vlasnika i uklanjanje sesije kreatora. |
| `GET/POST /kreator/kreiraj_kviz` | Forma i JSON upis kviza. Uspeh vraća `{success, kviz_id}`. |
| `GET /kreator/voditelj/:kviz_id` | Provera vlasnika, `aktivni_kviz_id` u sesiji i kompletne definicije igara u šablonu. |
| `GET/POST /igrac/login[?kviz=ID]` | Prijava sa `korisnicko_ime` (i `kviz_id` kad je aktivno više kvizova). Ime je jedinstveno u kvizu dok je igrač povezan. `GET /igrac/igra` vodi na prijavu ako sesija nije važeća. |
| `GET /monitor[?kviz=ID]`, `GET /api/aktivni_kviz` | Javni ekran izabranog kviza. API vraća `{kviz_id, naziv, kvizovi}`; `kviz_id` je popunjen samo kad je aktivan tačno jedan kviz. |
| `POST /api/pokreni_kviz/:id` | Vlasnik. Aktivira kviz (pauzira ostale kvizove istog vlasnika), globalni `kviz_pokrenut`. Služi i kao nastavak posle pauze. |
| `POST /api/zaustavi_kviz/:id` | Vlasnik. Pauza: kviz nije aktivan, runda i bodovi ostaju; `kviz_zaustavljen`. |
| `POST /api/restartuj_kviz/:id` | Vlasnik. Trajno briše igrače i akcije i stanje runde; `kviz_restartovan`. |
| `GET /api/kviz/:id/igraci` | Vlasnik. Rang lista `[{id, ime, poeni}]`. |

Neovlašćen zahtev vraća 401 (nije prijavljen) ili 403 (tuđi kviz).

## Socket.IO

`join_kviz({kviz_id, uloga})`, gde je `uloga` `voditelj`, `igrac` ili `monitor`. Server proverava ulogu iz Flask sesije (vlasnik kviza, odnosno igrač tog kviza), napušta prethodne sobe i odmah šalje prikaz trenutnog stanja za tu ulogu, istim događajima kao uživo (sa `obnova: true`). Sobe: `kviz_<id>` (monitori i igrači), `kviz_<id>_monitor`, `kviz_<id>_voditelj`, `igrac_<id>`.

Svaka komanda vraća ACK `{ok: true, ...}` ili `{ok: false, greska}`. Komanda iz pogrešne uloge, za neaktivnu rundu, van faze ili sa neispravnim ulazom se odbija bez promene stanja. Bodovi se upisuju pre emitovanja događaja.

| Komanda | Ulaz | Uslov | Događaj i primaoci |
| --- | --- | --- | --- |
| V `pokreni_igru` | `igra_id` | kviz aktivan | `igra_pokrenuta` svima. Ista aktivna runda: samo obnova prikaza voditelju. |
| V `zaustavi_igru` | `igra_id` | | `igra_zaustavljena` svima |
| V `prikazi_pravila` | `tip_igre` | | `prikazi_pravila` monitoru |
| V `prikazi_bodove` | | | `bodovna_tabela` svima; osvežava se posle svake promene bodova dok je prikazana |
| V `vrati_prikaz` | | | obnova runde na monitoru |
| V `prikazi_naziv_igre` | | runda | `prikazi_naziv_igre` monitoru |
| V `prikazi_pitanje` | `pitanje_index` | KZZ | `ko_zna_zna_pitanje` svima; novo pitanje prazni red |
| V `prikazi_odgovor` | `pitanje_index, odgovor_index` | pitanje na ekranu | `ko_zna_zna_odgovor` svima (jednom po opciji) |
| V `start_odgovaranje` | | pitanje na ekranu, nije završeno | `ko_zna_zna_start` jednom; ponavljanje ne menja red |
| I `igrac_odgovorio` | `pitanje_index?` | buzzer otvoren | `igrac_kliknuo` voditelju; ACK sa `redosled` |
| V `validacija_odgovora` | `igrac_id, tacan` | igrač je prvi neocenjeni u redu | `validacija_odgovora` svima (tačan odgovor samo kad je pogođen) |
| V `zatvori_pitanje` | | pitanje na ekranu | `pitanje_zatvoreno` svima sa tačnim odgovorom |
| V `asocijacije_glasanje_start` | | asocijacija nije rešena | isto ime svima, prazni glasove |
| I `glas_za_polje` | `polje` | faza glasanja, polje zatvoreno | `glasovi_update` voditelju |
| V `otvori_polje` | `polje` | polje nije otvoreno | `polje_otvoreno` svima, prazni glasove |
| V `asocijacije_pogodjanje_start` | | asocijacija nije rešena | isto ime svima |
| I `odgovor_asocijacija` | `kolona, odgovor` | faza pogađanja | ACK sa ishodom igraču; `odgovor_asocijacija_rezultat` voditelju; `kolona_pogodjena` / `konacno_pogodjena` svima |

Samo za voditelja: `bodovi_update`, `voditelj_kzz_stanje`, `asoc_stanje`, `glasovi_update`, `igrac_kliknuo`, `odgovor_asocijacija_rezultat`. Samo za igrača: `moji_poeni`, `odgovor_primljen`, `sesija_nevazeca`.

## Tokovi i bodovi

### Ko Zna Zna

```mermaid
sequenceDiagram
    participant V as Voditelj
    participant S as Server
    participant M as Monitor
    participant I as Igrači
    V->>S: Pokreni rundu, prikaži pitanje i opcije
    S-->>M: Naslov, pitanje i opcije
    S-->>I: Tekst pitanja
    V->>S: Start
    S-->>I: Omogući dugme
    I->>S: Buzzer
    S-->>V: Klik, mesto u redu
    V->>S: Ocenjivanje
    S-->>M: Rezultat i sledeći u redu
    S-->>I: Rezultat i lični bodovi
```

Opcije se otkrivaju redom kojim voditelj klikne, a monitor ih slaže po oznaci A–D. Ocenjuje se samo prvi neocenjeni igrač u redu: tačno (+10) zatvara pitanje, netačno (−5) prebacuje red na sledećeg. Buzzer prima klik samo dok je otvoren, jednom po igraču i pitanju. Reconnect vraća pitanje, otkrivene opcije, buzzer i red. [app.py](../app.py)

### Asocijacije

Voditelj pokreće rundu (glasanje se otvara automatski), otvara odabrano polje, zatim pokreće pogađanje. Server sprovodi faze `glasanje` → `pogadjanje` → `zavrseno`: glas se prima samo u glasanju, odgovor samo u pogađanju, a konačni pogodak zaključava rundu. Kolona se može pogađati kad ima otvoreno polje, konačno tek posle bar jedne rešene kolone. Reconnect vraća tablu i fazu. [app.py](../app.py), [igra_logika.py](../igra_logika.py)

Poređenje odgovora ignoriše velika/mala slova i višak razmaka. Kolona sa 1–4 otvorena polja vredi 6, 5, 4 ili 3 boda. Pogodak otvara sva njena polja. Konačni pogodak u implementaciji daje 12, 10, 8 ili 6 bodova za 1–4 rešene kolone. Ako `odgovarajući broj poena` iz specifikacije prati isti niz 6–3, doslovna formula daje 12, 20, 24 i 24. Implementacija zadržava 12/10/8/6 (`POENI_KONACNO` u [igra_logika.py](../igra_logika.py)) dok se ne donese odluka. [AGENTS.md](../AGENTS.md)
