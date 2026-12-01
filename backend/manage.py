#!/usr/bin/env python
"""Utility da riga di comando di Django (runserver, migrate, test, ...)."""
# Punto di ingresso per i comandi Django lanciati dal terminale.
import os
import sys


# Funzione di supporto main.
def main():
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    from django.core.management import execute_from_command_line
    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
