"""Confronto tollerante fra risposte scritte a mano: accenti, articoli, refusi."""
import unicodedata

ARTICLES = ("il", "lo", "la", "i", "gli", "le", "un", "uno", "una")


def clean(raw, limit):
    """Testo di un giocatore: senza caratteri di controllo e troncato."""
    if not isinstance(raw, str):
        return ""
    text = "".join(c for c in raw[:limit * 3] if unicodedata.category(c)[0] != "C")
    return " ".join(text.split())[:limit].strip()


def normalize(text):
    text = unicodedata.normalize("NFD", text.casefold().replace("’", "'"))
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = text.replace("l'", "il ").replace("un'", "un ")
    words = "".join(c if c.isalnum() else " " for c in text).split()
    if len(words) > 1 and words[0] in ARTICLES:
        words = words[1:]
    return "".join(words)


def distance(a, b):
    """Errori di battitura: aggiunte, mancanze, sostituzioni e lettere invertite."""
    rows = [list(range(len(b) + 1))]
    for i in range(1, len(a) + 1):
        row = [i] + [0] * len(b)
        for j in range(1, len(b) + 1):
            row[j] = min(rows[i - 1][j] + 1, row[j - 1] + 1,
                         rows[i - 1][j - 1] + (a[i - 1] != b[j - 1]))
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                row[j] = min(row[j], rows[i - 2][j - 2] + 1)
        rows.append(row)
    return rows[-1][-1]


def tolerance(word):
    return 0 if len(word) < 5 else 1 if len(word) < 9 else 2


def matches(guess, answer):
    g, a = normalize(guess), normalize(answer)
    if not g:
        return False
    if g == a:
        return True
    if any(c.isdigit() for c in a):      # i numeri devono essere esatti
        return False
    return distance(g, a) <= tolerance(a)


def close(guess, answer):
    g, a = normalize(guess), normalize(answer)
    return bool(g) and not matches(guess, answer) and distance(g, a) <= tolerance(a) + 1
