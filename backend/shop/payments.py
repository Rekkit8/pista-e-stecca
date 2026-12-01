"""Pagamento FINTO con carta di credito.

Non esiste nessuna banca: si controlla solo che i dati siano plausibili (come farebbe
un vero modulo di pagamento) e si decide l'esito con una regola fissa.
Il numero di carta e il CVV NON vengono mai salvati né scritti nei log: dell'ordine
restano solo il circuito e le ultime 4 cifre.

Carte di prova:
    4242 4242 4242 4242   Visa, pagamento riuscito
    5555 5555 5555 4444   Mastercard, pagamento riuscito
    4000 0000 0000 0002   pagamento RIFIUTATO (fondi insufficienti)
"""
# Valida i dati di carta dimostrativi e determina il circuito senza eseguire addebiti.
from dataclasses import dataclass
from datetime import date


# Raccoglie l’esito e i dati dimostrativi della simulazione di pagamento.
@dataclass
class EsitoPagamento:
    ok: bool
    circuito: str = ""
    ultime4: str = ""
    messaggio: str = ""


def luhn_valido(numero):
    """Algoritmo di Luhn: il controllo di correttezza che hanno tutte le carte reali."""
    totale = 0
    for posizione, cifra in enumerate(reversed(numero)):
        n = int(cifra)
        if posizione % 2 == 1:
            n *= 2
            if n > 9:
                n -= 9
        totale += n
    return totale % 10 == 0


# Riconosce il circuito della carta dalle cifre iniziali.
def circuito_da_numero(numero):
    if numero.startswith("4"):
        return "Visa"
    if numero[:2] in {"51", "52", "53", "54", "55"} or 2221 <= int(numero[:4] or 0) <= 2720:
        return "Mastercard"
    if numero[:2] in {"34", "37"}:
        return "American Express"
    return "Carta"


# Porta l’anno di scadenza a un formato confrontabile.
def normalizza_anno(anno):
    return 2000 + anno if anno < 100 else anno


def errori_carta(intestatario, numero, mese, anno, cvv, oggi=None):
    """Ritorna un dizionario {campo: messaggio}: vuoto se i dati sono plausibili."""
    oggi = oggi or date.today()
    errori = {}
    if len(intestatario.strip()) < 3:
        errori["carta_intestatario"] = "Inserisci il nome riportato sulla carta."
    if not (13 <= len(numero) <= 19) or not numero.isdigit() or not luhn_valido(numero):
        errori["carta_numero"] = "Il numero di carta non è valido."
    anno_completo = normalizza_anno(anno)
    if not 1 <= mese <= 12:
        errori["carta_mese"] = "Mese non valido."
    elif (anno_completo, mese) < (oggi.year, oggi.month):
        errori["carta_anno"] = "La carta è scaduta."
    elif anno_completo > oggi.year + 20:
        errori["carta_anno"] = "Anno di scadenza non valido."
    lunghezza_cvv = 4 if numero[:2] in {"34", "37"} else 3
    if not cvv.isdigit() or len(cvv) != lunghezza_cvv:
        errori["carta_cvv"] = f"Il codice di sicurezza ha {lunghezza_cvv} cifre."
    return errori


def simula_pagamento(numero, importo):
    """Esito del pagamento. Regola fissa: le carte che finiscono con 0002 vengono rifiutate."""
    if numero.endswith("0002"):
        return EsitoPagamento(False, messaggio="Pagamento rifiutato dalla banca: fondi insufficienti.")
    return EsitoPagamento(True, circuito=circuito_da_numero(numero), ultime4=numero[-4:],
                          messaggio="Pagamento riuscito.")
