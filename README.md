# np2bw

Konvertiert einen CSV-Export aus **Nextcloud Passwords** in ein **Bitwarden**-kompatibles JSON-Format zum Importieren.

![](https://github.com/user-attachments/assets/ede0011b-5a17-448e-9c60-20280d0fad7f)

## Features

- CLI mit [Typer](https://typer.tiangolo.com/) (`--help`, Argumente, Optionen)
- Automatische Sprach-Erkennung der CSV-Header (Englisch, Deutsch, Französisch)
- Case-insensitive Header-Matching – funktioniert mit verschiedenen Export-Versionen
- Rekonstruiert Ordner aus Folder-IDs
- Robust gegen BOM, Whitespace und fehlende Felder
- Generiert UUIDs für Einträge ohne ID

## Voraussetzungen

- Python 3.9+
- [uv](https://github.com/astral-sh/uv) (oder `pip`)

## Installation

```bash
git clone <dein-repo>
cd np2bw
uv add typer
```

Oder mit pip:

```bash
pip install typer
```

## Verwendung

### Export aus Nextcloud Passwords

In Nextcloud Passwords: _Einstellungen → Backup und Export → CSV exportieren_.

### Konvertieren

```bash
uv run np2bw.py ~/Downloads/Passwords.csv -o ~/Downloads/bitwarden.json
```

### Optionen

| Option                     | Beschreibung                                    |
| -------------------------- | ----------------------------------------------- |
| `SOURCE`                   | Pfad zur CSV-Datei (Pflicht)                    |
| `-o`, `--output`           | Zielpfad (Standard: `bitwarden_import.json`)    |
| `-l`, `--lang`             | Sprache der Spalten erzwingen: `en`, `de`, `fr` |
| `--folders / --no-folders` | Ordner rekonstruieren (Standard: an)            |
| `--show-headers`           | CSV-Header anzeigen und beenden (Debug)         |
| `--help`                   | Hilfe anzeigen                                  |

### Beispiele

```bash
# Standard-Konvertierung
uv run np2bw.py ~/Downloads/Passwords.csv

# Mit eigenem Ausgabepfad
uv run np2bw.py passwords.csv -o ~/Documents/bw.json

# Header anzeigen (falls Auto-Erkennung fehlschlägt)
uv run np2bw.py passwords.csv --show-headers

# Sprache erzwingen
uv run np2bw.py passwords.csv -l en

# Ohne Ordner-Struktur
uv run np2bw.py passwords.csv --no-folders
```

### Import in Bitwarden

1. In Bitwarden: _Tools → Import data_
2. Format: **Bitwarden (json)**
3. Datei `bitwarden.json` auswählen
4. Importieren

## Einschränkungen

- Nur Login-Einträge (keine Karten, Identitäten oder Notizen)
- Custom Fields aus Nextcloud werden nicht übernommen
- Ordnernamen werden mit ihrer ID befüllt (Bitwarden zeigt sie trotzdem korrekt an)
- TOTP-Secrets müssen manuell ergänzt werden

## Header-Format unbekannt?

Falls dein CSV-Header nicht erkannt wird:

```bash
uv run np2bw.py deine.csv --show-headers
```

Die Ausgabe zeigt dir die Spaltennamen. Diese kannst du in `COLUMN_MAPS` im Skript ergänzen.

## Lizenz

Public Domain

## Credits

Ursprüngliche Version von Martin Monperrus und Paul Lardet
([Gist](https://gist.github.com/monperrus/c671817d53f6fc4bfe8d1773f28262d7),
[Repo](https://github.com/godisopensource/np2bw/)).
