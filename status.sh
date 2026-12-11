#!/bin/bash

# Domaći Kviz - Provera statusa

echo "=========================================="
echo "   Domaći Kviz - Status Aplikacije"
echo "=========================================="
echo ""

# Proveri da li je aplikacija pokrenuta
PID=$(pgrep -f 'python3? app.py' | head -n1)

if [ -z "$PID" ]; then
    echo "❌ Aplikacija NIJE pokrenuta"
    echo ""
    echo "Za pokretanje koristite: ./start.sh"
else
    echo "✅ Aplikacija JE pokrenuta (PID: $PID)"
    echo ""
    echo "📱 Dostupno na:"
    echo "   - Lokalno: http://localhost:5000"
    echo "   - Mreža:   http://$(hostname -I | awk '{print $1}'):5000"
    echo ""
    echo "Za zaustavljanje koristite: ./stop.sh ili CTRL+C"
fi

echo ""

# Proveri virtuelno okruženje
if [ -d "venv" ]; then
    echo "✓ Virtuelno okruženje: Postoji"
else
    echo "⚠ Virtuelno okruženje: Ne postoji"
fi

# Proveri bazu podataka
if [ -f "instance/domski_kviz.db" ]; then
    echo "✓ Baza podataka: Postoji ($(du -h instance/domski_kviz.db | cut -f1))"
else
    echo "⚠ Baza podataka: Ne postoji (biće kreirana pri prvom pokretanju)"
fi

# Proveri broj kvizova u bazi (ako postoji)
if [ -f "instance/domski_kviz.db" ]; then
    BROJ_KVIZOVA=$(sqlite3 instance/domski_kviz.db "SELECT COUNT(*) FROM kvizovi;" 2>/dev/null || echo "0")
    BROJ_IGRACA=$(sqlite3 instance/domski_kviz.db "SELECT COUNT(*) FROM igraci;" 2>/dev/null || echo "0")
    
    echo "📊 Statistika:"
    echo "   - Kvizovi: $BROJ_KVIZOVA"
    echo "   - Igrači: $BROJ_IGRACA"
fi

echo ""
