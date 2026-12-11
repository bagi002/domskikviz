#!/bin/bash

# Domaći Kviz - Skripta za zaustavljanje
# Zaustavlja Flask aplikaciju i deaktivira virtuelno okruženje

echo "Zaustavljanje Domaći Kviz aplikacije..."

# Pronađi i zaustavi Flask proces
PID=$(pgrep -f 'python3? app.py')

if [ -z "$PID" ]; then
    echo "Aplikacija nije pokrenuta."
else
    kill $PID
    echo "✓ Aplikacija zaustavljena (PID: $PID)"
    echo "  Napomena: aktivni kvizovi se pri sledećem startu vraćaju kao pauzirani."
fi

# Deaktiviraj virtuelno okruženje ako je aktivno
if [ ! -z "$VIRTUAL_ENV" ]; then
    deactivate
    echo "✓ Virtuelno okruženje deaktivirano"
fi

echo "Gotovo!"
