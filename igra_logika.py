"""Čista pravila igre: validacija sadržaja kviza, bodovanje i poređenje odgovora.

Modul ne zna za Flask, bazu ni Socket.IO, pa se pravila mogu testirati izolovano.
"""

import re

TIPOVI_IGARA = ('ko_zna_zna', 'asocijacije')
KOLONE = ('A', 'B', 'C', 'D')
POLJA = tuple(f'{kolona}{broj}' for kolona in KOLONE for broj in range(1, 5))

MAX_NAZIV = 255
MAX_TEKST = 1000
MAX_ODGOVOR_IGRACA = 200
MAX_IME_IGRACA = 40

# Ko Zna Zna
POENI_TACNO = 10
POENI_NETACNO = -5

# Asocijacije: konačno rešenje prema broju rešenih kolona u trenutku pogotka.
# Zadržano postojeće ponašanje aplikacije (vidi docs/protokol.md#asocijacije).
POENI_KONACNO = {1: 12, 2: 10, 3: 8, 4: 6}


def poeni_kolone(broj_otvorenih_polja):
    """1 otvoreno polje = 6, 2 = 5, 3 = 4, 4 = 3 poena."""
    broj = max(1, min(4, broj_otvorenih_polja))
    return 7 - broj


def poeni_konacno(broj_resenih_kolona):
    return POENI_KONACNO[max(1, min(4, broj_resenih_kolona))]


def normalizuj_odgovor(tekst):
    """Poređenje bez obzira na velika/mala slova i višak razmaka."""
    return re.sub(r'\s+', ' ', str(tekst or '')).strip().casefold()


def odgovor_tacan(odgovor, resenje):
    return normalizuj_odgovor(odgovor) == normalizuj_odgovor(resenje) != ''


def _tekst(vrednost, maks=MAX_TEKST):
    if not isinstance(vrednost, str):
        return None
    vrednost = vrednost.strip()
    if not vrednost or len(vrednost) > maks:
        return None
    return vrednost


def validiraj_kviz(data):
    """Vrati (greske, kviz). Kviz je očišćena kopija ulaza ili None ako ima grešaka."""
    greske = []
    if not isinstance(data, dict):
        return ['Telo zahteva mora biti JSON objekat.'], None

    naziv = _tekst(data.get('naziv'), MAX_NAZIV)
    if not naziv:
        greske.append('Naziv kviza je obavezan (najviše 255 znakova).')

    igre_ulaz = data.get('igre')
    if not isinstance(igre_ulaz, list) or not igre_ulaz:
        greske.append('Kviz mora imati bar jednu igru.')
        igre_ulaz = []

    igre = []
    for i, igra in enumerate(igre_ulaz, start=1):
        oznaka = f'Igra {i}'
        if not isinstance(igra, dict):
            greske.append(f'{oznaka}: neispravan format.')
            continue
        tip = igra.get('tip_igre')
        naziv_runde = _tekst(igra.get('naziv_runde'), MAX_NAZIV)
        if tip not in TIPOVI_IGARA:
            greske.append(f'{oznaka}: nepoznat tip igre.')
            continue
        if not naziv_runde:
            greske.append(f'{oznaka}: naziv runde je obavezan.')
        else:
            oznaka = f'{oznaka} „{naziv_runde}”'
        podaci = igra.get('podaci')
        if not isinstance(podaci, dict):
            greske.append(f'{oznaka}: nedostaju podaci igre.')
            continue

        if tip == 'ko_zna_zna':
            cisti, g = _validiraj_ko_zna_zna(podaci, oznaka)
        else:
            cisti, g = _validiraj_asocijacije(podaci, oznaka)
        greske.extend(g)
        igre.append({'tip_igre': tip, 'naziv_runde': naziv_runde, 'podaci': cisti})

    if greske:
        return greske, None
    return [], {'naziv': naziv, 'igre': igre}


def _validiraj_ko_zna_zna(podaci, oznaka):
    greske = []
    pitanja = podaci.get('pitanja')
    if not isinstance(pitanja, list) or not pitanja:
        return None, [f'{oznaka}: dodajte bar jedno pitanje.']
    cista = []
    for j, pitanje in enumerate(pitanja, start=1):
        if not isinstance(pitanje, dict):
            greske.append(f'{oznaka}, pitanje {j}: neispravan format.')
            continue
        tekst = _tekst(pitanje.get('tekst'))
        if not tekst:
            greske.append(f'{oznaka}, pitanje {j}: tekst pitanja je obavezan.')
        odgovori = pitanje.get('odgovori')
        if not isinstance(odgovori, list) or len(odgovori) != 4:
            greske.append(f'{oznaka}, pitanje {j}: potrebna su tačno 4 odgovora.')
            continue
        odgovori = [_tekst(o) for o in odgovori]
        if not all(odgovori):
            greske.append(f'{oznaka}, pitanje {j}: popunite sva 4 odgovora.')
        tacan = pitanje.get('tacan')
        if isinstance(tacan, bool) or not isinstance(tacan, int) or not 0 <= tacan <= 3:
            greske.append(f'{oznaka}, pitanje {j}: označite tačan odgovor.')
        cista.append({'tekst': tekst, 'odgovori': odgovori, 'tacan': tacan})
    return {'pitanja': cista}, greske


def _validiraj_asocijacije(podaci, oznaka):
    greske = []
    polja_ulaz = podaci.get('polja') if isinstance(podaci.get('polja'), dict) else {}
    kolone_ulaz = podaci.get('kolone') if isinstance(podaci.get('kolone'), dict) else {}
    polja = {p: _tekst(polja_ulaz.get(p)) for p in POLJA}
    kolone = {k: _tekst(kolone_ulaz.get(k)) for k in KOLONE}
    konacno = _tekst(podaci.get('konacno'))
    nedostaju = [p for p, v in polja.items() if not v]
    if nedostaju:
        greske.append(f'{oznaka}: popunite polja {", ".join(nedostaju)}.')
    nedostaju = [k for k, v in kolone.items() if not v]
    if nedostaju:
        greske.append(f'{oznaka}: popunite rešenja kolona {", ".join(nedostaju)}.')
    if not konacno:
        greske.append(f'{oznaka}: konačno rešenje je obavezno.')
    return {'polja': polja, 'kolone': kolone, 'konacno': konacno}, greske
