// ==========================================
// IGRAČ - mobilni interfejs
// Server je izvor stanja: svaka akcija čeka ACK, a faza dolazi iz događaja.
// ==========================================

const socket = io();

let trenutnaIgraId = null;
let trenutniTip = null;
let trenutnoPitanje = null;
let izabranaKolona = null;
let glasaoZaPolje = null;
let konacnoReseno = false;
const otvorenaPolja = new Set();
const reseneKolone = new Set();

const $ = (id) => document.getElementById(id);

// ---------- Pomoćne ----------

function posalji(dogadjaj, podaci, timeoutMs = 6000) {
    return new Promise((resolve, reject) => {
        if (!socket.connected) {
            reject(new Error('Nema veze sa serverom. Sačekaj ponovno povezivanje.'));
            return;
        }
        socket.timeout(timeoutMs).emit(dogadjaj, podaci, (err, res) => {
            if (err) reject(new Error('Server nije potvrdio prijem. Proveri vezu i pokušaj ponovo.'));
            else if (res && res.ok) resolve(res);
            else reject(new Error((res && res.greska) || 'Akcija nije prihvaćena.'));
        });
    });
}

function status(elementId, tekst, tip = '') {
    const el = $(elementId);
    if (!el) return;
    if (!tekst) {
        el.textContent = '';
        el.className = el.dataset.base || el.className.split(' ')[0];
        el.classList.add('hidden');
        return;
    }
    el.dataset.base = el.dataset.base || el.className.split(' ')[0];
    el.textContent = tekst;
    el.className = `${el.dataset.base} ${tip}`.trim();
}

function prikaziSekciju(naziv) {
    $('status-poruka').classList.toggle('hidden', naziv !== 'cekanje');
    $('ko-zna-zna-ui').classList.toggle('hidden', naziv !== 'ko_zna_zna');
    $('asocijacije-ui').classList.toggle('hidden', naziv !== 'asocijacije');
}

function cekanje(tekst, ikona = '⏳') {
    $('status-ikona').textContent = ikona;
    $('status-tekst').textContent = tekst;
    prikaziSekciju('cekanje');
}

function azurirajPoene(noviPoeni) {
    const el = $('poeni');
    if (!el || noviPoeni === undefined || noviPoeni === null) return;
    if (el.textContent === String(noviPoeni)) return;
    el.textContent = noviPoeni;
    el.classList.remove('poeni-promena');
    void el.offsetWidth;
    el.classList.add('poeni-promena');
}

function postaviVezu(stanje, tekst) {
    const el = $('veza-status');
    el.className = `veza-status ${stanje}`;
    el.textContent = tekst;
}

// ---------- Veza ----------

socket.on('connect', () => {
    postaviVezu('ok', 'Povezan');
    posalji('join_kviz', { kviz_id: kvizId, uloga: 'igrac' })
        .then((res) => {
            if (!res.aktivan) cekanje('Kviz je pauziran. Sačekaj da voditelj nastavi.', '⏸️');
        })
        .catch((e) => postaviVezu('greska', e.message));
});

socket.on('disconnect', () => postaviVezu('prekid', 'Veza prekinuta — ponovno povezivanje…'));
socket.io.on('reconnect_attempt', () => postaviVezu('prekid', 'Ponovno povezivanje…'));

socket.on('sesija_nevazeca', () => {
    window.location.href = '/igrac/login?poruka=' + encodeURIComponent('Sesija je istekla. Prijavi se ponovo.');
});

socket.on('moji_poeni', (data) => azurirajPoene(data.poeni));

socket.on('bodovna_tabela', (data) => {
    const ja = (data.igraci || []).find((i) => i.id === igracId);
    if (ja) azurirajPoene(ja.poeni);
});

// ---------- Životni ciklus kviza ----------

socket.on('kviz_pokrenut', (data) => {
    if (data.kviz_id !== kvizId) return;
    cekanje('Kviz je pokrenut! Čekaj da voditelj pokrene igru…', '✅');
    // Ponovni join vraća trenutnu rundu ako je bila u toku pre pauze.
    socket.emit('join_kviz', { kviz_id: kvizId, uloga: 'igrac' });
});

socket.on('kviz_zaustavljen', () => {
    cekanje('Kviz je pauziran. Sačekaj da voditelj nastavi.', '⏸️');
});

socket.on('kviz_restartovan', () => {
    cekanje('Kviz je resetovan. Prijavi se ponovo…', '🔄');
    setTimeout(() => {
        window.location.href = `/igrac/login?kviz=${kvizId}`;
    }, 2500);
});

socket.on('igra_pokrenuta', (data) => {
    trenutnaIgraId = data.igra_id;
    trenutniTip = data.tip_igre;
    $('runda-naziv').textContent = data.naziv_runde || '';

    if (data.tip_igre === 'ko_zna_zna') {
        trenutnoPitanje = null;
        $('pitanje-tekst').textContent = 'Čekaj pitanje…';
        $('odgovori-btn').classList.add('hidden');
        status('odgovor-status', '');
        prikaziSekciju('ko_zna_zna');
    } else if (data.tip_igre === 'asocijacije') {
        otvorenaPolja.clear();
        reseneKolone.clear();
        konacnoReseno = false;
        glasaoZaPolje = null;
        izabranaKolona = null;
        $('glasanje-ui').classList.add('hidden');
        $('pogodjanje-ui').classList.add('hidden');
        status('asoc-faza', 'Čekaj da voditelj otvori glasanje…', 'waiting');
        osveziPolja();
        osveziKolone();
        prikaziSekciju('asocijacije');
    }
});

socket.on('igra_zaustavljena', () => {
    trenutnaIgraId = null;
    trenutniTip = null;
    cekanje('Runda je završena. Čekaj sledeću igru…', '🏁');
});

// ---------- Ko Zna Zna ----------

socket.on('ko_zna_zna_pitanje', (data) => {
    trenutnoPitanje = data.pitanje_index;
    $('pitanje-tekst').textContent = data.tekst;
    const btn = $('odgovori-btn');
    btn.classList.add('hidden');
    btn.disabled = false;
    status('odgovor-status', 'Pročitaj pitanje. Dugme se pojavljuje kad voditelj pritisne START.', 'waiting');
});

socket.on('ko_zna_zna_start', () => {
    const btn = $('odgovori-btn');
    btn.disabled = false;
    btn.classList.remove('hidden');
    status('odgovor-status', '');
    btn.focus();
});

socket.on('odgovor_primljen', (data) => {
    $('odgovori-btn').classList.add('hidden');
    status('odgovor-status', `✓ Prijavljen si — ${data.redosled}. u redu.`, 'waiting');
});

function odgovori() {
    const btn = $('odgovori-btn');
    if (btn.disabled) return;
    btn.disabled = true;
    status('odgovor-status', '⏳ Šaljem…', 'waiting');
    posalji('igrac_odgovorio', { igra_id: trenutnaIgraId, pitanje_index: trenutnoPitanje })
        .then((res) => {
            btn.classList.add('hidden');
            status('odgovor-status', `✓ Primljeno! Ti si ${res.redosled}. u redu.`, 'waiting');
        })
        .catch((e) => {
            btn.disabled = false;
            status('odgovor-status', e.message, 'error');
        });
}

socket.on('validacija_odgovora', (data) => {
    if (data.pitanje_zavrseno) $('odgovori-btn').classList.add('hidden');

    if (data.igrac_id === igracId) {
        azurirajPoene(data.ukupno_poena);
        if (data.tacan) status('odgovor-status', `✓ Tačno! +${data.poeni} poena`, 'success');
        else status('odgovor-status', `✗ Netačno! ${data.poeni} poena`, 'error');
    } else if (data.sledeci_igrac && data.sledeci_igrac.igrac_id === igracId) {
        status('odgovor-status', '🎤 Ti si na redu! Odgovori naglas.', 'success');
    } else if (data.tacan) {
        status('odgovor-status', `Pitanje je završeno — ${data.ime} je odgovorio tačno.`, '');
    }
});

socket.on('pitanje_zatvoreno', (data) => {
    $('odgovori-btn').classList.add('hidden');
    status('odgovor-status', `Pitanje je zatvoreno. Tačan odgovor: ${data.odgovor_tekst}`, '');
});

// ---------- Asocijacije ----------

function osveziPolja() {
    document.querySelectorAll('.polje-btn').forEach((btn) => {
        const polje = btn.dataset.polje;
        const otvoreno = otvorenaPolja.has(polje) || reseneKolone.has(polje[0]) || konacnoReseno;
        btn.classList.toggle('opened', otvoreno);
        btn.classList.toggle('selected', polje === glasaoZaPolje);
        btn.disabled = otvoreno || glasaoZaPolje !== null;
        btn.setAttribute('aria-label', otvoreno ? `${polje}, već otvoreno` : `Glasaj za ${polje}`);
    });
}

function osveziKolone() {
    document.querySelectorAll('.kolona-btn').forEach((btn) => {
        const kolona = btn.dataset.kolona;
        btn.classList.remove('locked', 'solved', 'selected');
        let razlog = '';
        if (kolona === 'KONACNO') {
            if (konacnoReseno) { btn.classList.add('solved'); razlog = 'rešeno'; }
            else if (reseneKolone.size === 0) { btn.classList.add('locked'); razlog = 'otključava se kad se reši bar jedna kolona'; }
        } else if (reseneKolone.has(kolona) || konacnoReseno) {
            btn.classList.add('solved'); razlog = 'rešena';
        } else if (![...otvorenaPolja].some((p) => p.startsWith(kolona))) {
            btn.classList.add('locked'); razlog = 'nema otvorenih polja';
        }
        btn.disabled = razlog !== '';
        if (kolona === izabranaKolona && !btn.disabled) btn.classList.add('selected');
        const naziv = kolona === 'KONACNO' ? 'Konačno rešenje' : `Kolona ${kolona}`;
        btn.setAttribute('aria-label', razlog ? `${naziv}, ${razlog}` : naziv);
        btn.title = razlog;
    });
    if (izabranaKolona) {
        const btn = document.querySelector(`.kolona-btn[data-kolona="${izabranaKolona}"]`);
        if (!btn || btn.disabled) zatvoriFormu();
    }
}

function zatvoriFormu() {
    izabranaKolona = null;
    $('odgovor-forma').classList.add('hidden');
    $('odgovor-input').value = '';
    document.querySelectorAll('.kolona-btn').forEach((b) => b.classList.remove('selected'));
}

socket.on('asocijacije_glasanje_start', (data) => {
    glasaoZaPolje = (data && data.moj_glas) || null;
    $('glasanje-ui').classList.remove('hidden');
    $('pogodjanje-ui').classList.add('hidden');
    status('asoc-faza', '🗳️ Glasanje: izaberi polje koje želiš da se otvori.', 'waiting');
    status('glas-status', glasaoZaPolje ? `✓ Glas za ${glasaoZaPolje} je primljen.` : '', 'success');
    osveziPolja();
});

function glasajZaPolje(polje) {
    if (glasaoZaPolje) return;
    document.querySelectorAll('.polje-btn').forEach((b) => { b.disabled = true; });
    status('glas-status', `⏳ Šaljem glas za ${polje}…`, 'waiting');
    posalji('glas_za_polje', { igra_id: trenutnaIgraId, polje })
        .then(() => {
            glasaoZaPolje = polje;
            status('glas-status', `✓ Glas za ${polje} je primljen.`, 'success');
            osveziPolja();
        })
        .catch((e) => {
            status('glas-status', e.message, 'error');
            osveziPolja();
        });
}

socket.on('polje_otvoreno', (data) => {
    (data.otvorena_polja || [{ polje: data.polje }]).forEach((p) => otvorenaPolja.add(p.polje));
    glasaoZaPolje = null;
    if (!data.obnova) status('glas-status', `Otvoreno polje ${data.polje}.`, '');
    osveziPolja();
    osveziKolone();
});

socket.on('asocijacije_pogodjanje_start', () => {
    $('glasanje-ui').classList.add('hidden');
    $('pogodjanje-ui').classList.remove('hidden');
    status('asoc-faza', '🎯 Pogađanje: izaberi kolonu ili konačno rešenje.', 'waiting');
    zatvoriFormu();
    osveziKolone();
});

function izaberiKolonu(kolona) {
    izabranaKolona = kolona;
    osveziKolone();
    $('odgovor-label').textContent = kolona === 'KONACNO' ? 'Konačno rešenje' : `Rešenje kolone ${kolona}`;
    $('odgovor-forma').classList.remove('hidden');
    $('odgovor-input').focus();
}

function posaljiOdgovor(event) {
    if (event) event.preventDefault();
    const input = $('odgovor-input');
    const odgovor = input.value.trim();
    if (!izabranaKolona) {
        status('pogadjanje-status', 'Najpre izaberi kolonu.', 'error');
        return;
    }
    if (!odgovor) {
        status('pogadjanje-status', 'Unesi odgovor.', 'error');
        input.focus();
        return;
    }
    const submit = $('odgovor-submit');
    submit.disabled = true;
    const kolona = izabranaKolona;
    status('pogadjanje-status', '⏳ Šaljem odgovor…', 'waiting');

    posalji('odgovor_asocijacija', { igra_id: trenutnaIgraId, kolona, odgovor })
        .then((res) => {
            azurirajPoene(res.ukupno_poena);
            const naziv = kolona === 'KONACNO' ? 'Konačno rešenje' : `Kolona ${kolona}`;
            if (res.tacan) status('pogadjanje-status', `✓ Tačno! ${naziv}: +${res.poeni} poena`, 'success');
            else if (res.kasno) status('pogadjanje-status', '⏱️ Tačno, ali neko je bio brži.', 'warning');
            else status('pogadjanje-status', `✗ Netačno: „${res.odgovor}”`, 'error');
            input.value = '';
            if (res.tacan) zatvoriFormu();
            else input.focus();
        })
        .catch((e) => status('pogadjanje-status', e.message, 'error'))
        .finally(() => { submit.disabled = false; });
}

socket.on('kolona_pogodjena', (data) => {
    reseneKolone.add(data.kolona);
    (data.sva_polja || []).forEach((p) => otvorenaPolja.add(p.polje));
    if (!data.obnova && data.igrac_id !== igracId) {
        status('glas-status', `${data.ime} je rešio kolonu ${data.kolona}: ${data.resenje}`, '');
    }
    osveziPolja();
    osveziKolone();
});

socket.on('konacno_pogodjena', (data) => {
    konacnoReseno = true;
    (data.sva_polja || []).forEach((p) => otvorenaPolja.add(p.polje));
    ['A', 'B', 'C', 'D'].forEach((k) => reseneKolone.add(k));
    zatvoriFormu();
    osveziPolja();
    osveziKolone();
    $('glasanje-ui').classList.add('hidden');
    $('pogodjanje-ui').classList.remove('hidden');
    if (data.igrac_id === igracId) {
        azurirajPoene(data.ukupno_poena);
        status('pogadjanje-status', `🏆 Tačno! Konačno rešenje! +${data.poeni} poena`, 'success');
    } else if (data.ime) {
        status('pogadjanje-status', `🏆 ${data.ime} je pogodio konačno rešenje: ${data.resenje}`, '');
    } else {
        status('pogadjanje-status', `Asocijacija je rešena: ${data.resenje}`, '');
    }
    status('asoc-faza', 'Runda je rešena. Čekaj sledeću igru…', '');
});
