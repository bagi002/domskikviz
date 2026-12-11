# Arhitektura Domaćeg Kviza

## Cilj i kontekst

Kreator sastavlja kviz, kao voditelj upravlja rundama uživo, monitor prikazuje javno stanje, a igrači se pridružuju i učestvuju sa telefona. HTTPS/produkcija, broj istovremenih učesnika i ciljna pouzdanost nisu definisani kao merljivi zahtevi. Najvažniji praktični kvaliteti su tačno bodovanje, isti prikaz na svim ekranima i oporavak od prekida mreže. [Specifikacija](../AGENTS.md)

## C4 — kontekst i kontejneri

```mermaid
flowchart LR
    K[Kreator / voditelj]
    I[Igrač]
    M[Monitor / publika]
    K --> W
    I --> W
    M --> W
    subgraph A[Domski Kviz]
        W[Browser: Jinja HTML + vanilla JS]
        S[Jedan Flask / Socket.IO proces]
        D[(SQLite)]
        R[(Stanje runde u memoriji procesa)]
        W <-->|HTTP + Socket.IO| S
        S -->|SQLAlchemy| D
        S --> R
    end
    W -->|Socket.IO JS i fontovi| CDN[Spoljni CDN servisi]
```

Jinja renderuje početni HTML i ubacuje identifikatore. Voditelju šablon prosleđuje definicije svih igara u kvizu sa tačnim odgovorima. Klijenti otvaraju Socket.IO vezu i menjaju DOM na osnovu događaja. Flask rute i Socket.IO handleri nalaze se u istom modulu. Flask Blueprint moduli i odvojeni folder modela iz specifikacije trenutno nisu prisutni. [app.py](../app.py#L188), [voditelj.html](../templates/kreator/voditelj.html#L161)

## Mapa komponenti

| Deo | Odgovornost | Orijentir |
| --- | --- | --- |
| Prijava i sesije | Lozinka identifikuje kreatora, korisničko ime označava igrača u prvom aktivnom kvizu | [app.py](../app.py#L45) |
| Kreiranje | Dinamička forma skuplja igre u DOM redosledu i šalje jedan JSON koji se čuva u jednoj transakciji | [kreator.js](../static/js/kreator.js#L183), [app.py](../app.py#L150) |
| Životni ciklus | HTTP pokreće, zaustavlja i resetuje kviz. Socket.IO upravlja rundama i ekranima | [app.py](../app.py#L218), [app.py](../app.py#L337) |
| Ko Zna Zna | Pitanje i otkrivanje opcija, red pritisaka, ručno ocenjivanje | [app.py](../app.py#L485), [voditelj.js](../static/js/voditelj.js#L175) |
| Asocijacije | Glasovi, otvaranje polja, provera i bodovanje pogodaka | [app.py](../app.py#L686), [igrac.js](../static/js/igrac.js#L155) |
| Monitor | Ekrani za čekanje, pravila, pitanje, tablu i bodove | [monitor.js](../static/js/monitor.js) |
| Igrač | Čekanje, buzzer, glasanje, forma odgovora i lični bodovi | [igrac.js](../static/js/igrac.js) |
| Stilovi | `main.css` pokriva početnu, prijave, dashboard i igrača. Monitor i voditelj imaju posebne stilove. Šabloni sadrže i inline CSS. | [static/css](../static/css), [templates](../templates) |

## Model podataka

```mermaid
erDiagram
    KREATORI ||--o{ KVIZOVI : pravi
    KVIZOVI ||--o{ IGRE : sadrzi
    KVIZOVI ||--o{ IGRACI : okuplja
    IGRE ||--o{ AKCIJE_IGRE : belezi
    IGRACI ||--o{ AKCIJE_IGRE : izvodi
```

| Tabela | Podaci i postojeća pravila |
| --- | --- |
| `kreatori` | ID, bcrypt hash i datum kreiranja. Hash je jedinstven u šemi. Nasumična so znači da dva hasha iste lozinke mogu biti različita. Model nema korisničko ime. |
| `kvizovi` | Naziv, vlasnik, status aktivnosti i datum kreiranja. Aplikacija pri aktivaciji deaktivira druge kvizove istog vlasnika. |
| `igre` | Tip, naziv runde, redosled, `podaci_json` kao TEXT i zastavica `zavrsena`, koju handleri ne upisuju. |
| `igraci` | Nadimak, ukupni poeni, kviz, datum prijave i zastavica `aktivan`. Pretraga prijave ponovo koristi prvi tačno podudarni nadimak u kvizu. |
| `akcije_igre` | Veza sa igrom i igračem, tip, vreme, sadržaj i dodeljeni poeni. Čuvaju se validacije Ko Zna Zna i priznati pogoci Asocijacija. Glasovi, pozicije u redu i pogrešni pokušaji Asocijacija ostaju van ove tabele. |

Modeli deklarišu strane ključeve i ORM kaskade. U kodu nema uključivanja SQLite `foreign_keys` po konekciji, posebnih indeksa na stranim ključevima ni migracija. `create_all()` pri importu kreira tabele koje nedostaju. Postojeća šema se time ne migrira. [database.py](../database.py)

**Format igre**

```json
{
  "naziv": "Primer",
  "igre": [
    {
      "tip_igre": "ko_zna_zna",
      "naziv_runde": "Matematika",
      "podaci": {
        "pitanja": [{"tekst": "Koliko je 2 + 2?", "odgovori": ["1", "2", "3", "4"], "tacan": 3}]
      }
    }
  ]
}
```

`tacan` je indeks od 0 do 3. Za `asocijacije`, `podaci` sadrži `polja` (mapa svih A1–D4), `kolone` (mapa A–D) i `konacno` (tekst). Redosled elemenata niza `igre` postaje `redosled` od 1. Ugrađena forma ne duplira `naziv_runde` unutar `podaci`, iako ga neke kontrole odatle čitaju. [kreator.js](../static/js/kreator.js#L211), [app.py](../app.py#L155)

## Stanje i oporavak

- **SQLite** čuva sadržaj kviza, spisak igrača, bodove, deo dnevnika akcija i status aktivnosti. Import `app.py` postavlja sve aktivne kvizove na neaktivan status.
- **Python memorija** čuva trenutnu igru, pitanje, prikazane opcije, red igrača, glasove, otvorena polja i rešene kolone u `trenutna_igra_state[kviz_id]`. Posebna mapa prati Socket.IO veze koje su se prijavile kao voditelji.
- **Browser** lokalno čuva i fazu, izabrana polja, kontrole voditelja i aktivni prikaz monitora. Trenutni reconnect vraća deo stanja Ko Zna Zna. Za detalje pogledaj [protokol](protokol.md). [app.py](../app.py#L17), [app.py](../app.py#L365)

## Pokretanje i operacije

`python app.py` vezuje aplikaciju na `0.0.0.0:5000` sa razvojnim debug režimom. Relativni SQLite URI završava u `instance/domski_kviz.db`. `SECRET_KEY` se čita iz okruženja. `python-dotenv` je zavisnost, ali aplikacija pri direktnom pokretanju ne poziva `load_dotenv()`. `start.sh` instalira zavisnosti pri svakom startu. Skripte proveravaju putanju baze u korenu, a status i stop pronalaze proces preko komandne linije. [app.py](../app.py#L8), [app.py](../app.py#L965), [start.sh](../start.sh), [status.sh](../status.sh), [stop.sh](../stop.sh)

Trenutno je stanje runde vezano za jedan proces. Dodavanje workera zahtevalo bi deljeno ili trajno stanje runde, koordinaciju SQLite upisa i Socket.IO distribuciju. Za prvi pouzdan paket dokumentovati produkcioni režim jednog procesa, verzije zavisnosti, lokalne JS resurse, backup/restore i migracije pre podizanja nove verzije. [Operativni nalazi](review.md#održavanje-i-operacije)
