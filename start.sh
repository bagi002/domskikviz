#!/bin/bash

# Domaći Kviz - Skripta za pokretanje
# Automatski instalira zavisnosti i pokreće aplikaciju u virtuelnom okruženju

set -e  # Zaustavi skriptu ako dođe do greške

echo "=========================================="
echo "   Domaći Kviz - Pokretanje Aplikacije"
echo "=========================================="
echo ""

# Boje za terminal
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Proveri da li je Python instaliran
if ! command -v python3 &> /dev/null; then
    echo "❌ Python3 nije instaliran. Molimo instalirajte Python 3.8 ili noviji."
    exit 1
fi

echo -e "${GREEN}✓${NC} Python3 je instaliran"

# Proveri da li postoji virtuelno okruženje
if [ ! -d "venv" ]; then
    echo -e "${YELLOW}⚙${NC} Kreiranje virtuelnog okruženja..."
    python3 -m venv venv
    echo -e "${GREEN}✓${NC} Virtuelno okruženje kreirano"
else
    echo -e "${GREEN}✓${NC} Virtuelno okruženje već postoji"
fi

# Aktiviraj virtuelno okruženje
echo -e "${YELLOW}⚙${NC} Aktiviranje virtuelnog okruženja..."
source venv/bin/activate

# Proveri da li je aktivirano
if [ -z "$VIRTUAL_ENV" ]; then
    echo "❌ Greška pri aktivaciji virtuelnog okruženja"
    exit 1
fi

echo -e "${GREEN}✓${NC} Virtuelno okruženje aktivirano"

# Ažuriraj pip
echo -e "${YELLOW}⚙${NC} Ažuriranje pip-a..."
pip install --upgrade pip -q

# Instaliraj/ažuriraj zavisnosti
echo -e "${YELLOW}⚙${NC} Instaliranje zavisnosti..."
pip install -r requirements.txt -q

echo -e "${GREEN}✓${NC} Sve zavisnosti instalirane"

# Proveri da li postoji baza podataka
if [ ! -f "domski_kviz.db" ]; then
    echo -e "${YELLOW}⚙${NC} Baza podataka ne postoji, biće kreirana pri prvom pokretanju"
fi

echo ""
echo "=========================================="
echo "   Pokretanje Flask aplikacije..."
echo "=========================================="
echo ""
echo "📱 Aplikacija će biti dostupna na:"
echo "   - Lokalno: http://localhost:5000"
echo "   - Mreža:   http://$(hostname -I | awk '{print $1}'):5000"
echo ""
echo "Za zaustavljanje pritisnite CTRL+C"
echo ""

# Pokreni aplikaciju
python app.py
