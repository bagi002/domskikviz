"""Domski Kviz — pokretač za Windows i Linux (pakuje se u DomskiKviz.exe / DomskiKviz).

Pokreće server u pozadini i prikazuje mali prozor sa linkom, QR kodom i dugmetom
„Zaustavi”. Baza i ključ sesija čuvaju se u %APPDATA%\\DomskiKviz, pa kvizovi ostaju
i posle zatvaranja i ponovnog pokretanja programa.

Pri prvom pokretanju traži dozvolu (UAC) da u Windows zaštitnom zidu otvori port
servera, kako bi telefoni na istoj Wi-Fi mreži mogli da se povežu.

Za proveru bez prozora (i na Linuxu): python pokretac/pokretac.py --bez-prozora
"""

import ctypes
import logging
import os
import secrets
import socket
import subprocess
import sys
import threading
import time
import webbrowser
from pathlib import Path

NAZIV = 'Domski Kviz'
PRAVILO_ZIDA = 'Domski Kviz'
PORTOVI = range(5000, 5011)
BEZ_KONZOLE = getattr(subprocess, 'CREATE_NO_WINDOW', 0)


# ------------------------------------------------------------------
# Folder sa podacima (baza, ključ, dnevnik)
# ------------------------------------------------------------------

def folder_podataka():
    if os.name == 'nt':
        osnova = Path(os.environ.get('APPDATA') or Path.home() / 'AppData' / 'Roaming')
    else:
        osnova = Path(os.environ.get('XDG_DATA_HOME') or Path.home() / '.local' / 'share')
    folder = osnova / 'DomskiKviz'
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def tajni_kljuc(folder):
    """Stalan ključ sesija: prijave voditelja i igrača preživljavaju restart programa."""
    putanja = folder / 'secret_key'
    if putanja.exists():
        kljuc = putanja.read_text(encoding='utf-8').strip()
        if kljuc:
            return kljuc
    kljuc = secrets.token_hex(32)
    putanja.write_text(kljuc, encoding='utf-8')
    return kljuc


def pripremi_okruzenje(folder, port):
    """Mora pre uvoza app.py: aplikacija pri uvozu otvara bazu."""
    os.environ.setdefault('DATABASE_URL', f'sqlite:///{(folder / "domski_kviz.db").as_posix()}')
    os.environ.setdefault('SECRET_KEY', tajni_kljuc(folder))
    os.environ['HOST'] = '0.0.0.0'
    os.environ['PORT'] = str(port)
    os.environ.setdefault('LOG_LEVEL', 'WARNING')
    # .env u folderu podataka ili pored programa (npr. WIFI_NAZIV, WIFI_LOZINKA).
    from dotenv import load_dotenv
    kandidati = [folder / '.env']
    if getattr(sys, 'frozen', False):
        kandidati.append(Path(sys.executable).with_name('.env'))
    for env in kandidati:
        if env.exists():
            load_dotenv(env)


# ------------------------------------------------------------------
# Mreža
# ------------------------------------------------------------------

def slobodan_port():
    for port in PORTOVI:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(('0.0.0.0', port))
                return port
            except OSError:
                continue
    raise RuntimeError(f'Nijedan port od {PORTOVI.start} do {PORTOVI.stop - 1} nije slobodan.')


def lan_adresa():
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(('10.255.255.255', 1))
            return s.getsockname()[0]
    except OSError:
        return '127.0.0.1'


def cekaj_server(port, rok=20):
    kraj = time.monotonic() + rok
    while time.monotonic() < kraj:
        try:
            with socket.create_connection(('127.0.0.1', port), timeout=0.5):
                return True
        except OSError:
            time.sleep(0.2)
    return False


# ------------------------------------------------------------------
# Windows zaštitni zid
# ------------------------------------------------------------------

def je_admin():
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except (AttributeError, OSError):
        return False


def pravilo_postoji():
    """Pravilo za ceo opseg portova, za sve mrežne profile (i „javne” Wi-Fi mreže)."""
    rezultat = subprocess.run(['netsh', 'advfirewall', 'firewall', 'show', 'rule', f'name={PRAVILO_ZIDA}'],
                              capture_output=True, text=True, errors='replace', creationflags=BEZ_KONZOLE)
    return rezultat.returncode == 0


def dodaj_pravilo_zida():
    """Traži UAC dozvolu i dodaje dolazno pravilo. Vraća poruku za prikaz ili None ako je sve u redu."""
    if os.name != 'nt':
        return None
    if pravilo_postoji():
        return None
    argumenti = (f'advfirewall firewall add rule name="{PRAVILO_ZIDA}" dir=in action=allow protocol=TCP '
                 f'localport={PORTOVI.start}-{PORTOVI.stop - 1} profile=any '
                 f'description="Telefoni igraca pristupaju Domskom Kvizu na lokalnoj mrezi"')
    if je_admin():
        subprocess.run(f'netsh {argumenti}', capture_output=True, creationflags=BEZ_KONZOLE, shell=True)
    else:
        SW_HIDE = 0
        kod = ctypes.windll.shell32.ShellExecuteW(None, 'runas', 'netsh', argumenti, None, SW_HIDE)
        if kod <= 32:
            return ('Dozvola za zaštitni zid nije data. Telefoni možda neće moći da se povežu.\n'
                    'Pokreni program ponovo i u prozoru „Kontrola korisničkog naloga” izaberi „Da”.')
        for _ in range(30):            # netsh radi u posebnom procesu; sačekaj da upiše pravilo
            if pravilo_postoji():
                break
            time.sleep(0.3)
    return None if pravilo_postoji() else 'Pravilo zaštitnog zida nije dodato; proveri podešavanja Windows zaštite.'


# ------------------------------------------------------------------
# Server
# ------------------------------------------------------------------

def pokreni_server(port):
    """Uvozi aplikaciju (otvara bazu) i pokreće Socket.IO server u pozadinskoj niti."""
    if getattr(sys, 'frozen', False):
        sys.path.insert(0, sys._MEIPASS)
    else:
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    import app as aplikacija

    def radi():
        aplikacija.socketio.run(aplikacija.app, host='0.0.0.0', port=port,
                                allow_unsafe_werkzeug=True, use_reloader=False, log_output=False)

    nit = threading.Thread(target=radi, name='server', daemon=True)
    nit.start()
    return aplikacija


def qr_png(link, putanja):
    import segno
    segno.make(link, error='m').save(str(putanja), kind='png', scale=6, border=2,
                                     dark='#0b1020', light='#ffffff')
    return putanja


# ------------------------------------------------------------------
# Prozor
# ------------------------------------------------------------------

def prozor(link, lokalni_link, wifi, folder, upozorenje):
    import tkinter as tk
    from tkinter import messagebox

    koren = tk.Tk()
    koren.title(NAZIV)
    koren.configure(bg='#0b1020')
    koren.resizable(False, False)

    def oznaka(tekst, velicina=12, boja='#e2e8f0', debljina='normal', **kw):
        return tk.Label(koren, text=tekst, bg='#0b1020', fg=boja, font=('Segoe UI', velicina, debljina), **kw)

    oznaka('🎯 Domski Kviz', 22, '#a5b4fc', 'bold').pack(padx=30, pady=(22, 2))
    oznaka('Server radi. Otvori ovaj link na računaru, projektoru ili telefonu:', 11).pack(padx=30)

    polje = tk.Entry(koren, font=('Consolas', 16, 'bold'), justify='center', width=34,
                     bg='#1e1b4b', fg='#fbbf24', relief='flat', readonlybackground='#1e1b4b')
    polje.insert(0, link)
    polje.configure(state='readonly')
    polje.pack(padx=30, pady=12, ipady=8)

    try:
        slika = tk.PhotoImage(file=str(qr_png(link, folder / 'link-qr.png')))
        tk.Label(koren, image=slika, bg='#0b1020').pack(pady=(0, 6))
        koren._qr = slika   # čuva referencu da slika ne nestane
    except Exception:  # QR je samo pomoć; link je dovoljan
        pass

    if wifi:
        oznaka(f'📶 Wi-Fi mreža: {wifi}', 12, '#fbbf24', 'bold').pack()
    oznaka('Telefoni moraju biti na istoj Wi-Fi mreži kao ovaj računar.', 10, '#94a3b8').pack(pady=(2, 0))
    if upozorenje:
        oznaka('⚠️ ' + upozorenje, 10, '#fca5a5', wraplength=460, justify='center').pack(padx=20, pady=(8, 0))

    dugmad = tk.Frame(koren, bg='#0b1020')
    dugmad.pack(pady=18)

    def dugme(tekst, komanda, boja='#334155'):
        tk.Button(dugmad, text=tekst, command=komanda, font=('Segoe UI', 11, 'bold'), bg=boja, fg='white',
                  activebackground=boja, relief='flat', padx=14, pady=8, cursor='hand2').pack(side='left', padx=6)

    def kopiraj():
        koren.clipboard_clear()
        koren.clipboard_append(link)

    def zaustavi():
        if messagebox.askokcancel(NAZIV, 'Zaustaviti server?\n\nKvizovi i bodovi ostaju sačuvani za sledeće pokretanje.'):
            koren.destroy()

    dugme('📋 Kopiraj link', kopiraj)
    dugme('🌐 Otvori', lambda: webbrowser.open(lokalni_link), '#4f46e5')
    dugme('📁 Podaci', lambda: os.startfile(folder) if os.name == 'nt' else webbrowser.open(folder.as_uri()))
    dugme('⏹ Zaustavi', zaustavi, '#dc2626')

    oznaka(f'Baza: {folder / "domski_kviz.db"}', 8, '#64748b').pack(pady=(0, 14))
    koren.protocol('WM_DELETE_WINDOW', zaustavi)
    webbrowser.open(lokalni_link)
    koren.mainloop()


def greska_prozor(poruka):
    try:
        import tkinter as tk
        from tkinter import messagebox
        tk.Tk().withdraw()
        messagebox.showerror(NAZIV, poruka)
    except Exception:
        print(poruka, file=sys.stderr)


def main():
    bez_prozora = '--bez-prozora' in sys.argv
    folder = folder_podataka()
    # U dnevnik idu samo upozorenja i greške (ne svaki zahtev), da fajl ne raste bez kraja.
    dnevnik = logging.FileHandler(folder / 'dnevnik.txt', encoding='utf-8')
    dnevnik.setLevel(logging.WARNING)
    logging.basicConfig(level=logging.WARNING, handlers=[dnevnik],
                        format='%(asctime)s %(levelname)s %(name)s: %(message)s')
    try:
        port = slobodan_port()
        upozorenje = dodaj_pravilo_zida()
        pripremi_okruzenje(folder, port)
        aplikacija = pokreni_server(port)
        if not cekaj_server(port):
            raise RuntimeError('Server se nije pokrenuo. Detalji su u dnevnik.txt u folderu podataka.')
    except Exception as e:  # noqa: BLE001 — korisniku pokaži razlog umesto tihog pada
        logging.exception('Pokretanje nije uspelo')
        greska_prozor(f'Domski Kviz ne može da se pokrene:\n\n{e}')
        return 1

    link = f'http://{lan_adresa()}:{port}'
    lokalni_link = f'http://127.0.0.1:{port}'
    wifi = aplikacija.wifi_naziv()
    if bez_prozora:
        print(f'Server radi: {link}  (Wi-Fi: {wifi or "nepoznato"}; podaci: {folder}). Ctrl+C zaustavlja.', flush=True)
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            pass
    else:
        prozor(link, lokalni_link, wifi, folder, upozorenje)
    # Server nit je daemon; SQLite upisi su već potvrđeni, pa je izlaz bezbedan.
    os._exit(0)


if __name__ == '__main__':
    sys.exit(main())
