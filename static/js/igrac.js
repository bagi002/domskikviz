// Igrač JavaScript - Interfejs za igru

const socket = io();

let izabranaKolona = null;
let glasaoZaPolje = null;
let trenutnaIgraId = null;

// Konektuj se na WebSocket
socket.on('connect', () => {
    console.log('Povezan na WebSocket');
    socket.emit('join_kviz', { kviz_id: kvizId });
});

// Ažuriranje poena
socket.on('bodovna_tabela', (data) => {
    const mojIgrac = data.igraci.find(i => i.id === igracId);
    if (mojIgrac) {
        document.getElementById('poeni').textContent = mojIgrac.poeni;
    }
});

// ========== KVIZ POKRENUT ==========

socket.on('kviz_pokrenut', (data) => {
    const statusPoruka = document.getElementById('status-poruka');
    statusPoruka.innerHTML = '<div class="status-icon">✅</div><p class="status-text">Kviz je pokrenut! Čekanje na početak igre...</p>';
});

// ========== IGRA POKRENUTA ==========

socket.on('igra_pokrenuta', (data) => {
    trenutnaIgraId = data.igra_id;
    
    document.getElementById('status-poruka').classList.add('hidden');
    document.getElementById('ko-zna-zna-ui').classList.add('hidden');
    document.getElementById('asocijacije-ui').classList.add('hidden');
    
    if (data.tip_igre === 'ko_zna_zna') {
        document.getElementById('ko-zna-zna-ui').classList.remove('hidden');
        document.getElementById('pitanje-prikaz').innerHTML = '<p>Čekanje na pitanje...</p>';
    } else if (data.tip_igre === 'asocijacije') {
        document.getElementById('asocijacije-ui').classList.remove('hidden');
    }
});

// ========== KO ZNA ZNA ==========

socket.on('ko_zna_zna_pitanje', (data) => {
    document.getElementById('pitanje-prikaz').innerHTML = `<p>${data.tekst}</p>`;
    
    const btn = document.getElementById('odgovori-btn');
    btn.classList.add('hidden');
    btn.disabled = false;
    
    const statusDiv = document.getElementById('odgovor-status');
    statusDiv.textContent = '';
    statusDiv.className = 'odgovor-status hidden';
});

socket.on('ko_zna_zna_odgovor', (data) => {
    // Odgovori se prikazuju na monitoru, igrač samo čeka
});

socket.on('ko_zna_zna_start', () => {
    const btn = document.getElementById('odgovori-btn');
    btn.disabled = false;
    btn.classList.remove('hidden');
});

function odgovori() {
    const btn = document.getElementById('odgovori-btn');
    btn.disabled = true;
    btn.classList.add('hidden');
    
    socket.emit('igrac_odgovorio', {
        igrac_id: igracId,
        igra_id: trenutnaIgraId
    });
    
    const statusDiv = document.getElementById('odgovor-status');
    statusDiv.textContent = '⏳ Odgovor poslat! Čekanje...';
    statusDiv.className = 'odgovor-status waiting';
    statusDiv.classList.remove('hidden');
}

socket.on('validacija_odgovora', (data) => {
    if (data.igrac_id === igracId) {
        const statusDiv = document.getElementById('odgovor-status');
        statusDiv.classList.remove('hidden');
        
        if (data.tacan) {
            statusDiv.textContent = `✓ Tačno! +${data.poeni} poena`;
            statusDiv.className = 'odgovor-status success';
        } else {
            statusDiv.textContent = `✗ Netačno! ${data.poeni} poena`;
            statusDiv.className = 'odgovor-status error';
        }
    }
    
    // Ažuriraj poene
    document.getElementById('poeni').textContent = data.novi_poeni || document.getElementById('poeni').textContent;
});

// ========== KVIZ ZAUSTAVLJEN/RESTARTOVAN ==========

socket.on('kviz_zaustavljen', (data) => {
    console.log('IGRAČ: Kviz zaustavljen', data);
    document.body.innerHTML = `
        <div style="min-height: 100vh; display: flex; align-items: center; justify-content: center; background: #0f172a; color: white; text-align: center; padding: 2rem;">
            <div>
                <div style="font-size: 4rem; margin-bottom: 1rem;">⏸️</div>
                <h1 style="margin-bottom: 0.5rem;">Kviz je zaustavljen</h1>
                <p style="color: #94a3b8;">Hvala na učešću!</p>
            </div>
        </div>
    `;
});

socket.on('kviz_restartovan', (data) => {
    console.log('IGRAČ: Kviz restartovan', data);
    alert('Kviz je restartovan. Molimo prijavite se ponovo.');
    window.location.href = '/igrac/login';
});

// ========== ASOCIJACIJE ==========

socket.on('asocijacije_glasanje_start', () => {
    document.getElementById('glasanje-ui').classList.remove('hidden');
    document.getElementById('pogodjanje-ui').classList.add('hidden');
    glasaoZaPolje = null;
    
    // Resetuj dugmad
    document.querySelectorAll('.polje-btn').forEach(btn => {
        btn.classList.remove('selected', 'opened');
        btn.disabled = false;
    });
    
    document.getElementById('glas-status').textContent = '';
    document.getElementById('glas-status').classList.add('hidden');
});

function glasajZaPolje(polje) {
    if (glasaoZaPolje) return;
    
    glasaoZaPolje = polje;
    
    // Označi izabrano polje
    document.querySelectorAll('.polje-btn').forEach(btn => {
        btn.classList.remove('selected');
        btn.disabled = true;
    });
    
    const selectedBtn = document.querySelector(`[data-polje="${polje}"]`);
    if (selectedBtn) selectedBtn.classList.add('selected');
    
    socket.emit('glas_za_polje', {
        igrac_id: igracId,
        polje: polje,
        igra_id: trenutnaIgraId
    });
    
    const glasStatus = document.getElementById('glas-status');
    glasStatus.textContent = `✓ Glasao si za: ${polje}`;
    glasStatus.className = 'glas-status success';
    glasStatus.classList.remove('hidden');
}

socket.on('polje_otvoreno', (data) => {
    glasaoZaPolje = null;
    document.getElementById('glas-status').classList.add('hidden');
    
    document.querySelectorAll('.polje-btn').forEach(btn => {
        btn.classList.remove('selected');
        btn.disabled = false;
    });
    
    // Označi otvorena polja
    if (data.otvorena_polja) {
        data.otvorena_polja.forEach(p => {
            const btn = document.querySelector(`[data-polje="${p.polje}"]`);
            if (btn) {
                btn.disabled = true;
                btn.classList.add('opened');
            }
        });
    }
});

socket.on('asocijacije_pogodjanje_start', () => {
    document.getElementById('glasanje-ui').classList.add('hidden');
    document.getElementById('pogodjanje-ui').classList.remove('hidden');
    izabranaKolona = null;
    
    // Resetuj formu
    document.querySelectorAll('.kolona-btn').forEach(btn => {
        btn.classList.remove('selected');
    });
    document.getElementById('odgovor-forma').classList.add('hidden');
    document.getElementById('odgovor-input').value = '';
    document.getElementById('pogadjanje-status').textContent = '';
    document.getElementById('pogadjanje-status').classList.add('hidden');
});

function izaberiKolonu(kolona) {
    izabranaKolona = kolona;
    
    document.querySelectorAll('.kolona-btn').forEach(btn => {
        btn.classList.remove('selected');
    });
    
    const selectedBtn = document.querySelector(`[data-kolona="${kolona}"]`);
    if (selectedBtn) selectedBtn.classList.add('selected');
    
    document.getElementById('odgovor-forma').classList.remove('hidden');
    document.getElementById('odgovor-input').focus();
}

function posaljiOdgovor() {
    if (!izabranaKolona) {
        alert('Izaberi kolonu prvo!');
        return;
    }
    
    const odgovor = document.getElementById('odgovor-input').value.trim();
    
    if (!odgovor) {
        alert('Unesi odgovor!');
        return;
    }
    
    socket.emit('odgovor_asocijacija', {
        igrac_id: igracId,
        kolona: izabranaKolona,
        odgovor: odgovor,
        igra_id: trenutnaIgraId
    });
    
    // Resetuj formu
    document.getElementById('odgovor-input').value = '';
    document.querySelectorAll('.kolona-btn').forEach(btn => {
        btn.classList.remove('selected');
    });
    document.getElementById('odgovor-forma').classList.add('hidden');
    izabranaKolona = null;
    
    const statusDiv = document.getElementById('pogadjanje-status');
    statusDiv.textContent = '⏳ Odgovor poslat...';
    statusDiv.className = 'odgovor-status waiting';
    statusDiv.classList.remove('hidden');
}

socket.on('kolona_pogodjena', (data) => {
    const statusDiv = document.getElementById('pogadjanje-status');
    statusDiv.classList.remove('hidden');
    
    if (data.igrac_id === igracId) {
        statusDiv.textContent = `✓ Tačno! ${data.kolona} pogođeno! +${data.poeni} poena`;
        statusDiv.className = 'odgovor-status success';
    }
    
    // Označi polja te kolone kao otvorena
    if (data.sva_polja) {
        data.sva_polja.forEach(p => {
            const btn = document.querySelector(`[data-polje="${p.polje}"]`);
            if (btn) {
                btn.disabled = true;
                btn.classList.add('opened');
            }
        });
    }
    
    // Onemogući pogađanje te kolone
    if (data.kolona && data.kolona !== 'KONACNO') {
        const kolonaBtn = document.querySelector(`[data-kolona="${data.kolona}"]`);
        if (kolonaBtn) {
            kolonaBtn.disabled = true;
            kolonaBtn.classList.add('solved');
        }
    }
});

socket.on('odgovor_asocijacija_rezultat', (data) => {
    if (data.igrac_id === igracId) {
        const statusDiv = document.getElementById('pogadjanje-status');
        statusDiv.classList.remove('hidden');
        
        if (data.tacan) {
            statusDiv.textContent = `✓ Tačno! ${data.kolona} - +${data.poeni} poena`;
            statusDiv.className = 'odgovor-status success';
        } else {
            statusDiv.textContent = `✗ Netačno: ${data.odgovor}`;
            statusDiv.className = 'odgovor-status error';
        }
        
        setTimeout(() => {
            statusDiv.classList.add('hidden');
        }, 3000);
    }
});

socket.on('konacno_pogodjena', (data) => {
    // Onemogući sva dugmad - igra završena
    document.querySelectorAll('.polje-btn').forEach(btn => {
        btn.disabled = true;
        btn.classList.add('opened');
    });
    document.querySelectorAll('.kolona-btn').forEach(btn => {
        btn.disabled = true;
        btn.classList.add('solved');
    });
    
    const statusDiv = document.getElementById('pogadjanje-status');
    statusDiv.classList.remove('hidden');
    
    if (data.igrac_id === igracId) {
        statusDiv.textContent = `🏆 Tačno! Konačno rešenje! +${data.poeni} poena`;
        statusDiv.className = 'odgovor-status success';
    } else {
        statusDiv.textContent = `🏆 ${data.ime} je pogodio konačno rešenje!`;
        statusDiv.className = 'odgovor-status';
    }
});
