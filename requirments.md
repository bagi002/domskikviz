BACKEND: FLASK/PYTHON
FRONTEND: HTML/CSS/JS NATIVE
BAZAPODATAKA: SQL LITE

Aplikaacija treba da sluzi za kreiranje i organizovanje kviza

Treba omoguciti da se u aplikaciju prijavi u tri rezima

- voditelj/organizator kviza
- prikaz na ekranu
- igraci 

- treba da postoje dve vrste igara
    -ko zna zna 
        Sastoji se od n pitanja svako pitanje ima 4 ponujena odgovora
    - Asocijacije 
        sastoje se od cetri kolone po 4 polja svakak kolona ima svoj pojam koji otrkrivaju kocacni pojam kao slagalica asocijacije igr ana  RTSu


na pocetnoj strani se bira kao se loguje
    - ako se izabere monitor (prikaz na ekranu odmah ce se upaliti prikaz naknadno cu objasniti sta to ide)

    - ako se izabere kreator  kviza on unosi svoju pristupnu lozinku 

    - ako se izabere korisnik on unosi svoje korisnicko ime bez lozinke


Kreator kviza kreira kviz daje mu ime

i dodaje igre iz jedne od kategorija moze dodoati n bilo kojih kategorija igra 

za ko zna zna unosi pitanja i po cetri ponujed ja odgovora svaka runda kategorija ima ime

takodje za socijacije popunjava rijeci za svako polje asoscijacije

kadaa je kviz kreiran kretor istovrememno i voditellj kviza pokrecec kviz

ime kviza tada se treba pojaviit na monitoru za pprikaz (roal aplikacije)

zatim se korisnici/igraci unoseci korisnico ime loguju u kviz

*** bitna napomena rola igrac treba da bude prilagodjena za prikaz na telefonu


dok ce druge  dve role biti na racunaru


Voditelj kviza moze redom pokretiti igre kategorije 

zatim moze prikazati bodove po igracima 

kod igre ko zna zna voditelj prvo priakze pitanje 
vec tada igracima se prikaze dugme odgovori
zatim u cetri klika prikazuje cetri odgovora i cita ih jedno po jedno

zatim klikne start i igraci kada znaju odgovor kliknu odgovori onaj koji je prvi kliknu prikazano je voditelju kojim redom su igraci kliknuli 
on zatim kaze odgovor 
ako je tacan vditelj cekira da je tacno taj igrac dobija + 10 poena i ide se na sl pitanje 
ako je pogresno odgovori ovoditelj to oznaci taj igrac dobije -5 poena a voditelj pozove sedeceg igraca zi liste po redu kom su kliknuli dugme
i ponavalja se dokk neko ne da tacan odgoovor ili prodju svi


kod igre asocijacije voditelj pokrene igru 

prvi korak 
igraci biraju ne otvoreno polje koje bih da otvore na svom telefonu 
a1, a2, a3 ,a4, b1 .... c1, c2 ... d3, d4
zatim voditelj otvarqa polje z akoje je najvis eigraca glasalo 
ako je za svako polje glaso isti broj  vdoitelj bira polje 

nakon toga voditelj klikne start i krece sedeca faza 
svaki igrac bira polje A, B, C, D ili konacno za sve 4 kolone 
i za jedno od ta cetri unosi odgovor koji mili d aje tacan 

ako za neko polje dva igraca unesu tacno poene dobija prvi koji napise

ako jedan igradc unese A neki B oba dobiju penen 

kada se pogodi naaprimer kolona A otvore se u prikazu sva polaje te kolone 


ako je otvoreno jedno polje kolone dobija se 6 poena 
za dva - 5, za tri 4 , za 4 tri

za konacan odgovor vazi sito koliko je kolona reseno sa tim da su poeni puta dva u odnosu na kolonu