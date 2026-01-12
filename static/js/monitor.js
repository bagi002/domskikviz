// ==========================================
// DOMSKI KVIZ - MONITOR JavaScript
// ==========================================

const socket = io();
let trenutniKvizId = null;
let trenutnaIgraInfo = null;
let autoNazivTimeout = null;

// ==========================================
// FULLSCREEN FUNKCIONALNOST
// ==========================================

function toggleFullscreen() {
    const icon = document.getElementById('fullscreen-icon');
    
    if (!document.fullscreenElement) {
        document.documentElement.requestFullscreen().then(() => {
            icon.textContent = '⛶';
        }).catch(err => {
            console.log('Fullscreen error:', err);
        });
    } else {
        document.exitFullscreen().then(() => {
            icon.textContent = '⛶';
        });
    }
}

document.addEventListener('fullscreenchange', () => {
    const icon = document.getElementById('fullscreen-icon');
    if (document.fullscreenElement) {
        icon.textContent = '⛶';
    } else {
        icon.textContent = '⛶';
    }
});

// Elementi
const pocetniEkran = document.getElementById('pocetni-ekran');
const kvizCekanje = document.getElementById('kviz-cekanje');
const glavniPrikaz = document.getElementById('glavni-prikaz');

// ==========================================
// KONEKTOVANJE
// ==========================================

socket.on('connect', () => {
    console.log('MONITOR: Povezan na WebSocket');
    
    if (kvizId) {
        trenutniKvizId = kvizId;
        socket.emit('join_kviz', { kviz_id: kvizId });
        console.log('MONITOR: Joinao kviz', kvizId);
        prikaziKvizCekanje();
    } else {
        prikaziPocetniEkran();
        proveraAktivnogKviza();
    }
});

// Periodično proveravaj da li ima aktivan kviz
function proveraAktivnogKviza() {
    fetch('/api/aktivni_kviz')
        .then(response => response.json())
        .then(data => {
            if (data.kviz_id && data.kviz_id !== trenutniKvizId) {
                console.log('MONITOR: Pronađen aktivan kviz:', data.kviz_id);
                trenutniKvizId = data.kviz_id;
                kvizId = data.kviz_id;
                kvizNaziv = data.naziv;
                socket.emit('join_kviz', { kviz_id: data.kviz_id });
                document.getElementById('naziv-kviza-veliki').textContent = data.naziv;
                prikaziKvizCekanje();
            }
        })
        .catch(err => console.log('Greška:', err));
}

// Proveravaj svakih 3 sekunde ako nema kviza
setInterval(() => {
    if (!trenutniKvizId) {
        proveraAktivnogKviza();
    }
}, 3000);

// ==========================================
// PRIKAZI EKRANA
// ==========================================

function prikaziPocetniEkran() {
    pocetniEkran.classList.remove('hidden');
    kvizCekanje.classList.add('hidden');
    glavniPrikaz.classList.add('hidden');
}

function prikaziKvizCekanje() {
    pocetniEkran.classList.add('hidden');
    kvizCekanje.classList.remove('hidden');
    glavniPrikaz.classList.add('hidden');
}

function prikaziGlavniPrikaz() {
    pocetniEkran.classList.add('hidden');
    kvizCekanje.classList.add('hidden');
    glavniPrikaz.classList.remove('hidden');
}

function sakrijSveGameContent() {
    document.getElementById('ko-zna-zna-prikaz').classList.add('hidden');
    document.getElementById('asocijacije-prikaz').classList.add('hidden');
    document.getElementById('bodovna-tabela-prikaz').classList.add('hidden');
    const pravilaPrikaz = document.getElementById('pravila-prikaz');
    if (pravilaPrikaz) pravilaPrikaz.classList.add('hidden');
}

// ==========================================
// KVIZ POKRENUT
// ==========================================

socket.on('kviz_pokrenut', (data) => {
    console.log('MONITOR: Kviz pokrenut', data);
    
    // Joini room za ovaj kviz ako još nije
    if (data.kviz_id && data.kviz_id !== trenutniKvizId) {
        trenutniKvizId = data.kviz_id;
        kvizId = data.kviz_id;
        socket.emit('join_kviz', { kviz_id: data.kviz_id });
        console.log('MONITOR: Joinovao room za kviz', data.kviz_id);
    }
    
    kvizNaziv = data.naziv;
    document.getElementById('naziv-kviza-veliki').textContent = data.naziv;
    document.getElementById('kviz-naziv-header').textContent = data.naziv;
    prikaziKvizCekanje();
});

// ==========================================
// PRAVILA IGRE
// ==========================================

socket.on('prikazi_pravila', (data) => {
    console.log('MONITOR: Prikazujem pravila za', data.tip_igre);
    
    prikaziGlavniPrikaz();
    sakrijSveGameContent();
    
    const pravilaPrikaz = document.getElementById('pravila-prikaz');
    if (!pravilaPrikaz) return;
    
    pravilaPrikaz.classList.remove('hidden');
    
    const pravilaNaslov = document.getElementById('pravila-naslov');
    const pravilaTekst = document.getElementById('pravila-tekst');
    
    if (data.tip_igre === 'ko_zna_zna') {
        pravilaNaslov.textContent = '❓ KO ZNA ZNA - Pravila';
        pravilaTekst.innerHTML = `
            <div class="pravilo">
                <span class="pravilo-icon">📺</span>
                <p>Voditelj prikazuje pitanje na ekranu</p>
            </div>
            <div class="pravilo">
                <span class="pravilo-icon">🔢</span>
                <p>Zatim se prikazuju 4 ponuđena odgovora</p>
            </div>
            <div class="pravilo">
                <span class="pravilo-icon">🖐️</span>
                <p>Kada voditelj kaže START, pritisnite dugme ODGOVORI na telefonu</p>
            </div>
            <div class="pravilo">
                <span class="pravilo-icon">⏱️</span>
                <p>Ko prvi pritisne, prvi odgovara naglas</p>
            </div>
            <div class="pravilo">
                <span class="pravilo-icon">✅</span>
                <p>Tačan odgovor: <strong>+10 poena</strong></p>
            </div>
            <div class="pravilo">
                <span class="pravilo-icon">❌</span>
                <p>Netačan odgovor: <strong>-5 poena</strong>, sledeći igrač pokušava</p>
            </div>
        `;
    } else if (data.tip_igre === 'asocijacije') {
        pravilaNaslov.textContent = '🔗 ASOCIJACIJE - Pravila';
        pravilaTekst.innerHTML = `
            <div class="pravilo">
                <span class="pravilo-icon">📋</span>
                <p>Tabla ima 4 kolone (A, B, C, D) sa po 4 polja</p>
            </div>
            <div class="pravilo">
                <span class="pravilo-icon">🗳️</span>
                <p><strong>GLASANJE:</strong> Izaberite polje koje želite da otvorite</p>
            </div>
            <div class="pravilo">
                <span class="pravilo-icon">👁️</span>
                <p>Polje sa najviše glasova se otvara</p>
            </div>
            <div class="pravilo">
                <span class="pravilo-icon">💡</span>
                <p><strong>POGAĐANJE:</strong> Izaberite kolonu i unesite rešenje</p>
            </div>
            <div class="pravilo-bodovi">
                <h4>Bodovanje po koloni:</h4>
                <ul>
                    <li>1 otvoreno polje = <strong>6 poena</strong></li>
                    <li>2 otvorena polja = <strong>5 poena</strong></li>
                    <li>3 otvorena polja = <strong>4 poena</strong></li>
                    <li>4 otvorena polja = <strong>3 poena</strong></li>
                </ul>
            </div>
            <div class="pravilo">
                <span class="pravilo-icon">⭐</span>
                <p><strong>KONAČNO rešenje:</strong> Dupli poeni!</p>
            </div>
        `;
    }
});

// ==========================================
// IGRA POKRENUTA
// ==========================================

socket.on('igra_pokrenuta', (data) => {
    console.log('MONITOR: Igra pokrenuta', data);
    trenutnaIgraInfo = data;
    
    // Postavi header
    document.getElementById('kviz-naziv-header').textContent = kvizNaziv || '';
    
    prikaziGlavniPrikaz();
    sakrijSveGameContent();
    
    if (data.tip_igre === 'ko_zna_zna') {
        const koZnaZnaPrikaz = document.getElementById('ko-zna-zna-prikaz');
        koZnaZnaPrikaz.classList.remove('hidden');
        
        // Prikaži naziv igre
        const nazivIgre = document.getElementById('naziv-igre');
        nazivIgre.textContent = data.naziv_runde || 'Ko Zna Zna';
        nazivIgre.classList.remove('hidden');
        
        document.getElementById('pitanje-tekst').classList.add('hidden');
        document.getElementById('odgovori-prikaz').innerHTML = '';
        
    } else if (data.tip_igre === 'asocijacije') {
        document.getElementById('asocijacije-prikaz').classList.remove('hidden');
        resetujAsocijacije();
    }
});

// ==========================================
// KO ZNA ZNA
// ==========================================

socket.on('ko_zna_zna_pitanje', (data) => {
    console.log('MONITOR: Pitanje primljeno', data);
    
    // Očisti timeout ako postoji
    if (autoNazivTimeout) {
        clearTimeout(autoNazivTimeout);
        autoNazivTimeout = null;
    }
    
    // Sakrij naziv igre, prikaži pitanje
    document.getElementById('naziv-igre').classList.add('hidden');
    
    const pitanjeElement = document.getElementById('pitanje-tekst');
    pitanjeElement.classList.remove('hidden');
    pitanjeElement.textContent = data.tekst;
    pitanjeElement.className = 'pitanje pitanje-animacija';
    
    document.getElementById('odgovori-prikaz').innerHTML = '';
});

socket.on('ko_zna_zna_odgovor', (data) => {
    console.log('MONITOR: Odgovor primljen', data);
    const container = document.getElementById('odgovori-prikaz');
    
    const odgovorDiv = document.createElement('div');
    odgovorDiv.className = 'odgovor-box odgovor-animacija';
    odgovorDiv.textContent = data.odgovor;
    container.appendChild(odgovorDiv);
});

socket.on('ko_zna_zna_start', () => {
    console.log('MONITOR: Start odgovaranja');
});

// ==========================================
// VALIDACIJA ODGOVORA
// ==========================================

socket.on('validacija_odgovora', (data) => {
    console.log('MONITOR: Validacija', data);
    
    if (data.tacan && data.odgovor_tekst) {
        const odgovoriContainer = document.getElementById('odgovori-prikaz');
        const odgovori = odgovoriContainer.querySelectorAll('.odgovor-box');
        
        // Pronađi tačan odgovor i prikaži ga zeleno
        odgovori.forEach(odgovorDiv => {
            if (odgovorDiv.textContent === data.odgovor_tekst) {
                odgovorDiv.classList.add('tacan');
            }
        });
        
        // Nakon 3 sekunde prikaži naziv igre
        if (autoNazivTimeout) clearTimeout(autoNazivTimeout);
        autoNazivTimeout = setTimeout(() => {
            prikaziNazivIgreNaEkranu();
        }, 3000);
    } else if (!data.tacan && !data.ima_sledeceg) {
        // Netačan odgovor i nema više igrača u redu - prikaži naziv igre
        if (autoNazivTimeout) clearTimeout(autoNazivTimeout);
        autoNazivTimeout = setTimeout(() => {
            prikaziNazivIgreNaEkranu();
        }, 2000);
    }
});

function prikaziNazivIgreNaEkranu() {
    const nazivIgre = document.getElementById('naziv-igre');
    const pitanjeElement = document.getElementById('pitanje-tekst');
    const odgovoriPrikaz = document.getElementById('odgovori-prikaz');
    
    // Animacija izlaza
    pitanjeElement.style.opacity = '0';
    pitanjeElement.style.transform = 'translateY(-30px)';
    odgovoriPrikaz.style.opacity = '0';
    
    setTimeout(() => {
        pitanjeElement.classList.add('hidden');
        pitanjeElement.style.opacity = '';
        pitanjeElement.style.transform = '';
        odgovoriPrikaz.innerHTML = '';
        odgovoriPrikaz.style.opacity = '';
        
        if (trenutnaIgraInfo) {
            nazivIgre.textContent = trenutnaIgraInfo.naziv_runde || 'Ko Zna Zna';
        }
        nazivIgre.classList.remove('hidden');
    }, 300);
}

// ==========================================
// PRIKAZI NAZIV IGRE (ručno od voditelja)
// ==========================================

socket.on('prikazi_naziv_igre', (data) => {
    console.log('MONITOR: Prikazi naziv igre', data);
    
    if (autoNazivTimeout) {
        clearTimeout(autoNazivTimeout);
        autoNazivTimeout = null;
    }
    
    if (data.naziv_runde) {
        trenutnaIgraInfo = { ...trenutnaIgraInfo, naziv_runde: data.naziv_runde };
    }
    
    prikaziNazivIgreNaEkranu();
});

// ==========================================
// ASOCIJACIJE
// ==========================================

function resetujAsocijacije() {
    // Resetuj polja
    const polja = document.querySelectorAll('.polje');
    polja.forEach(polje => {
        polje.textContent = '?';
        polje.classList.remove('otvoreno');
    });
    
    // Resetuj rešenja kolona
    ['A', 'B', 'C', 'D'].forEach(kolona => {
        const resenje = document.getElementById(`resenje-${kolona}`);
        if (resenje) {
            resenje.textContent = kolona;
            resenje.classList.remove('pogodjena');
        }
    });
    
    // Resetuj konačno rešenje
    const konacno = document.getElementById('konacno-resenje');
    if (konacno) {
        konacno.textContent = '?';
        konacno.classList.remove('pogodjena');
    }
}

socket.on('polje_otvoreno', (data) => {
    const poljeElement = document.getElementById(`polje-${data.polje}`);
    if (poljeElement) {
        poljeElement.textContent = data.tekst;
        poljeElement.classList.add('otvoreno');
    }
});

socket.on('kolona_pogodjena', (data) => {
    // Otvori sva polja kolone
    data.sva_polja.forEach(poljeData => {
        const poljeElement = document.getElementById(`polje-${poljeData.polje}`);
        if (poljeElement) {
            poljeElement.textContent = poljeData.tekst;
            poljeElement.classList.add('otvoreno');
        }
    });
    
    // Prikaži rešenje kolone
    if (data.kolona && data.resenje) {
        const resenjeElement = document.getElementById(`resenje-${data.kolona}`);
        if (resenjeElement) {
            resenjeElement.textContent = data.resenje;
            resenjeElement.classList.add('pogodjena');
        }
    }
});

socket.on('konacno_pogodjena', (data) => {
    console.log('MONITOR: Konačno pogođeno', data);
    
    // Otvori sva polja
    if (data.sva_polja) {
        data.sva_polja.forEach(poljeData => {
            const poljeElement = document.getElementById(`polje-${poljeData.polje}`);
            if (poljeElement) {
                poljeElement.textContent = poljeData.tekst;
                poljeElement.classList.add('otvoreno');
            }
        });
    }
    
    // Prikaži sva rešenja kolona
    if (data.sva_resenja) {
        ['A', 'B', 'C', 'D'].forEach(kolona => {
            const resenjeElement = document.getElementById(`resenje-${kolona}`);
            if (resenjeElement && data.sva_resenja[kolona]) {
                resenjeElement.textContent = data.sva_resenja[kolona];
                resenjeElement.classList.add('pogodjena');
            }
        });
    }
    
    // Prikaži konačno rešenje
    const konacno = document.getElementById('konacno-resenje');
    if (konacno && data.resenje) {
        konacno.textContent = data.resenje;
        konacno.classList.add('pogodjena');
    }
});

// ==========================================
// VRATI SE U IGRU IZ BODOVNE TABELE
// ==========================================

socket.on('vrati_asocijacije_prikaz', (data) => {
    console.log('MONITOR: Vraćam asocijacije prikaz', data);
    
    prikaziGlavniPrikaz();
    sakrijSveGameContent();
    document.getElementById('asocijacije-prikaz').classList.remove('hidden');
    
    // Resetuj prvo sve
    resetujAsocijacije();
    
    // Otvori polja koja su bila otvorena
    if (data.otvorena_polja) {
        data.otvorena_polja.forEach(p => {
            const poljeElement = document.getElementById(`polje-${p.polje}`);
            if (poljeElement) {
                poljeElement.textContent = p.tekst;
                poljeElement.classList.add('otvoreno');
            }
        });
    }
    
    // Prikaži pogođene kolone
    if (data.pogodjena_kolone && data.resenja) {
        data.pogodjena_kolone.forEach(kolona => {
            const resenjeElement = document.getElementById(`resenje-${kolona}`);
            if (resenjeElement && data.resenja[kolona]) {
                resenjeElement.textContent = data.resenja[kolona];
                resenjeElement.classList.add('pogodjena');
            }
        });
    }
});

// ==========================================
// BODOVNA TABELA
// ==========================================

socket.on('bodovna_tabela', (data) => {
    console.log('MONITOR: Bodovna tabela', data);
    
    if (autoNazivTimeout) {
        clearTimeout(autoNazivTimeout);
        autoNazivTimeout = null;
    }
    
    prikaziGlavniPrikaz();
    sakrijSveGameContent();
    
    document.getElementById('bodovna-tabela-prikaz').classList.remove('hidden');
    
    const tbody = document.getElementById('bodovi-tbody');
    tbody.innerHTML = '';
    
    data.igraci.forEach((igrac, index) => {
        const row = document.createElement('tr');
        let medal = '';
        if (index === 0) medal = '🥇 ';
        else if (index === 1) medal = '🥈 ';
        else if (index === 2) medal = '🥉 ';
        
        row.innerHTML = `
            <td>${medal}${index + 1}</td>
            <td>${igrac.ime}</td>
            <td>${igrac.poeni}</td>
        `;
        tbody.appendChild(row);
    });
});

// ==========================================
// KVIZ ZAUSTAVLJEN/RESTARTOVAN
// ==========================================

socket.on('kviz_zaustavljen', (data) => {
    console.log('MONITOR: Kviz zaustavljen', data);
    trenutniKvizId = null;
    trenutnaIgraInfo = null;
    if (autoNazivTimeout) clearTimeout(autoNazivTimeout);
    prikaziPocetniEkran();
});

socket.on('kviz_restartovan', (data) => {
    console.log('MONITOR: Kviz restartovan', data);
    trenutniKvizId = null;
    trenutnaIgraInfo = null;
    if (autoNazivTimeout) clearTimeout(autoNazivTimeout);
    prikaziPocetniEkran();
});

socket.on('igra_zaustavljena', (data) => {
    console.log('MONITOR: Igra zaustavljena', data);
    trenutnaIgraInfo = null;
    if (autoNazivTimeout) clearTimeout(autoNazivTimeout);
    
    // Vrati se na čekanje kviza
    prikaziKvizCekanje();
    document.getElementById('cekanje-poruka').innerHTML = `
        <div class="spinner"></div>
        <span>Igra je zaustavljena. Čekanje na sledeću igru...</span>
    `;
});

console.log('MONITOR: Inicijalizacija završena');
