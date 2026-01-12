// Kreator JavaScript - Kreiranje kviza

let igreData = [];
let igraCounter = 0;

function dodajIgru(tip) {
    igraCounter++;
    const igraId = `igra-${igraCounter}`;
    
    const igraHTML = `
        <div class="igra-item-edit" id="${igraId}" data-tip="${tip}">
            <h3>
                <span>${tip === 'ko_zna_zna' ? 'Ko Zna Zna' : 'Asocijacije'} #${igraCounter}</span>
                <button class="btn-remove" onclick="ukloniIgru('${igraId}')">Ukloni</button>
            </h3>
            
            <div class="form-group">
                <label>Naziv Runde/Igre:</label>
                <input type="text" class="naziv-runde" placeholder="npr. Istorija, Sport, Muzika..." required>
            </div>
            
            ${tip === 'ko_zna_zna' ? kreirajKoZnaZnaFormu(igraId) : kreirajAsocijacijeFormu(igraId)}
        </div>
    `;
    
    document.getElementById('igre-container').insertAdjacentHTML('beforeend', igraHTML);
}

function kreirajKoZnaZnaFormu(igraId) {
    return `
        <div class="pitanja-container" id="${igraId}-pitanja">
            <h4>Pitanja</h4>
            <button type="button" class="btn-add-small" onclick="dodajPitanje('${igraId}')">+ Dodaj Pitanje</button>
        </div>
    `;
}

function dodajPitanje(igraId) {
    const pitanjeId = `${igraId}-pitanje-${Date.now()}`;
    
    const pitanjeHTML = `
        <div class="pitanje-item" id="${pitanjeId}">
            <div class="form-group">
                <label>Tekst Pitanja:</label>
                <input type="text" class="pitanje-tekst" placeholder="Unesite pitanje..." required>
            </div>
            
            <div class="form-group">
                <label>Odgovori (označite tačan):</label>
                <div class="odgovori-grid">
                    <div class="odgovor-input">
                        <input type="radio" name="${pitanjeId}-tacan" value="0" required>
                        <input type="text" class="odgovor-tekst" placeholder="Odgovor 1" required>
                    </div>
                    <div class="odgovor-input">
                        <input type="radio" name="${pitanjeId}-tacan" value="1" required>
                        <input type="text" class="odgovor-tekst" placeholder="Odgovor 2" required>
                    </div>
                    <div class="odgovor-input">
                        <input type="radio" name="${pitanjeId}-tacan" value="2" required>
                        <input type="text" class="odgovor-tekst" placeholder="Odgovor 3" required>
                    </div>
                    <div class="odgovor-input">
                        <input type="radio" name="${pitanjeId}-tacan" value="3" required>
                        <input type="text" class="odgovor-tekst" placeholder="Odgovor 4" required>
                    </div>
                </div>
            </div>
            <button type="button" class="btn-remove" onclick="ukloniPitanje('${pitanjeId}')">Ukloni Pitanje</button>
        </div>
    `;
    
    document.getElementById(`${igraId}-pitanja`).insertAdjacentHTML('beforeend', pitanjeHTML);
}

function ukloniPitanje(pitanjeId) {
    document.getElementById(pitanjeId).remove();
}

function kreirajAsocijacijeFormu(igraId) {
    const polja = ['A1', 'A2', 'A3', 'A4', 'B1', 'B2', 'B3', 'B4', 'C1', 'C2', 'C3', 'C4', 'D1', 'D2', 'D3', 'D4'];
    
    let poljaHTML = '<h4>Polja (16 polja)</h4>';
    polja.forEach(polje => {
        poljaHTML += `
            <div class="form-group">
                <label>${polje}:</label>
                <input type="text" class="polje-input" data-polje="${polje}" placeholder="Tekst za ${polje}" required>
            </div>
        `;
    });
    
    poljaHTML += `
        <h4>Rešenja Kolona</h4>
        <div class="form-group">
            <label>Kolona A:</label>
            <input type="text" class="kolona-input" data-kolona="A" placeholder="Rešenje za kolonu A" required>
        </div>
        <div class="form-group">
            <label>Kolona B:</label>
            <input type="text" class="kolona-input" data-kolona="B" placeholder="Rešenje za kolonu B" required>
        </div>
        <div class="form-group">
            <label>Kolona C:</label>
            <input type="text" class="kolona-input" data-kolona="C" placeholder="Rešenje za kolonu C" required>
        </div>
        <div class="form-group">
            <label>Kolona D:</label>
            <input type="text" class="kolona-input" data-kolona="D" placeholder="Rešenje za kolonu D" required>
        </div>
        <div class="form-group">
            <label>Konačno Rešenje:</label>
            <input type="text" class="konacno-input" placeholder="Konačno rešenje za sve 4 kolone" required>
        </div>
    `;
    
    return poljaHTML;
}

function ukloniIgru(igraId) {
    document.getElementById(igraId).remove();
}

function sacuvajKviz() {
    const naziv = document.getElementById('naziv_kviza').value.trim();
    
    if (!naziv) {
        alert('Unesite naziv kviza!');
        return;
    }
    
    const igreElements = document.querySelectorAll('.igra-item-edit');
    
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
            poljaInputs.forEach(input => {
                const poljeId = input.dataset.polje;
                const vrednost = input.value.trim();
                
                if (!vrednost) {
                    alert(`Popunite polje ${poljeId}!`);
                    return;
                }
                
                polja[poljeId] = vrednost;
            });
            
            const kolone = {};
            koloneInputs.forEach(input => {
                const kolonaId = input.dataset.kolona;
                const vrednost = input.value.trim();
                
                if (!vrednost) {
                    alert(`Popunite rešenje za kolonu ${kolonaId}!`);
                    return;
                }
                
                kolone[kolonaId] = vrednost;
            });
            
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
            alert('Kviz uspešno kreiran!');
            window.location.href = '/kreator/dashboard';
        } else {
            alert('Greška pri kreiranju kviza!');
        }
    })
    .catch(error => {
        console.error('Error:', error);
        alert('Greška pri kreiranju kviza!');
    });
}
