#!/bin/bash

# Domaći Kviz - Skripta za zaustavljanje
# Zaustavlja Flask aplikaciju i deaktivira virtuelno okruženje

echo "Zaustavljanje Domaći Kviz aplikacije..."

# Pronađi i zaustavi Flask proces
PID=$(ps aux | grep 'python app.py' | grep -v grep | awk '{print $2}')

if [ -z "$PID" ]; then
    echo "Aplikacija nije pokrenuta."
else
    kill $PID
    echo "✓ Aplikacija zaustavljena (PID: $PID)"
fi

# Deaktiviraj virtuelno okruženje ako je aktivno
if [ ! -z "$VIRTUAL_ENV" ]; then
    deactivate
    echo "✓ Virtuelno okruženje deaktivirano"
fi

echo "Gotovo!"
