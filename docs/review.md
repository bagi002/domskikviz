# Tehnički pregled i prioriteti

Pregled obuhvata reviziju `299b699`. **Test** znači da postoji ponovljiva serverska provera. **Chrome** znači da je ponašanje provereno u renderovanom interfejsu sa simuliranim Socket.IO porukama. **Kod** označava statički nalaz. P0 ugrožava autoritet nad kvizom ili rezultat, P1 remeti uobičajeni tok uživo, a P2 označava operativni ili razvojni dug i unapređenja. [Pokretanje testova](../tests/README.md)

## Status ispravki

Nalazi P0 i P1 su ispravljeni posle revizije `299b699`; tabele ispod opisuju stanje pre ispravke. Regresije su u [test_regresije.py](../tests/test_regresije.py) i [test_pristup_i_stanje.py](../tests/test_pristup_i_stanje.py).

| Nalaz | Ispravka |
| --- | --- |
| SEC-01, SEC-02 | Sve komande životnog ciklusa proveravaju vlasnika (401/403). Uloga veze se određuje iz Flask sesije pri `join_kviz`; voditeljske komande prihvata samo veza vlasnika, a igračke koriste ID iz sesije, ne iz poruke. Ulazi se validiraju, a komande van faze se odbijaju ACK-om `{ok: false, greska}`. |
| SEC-03 | Dinamički tekst ide kroz `textContent`/DOM; šabloni koriste `tojson`. |
| SEC-04 | Sobe po ulozi (`_monitor`, `_voditelj`, `igrac_<id>`). Red za odgovor, glasovi i tekst pogađanja idu samo voditelju; netačna validacija ne otkriva tačan odgovor; obnova table šalje samo otkrivena polja i rešenja. |
| SEC-05 | `SECRET_KEY` iz okruženja ili generisan u `instance/`, obavezan uz `DOMSKI_KVIZ_PRODUCTION=1`; Socket.IO podrazumevano prihvata isti origin (`CORS_ORIGINS` za izuzetke); debug samo uz `FLASK_DEBUG=1`. |
| GAME-01, LIVE-04, LIVE-12 | Ocenjuje se samo prvi neocenjeni u redu; tačan zatvara pitanje. Start je idempotentan, klik se prima samo dok je buzzer otvoren i jednom po igraču i pitanju. Dodata komanda `zatvori_pitanje`. |
| GAME-02, LIVE-11 | Konačni pogodak zaključava rundu (`faza = zavrseno`) i čuva celu otkrivenu tablu u stanju. |
| LIVE-01 | `join_kviz` šalje svakoj ulozi kompletan prikaz: voditelju red, glasove i fazu; monitoru pitanje, opcije i tablu; igraču fazu i lični status. |
| LIVE-02, LIVE-03 | `vrati_prikaz` obnavlja rundu na monitoru. Pauza čuva rundu, ekrani ostaju povezani i nastavljaju posle ponovnog pokretanja; završetak runde vraća igrače na čekanje. |
| LIVE-05 | Otvorena polja su skup; ponovno otvaranje se odbija. Voditelj vidi sve glasove i sva izjednačena polja. |
| LIVE-06 | Monitor i prijava igrača primaju `?kviz=ID`; bez toga se kviz bira automatski samo ako je jedini aktivan. Veza napušta prethodnu sobu. |
| LIVE-07 | Server validira ceo kviz i vraća listu grešaka (400) pre upisa. |
| LIVE-08 | Bodovi se uvećavaju SQL izrazom u istoj transakciji sa akcijom, pod zaključavanjem; stanje i događaji se menjaju tek posle uspešnog commit-a. |
| LIVE-09 | Jedan serverski izvor rang liste (poeni, pa ID), automatsko osvežavanje dok je tabela prikazana i `bodovi_update` za voditelja umesto periodičnog učitavanja. |
| LIVE-10 | Ime je jedinstveno u kvizu bez obzira na velika/mala slova dok je igrač povezan; nevažeća sesija vodi na prijavu. |
| LIVE-13 | Akcije igrača i voditelja čekaju ACK sa vremenskim ograničenjem i prikazuju grešku; igrač i monitor prikazuju status veze. |
| Održavanje | Lokalni Socket.IO klijent, indeksi i `PRAGMA foreign_keys`, `logging`, start skripta instalira pakete samo kad se promeni `requirements.txt`, ispravljena putanja baze u skriptama, uputstvo za backup. |

Otvoreno: odluka o formuli za konačno rešenje (zadržano 12/10/8/6), sinonimi i dijakritika u odgovorima, preslaganje i naknadno uređivanje kviza, migracije šeme, linearna bcrypt provera pri prijavi, produkcioni WSGI server i proba na fizičkim uređajima.

## P0 — pristup i integritet rezultata

| ID | Nalaz i posledica | Kriterijum za kasniju ispravku |
| --- | --- | --- |
| SEC-01 · Kod | Zaustavljanje i reset nemaju proveru vlasnika kao pokretanje. Reset trajno briše igrače i akcije. [app.py](../app.py#L218) | Ista serverska provera identiteta i vlasništva na sve komande životnog ciklusa. Jasno testirati matricu pristupa po ulogama. |
| SEC-02 · Kod | Socket.IO mutacije nemaju dosledne provere uloge, vlasništva, pripadnosti igrača kvizu, aktivne igre i faze. Podaci o identitetu dolaze iz poruka klijenta. [app.py](../app.py#L365), [app.py](../app.py#L554), [app.py](../app.py#L765) | Serverski kontekst veze određuje identitet. Validirati tipove, pripadnost kvizu i prelaz faze pre izmene. |
| SEC-03 · Kod | Učesnički tekst završava u `innerHTML` na ekranima voditelja, igrača i monitora. Time se podaci tretiraju kao HTML u browseru. [voditelj.js](../static/js/voditelj.js#L253), [voditelj.js](../static/js/voditelj.js#L397), [igrac.js](../static/js/igrac.js#L73), [monitor.js](../static/js/monitor.js#L512) | Dinamički tekst prikazivati kroz `textContent` i DOM elemente. |
| SEC-04 · Kod | Podaci namenjeni pojedinačnom igraču i voditelju idu celoj sobi. Povratak na Asocijacije uključuje i rešenja nerešenih kolona. [app.py](../app.py#L662), [app.py](../app.py#L931) | Po ulozi izgraditi javni prikaz, prikaz voditelja i privatni rezultat. Javna tabla dobija tragove i rešenja tek kad su otkriveni. |
| SEC-05 · Kod | Konfiguracija ima poznatu rezervnu vrednost ključa sesije, Socket.IO prihvata sve origin-e i direktno pokretanje uključuje debug na svim mrežnim interfejsima. [app.py](../app.py#L8), [app.py](../app.py#L965) | Produkcioni start zahteva zadat ključ, isključen debug, eksplicitne dozvoljene origin-e i konfiguraciju transporta. |
| GAME-01 · Test | Ko Zna Zna dodeljuje +10 i prvom i sledećem igraču ako voditelj iskoristi oba vidljiva dugmeta. Server ne zaključava pitanje posle tačnog odgovora i ne vodi status već ocenjenog reda. [app.py](../app.py#L580), [voditelj.js](../static/js/voditelj.js#L253) | Oceniti samo trenutnog igrača u redu, tačno jednom po pitanju. Netačan odgovor unapređuje red, a tačan ga zatvara. |
| GAME-02 · Test | Asocijacije mogu dodeliti još bodova za nerešenu kolonu nakon konačnog pogotka. Provera stanja `konacno_pogodeno` važi samo pri novom pokušaju konačnog. [app.py](../app.py#L785), [app.py](../app.py#L856) | Zaključiti rundu i sve pokušaje po pogotku konačnog, pa uskladiti bazu, snimljeno stanje i ekran. |

## P1 — uobičajeni tokovi uživo

| ID | Nalaz i posledica | Kriterijum za kasniju ispravku |
| --- | --- | --- |
| LIVE-01 · Test | Reload voditelja briše red i prikaz kontrola. Ponovno povezivanje monitora gubi otkrivene tragove Asocijacija, a igrač ostaje bez glasanja do sledeće komande. [app.py](../app.py#L380), [voditelj.js](../static/js/voditelj.js#L17) | Role dobijaju kompletan autoritativni prikaz faze, reda, glasova, tragova i rezultata po povezivanju. |
| LIVE-02 · Chrome | Povratak sa bodova u Ko Zna Zna ostavlja bodovnu tabelu na monitoru. Monitor menja naziv unutar skrivene sekcije. [voditelj.js](../static/js/voditelj.js#L438), [monitor.js](../static/js/monitor.js#L350) | Pravila i tabela bodova su privremeni prikazi. Povratak obnavlja prethodnu rundu i njen napredak. |
| LIVE-03 · Chrome + kod | Posle `Završi` igrač i dalje vidi raniju formu. Posle `Pauza` klijent zamenjuje ceo DOM, pa za nastavak mora ponovo učitati stranicu. Zaustavljanje kviza čisti praćenje veza voditelja, dok memorijsko stanje runde preživljava. [igrac.js](../static/js/igrac.js#L136), [monitor.js](../static/js/monitor.js#L548), [app.py](../app.py#L246) | Uskladiti značenje pauze, završetka, nastavka i reseta. Ekrani ostaju povezani i pokazuju odgovarajuće dozvoljene akcije. |
| LIVE-04 · Test | Jedan klik na Start šalje dva događaja za uključivanje dugmeta za odgovor. Ponovni Start prazni red. [app.py](../app.py#L539) | Jedna potvrđena promena faze i jedan vidljiv rezultat. Ponovljena ista komanda čuva postojeći red. |
| LIVE-05 · Test + Chrome | Ponovo otvoreno isto polje broji se dvaput pri određivanju bodova. Voditelju i dalje ostaje aktivna prečica najpopularnijeg polja posle otvaranja. Kod isteka glasanja sa izjednačenjem sugeriše prvo polje iz liste. [app.py](../app.py#L732), [app.py](../app.py#L875), [voditelj.js](../static/js/voditelj.js#L348) | Otvorena polja računati kao skup. Nakon otvaranja osvežiti glasove i kontrole, a u slučaju izjednačenja prikazati sve legitimne izbore. |
| LIVE-06 · Kod | Javni monitor i prijava igrača biraju prvi aktivni kviz, iako više kreatora može istovremeno imati aktivan kviz. Monitor reaguje i na globalni start i ostaje član prethodne sobe nakon prelaska. [app.py](../app.py#L98), [app.py](../app.py#L325), [monitor.js](../static/js/monitor.js#L121) | Odabrati kviz preko linka ili koda. Javna veza prati samo izabrani kviz i napušta prethodni. |
| LIVE-07 · Test | Nepotpuna igra bez ijednog pitanja se upisuje i API vraća 200. Većina validacije ostaje u browseru. [app.py](../app.py#L150), [kreator.js](../static/js/kreator.js#L211) | Validirati celo telo i sadržaj obe vrste igara pre upisa. Vratiti greške po polju i odbiti ceo upis ako deo nedostaje. |
| LIVE-08 · Kod | Ispravni pogoci Asocijacija menjaju memorijsko stanje i obaveštavaju klijente pre SQLite potvrde. Istovremeni upisi istog ukupnog broja bodova mogu se prepisati. Bodovi i memorijsko stanje mogu se razići ako upis omane. [app.py](../app.py#L818), [app.py](../app.py#L875), [app.py](../app.py#L915) | U istoj transakciji upisati osvojeni cilj i bodove. Emitovati nakon uspeha. Pokriti konkurentne komande, retry i neuspeo commit. |
| LIVE-09 · Kod | Tabela bodova ima dve putanje. Jedna čita bazu, druga emituje prethodno preuzetu listu iz klijenta. Prikazana tabela se ne ažurira sama nakon rezultata. [app.py](../app.py#L649), [app.py](../app.py#L945), [voditelj.js](../static/js/voditelj.js#L412) | Jedan izvor rangiranja na serveru, stabilan red kod jednakog broja poena i osvežavanje po promenu rezultata. |
| LIVE-10 · Kod | Nadimak je i način nastavka sesije. Dvoje igrača istog imena mogu završiti na istom profilu, a konkurentne prijave mogu kreirati duplikat. Sačuvana sesija nakon reseta može pokazivati na obrisanog igrača. [app.py](../app.py#L98), [app.py](../app.py#L129), [app.py](../app.py#L274) | Odvojiti vidljivo ime od identiteta i povratka u učešće. Obraditi nevažeću sesiju i duplikate u bazi i na ekranu. |
| LIVE-11 · Kod | Konačni pogodak otkrije celu tablu u događaju, ali u memoriji ostaje uglavnom zastavica pogotka. Povratak sa bodova rekonstruiše samo prethodno otvorena polja i rešene kolone, uz ponovno sakrivanje konačnog rešenja. [app.py](../app.py#L662), [app.py](../app.py#L818), [monitor.js](../static/js/monitor.js#L459) | Sačuvati završni prikaz kao stanje. Aktivni i naknadno povezani monitor dobijaju isti sadržaj. |
| LIVE-12 · Kod | Dva već emitovana klika ili kasna poruka nemaju identifikator pitanja/faze. Red se resetuje na Start, a klikovi se primaju i van otvorenog buzzera. Server beleži lokalno vreme, a mesto određuje red upisa u memoriju. [app.py](../app.py#L539) | Ključ po rundi i pitanju, jednom prihvaćen klik po igraču i deterministički red koji preživi ponovno povezivanje. |
| LIVE-13 · Kod | Klikovi „poslato” u obe igre su optimistički. Igrač nema vidljiv status veze, potvrdu upisa ili standardnu grešku koja vraća kontrolu, a voditelj periodično učitava listu bez obrade neuspešnog odgovora. [igrac.js](../static/js/igrac.js#L95), [igrac.js](../static/js/igrac.js#L285), [voditelj.js](../static/js/voditelj.js#L92) | Povezati poruku „primljeno” sa ACK-om, razlikovati čekanje i neuspeh i bezbedno obraditi ponovno slanje. |

Dva paralelna zahteva za istu kolonu dala su jednog dobitnika u testu. Dva paralelna zahteva različitih igrača za različite kolone dala su oba očekivana rezultata. Oba testa prošla su i po osam puta u dodatnoj seriji. Testovi koriste stvarnu privremenu SQLite bazu i odvojene niti uz Socket.IO test klijente. Rizici višeg opterećenja, konkurentnih upisa istog igrača i mrežnog transporta ostaju za dodatnu proveru. [Testovi simultanih pogodaka](../tests/test_quiz_flows.py#L53)

## Razlike u pravilima i upravljanju sadržajem

- **Bodovanje konačnog** mora dobiti jednu tabelu očekivanih vrednosti. Tekst u specifikaciji i README-u, hardkodirane vrednosti i objašnjenje „dupli poeni” na monitoru opisuju različite nivoe detalja. [Protokol](protokol.md#asocijacije)
- **Ko Zna Zna** nema automatski prelaz na sledeće pitanje. Voditelj bira tab, opcije može otvoriti proizvoljnim redom i može pritisnuti Start pre otkrivanja. Igrač vidi buzzer tek nakon Starta. Naslov runde u nekim kontrolama koristi generičan tekst zbog različitog izvora naziva. [voditelj.js](../static/js/voditelj.js#L122), [voditelj.js](../static/js/voditelj.js#L194), [igrac.js](../static/js/igrac.js#L73)
- **Uređivanje kviza** podržava dodavanje i uklanjanje pre čuvanja. Nema preslaganja, naknadnog uređivanja i jasnog stanja završene runde. Praktičan redosled je uvesti pomeranje igara u formi, a zatim uređivanje spremljenog kviza uz pravila za već odigrane runde. [kreator.js](../static/js/kreator.js#L18), [kreator.js](../static/js/kreator.js#L191), [database.py](../database.py#L40)
- **Priznavanje sinonima** nije podržano. Trenutno veliko/malo slovo i spoljne razmake rešava jednostavno poređenje. Pravila za dijakritiku, latinicu/ćirilicu i više dozvoljenih odgovora zahtevaju odluku o sadržaju pre promene. [app.py](../app.py#L802), [app.py](../app.py#L873)

## Održavanje i operacije

| Oblast | Nalaz i pravac poboljšanja |
| --- | --- |
| Start i restart | Import kreira šemu i deaktivira aktivne kvizove. Uvesti konfigurabilnu fabriku aplikacije i eksplicitni start/migraciju, sa jasnim pravilom oporavka aktivne runde. [app.py](../app.py#L8) |
| SQLite | Nedostaju indeksi na čestim filterima i stranim ključevima, migracije i verzioniranje šeme. Prioritet su upiti po vlasniku i statusu, igre po kvizu i redosledu, igrači po kvizu i akcije po igri, uz proveru plana upita na realnoj veličini. [database.py](../database.py) |
| Bcrypt | Prijava poredi hash za svakog kreatora i raste linearno. Poruka o neuspešnoj autentifikaciji ne postoji jer nova lozinka otvara novi nalog. Razmotriti deterministički identifikator preko serverskog HMAC-a uz zadržavanje bcrypt verifikacije i definisati kako će se sačuvati pristup postojećim nalozima. [app.py](../app.py#L45), [database.py](../database.py#L18) |
| Struktura | Jedan modul sadrži rute, pravila, stanje i transport. Izdvojiti čistu logiku prelaza i bodovanja, a HTTP i Socket.IO handleri neka mapiraju sesiju i poruku na te operacije. [app.py](../app.py) |
| Pouzdanost starta | Socket.IO JS dolazi sa spoljnog CDN-a. LAN bez spoljnog pristupa zato može prikazati HTML bez funkcionalnih kontrola uživo. Start skripta instalira pakete pri svakom pokretanju. [igrac/igra.html](../templates/igrac/igra.html#L8), [start.sh](../start.sh) |
| Skripte i backup | Operativna uputstva i skripte proveravaju pogrešnu putanju baze. Primer rešavanja problema u README-u predlaže brisanje baze. Dokumentovati stvarnu putanju, bezbednu proveru šeme, backup/restore i precizan način upravljanja procesom. [README.md](../README.md), [status.sh](../status.sh), [stop.sh](../stop.sh) |
| Vidljivost problema | Logovi su mešavina `print` i browser konzole. Standardizovati logove komandi, transakcija i grešaka veze, sa ID-jem kviza i runde, uz izbegavanje beleženja tajni i nepotrebnih privatnih odgovora. [app.py](../app.py#L341) |
| Zavisnosti i CI | Učitane verzije rade sa postojećim venv-om. Nema trajne CI provere. Uvesti ponovljivo instaliranje, prolazne integracijske provere i obaveštenje o upozorenjima pri nadogradnji. Za pregled verzija i savetovanja o zavisnostima potreban je zaseban, ažuran inventar. [requirements.txt](../requirements.txt), [Testovi](../tests/README.md) |

## Redosled budućih izmena

1. Zatvoriti P0 provere pristupa i prikaz teksta. Definisati server kao izvor identiteta, stanja faze i bodovanja.
2. Učiniti obračun atomarnim i idempotentnim, pa proširiti postojeće testove na retry, konkurentne upise istog rezultata i gubitak veze.
3. Uvesti eksplicitan izbor kviza i potpun prikaz stanja po ulozi. Uskladiti prikaze posle upozorenja, tabele bodova, pauze i završetka.
4. Urediti prioritete interfejsa za živu igru i pristupačnost. [UI/UX nalazi](ui-ux.md)
5. Uvesti migracije, jednostavan produkcioni start, backup, CI i test na više fizičkih uređaja.
