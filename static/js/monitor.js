// ==========================================
// DOMSKI KVIZ - MONITOR (javni prikaz)
// Prati jedan izabrani kviz. Stanje posle povezivanja ili povratka sa
// bodova dolazi sa servera kao niz istih događaja kao uživo.
// ==========================================

const socket = io();
let trenutniKvizId = kvizId;
let trenutnaIgraInfo = null;
let revizija = 0;           // svaka promena prikaza poništava zakasnele tajmere

const $ = (id) => document.getElementById(id);
const pocetniEkran = $('pocetni-ekran');
const kvizCekanje = $('kviz-cekanje');
const glavniPrikaz = $('glavni-prikaz');

function kasnije(ms, fn) {
    const moja = revizija;
    setTimeout(() => { if (moja === revizija) fn(); }, ms);
}

function novaRevizija() {
    revizija += 1;
}

// ==========================================
// FULLSCREEN
// ==========================================

function toggleFullscreen() {
    if (!document.fullscreenElement) {
        document.documentElement.requestFullscreen().catch(() => {});
    } else {
        document.exitFullscreen();
    }
}

// ==========================================
// POVEZIVANJE I IZBOR KVIZA
// ==========================================

function pridruziSe(id) {
    trenutniKvizId = id;
    socket.emit('join_kviz', { kviz_id: id, uloga: 'monitor' }, (res) => {
        if (!res || !res.ok) return;
        postaviNaziv(res.naziv);
        popuniPrijavu(res.prijava);
        prikaziPrijavuNaCekanju(res.aktivan);
        if (!res.aktivan) prikaziKvizCekanje('Kviz je pauziran. Sačekajte nastavak…');
    });
}

socket.on('connect', () => {
    $('veza-status').classList.add('hidden');
    if (trenutniKvizId) {
        prikaziKvizCekanje();
        pridruziSe(trenutniKvizId);
    } else {
        prikaziPocetniEkran();
        proveraAktivnogKviza();
    }
});

socket.on('disconnect', () => {
    $('veza-status').classList.remove('hidden');
});

function proveraAktivnogKviza() {
    fetch('/api/aktivni_kviz')
        .then((r) => r.json())
        .then((data) => {
            if (trenutniKvizId) return;
            if (data.kviz_id) {
                postaviNaziv(data.naziv);
                prikaziKvizCekanje();
                pridruziSe(data.kviz_id);
            } else {
                prikaziIzborKviza(data.kvizovi || []);
            }
        })
        .catch(() => {});
}

function prikaziIzborKviza(kvizovi) {
    const lista = $('izbor-kviza');
    lista.replaceChildren();
    if (kvizovi.length < 2) return;
    const naslov = document.createElement('p');
    naslov.textContent = 'Aktivno je više kvizova. Izaberite koji se prikazuje:';
    lista.appendChild(naslov);
    kvizovi.forEach((k) => {
        const a = document.createElement('a');
        a.href = `/monitor?kviz=${k.kviz_id}`;
        a.className = 'izbor-kviza-link';
        a.textContent = k.naziv;
        lista.appendChild(a);
    });
}

setInterval(() => {
    if (!trenutniKvizId) proveraAktivnogKviza();
}, 3000);

function postaviNaziv(naziv) {
    if (!naziv) return;
    kvizNaziv = naziv;
    $('naziv-kviza-veliki').textContent = naziv;
    $('kviz-naziv-header').textContent = naziv;
}

// ==========================================
// EKRANI
// ==========================================

function prikaziPocetniEkran() {
    novaRevizija();
    pocetniEkran.classList.remove('hidden');
    kvizCekanje.classList.add('hidden');
    glavniPrikaz.classList.add('hidden');
}

function prikaziKvizCekanje(poruka) {
    novaRevizija();
    pocetniEkran.classList.add('hidden');
    kvizCekanje.classList.remove('hidden');
    glavniPrikaz.classList.add('hidden');
    $('cekanje-tekst').textContent = poruka || 'Čekanje da voditelj pokrene igru...';
}

function prikaziGlavniPrikaz() {
    pocetniEkran.classList.add('hidden');
    kvizCekanje.classList.add('hidden');
    glavniPrikaz.classList.remove('hidden');
}

function prikaziSekciju(id) {
    novaRevizija();
    prikaziGlavniPrikaz();
    ['ko-zna-zna-prikaz', 'asocijacije-prikaz', 'bodovna-tabela-prikaz', 'pravila-prikaz', 'prijava-prikaz'].forEach((s) => {
        $(s).classList.toggle('hidden', s !== id);
    });
}

// ==========================================
// ŽIVOTNI CIKLUS KVIZA
// ==========================================

socket.on('kviz_pokrenut', (data) => {
    if (data.kviz_id === trenutniKvizId) {
        postaviNaziv(data.naziv);
        prikaziKvizCekanje();
        pridruziSe(data.kviz_id);       // obnavlja rundu ako je bila u toku
    } else if (!trenutniKvizId && !monitorFiksiran) {
        postaviNaziv(data.naziv);
        prikaziKvizCekanje();
        pridruziSe(data.kviz_id);
    }
});

socket.on('kviz_zaustavljen', () => {
    prikaziPrijavuNaCekanju(false);
    prikaziKvizCekanje('Kviz je pauziran. Sačekajte nastavak…');
});

socket.on('kviz_restartovan', () => {
    trenutnaIgraInfo = null;
    prikaziKvizCekanje('Kviz je resetovan. Igrači se prijavljuju ponovo…');
});

socket.on('igra_zaustavljena', () => {
    trenutnaIgraInfo = null;
    prikaziKvizCekanje('Runda je završena. Čekanje na sledeću igru…');
});

// ==========================================
// PRIJAVA: QR kod, link i Wi-Fi mreža
// ==========================================

function popuniPrijavu(info) {
    if (!info) return;
    document.querySelectorAll('[data-prijava="link"]').forEach((e) => { e.textContent = info.link; });
    document.querySelectorAll('[data-prijava="qr"]').forEach((e) => { e.src = `${info.qr}?t=${Date.now()}`; });
    document.querySelectorAll('[data-prijava="wifi"]').forEach((e) => { e.textContent = info.wifi || ''; });
    document.querySelectorAll('[data-prijava="wifi-red"]').forEach((e) => e.classList.toggle('hidden', !info.wifi));
    document.querySelectorAll('[data-prijava="br-qr"]').forEach((e) => { e.textContent = info.wifi ? '2' : '1'; });
    document.querySelectorAll('[data-prijava="wifi-qr"], [data-prijava="wifi-qr-fig"]').forEach((e) => {
        e.classList.toggle('hidden', !info.wifi_qr);
        if (info.wifi_qr && e.tagName === 'IMG') e.src = info.wifi_qr;
    });
}

function prikaziPrijavuNaCekanju(vidljivo) {
    $('prijava-cekanje').classList.toggle('hidden', !vidljivo);
}

socket.on('prikazi_prijavu', (data) => {
    popuniPrijavu(data);
    prikaziSekciju('prijava-prikaz');
});

// ==========================================
// PRAVILA
// ==========================================

const PRAVILA = {
    ko_zna_zna: {
        naslov: '❓ KO ZNA ZNA - Pravila',
        stavke: [
            ['📺', 'Voditelj prikazuje pitanje na ekranu'],
            ['🔢', 'Zatim se prikazuju 4 ponuđena odgovora'],
            ['🖐️', 'Kada voditelj kaže START, pritisnite dugme ODGOVORI na telefonu'],
            ['⏱️', 'Ko prvi pritisne, prvi odgovara naglas'],
            ['✅', 'Tačan odgovor: +10 poena'],
            ['❌', 'Netačan odgovor: −5 poena, sledeći igrač u redu pokušava'],
        ],
    },
    asocijacije: {
        naslov: '🔗 ASOCIJACIJE - Pravila',
        stavke: [
            ['📋', 'Tabla ima 4 kolone (A, B, C, D) sa po 4 polja'],
            ['🗳️', 'GLASANJE: izaberite polje koje želite da otvorite'],
            ['👁️', 'Polje sa najviše glasova se otvara'],
            ['💡', 'POGAĐANJE: izaberite kolonu i unesite rešenje'],
            ['🔢', 'Kolona: 1 otvoreno polje = 6, 2 = 5, 3 = 4, 4 = 3 poena'],
            ['⭐', 'KONAČNO rešenje: 12 / 10 / 8 / 6 poena kad je rešena 1 / 2 / 3 / 4 kolona'],
        ],
    },
};

socket.on('prikazi_pravila', (data) => {
    const pravila = PRAVILA[data.tip_igre];
    if (!pravila) return;
    prikaziSekciju('pravila-prikaz');
    $('pravila-naslov').textContent = pravila.naslov;
    const sadrzaj = $('pravila-tekst');
    sadrzaj.replaceChildren();
    pravila.stavke.forEach(([ikona, tekst]) => {
        const red = document.createElement('div');
        red.className = 'pravilo';
        const i = document.createElement('span');
        i.className = 'pravilo-icon';
        i.textContent = ikona;
        const p = document.createElement('p');
        p.textContent = tekst;
        red.append(i, p);
        sadrzaj.appendChild(red);
    });
});

// ==========================================
// IGRA POKRENUTA
// ==========================================

socket.on('igra_pokrenuta', (data) => {
    trenutnaIgraInfo = data;
    if (kvizNaziv) $('kviz-naziv-header').textContent = kvizNaziv;

    if (data.tip_igre === 'ko_zna_zna') {
        prikaziSekciju('ko-zna-zna-prikaz');
        prikaziNazivRunde();
    } else if (data.tip_igre === 'asocijacije') {
        prikaziSekciju('asocijacije-prikaz');
        resetujAsocijacije();
    }
});

// ==========================================
// KO ZNA ZNA
// ==========================================

const SLOVA = ['A', 'B', 'C', 'D'];

function prikaziNazivRunde() {
    const naziv = $('naziv-igre');
    naziv.textContent = (trenutnaIgraInfo && trenutnaIgraInfo.naziv_runde) || 'Ko Zna Zna';
    naziv.classList.remove('hidden');
    $('pitanje-tekst').classList.add('hidden');
    $('odgovori-prikaz').replaceChildren();
}

socket.on('ko_zna_zna_pitanje', (data) => {
    prikaziSekciju('ko-zna-zna-prikaz');
    $('naziv-igre').classList.add('hidden');
    const pitanje = $('pitanje-tekst');
    pitanje.textContent = data.tekst;
    pitanje.className = 'pitanje pitanje-animacija';
    pitanje.classList.toggle('dugacko', data.tekst.length > 160);
    $('odgovori-prikaz').replaceChildren();
});

function dodajOdgovor(indeks, tekst) {
    const container = $('odgovori-prikaz');
    if (container.querySelector(`[data-index="${indeks}"]`)) return;
    const div = document.createElement('div');
    div.className = 'odgovor-box odgovor-animacija';
    div.dataset.index = indeks;
    div.style.order = indeks;
    div.classList.toggle('dugacko', tekst.length > 80);
    const slovo = document.createElement('span');
    slovo.className = 'odgovor-slovo';
    slovo.textContent = `${SLOVA[indeks]}) `;
    div.append(slovo, document.createTextNode(tekst));
    container.appendChild(div);
    return div;
}

socket.on('ko_zna_zna_odgovor', (data) => {
    dodajOdgovor(data.odgovor_index, data.odgovor);
});

function oznaciTacan(indeks, tekst) {
    let div = $('odgovori-prikaz').querySelector(`[data-index="${indeks}"]`);
    if (!div && tekst) div = dodajOdgovor(indeks, tekst);
    if (div) div.classList.add('tacan');
}

socket.on('validacija_odgovora', (data) => {
    if (data.tacan) {
        oznaciTacan(data.tacan_index, data.odgovor_tekst);
        kasnije(4000, prikaziNazivSaAnimacijom);
    }
});

socket.on('pitanje_zatvoreno', (data) => {
    oznaciTacan(data.tacan_index, data.odgovor_tekst);
    kasnije(4000, prikaziNazivSaAnimacijom);
});

function prikaziNazivSaAnimacijom() {
    const pitanje = $('pitanje-tekst');
    const odgovori = $('odgovori-prikaz');
    pitanje.style.opacity = '0';
    odgovori.style.opacity = '0';
    kasnije(300, () => {
        pitanje.style.opacity = '';
        odgovori.style.opacity = '';
        prikaziNazivRunde();
    });
}

socket.on('prikazi_naziv_igre', (data) => {
    if (data.naziv_runde) trenutnaIgraInfo = { ...trenutnaIgraInfo, naziv_runde: data.naziv_runde };
    prikaziSekciju('ko-zna-zna-prikaz');
    prikaziNazivRunde();
});

// ==========================================
// ASOCIJACIJE
// ==========================================

function resetujAsocijacije() {
    document.querySelectorAll('.polje').forEach((polje) => {
        polje.textContent = polje.dataset.polje;
        polje.classList.remove('otvoreno');
    });
    SLOVA.forEach((kolona) => {
        const resenje = $(`resenje-${kolona}`);
        resenje.textContent = kolona;
        resenje.classList.remove('pogodjena');
    });
    const konacno = $('konacno-resenje');
    konacno.textContent = '?';
    konacno.classList.remove('pogodjena');
}

function otvoriPolje(polje, tekst) {
    const el = $(`polje-${polje}`);
    if (el) {
        el.textContent = tekst;
        el.classList.add('otvoreno');
    }
}

socket.on('polje_otvoreno', (data) => otvoriPolje(data.polje, data.tekst));

socket.on('kolona_pogodjena', (data) => {
    (data.sva_polja || []).forEach((p) => otvoriPolje(p.polje, p.tekst));
    const resenje = $(`resenje-${data.kolona}`);
    if (resenje && data.resenje) {
        resenje.textContent = data.resenje;
        resenje.classList.add('pogodjena');
    }
});

socket.on('konacno_pogodjena', (data) => {
    (data.sva_polja || []).forEach((p) => otvoriPolje(p.polje, p.tekst));
    SLOVA.forEach((kolona) => {
        const resenje = $(`resenje-${kolona}`);
        if (data.sva_resenja && data.sva_resenja[kolona]) {
            resenje.textContent = data.sva_resenja[kolona];
            resenje.classList.add('pogodjena');
        }
    });
    const konacno = $('konacno-resenje');
    konacno.textContent = data.resenje;
    konacno.classList.add('pogodjena');
});

// ==========================================
// BODOVNA TABELA
// ==========================================

socket.on('bodovna_tabela', (data) => {
    prikaziSekciju('bodovna-tabela-prikaz');
    const tbody = $('bodovi-tbody');
    tbody.replaceChildren();
    const medalje = ['🥇 ', '🥈 ', '🥉 '];
    let mesto = 0;
    data.igraci.forEach((igrac, index) => {
        // Isti broj poena = isto mesto.
        if (index === 0 || igrac.poeni !== data.igraci[index - 1].poeni) mesto = index + 1;
        const row = document.createElement('tr');
        [`${medalje[mesto - 1] || ''}${mesto}`, igrac.ime, String(igrac.poeni)].forEach((tekst) => {
            const td = document.createElement('td');
            td.textContent = tekst;
            row.appendChild(td);
        });
        tbody.appendChild(row);
    });
});
