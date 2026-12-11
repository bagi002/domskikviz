# UI/UX pregled

Glavni problem u živoj igri je to što voditelj može pokrenuti akciju koju ekran igrača ili monitora još ne može pravilno prikazati. Kritične kontrole treba da prate potvrđenu fazu sa servera. Vizuelni pravac već ima dobru podelu prema ulozi, veliki buzzer za igrača, odvojen prikaz za publiku i panel voditelja sa rundama i spiskom igrača. [Početna](../templates/index.html), [Voditelj](../templates/kreator/voditelj.html), [Igrač](../templates/igrac/igra.html), [Monitor](../templates/monitor/prikaz.html)

## Šta je provereno u Chrome-u

Renderovani su stvarni šabloni, stilovi i JavaScript. Mrežni događaji su simulirani. Merenja koriste podrazumevane fontove. [Chrome proba](../tests/browser_review.py)

| Ekran / dimenzije | Posmatran rezultat |
| --- | --- |
| Igrač 320×568, 390×844 i 568×320 | U uzorku nema horizontalnog skrolovanja. Polja za glasanje mere približno 66, 84 i 111 px po stranici. Klik šalje glas. Izbor kolone otvara unos i prebacuje fokus na njega. |
| Igrač, sve tri dimenzije | Pogađanje ostaje vidljivo posle poruke o završetku igre. Polje za odgovor nema roditeljski HTML `form`, a status nema živu regiju. Za slanje se koristi dugme. |
| Voditelj 1366×768 | Red igre ne prima fokus. Start je aktivan i pre prikazivanja pitanja. Kod izjednačenja A1/B1 prikaz sugeriše A1 kao da vodi samostalno. Prečica za otvaranje ostaje vidljiva i posle otvaranja. |
| Monitor 1366×768 i 1920×1080 | Posle „Bodovi” → „Nazad” u Ko Zna Zna tabela ostaje vidljiva, a igra skrivena. U uzorku sa približno 115 znakova po odgovoru okvir poslednje opcije staje u ekran. Sa približno 400 znakova po odgovoru donja ivica je na oko 932 i 1383 px, izvan vidljivog dela bez vertikalnog skrolovanja tela. |

## Igrač

| Prioritet | Nalaz | Predlog i provera |
| --- | --- | --- |
| Visok | Ekran „čekanje” nema jasan status veze. Nakon dodira piše da je odgovor poslat, čak i pre potvrde servera. Kada voditelj završi rundu, ekran može ostati u prethodnoj interakciji. [igrac.js](../static/js/igrac.js#L14), [igrac.js](../static/js/igrac.js#L95) | Prikazati naziv kviza i jednu jasnu fazu, uz „ponovno povezivanje” i potvrdu za predat odgovor. Proveriti vraćanje iz pozadine i brzi prelazak između rundi. |
| Visok | Buzzer je skriven do Starta. Posle klika piše da se čeka, ali nema statusa „ti si na redu” ili „runda pitanja je završena” za ostale igrače. [igrac.js](../static/js/igrac.js#L73) | Zadržati stabilno mesto velikog dugmeta, jasno označiti fazu čitanja pitanja, potvrdu klika i poziciju samo ako server može autoritativno da je garantuje. |
| Srednji | Zaključane kolone izgledaju samo kao prigušena dugmad. Na unosu postoje placeholder i zasebno dugme, bez semantičke forme, trajne oznake polja ili najave rezultata čitaču ekrana. [igrac/igra.html](../templates/igrac/igra.html#L395), [igrac.js](../static/js/igrac.js#L233) | Vidljivo objasniti zašto je zaključana kolona i kada se otključava konačno. Obezbediti label, slanje sa tastature i status koji se čita bez promene fokusa. |
| Srednji | Poruka „Netačno” zamenjuje odgovore servera sa konkretnim razlogom, a tajmer jednog odgovora može sakriti noviju poruku na istom elementu. [igrac.js](../static/js/igrac.js#L367) | Razlikovati netačan, zakasneo i odbijen pokušaj. Status poslednjeg pokušaja ostaje do sledeće akcije ili promene faze. |

## Voditelj

| Prioritet | Nalaz | Predlog i provera |
| --- | --- | --- |
| Visok | Lista igara koristi `div onclick`. Više faznih akcija je aktivno unapred, a svi učesnici u redu imaju iste kontrole za ocenjivanje. [voditelj.html](../templates/kreator/voditelj.html#L37), [voditelj.html](../templates/kreator/voditelj.html#L97), [voditelj.js](../static/js/voditelj.js#L253) | Dugmad dostupna tastaturom i jedna primarna sledeća komanda relevantna za fazu. Naglasiti ko je trenutno na redu i koje akcije su prihvaćene. |
| Visok | „Pauza”, „Reset” i „Završi” imaju različite posledice prikazane kroz kratke generičke potvrde. Reset upisuje trajno brisanje učesnika i akcija. Pristup monitoru i poziv za ulaz nisu povezani sa konkretnim kvizom. [voditelj.js](../static/js/voditelj.js#L58), [app.py](../app.py#L274) | Razjasniti trajanje i posledice svake akcije. U početnom panelu staviti direktan link za monitor i kopiranje poziva za igrače uz oznaku kviza. |
| Srednji | Dve komande za bodove imaju različit efekat. Panel glasanja zadržava prečicu iz prethodnog kruga i ne prikazuje sve opcije kad je izjednačeno. [voditelj.js](../static/js/voditelj.js#L348), [voditelj.js](../static/js/voditelj.js#L412) | Objediniti prelaze prikaza monitora. Za glasanje prikazati raspodelu, označiti izjednačenje i deaktivirati otvorena polja uključujući polja rešene kolone. |
| Srednji | Na prikazu runde voditelj može videti generički naziv umesto naziva iz forme. Za duže događaje tabovi nemaju jasan nastavljivi prikaz trenutnog pitanja nakon reload-a. [voditelj.js](../static/js/voditelj.js#L128), [voditelj.js](../static/js/voditelj.js#L179) | Pokazati naziv iz istog izvora na svim ekranima i jasno odvojiti izabrano pitanje, pitanje na monitoru i završeno pitanje. |

## Kreator

- **Izrada dugog kviza.** Forma nema sažeti pregled rundi, preslaganje i naknadno uređivanje. Brisanje pitanja ostavlja razmake u brojevima, što otežava poređenje sa voditeljevim tabovima. Dodati navigaciju kroz runde, semantičke kontrole za pomeranje i stabilne redne brojeve prikaza. [kreator.js](../static/js/kreator.js#L18), [kreator.js](../static/js/kreator.js#L70)
- **Validacija.** Generički alerti prekidaju rad i ne vode do nedostajućeg podatka. Za dugačku formu redosled je prvi sažetak grešaka, naglasak na konkretnom unosu i očuvanje popunjenih vrednosti nakon neuspešnog čuvanja. Sadržaj formulara nestaje pri reload-u. [kreator.js](../static/js/kreator.js#L183)
- **Pristupačnost forme.** Nekoliko dinamičkih labela nije pridruženo inputu, a radio dugmad za tačan odgovor nemaju jasnu labelu koja opisuje izbor. Povezati label i input i grupisati četiri odgovora sa jedinstvenim naslovom pitanja. [kreator.js](../static/js/kreator.js#L42), [kreator.js](../static/js/kreator.js#L75)

## Monitor

- **Prikaz po udaljenosti.** Veliki font, kontrastni blokovi i fullscreen pomažu na projektoru. Za dugačak sadržaj unapred definisati ponašanje prostora za pitanje i četiri opcije, uz granicu dužine sadržaja ili adaptivno slaganje. Proba na oba desktop prikaza potvrđuje prelivanje kod ekstremnog teksta. [monitor.css](../static/css/monitor.css#L19), [monitor.css](../static/css/monitor.css#L403)
- **Predvidljivost.** Pravila, pitanje, tabla i rezultati imaju odvojene sekcije. Povratak sa bodova i preklapanje kratkih animacionih tajmera mogu ostaviti pogrešan prikaz. Vezati prelaz i otkazivanje animacije za istu aktuelnu rundu i reviziju prikaza. [monitor.js](../static/js/monitor.js#L256), [monitor.js](../static/js/monitor.js#L294)
- **Asocijacije.** Zatvorena polja monitora imaju samo znak `?`, dok igrači glasaju po oznakama A1–D4. Monitor slaže A/B gore i C/D dole, voditelj slaže redove po kolonama, a igrač u klasičnoj 4×4 rešetki po broju reda. Stabilne oznake polja na svim prikazima pomogle bi hostu i publici da prate isti izbor. [monitor/prikaz.html](../templates/monitor/prikaz.html#L75), [igrac/igra.html](../templates/igrac/igra.html#L365), [voditelj.js](../static/js/voditelj.js#L316)
- **Pristupačnost i dizajn.** Proveriti kontrast, čitljivost sa udaljenosti, vidljiv fokus, smanjeno kretanje i prikaz duge liste bodova. Pojedine ekrane već pokrivaju različiti CSS fajlovi i inline stilovi. Pri izmenama uvesti dosledne oznake faze, tipove grešaka i stilove fokusa bez potrebe za jedinstvenim rasporedom sve tri uloge. [main.css](../static/css/main.css), [monitor.css](../static/css/monitor.css), [voditelj.css](../static/css/voditelj.css)

## Sledeći nivo provere posle ispravki

U jednoj probi odigrati obe runde sa voditeljem, projektorom i najmanje dva fizička telefona. Pokriti tastaturu, veliki tekst, otvorenu mobilnu tastaturu, gubitak veze, kasno pridruživanje i povratak između prikaza. Proveriti da ista faza ima prepoznatljivo ime i iste posledice na svim ekranima.
