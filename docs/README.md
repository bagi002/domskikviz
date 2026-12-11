# Domski Kviz — dokumentacija projekta

Ovo je pregled implementacije zasnovan na reviziji `299b699`. [AGENTS.md](../AGENTS.md) opisuje željeno ponašanje. [requirments.md](../requirments.md) beleži ranije zahteve, a [glavni README](../README.md) sadrži korisničko uputstvo. Razlike između zahteva i koda navedene su u nalazima.

| Ako radiš na… | Počni od… |
| --- | --- |
| Strukturi aplikacije, modelu podataka, pokretanju ili granicama odgovornosti | [Arhitektura](arhitektura.md) |
| HTTP rutama, Socket.IO događajima, fazama igre ili reconnect-u | [Protokol i stanje igre](protokol.md) |
| Ispravci buga, prioritetima i tehničkom dugu | [Tehnički pregled](review.md) |
| Interfejsu za igrača, monitora, kreatora ili voditelja | [UI/UX pregled](ui-ux.md) |
| Pokretanju provera i dodavanju regresija | [Testovi](../tests/README.md) |

Za promenu pravila igre proveri relevantan handler u [app.py](../app.py), klijente koji slušaju njegove poruke i odgovarajući test. Za promene stanja i podataka proveri šta treba da preživi ponovno povezivanje, reload i restart procesa. Pri promeni događaja ažuriraj [protokol](protokol.md) zajedno sa klijentima i testom.
