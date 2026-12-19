"""Ziele von Links prüfen und bereinigen (Plan 9).

Geöffnet wird mit os.startfile. Das startet auch Programme und Skripte und kennt viele
Adress-Arten mit eigenen Nebenwirkungen. Darum gilt eine Positivliste: Webadressen,
OneNote-Links und lokale Pfade. Netzwerkpfade (\\\\server\\…) sind überall ausgeschlossen – schon
der Zugriff schickt die Windows-Anmeldung (NTLM) an den fremden Server.

Dieses Modul greift nicht auf die Festplatte zu; ob ein Pfad existiert, prüft services/links.py.
"""

import ntpath
import re
from dataclasses import dataclass
from urllib.parse import unquote, urlencode, urlsplit

TARGET_MAX = 2048

# Nur Dokumente, die ein Anzeigeprogramm öffnet. Bewusst nicht dabei: Programme, Skripte,
# Verknüpfungen (.lnk, .url) sowie .html und .svg (führen Skripte im Browser aus).
DOCUMENT_SUFFIXES = frozenset(
    (
        ".eml .msg .pdf .txt .md .rtf .csv"
        " .doc .docx .docm .xls .xlsx .xlsm .xlsb .ppt .pptx .pptm .odt .ods .odp"
        " .png .jpg .jpeg .gif .webp .bmp .tif .tiff .heic"
    ).split()
)

# re.ASCII gehört zu jeder Prüfung, die etwas erlaubt: Ohne das Flag gilt für IGNORECASE auch
# „ı“ als i und „ſ“ als s, und „sharepoınt.com“ ginge als Microsoft-Adresse durch.
_ALLOW = re.IGNORECASE | re.ASCII
_DRIVE = re.compile(r"[a-z]:[\\/]", _ALLOW)
# OneNote verbindet sich selbst mit dem Server im Link, bei fremden oder internen Namen womöglich
# samt Windows-Anmeldung. Darum nur die Server, auf denen Microsoft Notizbücher ablegt. Der „/“
# direkt nach dem Namen schließt Anhängsel wie „@fremd.example“ und Ports aus.
_ONENOTE_HOST = (
    r"https://(?:(?:[a-z0-9-]+\.)*docs\.live\.net|onedrive\.live\.com|[a-z0-9-]+\.sharepoint\.com)/"
)
_ONENOTE = re.compile(rf"onenote:({_ONENOTE_HOST}|/{{0,3}}[a-z]:[\\/]|#)", _ALLOW)
_BASE_PATH = re.compile("base-path=", re.IGNORECASE)  # sucht, was zu prüfen ist: ohne ASCII
_BASE_PATH_VALUE = re.compile(rf"{_ONENOTE_HOST}|[a-z]:[\\/]", _ALLOW)
_FORBIDDEN_IN_PATH = re.compile(r'[<>"|?*:]')
_CONTROL = re.compile(r"[\x00-\x1f\x7f-\x9f]")
# Unsichtbare Zeichen für die Schreibrichtung: Windows hängt sie beim Kopieren aus dem Dialog
# „Eigenschaften“ an, und sie könnten eine Endung anders aussehen lassen, als sie ist.
_DIRECTION_MARKS = re.compile("[\u200e\u200f\u202a-\u202e\u2066-\u2069]")
# Anführungs- und Leerzeichen könnten dem Zielprogramm zusätzliche Argumente unterschieben.
_URL_ESCAPES = str.maketrans({'"': "%22", " ": "%20", "<": "%3C", ">": "%3E"})

# Adresse einer einzelnen Mail: …/u/<Konto>/<Ordner>/<Mail oder Unterhaltung>[/<Nachricht>]
_PROTON_ID = r"([a-z0-9_-]{40,200}={0,2})"
_PROTON_MAIL = re.compile(
    rf"https://mail\.proton\.me/u/\d+/[^/?#]+/{_PROTON_ID}(?:/{_PROTON_ID})?/?(?:[?#].*)?",
    _ALLOW,
)
_PROTON_ALL_MAIL = "5"  # Ordner „Alle E-Mails“: findet die Mail auch nach dem Verschieben


class LinkError(ValueError):
    """Ziel nicht erlaubt; der Text ist für die Oberfläche gedacht."""


@dataclass(frozen=True)
class Target:
    value: str
    is_path: bool
    is_document: bool = False  # Pfad mit erlaubter Endung; sonst nur als Ordner zulässig


def parse_target(raw: str) -> Target:
    """Eingabe (auch „Als Pfad kopieren“ mit Anführungszeichen) → geprüftes Ziel."""
    if len(raw) > TARGET_MAX:
        raise LinkError(f"Der Link darf höchstens {TARGET_MAX} Zeichen lang sein.")
    value = _DIRECTION_MARKS.sub("", raw).strip()
    if len(value) >= 2 and value[0] == value[-1] == '"':
        value = value[1:-1].strip()
    if not value:
        raise LinkError("Der Link darf nicht leer sein.")
    if _CONTROL.search(value):
        raise LinkError("Der Link enthält unzulässige Zeichen.")

    lowered = value.lower()
    if lowered.startswith(("http://", "https://")):
        target = _web(value)
    elif lowered.startswith("onenote:"):
        target = _onenote(value)
    elif lowered.startswith("file:///"):
        target = _path(unquote(value[len("file:///") :]))
    else:
        target = _path(value)
    if len(target.value) > TARGET_MAX:  # Kodieren kann verlängern
        raise LinkError(f"Der Link darf höchstens {TARGET_MAX} Zeichen lang sein.")
    return target


def _web(value: str) -> Target:
    try:
        host = urlsplit(value).hostname
    except ValueError:
        host = None
    if not host:
        raise LinkError("Die Webadresse ist unvollständig.")
    return Target(value.translate(_URL_ESCAPES), is_path=False)


def _onenote(value: str) -> Target:
    decoded = unquote(value)
    bases_ok = all(
        _BASE_PATH_VALUE.match(decoded, found.end()) for found in _BASE_PATH.finditer(decoded)
    )
    if not _ONENOTE.match(value) or "\\\\" in decoded or not bases_ok:
        raise LinkError(
            "Dieser OneNote-Link wird nicht unterstützt. Erlaubt sind Notizbücher auf OneDrive, "
            "SharePoint oder einem lokalen Laufwerk."
        )
    return Target(value.translate(_URL_ESCAPES), is_path=False)


def _path(value: str) -> Target:
    if value.startswith(("\\\\", "//")):
        raise LinkError(
            "Netzwerkpfade sind nicht erlaubt. Verbinde die Freigabe mit einem Laufwerksbuchstaben."
        )
    if not _DRIVE.match(value):
        raise LinkError(
            "Bitte eine Webadresse (https://…), einen OneNote-Link oder einen vollständigen "
            "Pfad (C:\\…) angeben."
        )
    # Der Doppelpunkt ist nur nach dem Laufwerk erlaubt, sonst wäre „a.exe:b.pdf“ möglich.
    if _FORBIDDEN_IN_PATH.search(value, 2) or _CONTROL.search(value):
        raise LinkError("Der Pfad enthält unzulässige Zeichen.")
    # Windows übergeht Punkte und Leerzeichen am Ende: „a.exe.“ startet a.exe.
    path = ntpath.normpath(value).rstrip(" .")
    suffix = ntpath.splitext(path)[1].lower()
    return Target(path, is_path=True, is_document=suffix in DOCUMENT_SUFFIXES)


def proton_app_url(value: str) -> str | None:
    """Webadresse einer Mail in Proton Mail → Aufruf der Proton-App, sonst None.

    Der Aufruf ist nicht dokumentiert, sondern aus der Proton-App 1.16.1 abgelesen. Er entsteht
    nur aus den geprüften Kennungen. Die Kontonummer (/u/3/) fällt weg: Browser und App zählen
    die Konten verschieden, die App nimmt das gerade offene."""
    found = _PROTON_MAIL.fullmatch(unquote(value))
    if not found:
        return None
    query = {"labelID": _PROTON_ALL_MAIL, "elementID": found[1]}
    if found[2]:
        query["messageID"] = found[2]
    return f"proton-inbox://open_mail?{urlencode(query)}"
