from flask import Flask, render_template, request, session, redirect, url_for, jsonify
from flask_socketio import SocketIO, emit, join_room, leave_room
from database import db, init_db, Kreator, Kviz, Igra, Igrac, AkcijaIgre
from datetime import datetime
import json
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///domski_kviz.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Inicijalizacija baze i SocketIO
init_db(app)
socketio = SocketIO(app, cors_allowed_origins="*")

# Globalni state za trenutnu igru
trenutna_igra_state = {}

# Praćenje voditelja kvizova (session_id -> kviz_id)
voditelji_sesije = {}

# Automatsko resetovanje svih aktivnih kvizova pri startu aplikacije
with app.app_context():
    aktivni_kvizovi = Kviz.query.filter_by(aktivan=True).all()
    if aktivni_kvizovi:
        print(f'⚠️  Pronađeno {len(aktivni_kvizovi)} aktivnih kvizova - resetujem...')
        for kviz in aktivni_kvizovi:
            kviz.aktivan = False
            print(f'   - Resetovan kviz: {kviz.naziv} (ID: {kviz.id})')
        db.session.commit()
        print('✅ Svi kvizovi resetovani')
    else:
        print('✅ Nema aktivnih kvizova')

# ========================
# RUTE - Početna i Login
# ========================

@app.route('/')
def index():
    return render_template('index.html')


@app.route('/kreator/login', methods=['GET', 'POST'])
def kreator_login():
    if request.method == 'POST':
        lozinka = request.form.get('lozinka')
        
        if not lozinka:
            return render_template('kreator/login.html', error='Unesite lozinku')
        
        # Provjeri da li lozinka postoji tako što provjerimo sve kreatore
        svi_kreatori = Kreator.query.all()
        kreator_pronadjen = None
        
        for k in svi_kreatori:
            try:
                if k.provjeri_lozinku(lozinka):
                    kreator_pronadjen = k
                    break
            except:
                continue
        
        if kreator_pronadjen:
            kreator = kreator_pronadjen
        else:
            # Kreiraj novog kreatora
            kreator = Kreator(lozinka_hash=Kreator.hash_lozinka(lozinka))
            db.session.add(kreator)
            db.session.commit()
        
        session['kreator_id'] = kreator.id
        session['user_type'] = 'kreator'
        return redirect(url_for('kreator_dashboard'))
    
    return render_template('kreator/login.html')


@app.route('/kreator/dashboard')
def kreator_dashboard():
    if 'kreator_id' not in session:
        return redirect(url_for('kreator_login'))
    
    kreator = Kreator.query.get(session['kreator_id'])
    kvizovi = Kviz.query.filter_by(kreator_id=kreator.id).order_by(Kviz.datum_kreiranja.desc()).all()
    
    return render_template('kreator/dashboard.html', kvizovi=kvizovi)


@app.route('/kreator/logout')
def kreator_logout():
    session.pop('kreator_id', None)
    session.pop('user_type', None)
    return redirect(url_for('index'))


@app.route('/igrac/login', methods=['GET', 'POST'])
def igrac_login():
    if request.method == 'POST':
        korisnicko_ime = request.form.get('korisnicko_ime')
        
        if not korisnicko_ime:
            return render_template('igrac/login.html', error='Unesite korisničko ime')
        
        # Pronađi aktivan kviz - svež upit
        db.session.expire_all()
        aktivan_kviz = Kviz.query.filter_by(aktivan=True).first()
        
        if not aktivan_kviz:
            return render_template('igrac/login.html', error='Trenutno nema aktivnih kvizova. Sačekajte da voditelj pokrene kviz.')
        
        # Provjeri da li igrač već postoji
        igrac = Igrac.query.filter_by(kviz_id=aktivan_kviz.id, korisnicko_ime=korisnicko_ime).first()
        
        if not igrac:
            # Kreiraj novog igrača
            igrac = Igrac(kviz_id=aktivan_kviz.id, korisnicko_ime=korisnicko_ime)
            db.session.add(igrac)
            db.session.commit()
        
        session['igrac_id'] = igrac.id
        session['user_type'] = 'igrac'
        return redirect(url_for('igrac_igra'))
    
    return render_template('igrac/login.html')


@app.route('/igrac/igra')
def igrac_igra():
    if 'igrac_id' not in session:
        return redirect(url_for('igrac_login'))
    
    igrac = Igrac.query.get(session['igrac_id'])
    return render_template('igrac/igra.html', igrac=igrac)


@app.route('/monitor')
def monitor():
    # Svež upit za aktivan kviz
    db.session.expire_all()
    aktivan_kviz = Kviz.query.filter_by(aktivan=True).first()
    return render_template('monitor/prikaz.html', kviz=aktivan_kviz)


# ========================
# KREIRANJE KVIZA
# ========================

@app.route('/kreator/kreiraj_kviz', methods=['GET', 'POST'])
def kreiraj_kviz():
    if 'kreator_id' not in session:
        return redirect(url_for('kreator_login'))
    
    if request.method == 'POST':
        data = request.get_json()
        
        naziv = data.get('naziv')
        igre_data = data.get('igre', [])
        
        # Kreiraj kviz
        kviz = Kviz(naziv=naziv, kreator_id=session['kreator_id'])
        db.session.add(kviz)
        db.session.flush()
        
        # Dodaj igre
        for idx, igra_data in enumerate(igre_data):
            igra = Igra(
                kviz_id=kviz.id,
                tip_igre=igra_data['tip_igre'],
                naziv_runde=igra_data['naziv_runde'],
                redosled=idx + 1,
                podaci_json=json.dumps(igra_data['podaci'], ensure_ascii=False)
            )
            db.session.add(igra)
        
        db.session.commit()
        
        return jsonify({'success': True, 'kviz_id': kviz.id})
    
    return render_template('kreator/kreiraj_kviz.html')


# ========================
# VODITELJ - Upravljanje igrom
# ========================

@app.route('/kreator/voditelj/<int:kviz_id>')
def voditelj(kviz_id):
    if 'kreator_id' not in session:
        return redirect(url_for('kreator_login'))
    
    # Uvek povuci svež podatak iz baze - forsiraj refresh
    db.session.expire_all()
    kviz = db.session.get(Kviz, kviz_id)
    if not kviz:
        return redirect(url_for('kreator_dashboard'))
    db.session.refresh(kviz)
    
    if kviz.kreator_id != session['kreator_id']:
        return redirect(url_for('kreator_dashboard'))
    
    # Sačuvaj da je ovaj voditelj odgovoran za ovaj kviz
    session['aktivni_kviz_id'] = kviz_id
    
    # Konvertuj igre u dictionary za JSON serialization
    igre_data = [{
        'id': igra.id,
        'tip_igre': igra.tip_igre,
        'naziv_runde': igra.naziv_runde,
        'redosled': igra.redosled,
        'podaci_json': igra.podaci_json
    } for igra in kviz.igre]
    
    return render_template('kreator/voditelj.html', kviz=kviz, igre_data=igre_data)


@app.route('/api/pokreni_kviz/<int:kviz_id>', methods=['POST'])
def pokreni_kviz(kviz_id):
    if 'kreator_id' not in session:
        return jsonify({'success': False, 'error': 'Unauthorized'}), 401
    
    kviz = Kviz.query.get_or_404(kviz_id)
    
    if kviz.kreator_id != session['kreator_id']:
        return jsonify({'success': False, 'error': 'Unauthorized'}), 401
    
    # Deaktiviraj sve druge kvizove ovog kreatora
    Kviz.query.filter_by(kreator_id=session['kreator_id'], aktivan=True).update({'aktivan': False})
    
    # Aktiviraj ovaj kviz
    kviz.aktivan = True
    db.session.commit()
    
    print(f'SERVER: Kviz {kviz_id} "{kviz.naziv}" pokrenut od strane kreatora {session["kreator_id"]}')
    
    # Obavijesti sve preko WebSocket-a
    socketio.emit('kviz_pokrenut', {
        'kviz_id': kviz.id,
        'naziv': kviz.naziv
    })
    
    return jsonify({'success': True})


@app.route('/api/zaustavi_kviz/<int:kviz_id>', methods=['POST'])
def zaustavi_kviz(kviz_id):
    kviz = Kviz.query.get(kviz_id)
    
    if not kviz:
        return jsonify({'success': False, 'message': 'Kviz ne postoji'}), 404
    
    # Deaktiviraj kviz
    kviz.aktivan = False
    db.session.commit()
    
    # Ukloni sve voditelje ovog kviza iz tracking-a
    global voditelji_sesije
    voditelji_za_brisanje = [sid for sid, kid in voditelji_sesije.items() if kid == kviz_id]
    for sid in voditelji_za_brisanje:
        del voditelji_sesije[sid]
    
    print(f'SERVER: Kviz {kviz_id} zaustavljen, uklonjeno {len(voditelji_za_brisanje)} voditelja iz tracking-a')
    
    # Obavijesti sve preko WebSocket-a
    socketio.emit('kviz_zaustavljen', {
        'kviz_id': kviz.id,
        'poruka': 'Kviz je zaustavljen'
    }, room=f'kviz_{kviz.id}')
    
    return jsonify({'success': True})


@app.route('/api/restartuj_kviz/<int:kviz_id>', methods=['POST'])
def restartuj_kviz(kviz_id):
    kviz = Kviz.query.get(kviz_id)
    
    if not kviz:
        return jsonify({'success': False, 'message': 'Kviz ne postoji'}), 404
    
    # Obriši sve akcije igre
    for igra in kviz.igre:
        AkcijaIgre.query.filter_by(igra_id=igra.id).delete()
    
    # Obriši sve igrače
    Igrac.query.filter_by(kviz_id=kviz_id).delete()
    
    # Resetuj state
    global trenutna_igra_state
    if kviz_id in trenutna_igra_state:
        del trenutna_igra_state[kviz_id]
    
    # Ukloni sve voditelje ovog kviza iz tracking-a
    global voditelji_sesije
    voditelji_za_brisanje = [sid for sid, kid in voditelji_sesije.items() if kid == kviz_id]
    for sid in voditelji_za_brisanje:
        del voditelji_sesije[sid]
    
    print(f'SERVER: Kviz {kviz_id} restartovan, uklonjeno {len(voditelji_za_brisanje)} voditelja iz tracking-a')
    
    # Deaktiviraj kviz
    kviz.aktivan = False
    
    db.session.commit()
    
    # Obavijesti sve preko WebSocket-a
    socketio.emit('kviz_restartovan', {
        'kviz_id': kviz.id,
        'poruka': 'Kviz je restartovan. Svi igrači su odjavljeni.'
    }, room=f'kviz_{kviz.id}')
    
    return jsonify({'success': True})


@app.route('/api/kviz/<int:kviz_id>/igraci')
def get_igraci(kviz_id):
    igraci = Igrac.query.filter_by(kviz_id=kviz_id).all()
    return jsonify([{
        'id': i.id,
        'ime': i.korisnicko_ime,
        'poeni': i.poeni
    } for i in igraci])


@app.route('/api/aktivni_kviz')
def get_aktivni_kviz():
    """Pronađi bilo koji aktivan kviz"""
    kviz = Kviz.query.filter_by(aktivan=True).first()
    if kviz:
        return jsonify({
            'kviz_id': kviz.id,
            'naziv': kviz.naziv
        })
    return jsonify({'kviz_id': None})


# ========================
# WebSocket Eventi
# ========================

@socketio.on('connect')
def handle_connect():
    print(f'Klijent povezan - SID: {request.sid}')


@socketio.on('disconnect')
def handle_disconnect():
    print(f'Klijent odjavljen - SID: {request.sid}')
    
    # Proveri da li je voditelj koji se odjavio
    global voditelji_sesije
    if request.sid in voditelji_sesije:
        kviz_id = voditelji_sesije[request.sid]
        print(f'SERVER: Voditelj disconnected (možda reload) - kviz {kviz_id} ostaje aktivan')
        
        # NE zaustavljamo kviz automatski pri disconnect-u jer reload() 
        # takođe izaziva disconnect. Kviz se zaustavlja samo eksplicitno
        # kroz API endpoint /api/zaustavi_kviz
        
        # Ukloni iz tracking-a (ponovo će se registrovati pri reconnect)
        del voditelji_sesije[request.sid]
        print(f'SERVER: Voditelj uklonjen iz tracking-a')


@socketio.on('join_kviz')
def handle_join_kviz(data):
    kviz_id = data.get('kviz_id')
    je_voditelj = data.get('je_voditelj', False)
    
    if kviz_id:
        join_room(f'kviz_{kviz_id}')
        print(f'SERVER: Korisnik {request.sid} pridružen room-u kviz_{kviz_id}')
        
        # Ako je voditelj, sačuvaj sesiju
        global voditelji_sesije
        if je_voditelj:
            voditelji_sesije[request.sid] = kviz_id
            print(f'SERVER: Voditelj registrovan za kviz {kviz_id}')
        
        # Pošalji trenutno stanje igre ako igra postoji
        global trenutna_igra_state
        if kviz_id in trenutna_igra_state:
            state = trenutna_igra_state[kviz_id]
            print(f'SERVER: Šaljem trenutno stanje igre klijentu {request.sid}')
            
            # Pošalji da je igra pokrenuta
            igra = Igra.query.get(state['igra_id'])
            if igra:
                emit('igra_pokrenuta', {
                    'igra_id': igra.id,
                    'tip_igre': igra.tip_igre,
                    'naziv_runde': igra.naziv_runde
                })
                
                # Ako je Ko Zna Zna i ima trenutno pitanje, pošalji ga
                if state['tip_igre'] == 'ko_zna_zna' and state.get('trenutno_pitanje_tekst'):
                    emit('ko_zna_zna_pitanje', {
                        'tekst': state['trenutno_pitanje_tekst'],
                        'pitanje_index': state['trenutno_pitanje']
                    })
                    
                    # Pošalji prikazane odgovore
                    if state.get('prikazani_odgovori'):
                        for odg in state['prikazani_odgovori']:
                            emit('ko_zna_zna_odgovor', odg)
                    
                    # Ako je start odgovaranja aktivan
                    if state.get('odgovaranje_aktivno'):
                        emit('ko_zna_zna_start', {})
    else:
        print(f'SERVER: join_kviz pozvan bez kviz_id! Data: {data}')


@socketio.on('pokreni_igru')
def handle_pokreni_igru(data):
    igra_id = data.get('igra_id')
    igra = Igra.query.get(igra_id)
    
    if not igra:
        print(f'GREŠKA: Igra {igra_id} ne postoji!')
        return
    
    print(f'SERVER: Pokretanje igre {igra_id}, tip: {igra.tip_igre}, kviz: {igra.kviz_id}')
    
    global trenutna_igra_state
    trenutna_igra_state[igra.kviz_id] = {
        'igra_id': igra.id,
        'tip_igre': igra.tip_igre,
        'trenutno_pitanje': 0,
        'trenutno_pitanje_tekst': None,
        'prikazani_odgovori': [],
        'odgovaranje_aktivno': False,
        'odgovori_igraca': [],
        'otvorena_polja': [],
        'glasovi': {},
        'pogodjena_kolone': []
    }
    
    print(f'SERVER: Emitujem igra_pokrenuta u room kviz_{igra.kviz_id}')
    socketio.emit('igra_pokrenuta', {
        'igra_id': igra.id,
        'tip_igre': igra.tip_igre,
        'naziv_runde': igra.naziv_runde
    }, room=f'kviz_{igra.kviz_id}')


@socketio.on('zaustavi_igru')
def handle_zaustavi_igru(data):
    igra_id = data.get('igra_id')
    igra = Igra.query.get(igra_id)
    
    if not igra:
        return
    
    print(f'SERVER: Zaustavljanje igre {igra_id}')
    
    # Obriši state igre
    global trenutna_igra_state
    if igra.kviz_id in trenutna_igra_state:
        del trenutna_igra_state[igra.kviz_id]
    
    # Obavesti sve klijente
    socketio.emit('igra_zaustavljena', {
        'igra_id': igra.id,
        'kviz_id': igra.kviz_id
    }, room=f'kviz_{igra.kviz_id}')


# ==========================================
# PRAVILA IGRE
# ==========================================

@socketio.on('prikazi_pravila')
def handle_prikazi_pravila(data):
    kviz_id = data.get('kviz_id')
    tip_igre = data.get('tip_igre')
    
    print(f'SERVER: Prikazujem pravila za {tip_igre}')
    
    socketio.emit('prikazi_pravila', {
        'tip_igre': tip_igre
    }, room=f'kviz_{kviz_id}')


# Ko Zna Zna eventi
@socketio.on('prikazi_pitanje')
def handle_prikazi_pitanje(data):
    igra_id = data.get('igra_id')
    pitanje_index = data.get('pitanje_index')
    
    igra = Igra.query.get(igra_id)
    podaci = igra.get_podaci()
    
    print(f'SERVER: Prikazujem pitanje {pitanje_index} za igru {igra_id}')
    
    if pitanje_index < len(podaci['pitanja']):
        pitanje = podaci['pitanja'][pitanje_index]
        
        # Sačuvaj u state
        global trenutna_igra_state
        if igra.kviz_id in trenutna_igra_state:
            trenutna_igra_state[igra.kviz_id]['trenutno_pitanje'] = pitanje_index
            trenutna_igra_state[igra.kviz_id]['trenutno_pitanje_tekst'] = pitanje['tekst']
            trenutna_igra_state[igra.kviz_id]['prikazani_odgovori'] = []
            trenutna_igra_state[igra.kviz_id]['odgovaranje_aktivno'] = False
        
        print(f'SERVER: Emitujem ko_zna_zna_pitanje u room kviz_{igra.kviz_id}')
        socketio.emit('ko_zna_zna_pitanje', {
            'tekst': pitanje['tekst'],
            'pitanje_index': pitanje_index
        }, room=f'kviz_{igra.kviz_id}')


@socketio.on('prikazi_odgovor')
def handle_prikazi_odgovor(data):
    igra_id = data.get('igra_id')
    pitanje_index = data.get('pitanje_index')
    odgovor_index = data.get('odgovor_index')
    
    igra = Igra.query.get(igra_id)
    podaci = igra.get_podaci()
    pitanje = podaci['pitanja'][pitanje_index]
    
    print(f'SERVER: Prikazujem odgovor {odgovor_index} za pitanje {pitanje_index}')
    
    odgovor_data = {
        'odgovor': pitanje['odgovori'][odgovor_index],
        'odgovor_index': odgovor_index
    }
    
    # Sačuvaj u state
    global trenutna_igra_state
    if igra.kviz_id in trenutna_igra_state:
        trenutna_igra_state[igra.kviz_id]['prikazani_odgovori'].append(odgovor_data)
    
    socketio.emit('ko_zna_zna_odgovor', odgovor_data, room=f'kviz_{igra.kviz_id}')


@socketio.on('start_odgovaranje')
def handle_start_odgovaranje(data):
    igra_id = data.get('igra_id')
    igra = Igra.query.get(igra_id)
    
    global trenutna_igra_state
    if igra.kviz_id in trenutna_igra_state:
        trenutna_igra_state[igra.kviz_id]['odgovori_igraca'] = []
        trenutna_igra_state[igra.kviz_id]['odgovaranje_aktivno'] = True
    
    socketio.emit('ko_zna_zna_start', {}, room=f'kviz_{igra.kviz_id}')
    
    socketio.emit('ko_zna_zna_start', {}, room=f'kviz_{igra.kviz_id}')


@socketio.on('igrac_odgovorio')
def handle_igrac_odgovorio(data):
    igrac_id = data.get('igrac_id')
    igra_id = data.get('igra_id')
    vreme = datetime.now()
    
    igrac = Igrac.query.get(igrac_id)
    igra = Igra.query.get(igra_id)
    
    global trenutna_igra_state
    if igra.kviz_id in trenutna_igra_state:
        trenutna_igra_state[igra.kviz_id]['odgovori_igraca'].append({
            'igrac_id': igrac.id,
            'ime': igrac.korisnicko_ime,
            'vreme': vreme.isoformat()
        })
    
    # Pošalji voditelju
    socketio.emit('igrac_kliknuo', {
        'igrac_id': igrac.id,
        'ime': igrac.korisnicko_ime,
        'vreme': vreme.isoformat(),
        'redosled': len(trenutna_igra_state[igra.kviz_id]['odgovori_igraca'])
    }, room=f'kviz_{igra.kviz_id}')


@socketio.on('validacija_odgovora')
def handle_validacija(data):
    igrac_id = data.get('igrac_id')
    tacan = data.get('tacan')
    igra_id = data.get('igra_id')
    odgovor_tekst = data.get('odgovor_tekst', '')
    
    igrac = Igrac.query.get(igrac_id)
    igra = Igra.query.get(igra_id)
    
    poeni = 10 if tacan else -5
    igrac.poeni += poeni
    
    # Snimi akciju
    akcija = AkcijaIgre(
        igra_id=igra.id,
        igrac_id=igrac.id,
        tip_akcije='odgovor',
        poeni_dobijeni=poeni
    )
    db.session.add(akcija)
    db.session.commit()
    
    # Pronađi da li ima još igrača u redu
    ima_sledeceg = False
    sledeci_igrac = None
    
    global trenutna_igra_state
    if igra.kviz_id in trenutna_igra_state and not tacan:
        odgovori = trenutna_igra_state[igra.kviz_id].get('odgovori_igraca', [])
        # Pronađi poziciju ovog igrača
        pozicija = None
        for i, odg in enumerate(odgovori):
            if odg['igrac_id'] == igrac_id:
                pozicija = i
                break
        
        # Proveri ima li još igrača posle njega
        if pozicija is not None and pozicija + 1 < len(odgovori):
            ima_sledeceg = True
            sledeci_igrac = odgovori[pozicija + 1]
    
    socketio.emit('validacija_odgovora', {
        'igrac_id': igrac.id,
        'ime': igrac.korisnicko_ime,
        'tacan': tacan,
        'poeni': poeni,
        'ukupno_poena': igrac.poeni,
        'odgovor_tekst': odgovor_tekst,
        'ima_sledeceg': ima_sledeceg,
        'sledeci_igrac': sledeci_igrac
    }, room=f'kviz_{igra.kviz_id}')


@socketio.on('prikazi_naziv_igre')
def handle_prikazi_naziv_igre(data):
    igra_id = data.get('igra_id')
    
    igra = Igra.query.get(igra_id)
    
    if igra:
        podaci = json.loads(igra.podaci_json)
        naziv_runde = podaci.get('naziv_runde', 'Ko Zna Zna')
        
        socketio.emit('prikazi_naziv_igre', {
            'naziv_runde': naziv_runde
        }, room=f'kviz_{igra.kviz_id}')


@socketio.on('prikazi_bodovnu_tabelu')
def handle_prikazi_bodovnu_tabelu(data):
    igra_id = data.get('igra_id')
    igraci_data = data.get('igraci', [])
    
    igra = Igra.query.get(igra_id)
    
    if igra:
        socketio.emit('bodovna_tabela', {
            'igraci': igraci_data
        }, room=f'kviz_{igra.kviz_id}')


@socketio.on('vrati_asocijacije_prikaz')
def handle_vrati_asocijacije(data):
    igra_id = data.get('igra_id')
    igra = Igra.query.get(igra_id)
    
    if igra:
        global trenutna_igra_state
        otvorena_polja = []
        pogodjena_kolone = []
        
        if igra.kviz_id in trenutna_igra_state:
            otvorena_polja = trenutna_igra_state[igra.kviz_id].get('otvorena_polja', [])
            pogodjena_kolone = trenutna_igra_state[igra.kviz_id].get('pogodjena_kolone', [])
        
        podaci = igra.get_podaci()
        
        # Pošalji event za vraćanje asocijacija prikaza
        socketio.emit('vrati_asocijacije_prikaz', {
            'otvorena_polja': otvorena_polja,
            'pogodjena_kolone': pogodjena_kolone,
            'resenja': podaci.get('kolone', {})
        }, room=f'kviz_{igra.kviz_id}')


# Asocijacije eventi
@socketio.on('asocijacije_glasanje_start')
def handle_asocijacije_glasanje(data):
    igra_id = data.get('igra_id')
    igra = Igra.query.get(igra_id)
    
    socketio.emit('asocijacije_glasanje_start', {}, room=f'kviz_{igra.kviz_id}')


@socketio.on('glas_za_polje')
def handle_glas(data):
    igrac_id = data.get('igrac_id')
    polje = data.get('polje')
    igra_id = data.get('igra_id')
    
    igrac = Igrac.query.get(igrac_id)
    igra = Igra.query.get(igra_id)
    
    global trenutna_igra_state
    if igra.kviz_id not in trenutna_igra_state:
        trenutna_igra_state[igra.kviz_id] = {'glasovi': {}, 'otvorena_polja': [], 'pogodjena_kolone': []}
    
    if 'glasovi' not in trenutna_igra_state[igra.kviz_id]:
        trenutna_igra_state[igra.kviz_id]['glasovi'] = {}
    
    # Provjeri da li je polje već otvoreno ili kolona pogođena
    kolona = polje[0]  # A, B, C ili D
    otvorena_polja_ids = [p['polje'] for p in trenutna_igra_state[igra.kviz_id].get('otvorena_polja', [])]
    pogodjena_kolone = trenutna_igra_state[igra.kviz_id].get('pogodjena_kolone', [])
    
    if polje in otvorena_polja_ids or kolona in pogodjena_kolone:
        # Polje je već otvoreno ili kolona je pogođena - ignoriši glas
        return
    
    trenutna_igra_state[igra.kviz_id]['glasovi'][igrac.id] = polje
    
    # Prebroj glasove
    glasovi_count = {}
    for glas_polje in trenutna_igra_state[igra.kviz_id]['glasovi'].values():
        glasovi_count[glas_polje] = glasovi_count.get(glas_polje, 0) + 1
    
    socketio.emit('glasovi_update', {
        'glasovi': glasovi_count
    }, room=f'kviz_{igra.kviz_id}')


@socketio.on('otvori_polje')
def handle_otvori_polje(data):
    polje = data.get('polje')
    igra_id = data.get('igra_id')
    
    igra = Igra.query.get(igra_id)
    podaci = igra.get_podaci()
    
    # Pronađi tekst polja
    tekst = podaci['polja'].get(polje, '')
    
    global trenutna_igra_state
    if igra.kviz_id in trenutna_igra_state:
        if 'otvorena_polja' not in trenutna_igra_state[igra.kviz_id]:
            trenutna_igra_state[igra.kviz_id]['otvorena_polja'] = []
        trenutna_igra_state[igra.kviz_id]['otvorena_polja'].append({'polje': polje, 'tekst': tekst})
        trenutna_igra_state[igra.kviz_id]['glasovi'] = {}  # Resetuj glasove
    
    socketio.emit('polje_otvoreno', {
        'polje': polje,
        'tekst': tekst,
        'otvorena_polja': trenutna_igra_state[igra.kviz_id]['otvorena_polja']
    }, room=f'kviz_{igra.kviz_id}')


@socketio.on('asocijacije_pogodjanje_start')
def handle_pogodjanje_start(data):
    igra_id = data.get('igra_id')
    igra = Igra.query.get(igra_id)
    
    socketio.emit('asocijacije_pogodjanje_start', {}, room=f'kviz_{igra.kviz_id}')


@socketio.on('odgovor_asocijacija')
def handle_odgovor_asocijacija(data):
    igrac_id = data.get('igrac_id')
    kolona = data.get('kolona')
    odgovor = data.get('odgovor')
    igra_id = data.get('igra_id')
    vreme = datetime.now()
    
    igrac = Igrac.query.get(igrac_id)
    igra = Igra.query.get(igra_id)
    podaci = igra.get_podaci()
    
    tacan = False
    poeni = 0
    kasno = False  # Oznaka da je odgovor bio tačan ali neko je bio brži
    
    global trenutna_igra_state
    if igra.kviz_id not in trenutna_igra_state:
        trenutna_igra_state[igra.kviz_id] = {'otvorena_polja': [], 'pogodjena_kolone': []}
    
    # Provjeri odgovor
    if kolona == 'KONACNO':
        # Ne može se pogađati KONACNO dok nije pogođena bar jedna kolona
        broj_pogodenih = len(trenutna_igra_state[igra.kviz_id].get('pogodjena_kolone', []))
        if broj_pogodenih == 0:
            socketio.emit('odgovor_asocijacija_rezultat', {
                'igrac_id': igrac.id,
                'ime': igrac.korisnicko_ime,
                'kolona': kolona,
                'odgovor': odgovor,
                'tacan': False,
                'poeni': 0,
                'ukupno_poena': igrac.poeni,
                'poruka': 'Najpre morate pogoditi bar jednu kolonu!'
            }, room=f'kviz_{igra.kviz_id}')
            return
            
        if odgovor.lower().strip() == podaci['konacno'].lower().strip():
            # Provjeri da li je već neko pogodio konačno
            if trenutna_igra_state[igra.kviz_id].get('konacno_pogodeno', False):
                # Već je neko pogodio - pošalji poruku da je kasno
                socketio.emit('odgovor_asocijacija_rezultat', {
                    'igrac_id': igrac.id,
                    'ime': igrac.korisnicko_ime,
                    'kolona': kolona,
                    'odgovor': odgovor,
                    'tacan': False,
                    'kasno': True,  # Posebna oznaka da je bio tačan ali kasno
                    'poeni': 0,
                    'ukupno_poena': igrac.poeni
                }, room=f'kviz_{igra.kviz_id}')
                return
            
            tacan = True
            trenutna_igra_state[igra.kviz_id]['konacno_pogodeno'] = True
            
            # Poeni za konačno zavise od broja POGOĐENIH kolona
            broj_pogodenih_kolona = len(trenutna_igra_state[igra.kviz_id].get('pogodjena_kolone', []))
            if broj_pogodenih_kolona == 0:
                poeni = 12  # Nijedna kolona nije pogođena
            elif broj_pogodenih_kolona == 1:
                poeni = 12
            elif broj_pogodenih_kolona == 2:
                poeni = 10
            elif broj_pogodenih_kolona == 3:
                poeni = 8
            else:
                poeni = 6  # Sve 4 kolone pogođene
            
            # Otvori sva polja i sve kolone
            sva_polja = []
            sva_resenja = {}
            for kol in ['A', 'B', 'C', 'D']:
                sva_resenja[kol] = podaci['kolone'][kol]
                for i in range(1, 5):
                    polje_id = f'{kol}{i}'
                    sva_polja.append({
                        'polje': polje_id,
                        'tekst': podaci['polja'].get(polje_id, '')
                    })
            
            # Pošalji konačno pogođeno
            socketio.emit('konacno_pogodjena', {
                'resenje': podaci['konacno'],
                'sva_polja': sva_polja,
                'sva_resenja': sva_resenja,
                'poeni': poeni,
                'igrac_id': igrac.id,
                'ime': igrac.korisnicko_ime,
                'ukupno_poena': igrac.poeni + poeni  # Dodato za real-time update
            }, room=f'kviz_{igra.kviz_id}')
    else:
        if kolona in ['A', 'B', 'C', 'D']:
            # Provjeri da li kolona ima bar jedno otvoreno polje
            otvorena_u_koloni = [p for p in trenutna_igra_state[igra.kviz_id].get('otvorena_polja', []) if p['polje'].startswith(kolona)]
            if len(otvorena_u_koloni) == 0:
                socketio.emit('odgovor_asocijacija_rezultat', {
                    'igrac_id': igrac.id,
                    'ime': igrac.korisnicko_ime,
                    'kolona': kolona,
                    'odgovor': odgovor,
                    'tacan': False,
                    'poeni': 0,
                    'ukupno_poena': igrac.poeni,
                    'poruka': f'Kolona {kolona} nema otvorenih polja!'
                }, room=f'kviz_{igra.kviz_id}')
                return
            
            if odgovor.lower().strip() == podaci['kolone'][kolona].lower().strip():
                # Provjeri da li je već pogođeno
                if kolona not in trenutna_igra_state[igra.kviz_id].get('pogodjena_kolone', []):
                    tacan = True
                    # Izračunaj poene
                    broj_otvorenih_kolona = len([p for p in trenutna_igra_state[igra.kviz_id]['otvorena_polja'] if p['polje'].startswith(kolona)])
                    poeni = max(3, 7 - broj_otvorenih_kolona)
                    
                    # Dodaj u pogođene
                    if 'pogodjena_kolone' not in trenutna_igra_state[igra.kviz_id]:
                        trenutna_igra_state[igra.kviz_id]['pogodjena_kolone'] = []
                    trenutna_igra_state[igra.kviz_id]['pogodjena_kolone'].append(kolona)
                    
                    # Otvori sva polja te kolone
                    sva_polja_kolone = []
                    for i in range(1, 5):
                        polje_id = f'{kolona}{i}'
                        if polje_id not in [p['polje'] for p in trenutna_igra_state[igra.kviz_id]['otvorena_polja']]:
                            trenutna_igra_state[igra.kviz_id]['otvorena_polja'].append({
                                'polje': polje_id,
                                'tekst': podaci['polja'].get(polje_id, '')
                            })
                        sva_polja_kolone.append({
                            'polje': polje_id,
                            'tekst': podaci['polja'].get(polje_id, '')
                        })
                    
                    # Pošalji da je kolona pogođena
                    socketio.emit('kolona_pogodjena', {
                        'kolona': kolona,
                        'sva_polja': sva_polja_kolone,
                        'resenje': podaci['kolone'][kolona],  # Dodaj rešenje kolone
                        'poeni': poeni,
                        'igrac_id': igrac.id,
                        'ime': igrac.korisnicko_ime,
                        'ukupno_poena': igrac.poeni + poeni,  # Dodato za real-time update
                        'otvorena_polja': trenutna_igra_state[igra.kviz_id]['otvorena_polja']
                    }, room=f'kviz_{igra.kviz_id}')
                else:
                    # Kolona je već pogođena - odgovor je bio tačan ali kasno
                    kasno = True
    
    if tacan:
        igrac.poeni += poeni
        
        # Snimi akciju
        akcija = AkcijaIgre(
            igra_id=igra.id,
            igrac_id=igrac.id,
            tip_akcije='pogadjanje',
            sadrzaj=f'{kolona}:{odgovor}',
            poeni_dobijeni=poeni
        )
        db.session.add(akcija)
        db.session.commit()
        
        # NE prikazuj bodovnu tabelu automatski - igra se nastavlja
    
    # Obavijesti voditelja (za kolone, ne za konačno jer to već ima svoj emit)
    if kolona != 'KONACNO':
        socketio.emit('odgovor_asocijacija_rezultat', {
            'igrac_id': igrac.id,
            'ime': igrac.korisnicko_ime,
            'kolona': kolona,
            'odgovor': odgovor,
            'tacan': tacan,
            'kasno': kasno,  # Neko je bio brži
            'poeni': poeni,
            'ukupno_poena': igrac.poeni  # Dodato za real-time update
        }, room=f'kviz_{igra.kviz_id}')


def posalji_bodovnu_tabelu(kviz_id):
    igraci = Igrac.query.filter_by(kviz_id=kviz_id).order_by(Igrac.poeni.desc()).all()
    
    igraci_data = [{
        'id': i.id,
        'ime': i.korisnicko_ime,
        'poeni': i.poeni
    } for i in igraci]
    
    socketio.emit('bodovna_tabela', {
        'igraci': igraci_data
    }, room=f'kviz_{kviz_id}')


@socketio.on('prikazi_bodove')
def handle_prikazi_bodove(data):
    kviz_id = data.get('kviz_id')
    posalji_bodovnu_tabelu(kviz_id)


if __name__ == '__main__':
    socketio.run(app, debug=True, host='0.0.0.0', port=5000)
