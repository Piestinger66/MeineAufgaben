"""Prüfung von Link-Zielen: Positivliste, denn Windows startet beim Öffnen auch Programme."""

import pytest

from meineaufgaben.domain.links import LinkError, parse_target, proton_app_url


@pytest.mark.parametrize(
    ("raw", "value"),
    [
        ("https://example.org/a?b=c#d", "https://example.org/a?b=c#d"),
        ("  HTTP://example.org ", "HTTP://example.org"),
        ('https://example.org/a b"c', "https://example.org/a%20b%22c"),
        (
            "onenote:https://d.docs.live.net/1/Haus.one#Dach&section-id={1-2}&end",
            "onenote:https://d.docs.live.net/1/Haus.one#Dach&section-id={1-2}&end",
        ),
        (
            "onenote:https://firma-my.sharepoint.com/personal/x/Haus.one#Dach",
            "onenote:https://firma-my.sharepoint.com/personal/x/Haus.one#Dach",
        ),
        ("onenote:https://onedrive.live.com/x", "onenote:https://onedrive.live.com/x"),
        (r"onenote:///C:\Notizen\Haus.one#Dach", r"onenote:///C:\Notizen\Haus.one#Dach"),
        (
            "onenote:#Dach&section-id={1}&base-path=https://d.docs.live.net/1/Haus.one",
            "onenote:#Dach&section-id={1}&base-path=https://d.docs.live.net/1/Haus.one",
        ),
    ],
)
def test_urls(raw, value):
    target = parse_target(raw)
    assert (target.value, target.is_path) == (value, False)


@pytest.mark.parametrize(
    ("raw", "value"),
    [
        (r'"C:\Mails\Angebot Maler.eml"', r"C:\Mails\Angebot Maler.eml"),  # „Als Pfad kopieren“
        ("\u202aC:\\Mails\\a.MSG", r"C:\Mails\a.MSG"),  # unsichtbares Zeichen aus „Eigenschaften“
        ("C:/Mails/a.pdf", r"C:\Mails\a.pdf"),
        ("file:///C:/Meine%20Mails/a.eml", r"C:\Meine Mails\a.eml"),
        (r"Z:\Ablage\x\..\Plan.xlsx", r"Z:\Ablage\Plan.xlsx"),
        (r"C:\Mails\a.pdf. ", r"C:\Mails\a.pdf"),
    ],
)
def test_document_paths(raw, value):
    target = parse_target(raw)
    assert (target.value, target.is_path, target.is_document) == (value, True, True)


@pytest.mark.parametrize(
    "raw",
    [
        r"C:\Windows\System32\calc.exe",
        r"C:\x\a.bat",
        r"C:\x\a.lnk",
        r"C:\x\a.url",
        r"C:\x\a.pdf.js",
        r"C:\x\a.exe. .",
        r"C:\x\a.html",
        r"C:\Ordner",
    ],
)
def test_other_paths_are_no_documents(raw):
    """Nur noch als vorhandener Ordner zulässig – das prüft der Dienst."""
    assert parse_target(raw).is_document is False


@pytest.mark.parametrize(
    "raw",
    [
        "",
        "   ",
        '""',
        "nur Text",
        "example.org",
        "javascript:alert(1)",
        "data:text/html,x",
        "ms-msdt:/id",
        "search-ms:query=x",
        "mailto:a@example.org",
        "https://",
        "https:///pfad",
        "https://[kaputt",
        "https://example.org/a\nb",
        r"\\server\freigabe\a.pdf",
        "//server/freigabe/a.pdf",
        r"\\?\C:\a.pdf",
        "file://server/freigabe/a.pdf",
        "file:////server/freigabe/a.pdf",
        "C:a.pdf",
        r"..\a.pdf",
        r"C:\x\a.exe:b.pdf",
        'C:\\x\\a.exe" b.pdf',
        "C:\\x\\a\x00.pdf",
        r"C:\x\*.pdf",
        r"onenote:\\server\freigabe\a.one",
        r"onenote:///\\server\freigabe\a.one",
        "onenote:////server/freigabe/a.one",
        "onenote:///%5C%5Cserver/a.one",
        r"onenote:#x&base-path=\\server\freigabe",
        "onenote:#x&base-path=//server/freigabe",
        "onenote:#x&base-path=https://ok.example&BASE-PATH=//server/x",
        "onenote:http://example.org/a.one",
        "onenote:https://example.org/a.one",
        "onenote:https://server/a.one",
        "onenote:https://d.docs.live.net.example.org/a.one",
        "onenote:https://boesesharepoint.com/a.one",
        "onenote:https://d.docs.live.net@example.org/a.one",
        "onenote:https://d.docs.live.net:8443/a.one",
        "onenote:#x&base-path=https://example.org/a.one",
        # Getarnte Namen: \u0131 ist ein i ohne Punkt, \u017f ein langes s
        "onenote:https://firma.sharepo\u0131nt.com/a.one",
        "onenote:https://firma.\u017fharepoint.com/a.one",
        "onenote:https://d.docs.l\u0131ve.net/a.one",
        "onenote:https://onedr\u0131ve.live.com/a.one",
        "onenote:#x&base-path=https://firma.sharepo\u0131nt.com/a.one",
        "onenote:#x&base-path=https://firma.sharepo%C4%B1nt.com/a.one",
        "onenote:#x&ba\u017fe-path=//server/freigabe",
        "onenote:",
        "https://example.org/" + "a" * 2048,
    ],
)
def test_rejected(raw):
    with pytest.raises(LinkError):
        parse_target(raw)


def test_huge_input_is_rejected_by_length_first():
    with pytest.raises(LinkError, match="höchstens"):
        parse_target("onenote:#" + "base-path=" * 1_000_000)


MAIL_ID = "Ab-_" * 21 + "Ab=="  # Form wie bei Proton: 88 Zeichen, base64url
APP_URL = "proton-inbox://open_mail?labelID=5&elementID=" + "Ab-_" * 21 + "Ab%3D%3D"


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        (f"https://mail.proton.me/u/3/inbox/{MAIL_ID}", APP_URL),
        (f"HTTPS://Mail.Proton.me/u/0/all-mail/{MAIL_ID}/", APP_URL),
        (f"https://mail.proton.me/u/0/inbox/{MAIL_ID.replace('=', '%3D')}?sort=date#x", APP_URL),
        (
            f"https://mail.proton.me/u/0/inbox/{MAIL_ID}/{MAIL_ID}",
            APP_URL + "&messageID=" + "Ab-_" * 21 + "Ab%3D%3D",
        ),
    ],
)
def test_proton_mail_opens_in_app(url, expected):
    assert proton_app_url(url) == expected


@pytest.mark.parametrize(
    "url",
    [
        "https://mail.proton.me/u/0/inbox",
        "https://mail.proton.me/u/0/inbox/kurz",
        f"https://mail.proton.me/u/0/inbox/{MAIL_ID}%22%20--schalter",
        f"https://mail.proton.me/u/0/inbox/{MAIL_ID}&x=1",
        f"https://mail.proton.me.example.org/u/0/inbox/{MAIL_ID}",
        f"https://mail.proton.me@example.org/u/0/inbox/{MAIL_ID}",
        f"http://mail.proton.me/u/0/inbox/{MAIL_ID}",
        f"https://calendar.proton.me/u/0/inbox/{MAIL_ID}",
        f"https://example.org/?u=https://mail.proton.me/u/0/inbox/{MAIL_ID}",
    ],
)
def test_other_addresses_stay_in_browser(url):
    assert proton_app_url(url) is None


def test_app_address_itself_is_rejected():
    """Nur selbst gebaute Aufrufe gehen an die Proton-App, nie gespeicherte."""
    with pytest.raises(LinkError):
        parse_target(APP_URL)
