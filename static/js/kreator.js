// Kreator JavaScript - Kreiranje kviza

let igreData = [];
let igraCounter = 0;
let pitanjeCounters = {};

function updateEmptyState() {
    const container = document.getElementById('igre-container');
    const emptyState = document.getElementById('empty-state');
    
    if (container.children.length === 0) {
        emptyState.classList.remove('hidden');
    } else {
        emptyState.classList.add('hidden');
    }
}

function dodajIgru(tip) {
    igraCounter++;
    const igraId = `igra-${igraCounter}`;
    pitanjeCounters[igraId] = 0;
    
    const tipLabel = tip === 'ko_zna_zna' ? 'Ko Zna Zna' : 'Asocijacije';
    const tipIcon = tip === 'ko_zna_zna' ? '❓' : '🔗';
    const badgeClass = tip === 'ko_zna_zna' ? '' : 'asocijacije';
    
    const igraHTML = `
        <div class="igra-item" id="${igraId}" data-tip="${tip}">
            <div class="igra-header">
                <div class="igra-header-left">
                    <span class="igra-type-badge ${badgeClass}">${tipIcon} ${tipLabel}</span>
                    <span class="igra-number">Igra #${igraCounter}</span>
                </div>
                <div class="igra-header-actions">
                    <button class="btn-icon danger" onclick="ukloniIgru('${igraId}')" title="Ukloni igru">
                        🗑️
                    </button>
                </div>
            </div>
            
            <div class="igra-body">
                <div class="input-group">
                    <label>Naziv Runde</label>
                    <input type="text" class="naziv-runde" placeholder="npr. Istorija, Sport, Muzika..." required>
                </div>
                
                ${tip === 'ko_zna_zna' ? kreirajKoZnaZnaFormu(igraId) : kreirajAsocijacijeFormu(igraId)}
            </div>
        </div>
    `;
    
    document.getElementById('igre-container').insertAdjacentHTML('beforeend', igraHTML);
    updateEmptyState();
}

function kreirajKoZnaZnaFormu(igraId) {
    return `
        <div class="pitanja-section">
            <div class="pitanja-header">
                <h4>📋 Pitanja <span class="pitanja-count" id="${igraId}-count">0</span></h4>
            </div>
            <div class="pitanja-lista" id="${igraId}-pitanja"></div>
            <button type="button" class="btn-add-pitanje" onclick="dodajPitanje('${igraId}')">
                <span>+</span> Dodaj Pitanje
            </button>
        </div>
    `;
}

function dodajPitanje(igraId) {
    pitanjeCounters[igraId]++;
    const pitanjeNum = pitanjeCounters[igraId];
    const pitanjeId = `${igraId}-pitanje-${pitanjeNum}`;
    
    const pitanjeHTML = `
        <div class="pitanje-item" id="${pitanjeId}">
            <div class="pitanje-header">
                <span class="pitanje-number">Pitanje ${pitanjeNum}</span>
                <button class="btn-icon danger" onclick="ukloniPitanje('${igraId}', '${pitanjeId}')" title="Ukloni">🗑️</button>
            </div>
            
            <div class="input-group">
                <input type="text" class="pitanje-tekst" placeholder="Unesite tekst pitanja..." required>
            </div>
            
            <div class="odgovori-grid">
                <div class="odgovor-item">
                    <input type="radio" name="${pitanjeId}-tacan" value="0" required>
                    <input type="text" class="odgovor-tekst" placeholder="Odgovor 1" required>
                </div>
                <div class="odgovor-item">
                    <input type="radio" name="${pitanjeId}-tacan" value="1">
                    <input type="text" class="odgovor-tekst" placeholder="Odgovor 2" required>
                </div>
                <div class="odgovor-item">
                    <input type="radio" name="${pitanjeId}-tacan" value="2">
                    <input type="text" class="odgovor-tekst" placeholder="Odgovor 3" required>
                </div>
                <div class="odgovor-item">
                    <input type="radio" name="${pitanjeId}-tacan" value="3">
                    <input type="text" class="odgovor-tekst" placeholder="Odgovor 4" required>
                </div>
            </div>
        </div>
    `;
    
    document.getElementById(`${igraId}-pitanja`).insertAdjacentHTML('beforeend', pitanjeHTML);
    updatePitanjaCount(igraId);
}

function ukloniPitanje(igraId, pitanjeId) {
    document.getElementById(pitanjeId).remove();
    updatePitanjaCount(igraId);
}

function updatePitanjaCount(igraId) {
    const count = document.querySelectorAll(`#${igraId}-pitanja .pitanje-item`).length;
    document.getElementById(`${igraId}-count`).textContent = count;
}

function kreirajAsocijacijeFormu(igraId) {
    const kolone = ['A', 'B', 'C', 'D'];
    
    let gridHTML = '<div class="asocijacije-grid">';
    
    // Headers
    kolone.forEach(kol => {
        gridHTML += `<div class="kolona-header">Kolona ${kol}</div>`;
    });
    
    // Polja
    for (let i = 1; i <= 4; i++) {
        kolone.forEach(kol => {
            const polje = `${kol}${i}`;
            gridHTML += `
                <div class="input-group">
                    <input type="text" class="polje-input" data-polje="${polje}" placeholder="${polje}" required>
                </div>
            `;
        });
    }
    
    gridHTML += '</div>';
    
    // Rešenja
    gridHTML += `
        <div class="resenja-section">
            <div class="input-group">
                <label>Rešenje A</label>
                <input type="text" class="kolona-input" data-kolona="A" placeholder="Rešenje za kolonu A" required>
            </div>
            <div class="input-group">
                <label>Rešenje B</label>
                <input type="text" class="kolona-input" data-kolona="B" placeholder="Rešenje za kolonu B" required>
            </div>
            <div class="input-group">
                <label>Rešenje C</label>
                <input type="text" class="kolona-input" data-kolona="C" placeholder="Rešenje za kolonu C" required>
            </div>
            <div class="input-group">
                <label>Rešenje D</label>
                <input type="text" class="kolona-input" data-kolona="D" placeholder="Rešenje za kolonu D" required>
            </div>
            <div class="konacno-resenje">
                <div class="input-group">
                    <label>⭐ Konačno Rešenje</label>
                    <input type="text" class="konacno-input" placeholder="Konačno rešenje koje povezuje sve kolone" required>
                </div>
            </div>
        </div>
    `;
    
    return gridHTML;
}

function ukloniIgru(igraId) {
    if (confirm('Da li ste sigurni da želite ukloniti ovu igru?')) {
        document.getElementById(igraId).remove();
        updateEmptyState();
    }
}

function sacuvajKviz() {
    const naziv = document.getElementById('naziv_kviza').value.trim();
    
    if (!naziv) {
        alert('Unesite naziv kviza!');
        return;
    }
    
    const igreElements = document.querySelectorAll('.igra-item');
    
    if (igreElements.length === 0) {
        alert('Dodajte barem jednu igru!');
        return;
    }
    
    const igre = [];
    
    for (let igraEl of igreElements) {
        const tip = igraEl.dataset.tip;
        const nazivRunde = igraEl.querySelector('.naziv-runde').value.trim();
        
        if (!nazivRunde) {
            alert('Unesite naziv runde za sve igre!');
            return;
        }
        
        let podaci = {};
        
        if (tip === 'ko_zna_zna') {
            const pitanjaElements = igraEl.querySelectorAll('.pitanje-item');
            
            if (pitanjaElements.length === 0) {
                alert(`Dodajte barem jedno pitanje za igru "${nazivRunde}"!`);
                return;
            }
            
            const pitanja = [];
            
            for (let pitanjeEl of pitanjaElements) {
                const tekstPitanja = pitanjeEl.querySelector('.pitanje-tekst').value.trim();
                const odgovoriInputs = pitanjeEl.querySelectorAll('.odgovor-tekst');
                const tacanRadio = pitanjeEl.querySelector('input[type="radio"]:checked');
                
                if (!tekstPitanja || !tacanRadio) {
                    alert('Popunite sva pitanja i označite tačan odgovor!');
                    return;
                }
                
                const odgovori = Array.from(odgovoriInputs).map(input => input.value.trim());
                
                if (odgovori.some(o => !o)) {
                    alert('Popunite sve odgovore!');
                    return;
                }
                
                pitanja.push({
                    tekst: tekstPitanja,
                    odgovori: odgovori,
                    tacan: parseInt(tacanRadio.value)
                });
            }
            
            podaci = { pitanja };
            
        } else if (tip === 'asocijacije') {
            const poljaInputs = igraEl.querySelectorAll('.polje-input');
            const koloneInputs = igraEl.querySelectorAll('.kolona-input');
            const konacnoInput = igraEl.querySelector('.konacno-input');
            
            const polja = {};
            let poljaValid = true;
            
            poljaInputs.forEach(input => {
                const poljeId = input.dataset.polje;
                const vrednost = input.value.trim();
                
                if (!vrednost) {
                    alert(`Popunite polje ${poljeId}!`);
                    poljaValid = false;
                    return;
                }
                
                polja[poljeId] = vrednost;
            });
            
            if (!poljaValid) return;
            
            const kolone = {};
            let koloneValid = true;
            
            koloneInputs.forEach(input => {
                const kolonaId = input.dataset.kolona;
                const vrednost = input.value.trim();
                
                if (!vrednost) {
                    alert(`Popunite rešenje za kolonu ${kolonaId}!`);
                    koloneValid = false;
                    return;
                }
                
                kolone[kolonaId] = vrednost;
            });
            
            if (!koloneValid) return;
            
            const konacno = konacnoInput.value.trim();
            
            if (!konacno) {
                alert('Popunite konačno rešenje!');
                return;
            }
            
            podaci = { polja, kolone, konacno };
        }
        
        igre.push({
            tip_igre: tip,
            naziv_runde: nazivRunde,
            podaci: podaci
        });
    }
    
    // Pošalji na server
    fetch('/kreator/kreiraj_kviz', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({
            naziv: naziv,
            igre: igre
        })
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            window.location.href = '/kreator/dashboard';
        } else {
            const greske = data.greske || ['Greška pri kreiranju kviza!'];
            alert('Kviz nije sačuvan:\n\n• ' + greske.join('\n• '));
        }
    })
    .catch(error => {
        console.error('Error:', error);
        alert('Greška pri kreiranju kviza!');
    });
}
