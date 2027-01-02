# Regeln für Änderungen

1. Vor jedem Push: `scripts/test.sh` muss vollständig grün sein.
2. Jeder gemeldete Fehler bekommt zuerst einen Test, der ihn nachstellt, dann die Korrektur.
3. Jede neue Funktion bekommt mindestens einen Test.
4. Tests nicht abschwächen oder entfernen, um grün zu werden, ohne es zu sagen.
5. Nach dem Push das Ergebnis des GitHub-Testlaufs prüfen.
6. Keine Passwörter, Tokens oder signierten Links ins Repository.

Einrichtung: `pip install -r requirements_test.txt && playwright install chromium` (Python 3.14).
