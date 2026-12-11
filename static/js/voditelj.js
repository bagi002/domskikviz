// ==========================================
// VODITELJ - kontrolna tabla
// Prikaz prati stanje potvrđeno od servera (događaji + ACK), ne lokalne pretpostavke.
// ==========================================

const socket = io();
const POLJA = ['A1', 'A2', 'A3', 'A4', 'B1', 'B2', 'B3', 'B4', 'C1', 'C2', 'C3', 'C4', 'D1', 'D2', 'D3', 'D4'];

let trenutnaIgra = null;      // {igra_id, tip_igre, naziv_runde}
let podaci = null;            // definicija aktivne igre (sa rešenjima, samo za voditelja)

// Ko Zna Zna
const kzz = {
    izabrano: 0,          // tab koji voditelj gleda
    naEkranu: null,       // pitanje koje je server prikazao
    prikazani: new Set(),
    buzzer: false,
    zavrseno: false,
    red: [],
    zavrsenaPitanja: new Set(),
};

// Asocijacije
const asoc = { faza: null, otvorena: new Set(), resene: new Set(), konacno: false, glasovi: {} };

const $ = (id) => document.getElementById(id);

function el(tag, klasa, tekst) {
    const e = document.createElement(tag);
    if (klasa) e.className = klasa;
    if (tekst !== undefined) e.textContent = tekst;
    return e;
}

// ==========================================
// KOMUNIKACIJA
// ==========================================

function toast(poruka, tip = 'greska') {
    const t = el('div', `toast toast-${tip}`, poruka);
    t.setAttribute('role', tip === 'greska' ? 'alert' : 'status');
    $('toasts').appendChild(t);
    setTimeout(() => t.remove(), 4500);
}

function posalji(dogadjaj, podaciKomande = {}) {
    return new Promise((resolve) => {
        if (!socket.connected) {
            toast('Nema veze sa serverom.');
            resolve(null);
            return;
        }
        socket.timeout(6000).emit(dogadjaj, podaciKomande, (err, res) => {
            if (err) toast('Server nije potvrdio komandu. Proveri vezu.');
            else if (!res || !res.ok) toast((res && res.greska) || 'Komanda nije prihvaćena.');
            resolve(err || !res || !res.ok ? null : res);
        });
    });
}

socket.on('connect', () => {
    $('veza-status').textContent = '🟢 Povezan';
    $('veza-status').className = 'veza-status ok';
    posalji('join_kviz', { kviz_id: kvizId, uloga: 'voditelj' });
});

socket.on('disconnect', () => {
    $('veza-status').textContent = '🔴 Veza prekinuta — ponovno povezivanje…';
    $('veza-status').className = 'veza-status prekid';
});

// ==========================================
// KVIZ (HTTP)
// ==========================================

function kvizAkcija(url, potvrda) {
    if (potvrda && !confirm(potvrda)) return;
    fetch(url, { method: 'POST', credentials: 'include' })
        .then((r) => r.json().then((data) => ({ ok: r.ok, data })))
        .then(({ ok, data }) => {
            if (ok && data.success) location.reload();
            else toast('Greška: ' + (data.error || 'Nepoznata greška'));
        })
        .catch(() => toast('Greška u komunikaciji sa serverom.'));
}

function pokreniKviz() {
    kvizAkcija(`/api/pokreni_kviz/${kvizId}`);
}

function zaustaviKviz() {
    kvizAkcija(`/api/zaustavi_kviz/${kvizId}`,
        'Pauzirati kviz?\n\nIgrači i monitor prikazuju pauzu. Bodovi i stanje runde ostaju, a kviz nastavljaš dugmetom „Pokreni kviz”.');
}

function restartujKviz() {
    kvizAkcija(`/api/restartuj_kviz/${kvizId}`,
        'RESETOVATI kviz?\n\nTrajno se brišu svi igrači, njihovi bodovi i odgovori. Igrači moraju ponovo da se prijave. Ovo se ne može poništiti.');
}

socket.on('kviz_restartovan', () => location.reload());

function kopiraj(id) {
    const tekst = $(id).textContent.trim();
    navigator.clipboard.writeText(tekst)
        .then(() => toast('Link je kopiran.', 'info'))
        .catch(() => toast('Kopiranje nije uspelo — označi link ručno.'));
}

// ==========================================
// IGRAČI I BODOVI
// ==========================================

socket.on('bodovi_update', (data) => {
    const lista = $('igraci-mini-lista');
    lista.replaceChildren();
    data.igraci.forEach((igrac, i) => {
        lista.appendChild(el('div', 'igrac-chip', `${i + 1}. ${igrac.ime}: ${igrac.poeni}`));
    });
    $('broj-igraca').textContent = data.igraci.length;
});

function prikaziBodove() {
    posalji('prikazi_bodove').then((res) => { if (res) prikaziNazad(true); });
}

function prikaziPrijavu() {
    posalji('prikazi_prijavu').then((res) => { if (res) prikaziNazad(true); });
}

function prikaziPravila(tipIgre) {
    posalji('prikazi_pravila', { tip_igre: tipIgre }).then((res) => { if (res) prikaziNazad(true); });
}

function prikaziNazad(vidljivo) {
    document.querySelectorAll('.btn-vrati').forEach((b) => b.classList.toggle('hidden', !vidljivo));
}

function vratiSeUIgru() {
    posalji('vrati_prikaz').then((res) => { if (res) prikaziNazad(false); });
}

// ==========================================
// RUNDE
// ==========================================

function pokreniIgru(igraId) {
    if (trenutnaIgra && trenutnaIgra.igra_id !== igraId &&
        !confirm('Druga runda je u toku. Prekinuti je i pokrenuti izabranu?')) return;
    posalji('pokreni_igru', { igra_id: igraId });
}

function zaustaviIgru() {
    if (!trenutnaIgra) return;
    if (!confirm('Završiti ovu rundu? Igrači se vraćaju na čekanje, a bodovi ostaju.')) return;
    posalji('zaustavi_igru', { igra_id: trenutnaIgra.igra_id });
}

socket.on('igra_pokrenuta', (data) => {
    trenutnaIgra = data;
    const igra = kvizData.find((i) => i.id === data.igra_id);
    podaci = igra ? JSON.parse(igra.podaci_json) : null;
    prikaziNazad(false);

    document.querySelectorAll('.igra-nav-item').forEach((item) => {
        const aktivna = parseInt(item.dataset.igraId, 10) === data.igra_id;
        item.classList.toggle('active', aktivna);
        item.setAttribute('aria-current', aktivna ? 'true' : 'false');
    });
    $('default-view').classList.add('hidden');
    $('ko-zna-zna-view').classList.toggle('hidden', data.tip_igre !== 'ko_zna_zna');
    $('asocijacije-view').classList.toggle('hidden', data.tip_igre !== 'asocijacije');

    if (data.tip_igre === 'ko_zna_zna') {
        $('kzz-naziv').textContent = data.naziv_runde;
        Object.assign(kzz, { izabrano: 0, naEkranu: null, buzzer: false, zavrseno: false, red: [] });
        kzz.prikazani.clear();
        kzz.zavrsenaPitanja.clear();
        napraviTabove();
        renderKzz();
    } else {
        $('asoc-naziv').textContent = data.naziv_runde;
        Object.assign(asoc, { faza: null, konacno: false, glasovi: {} });
        asoc.otvorena.clear();
        asoc.resene.clear();
        $('asoc-odgovori').replaceChildren();
        renderAsoc();
        // Nova runda odmah otvara glasanje; obnova posle reload-a zadržava fazu sa servera.
        if (!data.obnova) posalji('asocijacije_glasanje_start', { igra_id: data.igra_id });
    }
});

socket.on('igra_zaustavljena', () => {
    trenutnaIgra = null;
    podaci = null;
    $('default-view').classList.remove('hidden');
    $('ko-zna-zna-view').classList.add('hidden');
    $('asocijacije-view').classList.add('hidden');
    document.querySelectorAll('.igra-nav-item').forEach((item) => {
        item.classList.remove('active');
        item.setAttribute('aria-current', 'false');
    });
});

// ==========================================
// KO ZNA ZNA
// ==========================================

function napraviTabove() {
    const tabs = $('pitanja-tabs');
    tabs.replaceChildren();
    podaci.pitanja.forEach((_, index) => {
        const tab = el('button', 'pitanje-tab', String(index + 1));
        tab.type = 'button';
        tab.setAttribute('aria-label', `Pitanje ${index + 1}`);
        tab.onclick = () => { kzz.izabrano = index; renderKzz(); };
        tabs.appendChild(tab);
    });
}

function renderKzz() {
    if (!podaci) return;
    const i = kzz.izabrano;
    const pitanje = podaci.pitanja[i];
    const naEkranu = kzz.naEkranu === i;

    document.querySelectorAll('.pitanje-tab').forEach((tab, idx) => {
        tab.classList.toggle('active', idx === i);
        tab.classList.toggle('na-ekranu', idx === kzz.naEkranu && !kzz.zavrseno);
        tab.classList.toggle('done', kzz.zavrsenaPitanja.has(idx));
    });

    let stanje = 'nije prikazano';
    if (naEkranu) stanje = kzz.zavrseno ? 'završeno' : (kzz.buzzer ? 'odgovaranje u toku' : 'na ekranu');
    else if (kzz.zavrsenaPitanja.has(i)) stanje = 'završeno ranije';
    $('pitanje-broj').textContent = `Pitanje ${i + 1} od ${podaci.pitanja.length} · ${stanje}`;
    $('pitanje-tekst-display').textContent = pitanje.tekst;

    const odgovori = $('odgovori-btns');
    odgovori.replaceChildren();
    pitanje.odgovori.forEach((odg, idx) => {
        const btn = el('button', 'odgovor-btn');
        btn.type = 'button';
        btn.appendChild(el('strong', '', `${idx + 1}. `));
        btn.appendChild(document.createTextNode(odg));
        if (idx === pitanje.tacan) {
            btn.classList.add('tacan-odgovor');
            btn.appendChild(el('span', 'tacan-marker', ' ★ TAČAN'));
        }
        const prikazan = naEkranu && kzz.prikazani.has(idx);
        btn.classList.toggle('shown', prikazan);
        btn.disabled = !naEkranu || prikazan || kzz.zavrseno;
        btn.title = naEkranu ? '' : 'Najpre prikaži ovo pitanje na ekranu';
        btn.onclick = () => posalji('prikazi_odgovor', {
            igra_id: trenutnaIgra.igra_id, pitanje_index: i, odgovor_index: idx,
        });
        odgovori.appendChild(btn);
    });

    const btnPitanje = $('btn-prikazi-pitanje');
    btnPitanje.disabled = naEkranu && !kzz.zavrseno;
    btnPitanje.textContent = naEkranu && !kzz.zavrseno ? '📺 Na ekranu' : `📺 Prikaži pitanje ${i + 1}`;
    $('btn-start').disabled = !naEkranu || kzz.buzzer || kzz.zavrseno;
    $('btn-start').textContent = naEkranu && kzz.buzzer ? '▶️ Odgovaranje u toku' : '▶️ START';
    $('btn-zatvori').disabled = !naEkranu || kzz.zavrseno;
    $('btn-sledece').disabled = i + 1 >= podaci.pitanja.length;

    renderRed();
}

function renderRed() {
    const lista = $('buzzer-lista');
    lista.replaceChildren();
    if (kzz.izabrano !== kzz.naEkranu) {
        lista.appendChild(el('div', 'prazno', 'Ovo pitanje nije na ekranu.'));
        return;
    }
    if (kzz.red.length === 0) {
        lista.appendChild(el('div', 'prazno', kzz.buzzer ? 'Čekanje na odgovore…' : 'Čeka se START…'));
        return;
    }
    const naRedu = kzz.zavrseno ? null : kzz.red.find((u) => u.status === 'ceka');
    kzz.red.forEach((unos) => {
        const item = el('div', 'buzzer-item');
        if (unos === naRedu) item.classList.add('na-redu');
        if (unos.status !== 'ceka') item.classList.add('ocenjen');

        const info = el('div', 'buzzer-info');
        info.appendChild(el('span', 'buzzer-rank', String(unos.redosled)));
        info.appendChild(el('span', '', unos.ime));
        item.appendChild(info);

        const akcije = el('div', 'buzzer-actions');
        if (unos === naRedu) {
            const da = el('button', 'btn-correct', '✓ Tačno');
            da.type = 'button';
            da.onclick = () => validiraj(unos.igrac_id, true, akcije);
            const ne = el('button', 'btn-wrong', '✗ Netačno');
            ne.type = 'button';
            ne.onclick = () => validiraj(unos.igrac_id, false, akcije);
            akcije.append(da, ne);
        } else {
            const oznake = { tacan: '✓ Tačno', netacan: '✗ Netačno', preskocen: '— Zatvoreno', ceka: 'čeka' };
            akcije.appendChild(el('span', `status-${unos.status}`, oznake[unos.status] || unos.status));
        }
        item.appendChild(akcije);
        lista.appendChild(item);
    });
}

function validiraj(igracId, tacan, akcije) {
    akcije.querySelectorAll('button').forEach((b) => { b.disabled = true; });
    posalji('validacija_odgovora', { igra_id: trenutnaIgra.igra_id, igrac_id: igracId, tacan })
        .then((res) => { if (!res) renderRed(); });
}

function prikaziPitanjeNaEkran() {
    posalji('prikazi_pitanje', { igra_id: trenutnaIgra.igra_id, pitanje_index: kzz.izabrano });
}

function startOdgovaranje() {
    posalji('start_odgovaranje', { igra_id: trenutnaIgra.igra_id });
}

function zatvoriPitanje() {
    if (!confirm('Zatvoriti pitanje bez tačnog odgovora? Tačan odgovor se prikazuje na monitoru.')) return;
    posalji('zatvori_pitanje', { igra_id: trenutnaIgra.igra_id });
}

function sledecePitanje() {
    if (kzz.izabrano + 1 < podaci.pitanja.length) {
        kzz.izabrano += 1;
        renderKzz();
    }
}

function prikaziNazivIgre() {
    posalji('prikazi_naziv_igre', { igra_id: trenutnaIgra.igra_id }).then((res) => {
        if (res) prikaziNazad(false);
    });
}

socket.on('voditelj_kzz_stanje', (data) => {
    kzz.naEkranu = data.pitanje_index;
    kzz.prikazani = new Set(data.prikazani);
    kzz.buzzer = data.buzzer_otvoren;
    kzz.zavrseno = data.pitanje_zavrseno;
    kzz.red = [];
    if (data.pitanje_index !== null) {
        kzz.izabrano = data.pitanje_index;
        if (data.pitanje_zavrseno) kzz.zavrsenaPitanja.add(data.pitanje_index);
    }
    renderKzz();
});

socket.on('ko_zna_zna_pitanje', (data) => {
    Object.assign(kzz, { naEkranu: data.pitanje_index, izabrano: data.pitanje_index,
        buzzer: false, zavrseno: false, red: [] });
    kzz.prikazani.clear();
    prikaziNazad(false);
    renderKzz();
});

socket.on('ko_zna_zna_odgovor', (data) => {
    kzz.prikazani.add(data.odgovor_index);
    renderKzz();
});

socket.on('ko_zna_zna_start', () => {
    kzz.buzzer = true;
    renderKzz();
});

socket.on('igrac_kliknuo', (data) => {
    const postojeci = kzz.red.findIndex((u) => u.igrac_id === data.igrac_id);
    if (postojeci >= 0) kzz.red[postojeci] = data;
    else kzz.red.push(data);
    kzz.red.sort((a, b) => a.redosled - b.redosled);
    renderRed();
});

socket.on('validacija_odgovora', (data) => {
    const unos = kzz.red.find((u) => u.igrac_id === data.igrac_id && u.status === 'ceka');
    if (unos) unos.status = data.tacan ? 'tacan' : 'netacan';
    if (data.pitanje_zavrseno) {
        kzz.zavrseno = true;
        kzz.buzzer = false;
        kzz.zavrsenaPitanja.add(data.pitanje_index);
    }
    renderKzz();
});

socket.on('pitanje_zatvoreno', (data) => {
    kzz.zavrseno = true;
    kzz.buzzer = false;
    kzz.zavrsenaPitanja.add(data.pitanje_index);
    kzz.red.forEach((u) => { if (u.status === 'ceka') u.status = 'preskocen'; });
    renderKzz();
});

// ==========================================
// ASOCIJACIJE
// ==========================================

function renderAsoc() {
    $('btn-glasanje').classList.toggle('active', asoc.faza === 'glasanje');
    $('btn-pogodjanje').classList.toggle('active', asoc.faza === 'pogadjanje');
    $('btn-glasanje').disabled = asoc.konacno;
    $('btn-pogodjanje').disabled = asoc.konacno;
    const faze = { glasanje: '🗳️ Glasanje je otvoreno', pogadjanje: '🎯 Pogađanje je otvoreno', zavrseno: '🏆 Asocijacija je rešena' };
    $('asoc-faza').textContent = faze[asoc.faza] || 'Faza nije pokrenuta';

    const grid = $('polja-grid');
    grid.replaceChildren();
    ['A', 'B', 'C', 'D'].forEach((kolona) => {
        const kol = el('div', 'polja-kolona');
        for (let i = 1; i <= 4; i += 1) {
            const polje = `${kolona}${i}`;
            const btn = el('button', 'polje-btn');
            btn.type = 'button';
            const otvoreno = asoc.otvorena.has(polje) || asoc.resene.has(kolona) || asoc.konacno;
            btn.appendChild(el('strong', '', polje));
            if (podaci) btn.appendChild(el('span', 'polje-tekst', podaci.polja[polje]));
            btn.classList.toggle('otvoreno', otvoreno);
            btn.disabled = otvoreno;
            btn.onclick = () => otvoriPolje(polje);
            kol.appendChild(btn);
        }
        const resenje = el('div', 'kolona-resenje-voditelj', `${kolona}: ${podaci ? podaci.kolone[kolona] : ''}`);
        resenje.classList.toggle('reseno', asoc.resene.has(kolona) || asoc.konacno);
        kol.appendChild(resenje);
        grid.appendChild(kol);
    });
    const konacno = $('asoc-konacno');
    konacno.textContent = podaci ? `Konačno: ${podaci.konacno}` : '';
    konacno.classList.toggle('reseno', asoc.konacno);

    renderGlasove();
}

function renderGlasove() {
    const lista = $('glasovi-lista');
    lista.replaceChildren();
    const unosi = Object.entries(asoc.glasovi).filter(([polje]) => !asoc.otvorena.has(polje))
        .sort((a, b) => b[1] - a[1] || POLJA.indexOf(a[0]) - POLJA.indexOf(b[0]));
    if (unosi.length === 0) {
        lista.appendChild(el('div', 'prazno', asoc.faza === 'glasanje' ? 'Još nema glasova.' : 'Glasanje nije otvoreno.'));
        return;
    }
    const max = unosi[0][1];
    const lideri = unosi.filter(([, n]) => n === max).length;
    if (lideri > 1) lista.appendChild(el('div', 'izjednaceno', `Izjednačeno (${lideri} polja) — izaberi koje otvaraš.`));
    unosi.forEach(([polje, broj]) => {
        const red = el('div', 'glas-red');
        if (broj === max) red.classList.add('vodi');
        red.appendChild(el('span', 'glas-badge', `${polje}: ${broj} ${broj === 1 ? 'glas' : 'glasa'}`));
        const btn = el('button', 'btn-otvori', `Otvori ${polje}`);
        btn.type = 'button';
        btn.onclick = () => otvoriPolje(polje);
        red.appendChild(btn);
        lista.appendChild(red);
    });
}

function otvoriPolje(polje) {
    posalji('otvori_polje', { igra_id: trenutnaIgra.igra_id, polje });
}

function novoGlasanje() {
    posalji('asocijacije_glasanje_start', { igra_id: trenutnaIgra.igra_id });
}

function startPogodjanje() {
    posalji('asocijacije_pogodjanje_start', { igra_id: trenutnaIgra.igra_id });
}

socket.on('asoc_stanje', (data) => {
    asoc.faza = data.faza;
    asoc.otvorena = new Set(data.otvorena_polja);
    asoc.resene = new Set(data.pogodjena_kolone);
    asoc.konacno = data.konacno_pogodeno;
    renderAsoc();
});

socket.on('asocijacije_glasanje_start', () => {
    asoc.faza = 'glasanje';
    asoc.glasovi = {};
    renderAsoc();
});

socket.on('asocijacije_pogodjanje_start', () => {
    asoc.faza = 'pogadjanje';
    renderAsoc();
});

socket.on('glasovi_update', (data) => {
    asoc.glasovi = data.glasovi || {};
    renderGlasove();
});

socket.on('polje_otvoreno', (data) => {
    asoc.otvorena.add(data.polje);
    renderAsoc();
});

socket.on('kolona_pogodjena', (data) => {
    asoc.resene.add(data.kolona);
    (data.sva_polja || []).forEach((p) => asoc.otvorena.add(p.polje));
    renderAsoc();
});

socket.on('konacno_pogodjena', () => {
    asoc.konacno = true;
    asoc.faza = 'zavrseno';
    POLJA.forEach((p) => asoc.otvorena.add(p));
    ['A', 'B', 'C', 'D'].forEach((k) => asoc.resene.add(k));
    renderAsoc();
});

socket.on('odgovor_asocijacija_rezultat', (data) => {
    const container = $('asoc-odgovori');
    const item = el('div', 'odg-item ' + (data.tacan ? 'tacan' : (data.kasno ? 'kasno' : 'netacan')));
    const kolona = data.kolona === 'KONACNO' ? 'Konačno' : data.kolona;
    item.appendChild(document.createTextNode(`${data.tacan ? '✓' : (data.kasno ? '⏱' : '✗')} `));
    item.appendChild(el('strong', '', data.ime));
    item.appendChild(document.createTextNode(` — ${kolona}: „${data.odgovor}”${data.tacan ? ` (+${data.poeni})` : ''}${data.kasno ? ' (kasno)' : ''}`));
    container.insertBefore(item, container.firstChild);
});
