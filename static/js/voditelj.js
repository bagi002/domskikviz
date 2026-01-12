// ==========================================
// VODITELJ - MODERN DASHBOARD JavaScript
// ==========================================

const socket = io();

let trenutnaIgra = null;
let trenutnoPitanje = 0;
let trenutnePodaci = null;
let trenutniTipIgre = null;
let bodovnaTabelaPrikazana = false;

// ==========================================
// SOCKET CONNECTION
// ==========================================

socket.on('connect', () => {
    console.log('Voditelj povezan');
    socket.emit('join_kviz', { kviz_id: kvizId, je_voditelj: true });
    ucitajIgrace();
});

// ==========================================
// PRAVILA IGRE
// ==========================================

function prikaziPravila(tipIgre) {
    socket.emit('prikazi_pravila', {
        kviz_id: kvizId,
        tip_igre: tipIgre
    });
}

// ==========================================
// KVIZ KONTROLE
// ==========================================

function pokreniKviz() {
    fetch(`/api/pokreni_kviz/${kvizId}`, { 
        method: 'POST',
        credentials: 'include'
    })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                // Sačekaj malo da se baza ažurira pa reload
                setTimeout(() => location.reload(), 500);
            } else {
                alert('Greška: ' + (data.error || 'Nepoznata greška'));
            }
        })
        .catch(error => {
            console.error('Error:', error);
            alert('Greška pri pokretanju kviza!');
        });
}

function zaustaviKviz() {
    if (!confirm('Zaustaviti kviz?')) return;
    
    fetch(`/api/zaustavi_kviz/${kvizId}`, { 
        method: 'POST',
        credentials: 'include'
    })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                setTimeout(() => location.reload(), 500);
            }
        });
}

function restartujKviz() {
    if (!confirm('Resetovati kviz? Svi poeni će biti obrisani!')) return;
    
    fetch(`/api/restartuj_kviz/${kvizId}`, { 
        method: 'POST',
        credentials: 'include'
    })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                setTimeout(() => location.reload(), 500);
            }
        });
}

// ==========================================
// IGRAČI
// ==========================================

function ucitajIgrace() {
    fetch(`/api/kviz/${kvizId}/igraci`)
        .then(response => response.json())
        .then(igraci => {
            // Mini lista u sidebar-u
            const miniLista = document.getElementById('igraci-mini-lista');
            const brojIgraca = document.getElementById('broj-igraca');
            
            if (miniLista) {
                miniLista.innerHTML = '';
                igraci.forEach(igrac => {
                    const chip = document.createElement('div');
                    chip.className = 'igrac-chip';
                    chip.textContent = `${igrac.ime}: ${igrac.poeni}`;
                    miniLista.appendChild(chip);
                });
            }
            
            if (brojIgraca) {
                brojIgraca.textContent = igraci.length;
            }
        });
}

setInterval(ucitajIgrace, 5000);

// ==========================================
// IGRA KONTROLE
// ==========================================

function pokreniIgru(igraId, tip) {
    trenutnaIgra = igraId;
    trenutniTipIgre = tip;
    trenutnoPitanje = 0;
    bodovnaTabelaPrikazana = false;
    
    const igra = kvizData.find(i => i.id === igraId);
    trenutnePodaci = JSON.parse(igra.podaci_json);
    
    console.log('Pokrećem igru:', igraId, tip);
    socket.emit('pokreni_igru', { igra_id: igraId });
    
    // Označi aktivnu igru u sidebar-u
    document.querySelectorAll('.igra-nav-item').forEach(item => {
        item.classList.remove('active');
        if (parseInt(item.dataset.igraId) === igraId) {
            item.classList.add('active');
        }
    });
    
    // Sakrij sve sekcije
    document.getElementById('default-view').classList.add('hidden');
    document.getElementById('ko-zna-zna-view').classList.add('hidden');
    document.getElementById('asocijacije-view').classList.add('hidden');
    
    if (tip === 'ko_zna_zna') {
        document.getElementById('ko-zna-zna-view').classList.remove('hidden');
        document.getElementById('kzz-naziv').textContent = trenutnePodaci.naziv_runde || 'Ko Zna Zna';
        prikaziKoZnaZnaKontrole();
    } else if (tip === 'asocijacije') {
        document.getElementById('asocijacije-view').classList.remove('hidden');
        document.getElementById('asoc-naziv').textContent = trenutnePodaci.naziv_runde || 'Asocijacije';
        prikaziAsocijacijeKontrole();
    }
}

function zaustaviIgru() {
    if (!confirm('Završiti ovu igru?')) return;
    
    socket.emit('zaustavi_igru', { igra_id: trenutnaIgra });
    
    document.getElementById('default-view').classList.remove('hidden');
    document.getElementById('ko-zna-zna-view').classList.add('hidden');
    document.getElementById('asocijacije-view').classList.add('hidden');
    
    document.querySelectorAll('.igra-nav-item').forEach(item => {
        item.classList.remove('active');
    });
    
    trenutnaIgra = null;
    trenutnePodaci = null;
}

// ==========================================
// KO ZNA ZNA
// ==========================================

function prikaziKoZnaZnaKontrole() {
    const tabs = document.getElementById('pitanja-tabs');
    tabs.innerHTML = '';
    
    trenutnePodaci.pitanja.forEach((_, index) => {
        const tab = document.createElement('button');
        tab.className = 'pitanje-tab' + (index === 0 ? ' active' : '');
        tab.textContent = index + 1;
        tab.onclick = () => izaberiPitanje(index);
        tabs.appendChild(tab);
    });
    
    izaberiPitanje(0);
}

function izaberiPitanje(index) {
    trenutnoPitanje = index;
    
    // Update tabs
    document.querySelectorAll('.pitanje-tab').forEach((tab, i) => {
        tab.classList.toggle('active', i === index);
    });
    
    const pitanje = trenutnePodaci.pitanja[index];
    
    document.getElementById('pitanje-broj').textContent = `Pitanje ${index + 1} od ${trenutnePodaci.pitanja.length}`;
    document.getElementById('pitanje-tekst-display').textContent = pitanje.tekst;
    
    // Odgovori
    const odgovoriBtns = document.getElementById('odgovori-btns');
    odgovoriBtns.innerHTML = '';
    
    pitanje.odgovori.forEach((odg, i) => {
        const btn = document.createElement('button');
        btn.className = 'odgovor-btn';
        // Označi tačan odgovor sa zvezdicom
        const isTacan = (i === pitanje.tacan);
        btn.innerHTML = `<strong>${i + 1}.</strong> ${odg}${isTacan ? ' <span class="tacan-marker">★ TAČAN</span>' : ''}`;
        if (isTacan) {
            btn.classList.add('tacan-odgovor');
        }
        btn.onclick = () => prikaziOdgovor(index, i, btn);
        odgovoriBtns.appendChild(btn);
    });
    
    // Reset buzzer
    document.getElementById('buzzer-lista').innerHTML = '<div style="color: rgba(255,255,255,0.5); text-align: center; padding: 20px;">Čeka se START...</div>';
}

function prikaziPitanjeNaEkran() {
    socket.emit('prikazi_pitanje', {
        igra_id: trenutnaIgra,
        pitanje_index: trenutnoPitanje
    });
}

function prikaziOdgovor(pitanjeIndex, odgovorIndex, btn) {
    if (btn.disabled) return;
    
    btn.disabled = true;
    btn.classList.add('shown');
    
    socket.emit('prikazi_odgovor', {
        igra_id: trenutnaIgra,
        pitanje_index: pitanjeIndex,
        odgovor_index: odgovorIndex
    });
}

function startOdgovaranje() {
    socket.emit('start_odgovaranje', { igra_id: trenutnaIgra });
    document.getElementById('buzzer-lista').innerHTML = '<div style="color: rgba(255,255,255,0.5); text-align: center; padding: 20px;">Čekanje na odgovore...</div>';
}

socket.on('igrac_kliknuo', (data) => {
    const lista = document.getElementById('buzzer-lista');
    
    if (lista.querySelector('div[style]')) {
        lista.innerHTML = '';
    }
    
    const item = document.createElement('div');
    item.className = 'buzzer-item';
    item.id = `buzzer-${data.igrac_id}`;
    item.innerHTML = `
        <div class="buzzer-info">
            <span class="buzzer-rank">${data.redosled}</span>
            <span>${data.ime}</span>
        </div>
        <div class="buzzer-actions">
            <button class="btn-correct" onclick="validirajOdgovor(${data.igrac_id}, true)">✓ Tačno</button>
            <button class="btn-wrong" onclick="validirajOdgovor(${data.igrac_id}, false)">✗ Netačno</button>
        </div>
    `;
    lista.appendChild(item);
});

function validirajOdgovor(igracId, tacan) {
    const pitanje = trenutnePodaci.pitanja[trenutnoPitanje];
    const tacanOdgovor = pitanje.odgovori[pitanje.tacan];
    
    socket.emit('validacija_odgovora', {
        igrac_id: igracId,
        tacan: tacan,
        igra_id: trenutnaIgra,
        odgovor_tekst: tacanOdgovor
    });
    
    const item = document.getElementById(`buzzer-${igracId}`);
    if (item) {
        item.style.opacity = '0.4';
        item.querySelector('.buzzer-actions').innerHTML = tacan ? 
            '<span style="color: #4CAF50">✓ Tačno</span>' : 
            '<span style="color: #f44336">✗ Netačno</span>';
    }
    
    // Ako je tačno, označi tačan odgovor
    if (tacan) {
        const btns = document.querySelectorAll('.odgovor-btn');
        btns[pitanje.tacan].classList.add('correct');
        
        // Označi pitanje kao završeno
        const tabs = document.querySelectorAll('.pitanje-tab');
        tabs[trenutnoPitanje].classList.add('done');
    }
    
    ucitajIgrace();
}

function prikaziNazivIgre() {
    socket.emit('prikazi_naziv_igre', { igra_id: trenutnaIgra });
}

// ==========================================
// ASOCIJACIJE
// ==========================================

function prikaziAsocijacijeKontrole() {
    // Generiši polja grid
    const grid = document.getElementById('polja-grid');
    grid.innerHTML = '';
    
    const polja = ['A1', 'A2', 'A3', 'A4', 'B1', 'B2', 'B3', 'B4', 'C1', 'C2', 'C3', 'C4', 'D1', 'D2', 'D3', 'D4'];
    polja.forEach(polje => {
        const btn = document.createElement('button');
        btn.className = 'polje-btn';
        btn.textContent = polje;
        btn.onclick = () => otvoriPolje(polje, btn);
        grid.appendChild(btn);
    });
    
    // Pokreni glasanje
    socket.emit('asocijacije_glasanje_start', { igra_id: trenutnaIgra });
    
    document.getElementById('btn-glasanje').classList.add('active');
    document.getElementById('btn-pogodjanje').classList.remove('active');
}

function novoGlasanje() {
    document.getElementById('glasovi-lista').innerHTML = '';
    document.getElementById('btn-otvori-top').classList.add('hidden');
    document.getElementById('asoc-odgovori').innerHTML = '';
    
    document.getElementById('btn-glasanje').classList.add('active');
    document.getElementById('btn-pogodjanje').classList.remove('active');
    
    socket.emit('asocijacije_glasanje_start', { igra_id: trenutnaIgra });
}

socket.on('glasovi_update', (data) => {
    const lista = document.getElementById('glasovi-lista');
    lista.innerHTML = '';
    
    let maxGlasova = 0;
    let topPolje = null;
    
    for (let polje in data.glasovi) {
        const glasova = data.glasovi[polje];
        const badge = document.createElement('span');
        badge.className = 'glas-badge';
        badge.innerHTML = `<strong>${polje}</strong>: ${glasova}`;
        lista.appendChild(badge);
        
        if (glasova > maxGlasova) {
            maxGlasova = glasova;
            topPolje = polje;
        }
    }
    
    const btnOtvori = document.getElementById('btn-otvori-top');
    if (topPolje && maxGlasova > 0) {
        btnOtvori.classList.remove('hidden');
        btnOtvori.textContent = `Otvori ${topPolje} (${maxGlasova} glasova)`;
        btnOtvori.onclick = () => {
            const poljeBtn = Array.from(document.querySelectorAll('.polje-btn')).find(b => b.textContent === topPolje);
            otvoriPolje(topPolje, poljeBtn);
        };
    }
});

function otvoriPolje(polje, btn) {
    socket.emit('otvori_polje', {
        polje: polje,
        igra_id: trenutnaIgra
    });
    
    if (btn) {
        btn.disabled = true;
    }
}

function startPogodjanje() {
    document.getElementById('btn-glasanje').classList.remove('active');
    document.getElementById('btn-pogodjanje').classList.add('active');
    
    socket.emit('asocijacije_pogodjanje_start', { igra_id: trenutnaIgra });
}

socket.on('odgovor_asocijacija_rezultat', (data) => {
    const container = document.getElementById('asoc-odgovori');
    
    const item = document.createElement('div');
    item.className = 'odg-item ' + (data.tacan ? 'tacan' : 'netacan');
    item.innerHTML = `${data.tacan ? '✓' : '✗'} <strong>${data.ime}</strong> - ${data.kolona}: "${data.odgovor}" ${data.tacan ? `(+${data.poeni})` : ''}`;
    container.insertBefore(item, container.firstChild);
    
    ucitajIgrace();
});

// ==========================================
// BODOVNA TABELA
// ==========================================

function prikaziBodove() {
    socket.emit('prikazi_bodove', { kviz_id: kvizId });
}

function prikaziBodovnuTabelu() {
    fetch(`/api/kviz/${kvizId}/igraci`)
        .then(response => response.json())
        .then(igraci => {
            igraci.sort((a, b) => b.poeni - a.poeni);
            
            socket.emit('prikazi_bodovnu_tabelu', {
                igra_id: trenutnaIgra,
                igraci: igraci
            });
            
            bodovnaTabelaPrikazana = true;
            
            // Prikaži dugme za povratak
            if (trenutniTipIgre === 'ko_zna_zna') {
                document.getElementById('btn-vrati-kzz').classList.remove('hidden');
            } else if (trenutniTipIgre === 'asocijacije') {
                document.getElementById('btn-vrati-asoc').classList.remove('hidden');
            }
        });
}

function vratiSeUIgru() {
    bodovnaTabelaPrikazana = false;
    
    // Sakrij dugme za povratak
    document.getElementById('btn-vrati-kzz').classList.add('hidden');
    document.getElementById('btn-vrati-asoc').classList.add('hidden');
    
    // Vrati prikaz igre na monitor
    if (trenutniTipIgre === 'ko_zna_zna') {
        // Prikaži naziv igre
        socket.emit('prikazi_naziv_igre', { igra_id: trenutnaIgra });
    } else if (trenutniTipIgre === 'asocijacije') {
        // Vrati asocijacije prikaz
        socket.emit('vrati_asocijacije_prikaz', { igra_id: trenutnaIgra });
    }
}

socket.on('bodovna_tabela', () => {
    ucitajIgrace();
});
