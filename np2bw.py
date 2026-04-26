#!/usr/bin/env python3
"""Nextcloud Passwords (CSV) → Bitwarden (JSON) Konverter.

Konvertiert einen CSV-Export aus Nextcloud Passwords in ein
Bitwarden-kompatibles JSON-Format zum Importieren.

Bitwarden JSON-Format: https://bitwarden.com/help/export-your-data/
"""

from __future__ import annotations

import csv
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import typer

app = typer.Typer(add_completion=False, help=__doc__)

# Mögliche Spaltennamen je nach Sprache/Version des Nextcloud-Exports.
# Vergleich ist case-insensitive. Reihenfolge = Priorität.
COLUMN_MAPS = {
    "en": {
        "id": ["id"],
        "folder": ["folder id", "folder_id", "folder"],
        "name": ["label", "name"],
        "favorite": ["favorite", "favourite"],
        "url": ["url", "website"],
        "username": ["username", "user", "login"],
        "password": ["password"],
        "notes": ["notes", "note", "description"],
        "favorite_true": {"true", "1", "yes"},
    },
    "de": {
        "id": ["id"],
        "folder": ["ordner-id", "ordner"],
        "name": ["bezeichnung", "name"],
        "favorite": ["favorit"],
        "url": ["link", "url", "webseite"],
        "username": ["benutzername"],
        "password": ["passwort"],
        "notes": ["notizen", "notiz"],
        "favorite_true": {"wahr", "ja", "true", "1"},
    },
    "fr": {
        "id": ["id"],
        "folder": ["id du dossier", "dossier"],
        "name": ["libéllé", "libellé", "nom"],
        "favorite": ["favori"],
        "url": ["lien", "url"],
        "username": ["nom d\u2019utilisateur", "nom d'utilisateur"],
        "password": ["mot de passe"],
        "notes": ["notes"],
        "favorite_true": {"vrai", "oui", "true", "1"},
    },
}


def resolve_columns(headers: list[str], language: Optional[str]) -> dict:
    """Findet die passenden Spaltennamen aus dem CSV-Header (case-insensitive)."""
    header_lookup = {h.strip().lower(): h for h in headers}
    langs = [language] if language else list(COLUMN_MAPS.keys())

    for lang in langs:
        mapping = COLUMN_MAPS.get(lang)
        if not mapping:
            raise typer.BadParameter(
                f"Unbekannte Sprache: {lang}. Verfügbar: {', '.join(COLUMN_MAPS)}"
            )

        def pick(key: str) -> Optional[str]:
            for candidate in mapping[key]:
                actual = header_lookup.get(candidate.lower())
                if actual:
                    return actual
            return None

        name_col = pick("name")
        if not name_col:
            continue

        return {
            "lang": lang,
            "id": pick("id"),
            "folder": pick("folder"),
            "name": name_col,
            "favorite": pick("favorite"),
            "url": pick("url"),
            "username": pick("username"),
            "password": pick("password"),
            "notes": pick("notes"),
            "favorite_true": mapping["favorite_true"],
        }

    raise typer.BadParameter(
        "CSV-Header nicht erkannt.\n"
        f"Gefunden: {sorted(headers)}\n"
        "Bitte mit --lang en/de/fr forcieren oder COLUMN_MAPS erweitern."
    )


def get(entry: dict, col: Optional[str]) -> str:
    """Holt einen Wert aus einer CSV-Zeile, robust gegen None und Whitespace."""
    if not col:
        return ""
    return (entry.get(col) or "").strip()


def entry_to_bw(entry: dict, cols: dict) -> dict:
    """Wandelt eine CSV-Zeile in einen Bitwarden-Item-Eintrag um."""
    ts = datetime.now(timezone.utc).isoformat()
    fav = get(entry, cols["favorite"]).lower()
    url = get(entry, cols["url"])

    return {
        "passwordHistory": None,
        "revisionDate": ts,
        "creationDate": ts,
        "deletedDate": None,
        "id": get(entry, cols["id"]) or str(uuid.uuid4()),
        "organizationId": None,
        "folderId": get(entry, cols["folder"]) or None,
        "type": 1,  # 1 = login
        "reprompt": 0,
        "name": get(entry, cols["name"]) or "(no name)",
        "notes": get(entry, cols["notes"]) or None,
        "favorite": fav in cols["favorite_true"],
        "login": {
            "fido2Credentials": [],
            "uris": [{"match": None, "uri": url}] if url else [],
            "username": get(entry, cols["username"]),
            "password": get(entry, cols["password"]),
            "totp": None,
        },
        "collectionIds": None,
    }


def collect_folders(rows: list[dict], cols: dict) -> list[dict]:
    """Sammelt eindeutige Folder-IDs aus den Einträgen."""
    seen: dict[str, dict] = {}
    for r in rows:
        fid = get(r, cols["folder"])
        if fid and fid not in seen:
            seen[fid] = {"id": fid, "name": fid}
    return list(seen.values())


@app.command()
def convert(
    source: Path = typer.Argument(
        ...,
        exists=True,
        file_okay=True,
        dir_okay=False,
        readable=True,
        help="Nextcloud Passwords CSV-Export.",
    ),
    output: Path = typer.Option(
        Path("bitwarden_import.json"),
        "--output",
        "-o",
        help="Zielpfad für die Bitwarden-JSON-Datei.",
    ),
    language: Optional[str] = typer.Option(
        None,
        "--lang",
        "-l",
        help="Sprache der Spalten erzwingen (en/de/fr). Sonst auto-detect.",
    ),
    include_folders: bool = typer.Option(
        True,
        "--folders/--no-folders",
        help="Ordner aus den Folder-IDs der CSV rekonstruieren.",
    ),
    show_headers: bool = typer.Option(
        False,
        "--show-headers",
        help="Nur die CSV-Header ausgeben und beenden.",
    ),
):
    """Konvertiert einen Nextcloud-Passwords-CSV-Export in ein Bitwarden-JSON."""
    with source.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames:
            typer.echo("CSV hat keinen Header.", err=True)
            raise typer.Exit(code=1)

        if show_headers:
            for h in reader.fieldnames:
                typer.echo(repr(h))
            raise typer.Exit()

        cols = resolve_columns(reader.fieldnames, language)
        rows = list(reader)

    items = [entry_to_bw(r, cols) for r in rows]
    folders = collect_folders(rows, cols) if include_folders else []

    data = {"encrypted": False, "folders": folders, "items": items}

    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(data, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    typer.echo(
        f"✓ Sprache: {cols['lang']} | {len(items)} Einträge, {len(folders)} Ordner → {output}"
    )


if __name__ == "__main__":
    app()
