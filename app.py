"""Domski Kviz — Flask + Socket.IO server.

Server je jedini izvor identiteta (iz Flask sesije), faze runde i bodova.
Klijenti šalju komande, server ih proverava i odgovara ACK-om
`{"ok": bool, "greska"?: str, ...}`, a promene stanja emituje po ulozi:

* `kviz_<id>`          monitori i igrači (javni prikaz)
* `kviz_<id>_monitor`  samo monitori
* `kviz_<id>_voditelj` samo voditelj (red za odgovor, glasovi, tuđi odgovori)
* `igrac_<id>`         lične poruke jednom igraču
"""

import io
import json
import logging
import os
import platform
import re
import subprocess
import time
import secrets
import socket as net
import threading
from datetime import datetime
from functools import wraps

from dotenv import load_dotenv
import segno
import segno.helpers
from flask import (Flask, Response, abort, render_template, request, session, redirect, url_for, jsonify,
                   send_file)
from flask_socketio import SocketIO, join_room, leave_room, rooms
from sqlalchemy import func, select, update

import igra_logika as logika
from database import db, init_db, Kreator, Kviz, Igra, Igrac, AkcijaIgre

load_dotenv()
logging.basicConfig(level=os.environ.get('LOG_LEVEL', 'INFO'),
                    format='%(asctime)s %(levelname)s %(name)s: %(message)s')
log = logging.getLogger('domski_kviz')

app = Flask(__name__)


def _tajni_kljuc(flask_app):
    """SECRET_KEY iz okruženja; lokalno se generiše i čuva u instance folderu."""
    kljuc = os.environ.get('SECRET_KEY')
    if kljuc:
        return kljuc
    if os.environ.get('DOMSKI_KVIZ_PRODUCTION') == '1':
        raise RuntimeError('U produkciji SECRET_KEY mora biti zadat kroz okruženje.')
    os.makedirs(flask_app.instance_path, exist_ok=True)
    putanja = os.path.join(flask_app.instance_path, 'secret_key')
    if os.path.exists(putanja):
        with open(putanja) as f:
            return f.read().strip()
    kljuc = secrets.token_hex(32)
    with open(putanja, 'w') as f:
        f.write(kljuc)
    os.chmod(putanja, 0o600)
    return kljuc


app.config.update(
    SECRET_KEY=_tajni_kljuc(app),
    SQLALCHEMY_DATABASE_URI=os.environ.get('DATABASE_URL', 'sqlite:///domski_kviz.db'),
    SQLALCHEMY_TRACK_MODIFICATIONS=False,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE='Lax',
    MAX_CONTENT_LENGTH=2 * 1024 * 1024,
)

init_db(app)

_socketio_opcije = {}
if os.environ.get('CORS_ORIGINS'):
    # Podrazumevano Engine.IO prihvata samo isti origin.
    _socketio_opcije['cors_allowed_origins'] = [
        o.strip() for o in os.environ['CORS_ORIGINS'].split(',') if o.strip()
    ]
socketio = SocketIO(app, **_socketio_opcije)

# Stanje runde po kvizu (kviz_id -> dict). Ne šalje se klijentima direktno.
trenutna_igra_state = {}
# Privremeni prikaz monitora (kviz_id -> {'tip': 'bodovi'|'pravila', ...}).
prikaz_monitora = {}
# Veze (sid -> {'uloga', 'kviz_id', 'igrac_id'}), određene iz sesije pri join_kviz.
veze = {}
# Serijalizuje izmene stanja i bodova (handleri rade u više niti).
lock = threading.RLock()


# Stanje runde se ne čuva između pokretanja procesa, pa aktivni kvizovi iz
# prethodnog pokretanja počinju kao pauzirani.
with app.app_context():
    _broj = Kviz.query.filter_by(aktivan=True).update({'aktivan': False})
    db.session.commit()
    if _broj:
        log.info('Pri startu pauzirano %d aktivnih kvizova', _broj)


# ========================
# Pomoćne funkcije
# ========================

def soba(kviz_id):
    return f'kviz_{kviz_id}'


def soba_monitor(kviz_id):
    return f'kviz_{kviz_id}_monitor'


def soba_voditelj(kviz_id):
    return f'kviz_{kviz_id}_voditelj'


def soba_igrac(igrac_id):
    return f'igrac_{igrac_id}'


def emit_svima(dogadjaj, podaci, kviz_id):
    """Javni događaj: monitori, igrači i voditelj."""
    socketio.emit(dogadjaj, podaci, to=soba(kviz_id))
    socketio.emit(dogadjaj, podaci, to=soba_voditelj(kviz_id))


def emit_voditelju(dogadjaj, podaci, kviz_id):
    socketio.emit(dogadjaj, podaci, to=soba_voditelj(kviz_id))


def odbij(poruka):
    return {'ok': False, 'greska': poruka}


class Odbijeno(Exception):
    """Komanda nije dozvoljena u trenutnom stanju."""


def ceo_broj(vrednost, naziv):
    if isinstance(vrednost, bool):
        raise Odbijeno(f'Neispravna vrednost: {naziv}')
    try:
        return int(vrednost)
    except (TypeError, ValueError):
        raise Odbijeno(f'Neispravna vrednost: {naziv}')


def igrac_povezan(igrac_id):
    return any(v.get('igrac_id') == igrac_id for v in veze.values())


def lan_adresa():
    """Najverovatnija LAN adresa računara (UDP connect ne šalje pakete)."""
    try:
        with net.socket(net.AF_INET, net.SOCK_DGRAM) as s:
            s.connect(('10.255.255.255', 1))
            return s.getsockname()[0]
    except OSError:
        return None


# ========================
# PRIJAVA: link, QR kod i Wi-Fi mreža
# ========================

WIFI_NAZIV = os.environ.get('WIFI_NAZIV', '').strip() or None
WIFI_LOZINKA = os.environ.get('WIFI_LOZINKA', '') or None
_wifi_kes = {'vreme': -1e9, 'naziv': None}
# Na Windowsu (pokretač bez konzole) sistemski alati ne smeju da otvaraju crni prozor.
BEZ_KONZOLE = getattr(subprocess, 'CREATE_NO_WINDOW', 0)


def parsiraj_wifi(alat, izlaz):
    """Izvlači naziv aktivne Wi-Fi mreže iz izlaza sistemskog alata."""
    for linija in izlaz.splitlines():
        linija = linija.strip()
        if alat == 'nmcli' and linija.startswith('yes:'):
            return linija[4:].replace('\\:', ':') or None
        if alat == 'iwgetid' and linija:
            return linija
        if alat == 'netsh' and linija.startswith('SSID') and ':' in linija:
            return linija.split(':', 1)[1].strip() or None
        if alat == 'networksetup' and linija.startswith('Current Wi-Fi Network:'):
            return linija.split(':', 1)[1].strip() or None
    return None


def _ocitaj_wifi():
    komande = {
        'Linux': [['nmcli', '-t', '-f', 'active,ssid', 'dev', 'wifi', 'list', '--rescan', 'no'], ['iwgetid', '-r']],
        'Windows': [['netsh', 'wlan', 'show', 'interfaces']],
        'Darwin': [['networksetup', '-getairportnetwork', 'en0']],
    }.get(platform.system(), [])
    for komanda in komande:
        try:
            izlaz = subprocess.run(komanda, capture_output=True, text=True, errors='replace', timeout=3,
                                   creationflags=BEZ_KONZOLE).stdout
        except (OSError, subprocess.SubprocessError):
            continue
        naziv = parsiraj_wifi(komanda[0], izlaz)
        if naziv:
            return naziv
    return None


def wifi_naziv():
    """Wi-Fi mreža na kojoj je server (isti ruter kao igrači). WIFI_NAZIV u .env ima prednost."""
    if WIFI_NAZIV:
        return WIFI_NAZIV
    sada = time.monotonic()
    if sada - _wifi_kes['vreme'] > 60:
        _wifi_kes.update(vreme=sada, naziv=_ocitaj_wifi())
    return _wifi_kes['naziv']


def osnovna_adresa():
    """Adresa servera kakvu vide drugi uređaji: localhost se menja LAN adresom."""
    osnova = request.host_url.rstrip('/')
    if request.host.split(':')[0] in ('localhost', '127.0.0.1'):
        lan = lan_adresa()
        if lan:
            port = request.host.split(':')[1] if ':' in request.host else None
            osnova = f'{request.scheme}://{lan}' + (f':{port}' if port else '')
    return osnova


def link_igraca(kviz_id):
    return f'{osnovna_adresa()}{url_for("igrac_login", kviz=kviz_id)}'


def prijava_info(kviz_id):
    naziv = wifi_naziv()
    return {
        'link': link_igraca(kviz_id),
        'qr': url_for('qr_prijava', kviz_id=kviz_id),
        'wifi': naziv,
        'wifi_qr': url_for('qr_wifi') if naziv and WIFI_LOZINKA else None,
    }


def svg_qr(qr):
    buf = io.BytesIO()
    qr.save(buf, kind='svg', scale=10, border=2, dark='#0b1020', light='#ffffff', xmldecl=False)
    return Response(buf.getvalue(), mimetype='image/svg+xml', headers={'Cache-Control': 'no-store'})


def rang_lista(kviz_id):
    igraci = (Igrac.query.filter_by(kviz_id=kviz_id)
              .order_by(Igrac.poeni.desc(), Igrac.id.asc()).all())
    return [{'id': i.id, 'ime': i.korisnicko_ime, 'poeni': i.poeni} for i in igraci]


def posalji_bodovnu_tabelu(kviz_id):
    emit_svima('bodovna_tabela', {'igraci': rang_lista(kviz_id)}, kviz_id)


def posle_promene_bodova(kviz_id):
    emit_voditelju('bodovi_update', {'igraci': rang_lista(kviz_id)}, kviz_id)
    if prikaz_monitora.get(kviz_id, {}).get('tip') == 'bodovi':
        posalji_bodovnu_tabelu(kviz_id)


def dodeli_poene(igrac_id, igra_id, poeni, tip_akcije, sadrzaj=None):
    """Atomarno uvećanje bodova i upis akcije u istoj transakciji. Vraća novi zbir."""
    try:
        db.session.execute(
            update(Igrac).where(Igrac.id == igrac_id).values(poeni=Igrac.poeni + poeni))
        db.session.add(AkcijaIgre(igra_id=igra_id, igrac_id=igrac_id, tip_akcije=tip_akcije,
                                  sadrzaj=sadrzaj, poeni_dobijeni=poeni))
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
    return db.session.execute(select(Igrac.poeni).where(Igrac.id == igrac_id)).scalar_one()


def otvorena_polja_lista(state):
    podaci = state['podaci']
    return [{'polje': p, 'tekst': podaci['polja'].get(p, '')} for p in state['otvorena_polja']]


def polja_kolone(state, kolona):
    podaci = state['podaci']
    return [{'polje': f'{kolona}{i}', 'tekst': podaci['polja'].get(f'{kolona}{i}', '')}
            for i in range(1, 5)]


def info_igre(state):
    return {'igra_id': state['igra_id'], 'tip_igre': state['tip_igre'],
            'naziv_runde': state['naziv_runde']}


def nova_runda(igra):
    return {
        'igra_id': igra.id,
        'tip_igre': igra.tip_igre,
        'naziv_runde': igra.naziv_runde,
        'podaci': igra.get_podaci(),
        # Ko Zna Zna
        'pitanje_index': None,
        'prikazani_odgovori': [],
        'buzzer_otvoren': False,
        'pitanje_zavrseno': False,
        'red': [],
        # Asocijacije
        'faza': None,
        'otvorena_polja': [],
        'glasovi': {},
        'pogodjena_kolone': [],
        'konacno_pogodeno': False,
    }


def trenutna_runda(kviz_id, data, tip=None):
    state = trenutna_igra_state.get(kviz_id)
    if not state:
        raise Odbijeno('Nijedna runda nije pokrenuta.')
    if data.get('igra_id') is not None and ceo_broj(data['igra_id'], 'igra_id') != state['igra_id']:
        raise Odbijeno('Komanda se odnosi na rundu koja nije aktivna.')
    if tip and state['tip_igre'] != tip:
        raise Odbijeno('Komanda ne odgovara tipu aktivne runde.')
    return state


def zahtevaj_aktivan(kviz):
    if not kviz.aktivan:
        raise Odbijeno('Kviz je pauziran.')


# ========================
# Snapshot stanja po ulozi (reconnect, povratak sa bodova, nastavak)
# ========================

def kzz_glasovi_brojanje(state):
    brojanje = {}
    for polje in state['glasovi'].values():
        brojanje[polje] = brojanje.get(polje, 0) + 1
    return brojanje


def _emit_tabla(state, to):
    """Otvorena polja, rešene kolone i konačno, samo ono što je javno otkriveno."""
    podaci = state['podaci']
    otvorena = otvorena_polja_lista(state)
    for p in otvorena:
        socketio.emit('polje_otvoreno', {**p, 'otvorena_polja': otvorena, 'obnova': True}, to=to)
    for kolona in state['pogodjena_kolone']:
        socketio.emit('kolona_pogodjena', {
            'kolona': kolona, 'resenje': podaci['kolone'][kolona],
            'sva_polja': polja_kolone(state, kolona), 'igrac_id': None, 'obnova': True,
        }, to=to)
    if state['konacno_pogodeno']:
        socketio.emit('konacno_pogodjena', {
            'resenje': podaci['konacno'], 'sva_polja': otvorena,
            'sva_resenja': dict(podaci['kolone']), 'igrac_id': None, 'obnova': True,
        }, to=to)


def posalji_stanje(uloga, kviz_id, to, igrac_id=None):
    state = trenutna_igra_state.get(kviz_id)
    if uloga == 'voditelj':
        socketio.emit('bodovi_update', {'igraci': rang_lista(kviz_id)}, to=to)
    if uloga == 'igrac' and igrac_id:
        igrac = db.session.get(Igrac, igrac_id)
        if igrac:
            socketio.emit('moji_poeni', {'poeni': igrac.poeni}, to=to)

    if state:
        socketio.emit('igra_pokrenuta', {**info_igre(state), 'obnova': True}, to=to)
        if state['tip_igre'] == 'ko_zna_zna':
            _posalji_kzz(state, uloga, to, igrac_id)
        else:
            _posalji_asoc(state, uloga, to, igrac_id)

    if uloga == 'monitor':
        prikaz = prikaz_monitora.get(kviz_id)
        if prikaz and prikaz['tip'] == 'bodovi':
            socketio.emit('bodovna_tabela', {'igraci': rang_lista(kviz_id)}, to=to)
        elif prikaz and prikaz['tip'] == 'pravila':
            socketio.emit('prikazi_pravila', {'tip_igre': prikaz['tip_igre']}, to=to)
        elif prikaz and prikaz['tip'] == 'prijava':
            socketio.emit('prikazi_prijavu', prijava_info(kviz_id), to=to)


def _posalji_kzz(state, uloga, to, igrac_id):
    indeks = state['pitanje_index']
    if uloga == 'voditelj':
        socketio.emit('voditelj_kzz_stanje', {
            'pitanje_index': indeks,
            'prikazani': [o['odgovor_index'] for o in state['prikazani_odgovori']],
            'buzzer_otvoren': state['buzzer_otvoren'],
            'pitanje_zavrseno': state['pitanje_zavrseno'],
        }, to=to)
        for unos in state['red']:
            socketio.emit('igrac_kliknuo', dict(unos), to=to)
        return
    if indeks is None or state['pitanje_zavrseno']:
        return
    pitanje = state['podaci']['pitanja'][indeks]
    socketio.emit('ko_zna_zna_pitanje', {'tekst': pitanje['tekst'], 'pitanje_index': indeks}, to=to)
    if uloga == 'monitor':
        for odgovor in state['prikazani_odgovori']:
            socketio.emit('ko_zna_zna_odgovor', odgovor, to=to)
        if state['buzzer_otvoren']:
            socketio.emit('ko_zna_zna_start', {'pitanje_index': indeks}, to=to)
    elif uloga == 'igrac' and state['buzzer_otvoren']:
        moj = next((u for u in state['red'] if u['igrac_id'] == igrac_id), None)
        if moj:
            socketio.emit('odgovor_primljen', {'redosled': moj['redosled'], 'status': moj['status']}, to=to)
        else:
            socketio.emit('ko_zna_zna_start', {'pitanje_index': indeks}, to=to)


def _posalji_asoc(state, uloga, to, igrac_id):
    _emit_tabla(state, to)
    if uloga == 'voditelj':
        socketio.emit('asoc_stanje', {
            'faza': state['faza'],
            'otvorena_polja': list(state['otvorena_polja']),
            'pogodjena_kolone': list(state['pogodjena_kolone']),
            'konacno_pogodeno': state['konacno_pogodeno'],
        }, to=to)
        socketio.emit('glasovi_update', {'glasovi': kzz_glasovi_brojanje(state)}, to=to)
    elif uloga == 'igrac':
        if state['faza'] == 'glasanje':
            socketio.emit('asocijacije_glasanje_start', {
                'moj_glas': state['glasovi'].get(igrac_id)}, to=to)
        elif state['faza'] == 'pogadjanje':
            socketio.emit('asocijacije_pogodjanje_start', {}, to=to)


# ========================
# Dekoratori Socket.IO komandi
# ========================

def _izvrsi(fn, *args):
    try:
        rezultat = fn(*args)
    except Odbijeno as e:
        db.session.rollback()
        return odbij(str(e))
    except Exception:
        db.session.rollback()
        log.exception('Greška u komandi %s', fn.__name__)
        return odbij('Greška na serveru. Pokušaj ponovo.')
    return rezultat if rezultat is not None else {'ok': True}


def komanda_voditelja(fn):
    @wraps(fn)
    def omotac(data=None):
        data = data if isinstance(data, dict) else {}
        veza = veze.get(request.sid)
        if not veza or veza['uloga'] != 'voditelj':
            return odbij('Samo voditelj ovog kviza može da izvrši ovu komandu.')
        with lock:
            kviz = db.session.get(Kviz, veza['kviz_id'])
            if not kviz:
                return odbij('Kviz ne postoji.')
            return _izvrsi(fn, data, kviz)
    return omotac


def komanda_igraca(fn):
    @wraps(fn)
    def omotac(data=None):
        data = data if isinstance(data, dict) else {}
        veza = veze.get(request.sid)
        if not veza or veza['uloga'] != 'igrac':
            return odbij('Nisi prijavljen kao igrač ovog kviza.')
        with lock:
            igrac = db.session.get(Igrac, veza['igrac_id'])
            if not igrac or igrac.kviz_id != veza['kviz_id']:
                return odbij('Sesija igrača nije važeća. Prijavi se ponovo.')
            kviz = db.session.get(Kviz, igrac.kviz_id)
            if not kviz or not kviz.aktivan:
                return odbij('Kviz je pauziran.')
            return _izvrsi(fn, data, kviz, igrac)
    return omotac


# ========================
# RUTE - Početna i Login
# ========================

def trenutni_kreator():
    kreator_id = session.get('kreator_id')
    if kreator_id is None:
        return None
    kreator = db.session.get(Kreator, kreator_id)
    if not kreator:
        session.pop('kreator_id', None)
    return kreator


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/kreator/login', methods=['GET', 'POST'])
def kreator_login():
    if request.method == 'POST':
        lozinka = request.form.get('lozinka') or ''
        if not lozinka:
            return render_template('kreator/login.html', error='Unesite lozinku')

        # Lozinka je identifikator: postojeći kreator ili novi nalog.
        kreator = None
        for k in Kreator.query.all():
            try:
                if k.provjeri_lozinku(lozinka):
                    kreator = k
                    break
            except ValueError:
                continue

        if not kreator:
            if len(lozinka) < 8:
                return render_template(
                    'kreator/login.html',
                    error='Nova lozinka mora imati bar 8 znakova (ona je i tvoj identifikator).')
            kreator = Kreator(lozinka_hash=Kreator.hash_lozinka(lozinka))
            db.session.add(kreator)
            db.session.commit()
            log.info('Kreiran novi kreator %s', kreator.id)

        session['kreator_id'] = kreator.id
        session['user_type'] = 'kreator'
        return redirect(url_for('kreator_dashboard'))

    return render_template('kreator/login.html')


@app.route('/kreator/dashboard')
def kreator_dashboard():
    kreator = trenutni_kreator()
    if not kreator:
        return redirect(url_for('kreator_login'))
    kvizovi = Kviz.query.filter_by(kreator_id=kreator.id).order_by(Kviz.datum_kreiranja.desc()).all()
    return render_template('kreator/dashboard.html', kvizovi=kvizovi,
                           poruka=request.args.get('poruka'), greska=request.args.get('greska'))


@app.route('/kreator/logout')
def kreator_logout():
    session.pop('kreator_id', None)
    session.pop('user_type', None)
    session.pop('aktivni_kviz_id', None)
    return redirect(url_for('index'))


def aktivni_kvizovi():
    db.session.expire_all()
    return Kviz.query.filter_by(aktivan=True).order_by(Kviz.id).all()


@app.route('/igrac/login', methods=['GET', 'POST'])
def igrac_login():
    izabran = request.values.get('kviz', type=int) or request.values.get('kviz_id', type=int)
    poruka = request.args.get('poruka')

    def prikazi(error=None, ime=''):
        return render_template('igrac/login.html', error=error or poruka, kvizovi=aktivni_kvizovi(),
                               izabran=izabran, ime=ime)

    if request.method == 'POST':
        korisnicko_ime = ' '.join((request.form.get('korisnicko_ime') or '').split())
        if not korisnicko_ime:
            return prikazi('Unesite korisničko ime')
        if len(korisnicko_ime) > logika.MAX_IME_IGRACA:
            return prikazi(f'Ime može imati najviše {logika.MAX_IME_IGRACA} znakova', korisnicko_ime)

        aktivni = aktivni_kvizovi()
        if not aktivni:
            return prikazi('Trenutno nema aktivnih kvizova. Sačekajte da voditelj pokrene kviz.', korisnicko_ime)
        if izabran:
            kviz = next((k for k in aktivni if k.id == izabran), None)
            if not kviz:
                return prikazi('Izabrani kviz nije aktivan.', korisnicko_ime)
        elif len(aktivni) == 1:
            kviz = aktivni[0]
        else:
            return prikazi('Izaberi kviz kome se pridružuješ.', korisnicko_ime)

        with lock:
            igrac = (Igrac.query.filter(Igrac.kviz_id == kviz.id,
                                        func.lower(Igrac.korisnicko_ime) == korisnicko_ime.lower())
                     .order_by(Igrac.id).first())
            if igrac:
                # Povratak je dozvoljen istom browseru ili ako to ime trenutno nije povezano.
                if session.get('igrac_id') != igrac.id and igrac_povezan(igrac.id):
                    return prikazi('To ime je već zauzeto u ovom kvizu. Izaberi drugo.', korisnicko_ime)
            else:
                igrac = Igrac(kviz_id=kviz.id, korisnicko_ime=korisnicko_ime)
                db.session.add(igrac)
                db.session.commit()
                log.info('Igrač %s pridružen kvizu %s', igrac.id, kviz.id)
                emit_voditelju('bodovi_update', {'igraci': rang_lista(kviz.id)}, kviz.id)

        session['igrac_id'] = igrac.id
        session['user_type'] = 'igrac'
        return redirect(url_for('igrac_igra'))

    return prikazi()


@app.route('/igrac/igra')
def igrac_igra():
    igrac = db.session.get(Igrac, session['igrac_id']) if 'igrac_id' in session else None
    if not igrac:
        session.pop('igrac_id', None)
        return redirect(url_for('igrac_login', poruka='Prijavi se da bi učestvovao.'))
    return render_template('igrac/igra.html', igrac=igrac, kviz=igrac.kviz)


@app.route('/monitor')
def monitor():
    izabran = request.args.get('kviz', type=int)
    aktivni = aktivni_kvizovi()
    if izabran:
        kviz = db.session.get(Kviz, izabran)
    else:
        kviz = aktivni[0] if len(aktivni) == 1 else None
    return render_template('monitor/prikaz.html', kviz=kviz, fiksiran=bool(izabran and kviz),
                           kvizovi=aktivni)


# ========================
# KREIRANJE KVIZA
# ========================

@app.route('/kreator/kreiraj_kviz', methods=['GET', 'POST'])
def kreiraj_kviz():
    kreator = trenutni_kreator()
    if not kreator:
        if request.method == 'POST':
            return jsonify({'success': False, 'greske': ['Sesija je istekla. Prijavite se ponovo.']}), 401
        return redirect(url_for('kreator_login'))

    if request.method == 'POST':
        greske, kviz_data = logika.validiraj_kviz(request.get_json(silent=True))
        if greske:
            return jsonify({'success': False, 'greske': greske}), 400

        kviz = sacuvaj_kviz(kreator, kviz_data)
        return jsonify({'success': True, 'kviz_id': kviz.id})

    return render_template('kreator/kreiraj_kviz.html')


def sacuvaj_kviz(kreator, kviz_data):
    """Upisuje validiran kviz (rezultat validiraj_kviz) sa igrama po redu."""
    kviz = Kviz(naziv=kviz_data['naziv'], kreator_id=kreator.id)
    db.session.add(kviz)
    db.session.flush()
    for idx, igra_data in enumerate(kviz_data['igre'], start=1):
        igra = Igra(kviz_id=kviz.id, tip_igre=igra_data['tip_igre'],
                    naziv_runde=igra_data['naziv_runde'], redosled=idx)
        igra.set_podaci(igra_data['podaci'])
        db.session.add(igra)
    db.session.commit()
    return kviz


# ========================
# IZVOZ I UVOZ KVIZA
# ========================

FORMAT_IZVOZA = 'domski-kviz'
VERZIJA_IZVOZA = 1


def kviz_za_izvoz(kviz):
    """Sadržaj kviza bez igrača, bodova i stanja; isti oblik koji prima kreiranje."""
    return {
        'format': FORMAT_IZVOZA,
        'verzija': VERZIJA_IZVOZA,
        'naziv': kviz.naziv,
        'igre': [{'tip_igre': i.tip_igre, 'naziv_runde': i.naziv_runde, 'podaci': i.get_podaci()}
                 for i in sorted(kviz.igre, key=lambda i: i.redosled)],
    }


def ime_fajla(naziv):
    osnova = re.sub(r'[^\w\- ]+', '', naziv, flags=re.UNICODE).strip().replace(' ', '-') or 'kviz'
    return f'{osnova[:60]}.domski-kviz.json'


@app.route('/kreator/kviz/<int:kviz_id>/izvoz')
def izvoz_kviza(kviz_id):
    kviz, greska = kviz_vlasnika(kviz_id)
    if greska:
        return greska
    sadrzaj = json.dumps(kviz_za_izvoz(kviz), ensure_ascii=False, indent=2).encode('utf-8')
    return send_file(io.BytesIO(sadrzaj), mimetype='application/json', as_attachment=True,
                     download_name=ime_fajla(kviz.naziv), max_age=0)


@app.route('/kreator/uvoz', methods=['POST'])
def uvoz_kviza():
    """Uvozi kviz iz izvezenog JSON fajla (polje 'fajl') kao novi kviz prijavljenog kreatora."""
    kreator = trenutni_kreator()
    if not kreator:
        return redirect(url_for('kreator_login'))
    fajl = request.files.get('fajl')
    if not fajl or not fajl.filename:
        return redirect(url_for('kreator_dashboard', greska='Izaberite fajl sa kvizom.'))
    try:
        podaci = json.loads(fajl.read().decode('utf-8-sig'))
    except (UnicodeDecodeError, ValueError):
        return redirect(url_for('kreator_dashboard', greska='Fajl nije ispravan JSON izvezenog kviza.'))
    if isinstance(podaci, dict) and podaci.get('format') not in (None, FORMAT_IZVOZA):
        return redirect(url_for('kreator_dashboard', greska='Fajl nije izvezen iz Domskog Kviza.'))
    if isinstance(podaci, dict) and isinstance(podaci.get('verzija'), int) and podaci['verzija'] > VERZIJA_IZVOZA:
        return redirect(url_for('kreator_dashboard', greska='Fajl je iz novije verzije aplikacije.'))
    greske, kviz_data = logika.validiraj_kviz(podaci)
    if greske:
        return redirect(url_for('kreator_dashboard', greska='Kviz nije uvezen: ' + ' '.join(greske[:3])))
    kviz = sacuvaj_kviz(kreator, kviz_data)
    return redirect(url_for('kreator_dashboard', poruka=f'Kviz „{kviz.naziv}” je uvezen ({len(kviz.igre)} igara).'))


# ========================
# VODITELJ - Upravljanje kvizom (HTTP)
# ========================

def kviz_vlasnika(kviz_id):
    """Vrati (kviz, None) ili (None, odgovor sa greškom)."""
    kreator = trenutni_kreator()
    if not kreator:
        return None, (jsonify({'success': False, 'error': 'Niste prijavljeni'}), 401)
    kviz = db.session.get(Kviz, kviz_id)
    if not kviz:
        return None, (jsonify({'success': False, 'error': 'Kviz ne postoji'}), 404)
    if kviz.kreator_id != kreator.id:
        return None, (jsonify({'success': False, 'error': 'Nemate pristup ovom kvizu'}), 403)
    return kviz, None


@app.route('/kreator/voditelj/<int:kviz_id>')
def voditelj(kviz_id):
    kreator = trenutni_kreator()
    if not kreator:
        return redirect(url_for('kreator_login'))
    db.session.expire_all()
    kviz = db.session.get(Kviz, kviz_id)
    if not kviz or kviz.kreator_id != kreator.id:
        return redirect(url_for('kreator_dashboard'))

    session['aktivni_kviz_id'] = kviz_id
    igre_data = [{
        'id': igra.id,
        'tip_igre': igra.tip_igre,
        'naziv_runde': igra.naziv_runde,
        'redosled': igra.redosled,
        'podaci_json': igra.podaci_json,
    } for igra in kviz.igre]

    linkovi = {
        'monitor': f'{osnovna_adresa()}{url_for("monitor", kviz=kviz.id)}',
        'igrac': link_igraca(kviz.id),
        'wifi': wifi_naziv(),
    }
    return render_template('kreator/voditelj.html', kviz=kviz, igre_data=igre_data, linkovi=linkovi)


@app.route('/api/pokreni_kviz/<int:kviz_id>', methods=['POST'])
def pokreni_kviz(kviz_id):
    kviz, greska = kviz_vlasnika(kviz_id)
    if greska:
        return greska
    with lock:
        drugi = Kviz.query.filter(Kviz.kreator_id == kviz.kreator_id, Kviz.aktivan.is_(True),
                                  Kviz.id != kviz.id).all()
        for k in drugi:
            k.aktivan = False
        kviz.aktivan = True
        db.session.commit()
        for k in drugi:
            emit_svima('kviz_zaustavljen', {'kviz_id': k.id, 'poruka': 'Kviz je pauziran'}, k.id)
    log.info('Kviz %s pokrenut', kviz_id)
    # Globalno: monitori bez izabranog kviza mogu da ga pronađu.
    socketio.emit('kviz_pokrenut', {'kviz_id': kviz.id, 'naziv': kviz.naziv})
    return jsonify({'success': True})


@app.route('/api/zaustavi_kviz/<int:kviz_id>', methods=['POST'])
def zaustavi_kviz(kviz_id):
    """Pauza: kviz nije aktivan, ali stanje runde i bodovi ostaju za nastavak."""
    kviz, greska = kviz_vlasnika(kviz_id)
    if greska:
        return greska
    with lock:
        kviz.aktivan = False
        db.session.commit()
        emit_svima('kviz_zaustavljen', {'kviz_id': kviz.id, 'poruka': 'Kviz je pauziran'}, kviz.id)
    log.info('Kviz %s pauziran', kviz_id)
    return jsonify({'success': True})


@app.route('/api/restartuj_kviz/<int:kviz_id>', methods=['POST'])
def restartuj_kviz(kviz_id):
    """Reset: trajno briše igrače, njihove akcije i stanje runde; kviz ostaje pauziran."""
    kviz, greska = kviz_vlasnika(kviz_id)
    if greska:
        return greska
    with lock:
        igre_ids = [igra.id for igra in kviz.igre]
        if igre_ids:
            AkcijaIgre.query.filter(AkcijaIgre.igra_id.in_(igre_ids)).delete(synchronize_session=False)
        Igrac.query.filter_by(kviz_id=kviz_id).delete(synchronize_session=False)
        kviz.aktivan = False
        db.session.commit()
        trenutna_igra_state.pop(kviz_id, None)
        prikaz_monitora.pop(kviz_id, None)
        for veza in veze.values():
            if veza['kviz_id'] == kviz_id and veza['uloga'] == 'igrac':
                veza['uloga'] = 'odjavljen'
        emit_svima('kviz_restartovan', {
            'kviz_id': kviz.id, 'poruka': 'Kviz je resetovan. Svi igrači su odjavljeni.'}, kviz.id)
    log.info('Kviz %s resetovan', kviz_id)
    return jsonify({'success': True})


@app.route('/api/kviz/<int:kviz_id>/igraci')
def get_igraci(kviz_id):
    kviz, greska = kviz_vlasnika(kviz_id)
    if greska:
        return greska
    return jsonify(rang_lista(kviz.id))


@app.route('/qr/prijava/<int:kviz_id>.svg')
def qr_prijava(kviz_id):
    """QR kod linka za prijavu igrača; skenira se sa monitora (projektora)."""
    if not db.session.get(Kviz, kviz_id):
        abort(404)
    return svg_qr(segno.make(link_igraca(kviz_id), error='m'))


@app.route('/qr/wifi.svg')
def qr_wifi():
    """QR za povezivanje na Wi-Fi, samo ako je WIFI_LOZINKA podešena."""
    naziv = wifi_naziv()
    if not naziv or not WIFI_LOZINKA:
        abort(404)
    return svg_qr(segno.helpers.make_wifi(ssid=naziv, password=WIFI_LOZINKA, security='WPA'))


@app.route('/api/aktivni_kviz')
def get_aktivni_kviz():
    aktivni = aktivni_kvizovi()
    return jsonify({
        'kviz_id': aktivni[0].id if len(aktivni) == 1 else None,
        'naziv': aktivni[0].naziv if len(aktivni) == 1 else None,
        'kvizovi': [{'kviz_id': k.id, 'naziv': k.naziv} for k in aktivni],
    })


# ========================
# WebSocket - povezivanje
# ========================

@socketio.on('connect')
def handle_connect():
    log.debug('Povezan %s', request.sid)


@socketio.on('disconnect')
def handle_disconnect():
    with lock:
        veze.pop(request.sid, None)
    log.debug('Odjavljen %s', request.sid)


@socketio.on('join_kviz')
def handle_join_kviz(data=None):
    data = data if isinstance(data, dict) else {}
    try:
        kviz_id = ceo_broj(data.get('kviz_id'), 'kviz_id')
    except Odbijeno as e:
        return odbij(str(e))

    wifi_naziv()  # osveži keš van zaključavanja (poziva sistemski alat)
    with lock:
        kviz = db.session.get(Kviz, kviz_id)
        if not kviz:
            return odbij('Kviz ne postoji.')

        trazena = data.get('uloga') or ('voditelj' if data.get('je_voditelj') else None)
        uloga, igrac_id = None, None
        if trazena == 'voditelj':
            if session.get('kreator_id') != kviz.kreator_id:
                return odbij('Samo vlasnik kviza može biti voditelj.')
            uloga = 'voditelj'
        elif trazena in (None, 'igrac'):
            igrac = db.session.get(Igrac, session['igrac_id']) if session.get('igrac_id') else None
            if igrac and igrac.kviz_id == kviz_id:
                uloga, igrac_id = 'igrac', igrac.id
            elif trazena == 'igrac':
                socketio.emit('sesija_nevazeca', {'poruka': 'Prijavi se ponovo.'}, to=request.sid)
                return odbij('Sesija igrača nije važeća.')
        if uloga is None:
            uloga = 'monitor'

        for r in list(rooms()):
            if r.startswith('kviz_') or r.startswith('igrac_'):
                leave_room(r)
        veze[request.sid] = {'uloga': uloga, 'kviz_id': kviz_id, 'igrac_id': igrac_id}
        if uloga == 'voditelj':
            join_room(soba_voditelj(kviz_id))
        else:
            join_room(soba(kviz_id))
        if uloga == 'monitor':
            join_room(soba_monitor(kviz_id))
        if uloga == 'igrac':
            join_room(soba_igrac(igrac_id))

        posalji_stanje(uloga, kviz_id, request.sid, igrac_id)
        odgovor = {'ok': True, 'uloga': uloga, 'aktivan': kviz.aktivan, 'naziv': kviz.naziv}
        if uloga == 'monitor':
            odgovor['prijava'] = prijava_info(kviz_id)
        return odgovor


# ========================
# Runde (voditelj)
# ========================

@socketio.on('pokreni_igru')
@komanda_voditelja
def handle_pokreni_igru(data, kviz):
    zahtevaj_aktivan(kviz)
    igra_id = ceo_broj(data.get('igra_id'), 'igra_id')
    igra = db.session.get(Igra, igra_id)
    if not igra or igra.kviz_id != kviz.id:
        raise Odbijeno('Igra ne pripada ovom kvizu.')

    postojeca = trenutna_igra_state.get(kviz.id)
    if postojeca and postojeca['igra_id'] == igra.id:
        # Ponovni klik na aktivnu rundu ne briše njen napredak.
        posalji_stanje('voditelj', kviz.id, request.sid)
        return {'ok': True, 'nastavak': True}

    trenutna_igra_state[kviz.id] = nova_runda(igra)
    prikaz_monitora.pop(kviz.id, None)
    log.info('Kviz %s: pokrenuta runda %s (%s)', kviz.id, igra.id, igra.tip_igre)
    emit_svima('igra_pokrenuta', info_igre(trenutna_igra_state[kviz.id]), kviz.id)
    return {'ok': True}


@socketio.on('zaustavi_igru')
@komanda_voditelja
def handle_zaustavi_igru(data, kviz):
    state = trenutna_runda(kviz.id, data)
    del trenutna_igra_state[kviz.id]
    prikaz_monitora.pop(kviz.id, None)
    emit_svima('igra_zaustavljena', {'igra_id': state['igra_id'], 'kviz_id': kviz.id}, kviz.id)


@socketio.on('prikazi_pravila')
@komanda_voditelja
def handle_prikazi_pravila(data, kviz):
    tip_igre = data.get('tip_igre')
    if tip_igre not in logika.TIPOVI_IGARA:
        raise Odbijeno('Nepoznat tip igre.')
    prikaz_monitora[kviz.id] = {'tip': 'pravila', 'tip_igre': tip_igre}
    socketio.emit('prikazi_pravila', {'tip_igre': tip_igre}, to=soba_monitor(kviz.id))


@socketio.on('prikazi_prijavu')
@komanda_voditelja
def handle_prikazi_prijavu(data, kviz):
    prikaz_monitora[kviz.id] = {'tip': 'prijava'}
    socketio.emit('prikazi_prijavu', prijava_info(kviz.id), to=soba_monitor(kviz.id))


@socketio.on('prikazi_bodove')
@socketio.on('prikazi_bodovnu_tabelu')
@komanda_voditelja
def handle_prikazi_bodove(data, kviz):
    prikaz_monitora[kviz.id] = {'tip': 'bodovi'}
    posalji_bodovnu_tabelu(kviz.id)


@socketio.on('vrati_prikaz')
@socketio.on('vrati_asocijacije_prikaz')
@komanda_voditelja
def handle_vrati_prikaz(data, kviz):
    """Zatvara privremeni prikaz (bodovi, pravila, prijava) i obnavlja rundu na monitoru."""
    prikaz_monitora.pop(kviz.id, None)
    if kviz.id in trenutna_igra_state:
        posalji_stanje('monitor', kviz.id, soba_monitor(kviz.id))
    else:
        socketio.emit('igra_zaustavljena', {'igra_id': None, 'kviz_id': kviz.id}, to=soba_monitor(kviz.id))


@socketio.on('prikazi_naziv_igre')
@komanda_voditelja
def handle_prikazi_naziv_igre(data, kviz):
    state = trenutna_runda(kviz.id, data)
    prikaz_monitora.pop(kviz.id, None)
    socketio.emit('prikazi_naziv_igre', {'naziv_runde': state['naziv_runde']},
                  to=soba_monitor(kviz.id))


# ========================
# Ko Zna Zna
# ========================

@socketio.on('prikazi_pitanje')
@komanda_voditelja
def handle_prikazi_pitanje(data, kviz):
    zahtevaj_aktivan(kviz)
    state = trenutna_runda(kviz.id, data, 'ko_zna_zna')
    pitanja = state['podaci']['pitanja']
    indeks = ceo_broj(data.get('pitanje_index'), 'pitanje_index')
    if not 0 <= indeks < len(pitanja):
        raise Odbijeno('Pitanje ne postoji.')

    prikaz_monitora.pop(kviz.id, None)
    if indeks == state['pitanje_index'] and not state['pitanje_zavrseno']:
        # Isto pitanje je već u toku: osveži monitor bez brisanja reda.
        posalji_stanje('monitor', kviz.id, soba_monitor(kviz.id))
        return {'ok': True, 'nastavak': True}

    state.update(pitanje_index=indeks, prikazani_odgovori=[], buzzer_otvoren=False,
                 pitanje_zavrseno=False, red=[])
    emit_svima('ko_zna_zna_pitanje', {'tekst': pitanja[indeks]['tekst'], 'pitanje_index': indeks}, kviz.id)


@socketio.on('prikazi_odgovor')
@komanda_voditelja
def handle_prikazi_odgovor(data, kviz):
    zahtevaj_aktivan(kviz)
    state = trenutna_runda(kviz.id, data, 'ko_zna_zna')
    if state['pitanje_index'] is None:
        raise Odbijeno('Najpre prikaži pitanje.')
    if data.get('pitanje_index') is not None and ceo_broj(data['pitanje_index'], 'pitanje_index') != state['pitanje_index']:
        raise Odbijeno('Na ekranu je drugo pitanje. Najpre prikaži izabrano pitanje.')
    odgovor_index = ceo_broj(data.get('odgovor_index'), 'odgovor_index')
    if not 0 <= odgovor_index <= 3:
        raise Odbijeno('Odgovor ne postoji.')
    if any(o['odgovor_index'] == odgovor_index for o in state['prikazani_odgovori']):
        return {'ok': True, 'nastavak': True}

    pitanje = state['podaci']['pitanja'][state['pitanje_index']]
    odgovor = {'odgovor': pitanje['odgovori'][odgovor_index], 'odgovor_index': odgovor_index}
    state['prikazani_odgovori'].append(odgovor)
    emit_svima('ko_zna_zna_odgovor', odgovor, kviz.id)


@socketio.on('start_odgovaranje')
@komanda_voditelja
def handle_start_odgovaranje(data, kviz):
    zahtevaj_aktivan(kviz)
    state = trenutna_runda(kviz.id, data, 'ko_zna_zna')
    if state['pitanje_index'] is None:
        raise Odbijeno('Najpre prikaži pitanje.')
    if state['pitanje_zavrseno']:
        raise Odbijeno('Pitanje je završeno. Izaberi sledeće pitanje.')
    if state['buzzer_otvoren']:
        return {'ok': True, 'nastavak': True}
    state['buzzer_otvoren'] = True
    emit_svima('ko_zna_zna_start', {'pitanje_index': state['pitanje_index']}, kviz.id)


@socketio.on('igrac_odgovorio')
@komanda_igraca
def handle_igrac_odgovorio(data, kviz, igrac):
    state = trenutna_runda(kviz.id, data, 'ko_zna_zna')
    if data.get('pitanje_index') is not None and ceo_broj(data['pitanje_index'], 'pitanje_index') != state['pitanje_index']:
        raise Odbijeno('Pitanje se promenilo.')
    postojeci = next((u for u in state['red'] if u['igrac_id'] == igrac.id), None)
    if postojeci:
        return {'ok': True, 'redosled': postojeci['redosled']}
    if state['pitanje_zavrseno']:
        raise Odbijeno('Pitanje je već završeno.')
    if not state['buzzer_otvoren']:
        raise Odbijeno('Odgovaranje još nije počelo.')

    unos = {
        'igrac_id': igrac.id,
        'ime': igrac.korisnicko_ime,
        'vreme': datetime.now().isoformat(timespec='milliseconds'),
        'redosled': len(state['red']) + 1,
        'status': 'ceka',
        'pitanje_index': state['pitanje_index'],
    }
    state['red'].append(unos)
    emit_voditelju('igrac_kliknuo', dict(unos), kviz.id)
    return {'ok': True, 'redosled': unos['redosled']}


@socketio.on('validacija_odgovora')
@komanda_voditelja
def handle_validacija(data, kviz):
    state = trenutna_runda(kviz.id, data, 'ko_zna_zna')
    if state['pitanje_zavrseno']:
        raise Odbijeno('Pitanje je već ocenjeno kao tačno.')
    igrac_id = ceo_broj(data.get('igrac_id'), 'igrac_id')
    na_redu = next((u for u in state['red'] if u['status'] == 'ceka'), None)
    if not na_redu or na_redu['igrac_id'] != igrac_id:
        raise Odbijeno('Ocenjuje se samo igrač koji je trenutno na redu.')
    tacan = data.get('tacan') is True

    poeni = logika.POENI_TACNO if tacan else logika.POENI_NETACNO
    pitanje = state['podaci']['pitanja'][state['pitanje_index']]
    ukupno = dodeli_poene(igrac_id, state['igra_id'], poeni, 'odgovor',
                          f'pitanje:{state["pitanje_index"]}:{"tacan" if tacan else "netacan"}')

    na_redu['status'] = 'tacan' if tacan else 'netacan'
    if tacan:
        state['pitanje_zavrseno'] = True
        state['buzzer_otvoren'] = False
    sledeci = None if tacan else next((u for u in state['red'] if u['status'] == 'ceka'), None)

    emit_svima('validacija_odgovora', {
        'igrac_id': igrac_id,
        'ime': na_redu['ime'],
        'tacan': tacan,
        'poeni': poeni,
        'ukupno_poena': ukupno,
        'pitanje_index': state['pitanje_index'],
        # Tačan odgovor se otkriva tek kad je pogođen.
        'odgovor_tekst': pitanje['odgovori'][pitanje['tacan']] if tacan else None,
        'tacan_index': pitanje['tacan'] if tacan else None,
        'ima_sledeceg': sledeci is not None,
        'sledeci_igrac': dict(sledeci) if sledeci else None,
        'pitanje_zavrseno': state['pitanje_zavrseno'],
    }, kviz.id)
    posle_promene_bodova(kviz.id)


@socketio.on('zatvori_pitanje')
@komanda_voditelja
def handle_zatvori_pitanje(data, kviz):
    """Niko nije tačno odgovorio: zatvori pitanje i otkrij tačan odgovor."""
    state = trenutna_runda(kviz.id, data, 'ko_zna_zna')
    if state['pitanje_index'] is None:
        raise Odbijeno('Nijedno pitanje nije prikazano.')
    if state['pitanje_zavrseno']:
        return {'ok': True, 'nastavak': True}
    state['pitanje_zavrseno'] = True
    state['buzzer_otvoren'] = False
    for unos in state['red']:
        if unos['status'] == 'ceka':
            unos['status'] = 'preskocen'
    pitanje = state['podaci']['pitanja'][state['pitanje_index']]
    emit_svima('pitanje_zatvoreno', {
        'pitanje_index': state['pitanje_index'],
        'odgovor_tekst': pitanje['odgovori'][pitanje['tacan']],
        'tacan_index': pitanje['tacan'],
    }, kviz.id)


# ========================
# Asocijacije
# ========================

@socketio.on('asocijacije_glasanje_start')
@komanda_voditelja
def handle_asocijacije_glasanje(data, kviz):
    zahtevaj_aktivan(kviz)
    state = trenutna_runda(kviz.id, data, 'asocijacije')
    if state['konacno_pogodeno']:
        raise Odbijeno('Asocijacija je rešena.')
    state['faza'] = 'glasanje'
    state['glasovi'] = {}
    emit_svima('asocijacije_glasanje_start', {}, kviz.id)
    emit_voditelju('glasovi_update', {'glasovi': {}}, kviz.id)


@socketio.on('glas_za_polje')
@komanda_igraca
def handle_glas(data, kviz, igrac):
    state = trenutna_runda(kviz.id, data, 'asocijacije')
    if state['faza'] != 'glasanje':
        raise Odbijeno('Glasanje trenutno nije otvoreno.')
    polje = data.get('polje')
    if polje not in logika.POLJA:
        raise Odbijeno('Nepostojeće polje.')
    if polje in state['otvorena_polja'] or polje[0] in state['pogodjena_kolone']:
        raise Odbijeno('To polje je već otvoreno.')
    state['glasovi'][igrac.id] = polje
    emit_voditelju('glasovi_update', {'glasovi': kzz_glasovi_brojanje(state)}, kviz.id)
    return {'ok': True, 'polje': polje}


@socketio.on('otvori_polje')
@komanda_voditelja
def handle_otvori_polje(data, kviz):
    zahtevaj_aktivan(kviz)
    state = trenutna_runda(kviz.id, data, 'asocijacije')
    if state['konacno_pogodeno']:
        raise Odbijeno('Asocijacija je rešena.')
    polje = data.get('polje')
    if polje not in logika.POLJA:
        raise Odbijeno('Nepostojeće polje.')
    if polje in state['otvorena_polja']:
        raise Odbijeno(f'Polje {polje} je već otvoreno.')

    state['otvorena_polja'].append(polje)
    state['glasovi'] = {}
    tekst = state['podaci']['polja'].get(polje, '')
    emit_svima('polje_otvoreno', {
        'polje': polje, 'tekst': tekst, 'otvorena_polja': otvorena_polja_lista(state),
    }, kviz.id)
    emit_voditelju('glasovi_update', {'glasovi': {}}, kviz.id)


@socketio.on('asocijacije_pogodjanje_start')
@komanda_voditelja
def handle_pogodjanje_start(data, kviz):
    zahtevaj_aktivan(kviz)
    state = trenutna_runda(kviz.id, data, 'asocijacije')
    if state['konacno_pogodeno']:
        raise Odbijeno('Asocijacija je rešena.')
    state['faza'] = 'pogadjanje'
    emit_svima('asocijacije_pogodjanje_start', {}, kviz.id)


@socketio.on('odgovor_asocijacija')
@komanda_igraca
def handle_odgovor_asocijacija(data, kviz, igrac):
    state = trenutna_runda(kviz.id, data, 'asocijacije')
    kolona = data.get('kolona')
    odgovor = data.get('odgovor')
    if kolona not in logika.KOLONE + ('KONACNO',):
        raise Odbijeno('Nepostojeća kolona.')
    if not isinstance(odgovor, str) or not odgovor.strip():
        raise Odbijeno('Unesi odgovor.')
    odgovor = odgovor.strip()[:logika.MAX_ODGOVOR_IGRACA]
    if state['konacno_pogodeno']:
        raise Odbijeno('Asocijacija je već rešena.')
    if state['faza'] != 'pogadjanje':
        raise Odbijeno('Pogađanje trenutno nije otvoreno.')

    podaci = state['podaci']
    rezultat = {'igrac_id': igrac.id, 'ime': igrac.korisnicko_ime, 'kolona': kolona,
                'odgovor': odgovor, 'tacan': False, 'kasno': False, 'poeni': 0,
                'ukupno_poena': igrac.poeni, 'poruka': None}

    if kolona == 'KONACNO':
        broj_resenih = len(state['pogodjena_kolone'])
        if broj_resenih == 0:
            raise Odbijeno('Najpre morate pogoditi bar jednu kolonu!')
        if logika.odgovor_tacan(odgovor, podaci['konacno']):
            poeni = logika.poeni_konacno(broj_resenih)
            ukupno = dodeli_poene(igrac.id, state['igra_id'], poeni, 'pogadjanje', f'KONACNO:{odgovor}')
            state['konacno_pogodeno'] = True
            state['faza'] = 'zavrseno'
            state['pogodjena_kolone'] = list(logika.KOLONE)
            state['otvorena_polja'] = list(logika.POLJA)
            rezultat.update(tacan=True, poeni=poeni, ukupno_poena=ukupno)
            emit_svima('konacno_pogodjena', {
                'resenje': podaci['konacno'],
                'sva_polja': otvorena_polja_lista(state),
                'sva_resenja': dict(podaci['kolone']),
                'poeni': poeni, 'igrac_id': igrac.id, 'ime': igrac.korisnicko_ime,
                'ukupno_poena': ukupno,
            }, kviz.id)
    else:
        otvorenih = sum(1 for p in state['otvorena_polja'] if p[0] == kolona)
        if otvorenih == 0:
            raise Odbijeno(f'Kolona {kolona} nema otvorenih polja!')
        if logika.odgovor_tacan(odgovor, podaci['kolone'][kolona]):
            if kolona in state['pogodjena_kolone']:
                rezultat['kasno'] = True
            else:
                poeni = logika.poeni_kolone(otvorenih)
                ukupno = dodeli_poene(igrac.id, state['igra_id'], poeni, 'pogadjanje', f'{kolona}:{odgovor}')
                state['pogodjena_kolone'].append(kolona)
                for p in polja_kolone(state, kolona):
                    if p['polje'] not in state['otvorena_polja']:
                        state['otvorena_polja'].append(p['polje'])
                rezultat.update(tacan=True, poeni=poeni, ukupno_poena=ukupno)
                emit_svima('kolona_pogodjena', {
                    'kolona': kolona, 'sva_polja': polja_kolone(state, kolona),
                    'resenje': podaci['kolone'][kolona], 'poeni': poeni,
                    'igrac_id': igrac.id, 'ime': igrac.korisnicko_ime, 'ukupno_poena': ukupno,
                    'otvorena_polja': otvorena_polja_lista(state),
                }, kviz.id)

    # Tekst odgovora vide samo voditelj i igrač koji ga je poslao.
    emit_voditelju('odgovor_asocijacija_rezultat', rezultat, kviz.id)
    if rezultat['tacan']:
        posle_promene_bodova(kviz.id)
    return {'ok': True, **rezultat}


if __name__ == '__main__':
    debug = os.environ.get('FLASK_DEBUG') == '1'
    socketio.run(app, debug=debug, host=os.environ.get('HOST', '0.0.0.0'),
                 port=int(os.environ.get('PORT', '5000')), allow_unsafe_werkzeug=True)
