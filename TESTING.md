# Tests

`scripts/test.sh` läuft auch automatisch bei jedem Push (GitHub → Actions).
**Ein Release nur veröffentlichen, wenn der letzte Lauf grün ist.**

## Von Hand nach dem Update
Echtes Sonos und der echte Adonia-Dienst werden von den Tests nicht geprüft.

- [ ] Album auf der Karte antippen: es läuft auf dem richtigen Lautsprecher
- [ ] Über den Listenknopf Titel 5 starten: es läuft Titel 5, «Zurück» geht zu Titel 4
- [ ] Kind mit Foto erfassen, Knopf erscheint auf der Karte
- [ ] Am Sonos über das Maximum drehen: wird herunterregelt; bei Radio/Spotify passiert nichts
- [ ] Ruhezeit kurz auf jetzt stellen: nichts bzw. nur leise
- [ ] Einschlaftimer mit 1 Minute (in den Einstellungen) prüfen
- [ ] Listenknopf im Player: laufender Titel ist markiert, Wechsel klappt
- [ ] Weiter, Zurück, Pause, Start, Lautstärke
- [ ] Nach Pause bleibt das Album im Kopf stehen
- [ ] Karte auf Tablet und Handy ansehen
- [ ] Tablet-Benutzer sieht «Favoriten bearbeiten» nicht
