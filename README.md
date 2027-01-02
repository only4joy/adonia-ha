# Adonia für Home Assistant

Inoffizielle Integration, um ein eigenes Adonia-Streaming-Abo im eigenen Haushalt zu nutzen
**und Hörspiele und Musik direkt auf Sonos-Lautsprechern abzuspielen.**
Nicht von Adonia unterstützt; die Schnittstelle kann sich jederzeit ändern.

## Was du damit kannst
- **Kinder-Dashboard** mit grossen Cover-Kacheln für das Tablet
- **Favoriten** mit ♥ merken (gemeinsame Liste für alle)
- **Titelliste** pro Album und für das laufende Album: ab einem bestimmten Titel starten
- **Suchen** und nach Rubrik filtern (z. B. Hörspiele, Musik, Musicals)
- **Lautsprecher wählen**, mit einstellbarem Standard, und Pause / Weiter
- **Kinderprofile:** pro Kind ein Knopf mit Bild oder Symbol, eigene Favoriten, eigenes Zimmer, Inhalte und Lautstärke
- **Ruhezeit** (global oder pro Kind, gesperrt oder leise) und **Einschlaftimer**
- **Hörspiele und Musik auf Sonos abspielen**, die Kinder brauchen kein Handy sondern nur einen Speaker im Zimmer
- **Eltern-Filter:** erlaubte Rubriken, Altersstufen und ausgeblendete Alben oder nur Favoriten, direkt im Karten-Editor
- **Medienbrowser:** einzelne Titel durchstöbern und abspielen
- **Automationen:** ganze Alben mit der Aktion `adonia.play_album` starten

Voraussetzung ist ein eigenes Adonia-Streaming-Abo.

## Installation (Home Assistant ab 2026.11)
1. Einstellungen → Marketplace → «Add from link» → `only4joy/adonia-ha`, Typ «Integration».
2. «Adonia» herunterladen und Home Assistant neu starten.

Ältere Versionen: über HACS als benutzerdefiniertes Repository.
3. Geräte & Dienste → Integration hinzufügen → Adonia.

## Dashboard für die Kinder
Neues Dashboard anlegen, Ansicht vom Typ «Panel», Karte «Manuell»:

```yaml
type: custom:adonia-card
default_player: media_player.buero   # optional, auch im Karten-Editor wählbar
# players:                           # optional, sonst alle Sonos
#   - media_player.buero
```

Cover antippen = Album von Anfang an abspielen. Der Listenknopf zeigt die einzelnen Titel zum Starten ab einer Stelle. Favoriten sind eine gemeinsame Liste für alle Benutzer.
Zum Ändern «Favoriten bearbeiten» antippen (standardmässig nur für Admins sichtbar, sperrt sich nach 2 Minuten).

Im Karten-Editor lässt sich einschränken, was sichtbar ist (Rubriken, Altersstufen, einzelne Alben).
Das filtert nur diese Karte, es ist keine Zugriffssperre für Medienbrowser oder Aktionen.

## Hinweis
Das Passwort wird unverschlüsselt in `.storage` gespeichert. Backups schützen.

## Kinderprofile einrichten
- **Kind erfassen:** Einstellungen → Geräte & Dienste → Adonia → «Kind hinzufügen».
- **Für alle:** beim Eintrag auf «Konfigurieren»: Ruhezeit und die drei Einschlafzeiten.
- Erwachsene (Admins) erreichen über den Lautsprecherknopf neben dem Schloss jeden Lautsprecher.
- Regeln wirken nur, wenn auf dem Lautsprecher Adonia läuft. Wer ohne Kinderprofil startet, ist davon ausgenommen.
- Die Regeln sind Komfort im Haushalt, keine Zugriffssperre: Medienbrowser und Automationen bleiben möglich.
- Der Einschlaftimer geht bei einem Neustart von Home Assistant verloren.
