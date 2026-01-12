// Igrač JavaScript - Interfejs za igru

const socket = io();

let izabranaKolona = null;
let glasaoZaPolje = null;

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
    document.getElementById('status-poruka').textContent = 'Kviz je pokrenut! Čekanje na početak igre...';
});

// ========== IGRA POKRENUTA ==========

socket.on('igra_pokrenuta', (data) => {
    document.getElementById('status-poruka').style.display = 'none';
    document.getElementById('ko-zna-zna-ui').style.display = 'none';
    document.getElementById('asocijacije-ui').style.display = 'none';
    
    if (data.tip_igre === 'ko_zna_zna') {
        document.getElementById('ko-zna-zna-ui').style.display = 'block';
        document.getElementById('pitanje-prikaz').textContent = 'Čekanje na pitanje...';
    } else if (data.tip_igre === 'asocijacije') {
        document.getElementById('asocijacije-ui').style.display = 'block';
    }
});

// ========== KO ZNA ZNA ==========

socket.on('ko_zna_zna_pitanje', (data) => {
    document.getElementById('pitanje-prikaz').textContent = data.tekst;
    // NE prikazuj dugme odmah - čekaj start_odgovaranje
    document.getElementById('odgovori-btn').style.display = 'none';
    document.getElementById('odgovori-btn').disabled = false;
    document.getElementById('odgovor-status').textContent = '';
    document.getElementById('odgovor-status').className = '';
});

socket.on('ko_zna_zna_odgovor', (data) => {
    // Odgovori se prikazuju na monitoru, igrač samo čeka
});

socket.on('ko_zna_zna_start', () => {
    // Omogući dugme za odgovaranje
    const btn = document.getElementById('odgovori-btn');
    btn.disabled = false;
    btn.style.display = 'block';
});

function odgovori() {
    const btn = document.getElementById('odgovori-btn');
    btn.disabled = true;
    btn.style.display = 'none';
    
    socket.emit('igrac_odgovorio', {
        igrac_id: igracId,
        igra_id: trenutnaIgraId
    });
    
    document.getElementById('odgovor-status').textContent = 'Odgovor poslat! Čekanje...';
    document.getElementById('odgovor-status').className = 'cekanje';
}

socket.on('validacija_odgovora', (data) => {
    if (data.igrac_id === igracId) {
        const statusDiv = document.getElementById('odgovor-status');
        
        if (data.tacan) {
            statusDiv.textContent = `Tačno! +${data.poeni} poena`;
            statusDiv.className = 'uspeh';
        } else {
            statusDiv.textContent = `Netačno! ${data.poeni} poena`;
            statusDiv.className = 'cekanje';
        }
    }
});

// ========== KVIZ ZAUSTAVLJEN/RESTARTOVAN ==========

socket.on('kviz_zaustavljen', (data) => {
    console.log('IGRAČ: Kviz zaustavljen', data);
    alert('Kviz je zaustavljen od strane voditelja.');
    // Možeš preusmjeriti igrača na početnu stranicu ili prikazati poruku
    document.body.innerHTML = '<div style="text-align: center; padding: 50px;"><h1>Kviz je zaustavljen</h1><p>Hvala na učešću!</p></div>';
});

socket.on('kviz_restartovan', (data) => {
    console.log('IGRAČ: Kviz restartovan', data);
    alert('Kviz je restartovan. Molimo prijavite se ponovo.');
    // Odjavi igrača i preusmeri na login
    window.location.href = '/igrac/login';
});

// ========== ASOCIJACIJE ==========

socket.on('asocijacije_glasanje_start', () => {
    document.getElementById('glasanje-ui').style.display = 'block';
    document.getElementById('pogodjanje-ui').style.display = 'none';
    glasaoZaPolje = null;
    
    // Resetuj dugmad
    document.querySelectorAll('.polje-btn').forEach(btn => {
        btn.classList.remove('selected');
        btn.disabled = false;
    });
});

function glasajZaPolje(polje) {
    if (glasaoZaPolje) return;
    
    glasaoZaPolje = polje;
    
    // Označi izabrano polje
    document.querySelectorAll('.polje-btn').forEach(btn => {
        btn.classList.remove('selected');
        btn.disabled = true;
    });
    
    event.target.classList.add('selected');
    
    socket.emit('glas_za_polje', {
        igrac_id: igracId,
        polje: polje,
        igra_id: trenutnaIgraId
    });
    
    document.getElementById('glas-status').textContent = `Glasao si za: ${polje}`;
}

socket.on('polje_otvoreno', (data) => {
    // Resetuj glasanje
    glasaoZaPolje = null;
    document.getElementById('glas-status').textContent = '';
    
    document.querySelectorAll('.polje-btn').forEach(btn => {
        btn.classList.remove('selected');
        btn.disabled = false;
    });
    
    // Onemogući otvorena polja
    data.otvorena_polja.forEach(p => {
        const btn = document.querySelector(`[onclick="glasajZaPolje('${p.polje}')"]`);
        if (btn) {
            btn.disabled = true;
            btn.style.opacity = '0.5';
        }
    });
});

socket.on('asocijacije_pogodjanje_start', () => {
    document.getElementById('glasanje-ui').style.display = 'none';
    document.getElementById('pogodjanje-ui').style.display = 'block';
    izabranaKolona = null;
    
    // Resetuj formu
    document.querySelectorAll('.kolona-btn').forEach(btn => {
        btn.classList.remove('selected');
    });
    document.getElementById('odgovor-forma').style.display = 'none';
    document.getElementById('odgovor-input').value = '';
    document.getElementById('pogadjanje-status').textContent = '';
    document.getElementById('pogadjanje-status').className = '';
});

function izaberiKolonu(kolona) {
    izabranaKolona = kolona;
    
    document.querySelectorAll('.kolona-btn').forEach(btn => {
        btn.classList.remove('selected');
    });
    
    event.target.classList.add('selected');
    
    document.getElementById('odgovor-forma').style.display = 'block';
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
    document.getElementById('odgovor-forma').style.display = 'none';
    izabranaKolona = null;
    
    document.getElementById('pogadjanje-status').textContent = 'Odgovor poslat...';
    document.getElementById('pogadjanje-status').className = '';
}

socket.on('kolona_pogodjena', (data) => {
    if (data.igrac_id === igracId) {
        document.getElementById('pogadjanje-status').textContent = `Tačno! ${data.kolona} pogođeno! +${data.poeni}`;
        document.getElementById('pogadjanje-status').className = 'tacan';
    }
    
    // Onemogući glasanje za polja te kolone
    if (data.sva_polja) {
        data.sva_polja.forEach(p => {
            const btn = document.querySelector(`[onclick="glasajZaPolje('${p.polje}')"]`);
            if (btn) {
                btn.disabled = true;
                btn.style.opacity = '0.5';
            }
        });
    }
    
    // Onemogući pogađanje te kolone
    if (data.kolona) {
        const kolonaBtn = document.querySelector(`[onclick="izaberiKolonu('${data.kolona}')"]`);
        if (kolonaBtn) {
            kolonaBtn.disabled = true;
            kolonaBtn.style.opacity = '0.5';
        }
    }
});

socket.on('odgovor_asocijacija_rezultat', (data) => {
    if (data.igrac_id === igracId) {
        const statusDiv = document.getElementById('pogadjanje-status');
        
        if (data.tacan) {
            statusDiv.textContent = `Tačno! ${data.kolona} - +${data.poeni} poena`;
            statusDiv.className = 'tacan';
        } else {
            statusDiv.textContent = `Netačno: ${data.odgovor}`;
            statusDiv.className = 'netacan';
        }
        
        setTimeout(() => {
            statusDiv.textContent = '';
            statusDiv.className = '';
        }, 3000);
    }
});

socket.on('konacno_pogodjena', (data) => {
    // Onemogući sva dugmad - igra završena
    document.querySelectorAll('.polje-btn').forEach(btn => {
        btn.disabled = true;
        btn.style.opacity = '0.5';
    });
    document.querySelectorAll('.kolona-btn').forEach(btn => {
        btn.disabled = true;
        btn.style.opacity = '0.5';
    });
    
    if (data.igrac_id === igracId) {
        document.getElementById('pogadjanje-status').textContent = `Tačno! Konačno rešenje! +${data.poeni}`;
        document.getElementById('pogadjanje-status').className = 'tacan';
    } else {
        document.getElementById('pogadjanje-status').textContent = `${data.ime} je pogodio konačno rešenje!`;
        document.getElementById('pogadjanje-status').className = '';
    }
});

// Globalna promenljiva za trenutnu igru (setuje se dinamički)
let trenutnaIgraId = null;

socket.on('igra_pokrenuta', (data) => {
    trenutnaIgraId = data.igra_id;
    // ... ostatak koda
});
