# Adonia für Home Assistant

Inoffizielle Integration, um ein eigenes Adonia-Streaming-Abo im eigenen Haushalt zu nutzen.
Nicht von Adonia unterstützt; die Schnittstelle kann sich jederzeit ändern.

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

Herz = Favorit (gemeinsame Liste), Cover antippen = Album abspielen.

Im Karten-Editor lässt sich einschränken, was sichtbar ist (Rubriken, Altersstufen, einzelne Alben).
Das filtert nur diese Karte, es ist keine Zugriffssperre für Medienbrowser oder Aktionen.

## Hinweis
Das Passwort wird unverschlüsselt in `.storage` gespeichert. Backups schützen.
