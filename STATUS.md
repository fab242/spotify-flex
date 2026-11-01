# Projektstatus – Spotify Flex Integration

**Stand: 2026-11-01** (GitHub-Mergestand geprüft gegen `main` @ `865ee8e`; fachliche Tests siehe Prüfstand `f278775` unten)

## Bestätigt
- Das Projekt-Repository ist `fab242/spotify-flex`; Integrationsversion laut `manifest.json`: 1.0.0 (Changelog: 2026-10-13, kompletter Neuaufbau).
- Gemergte PRs in `main`:
  - [#1](https://github.com/fab242/spotify-flex/pull/1) Onboarding: KI-Projektkontext für ChatGPT und Claude.
  - [#2](https://github.com/fab242/spotify-flex/pull/2) ChatGPT-Schreibtest (Branch `test/chatgpt-write-sync-20261024`).
  - [#3](https://github.com/fab242/spotify-flex/pull/3) KI-Übergabe v1.2.1 für ChatGPT und Claude.
  - [#4](https://github.com/fab242/spotify-flex/pull/4) Claude-Code-Schreibtest (Branch `test/claude-write-sync-20261031`).
  - [#5](https://github.com/fab242/spotify-flex/pull/5) Aktualisierung von Status, Entscheidungen und nächsten Schritten.
  - [#6](https://github.com/fab242/spotify-flex/pull/6) Dokumentation von Projektzielen, Umfang und fachlichem Stand.
- Schreibzugriff von Claude Code auf dieses Repository per Branch/PR ist durch PR #4 belegt.
- Bei der Bestandsaufnahme vor diesem Bereinigungs-PR (2026-11-01) gab es keine offenen PRs; den aktuellen PR-Status bitte live auf GitHub prüfen.

## Fachlicher Stand (geprüft 2026-11-01, `main` @ `f278775`)
- Tests: `pytest tests` → 21 passed; `node tests/test_card.mjs` → "card smoke test OK" (Karten-Test ist ein kleiner Smoke-Test).
- Issues: im Repository keine vorhanden (offen oder geschlossen). Im Code und in der README sind keine TODO/FIXME-Hinweise vermerkt.
- Nicht geprüft: Verhalten gegen die echte Spotify-API und ein laufendes Home Assistant. Bekannte Fehler: keine dokumentiert; für die Fehlersuche werden konkrete Symptome (Logs, Diagnose, Beschreibung) benötigt.

## CI-Einführung (in `main` seit PR #8)

- Ausgangsstand `main`: `3f03685e8389af021001a6f00f163407496ce47b`.
- Der temporäre Bootstrap-Workflow hat im [Actions-Lauf #41280128037](https://github.com/fab242/spotify-flex/actions/runs/41280128037) erfolgreich `npm install --package-lock-only --ignore-scripts`, `npm ci --ignore-scripts` und `npm test` ausgeführt (`card smoke test OK`).
- Das npm-generierte `package-lock.json` stammt aus Artifact `13072494679` (ZIP-SHA-256 `4f048c3ccfd8d94526a46cf447e153123e7928b87492ff5844990260334dfe44`); JSON, vier aufgelöste Pakete und Registry-URLs wurden geprüft.
- Der reguläre [PR-CI-Lauf #41280355504](https://github.com/fab242/spotify-flex/actions/runs/41280355504) war erfolgreich: Python `21 passed in 2.06s`, JavaScript `card smoke test OK` und `npm ci` erfolgreich. Anschließend wurden die Action-Majors wegen der protokollierten Node-20-Deprecation-Warnung auf v7 angehoben; der abschließende PR-CI-Lauf #41280439795 mit Actions v7 war erfolgreich (21 Python-Tests, JavaScript-Smoke-Test, npm ci). PR #8 wurde mit Commit 58151f24a05ca7def1193e991f40127b50915ea2 gemergt; Push-CI-Lauf #41280645587 auf main war in beiden Jobs erfolgreich.
- Keine Prüfung gegen ein laufendes Home Assistant oder die echte Spotify-API; kein Deployment.

## Noch offen
- Erste konkrete Weiterentwicklungs- und Fehlersuche-Aufgaben festlegen.

## Arbeitsweise
Nur bestätigte Änderungen und überprüfte Commits/PRs als erledigt markieren. Diese Datei ist keine automatisch erzeugte Live-Statusanzeige.

## P0-Integrationstests (Entwicklungsbranch, nicht in `main`)

- Isolierte Offline-Testbasis in `tests/test_ha_p0.py` ergänzt: Home-Assistant-Imports als Stubs, Spotify-Antworten ausschließlich simuliert; keine Tokens, keine realen API-Aufrufe und keine HA-Instanz.
- Testfälle: OAuth-Scopes und Reauth-Kontobindung, Coordinator-401/403/429, Gerätewahl und Grace-Period, doppelte Namen, kein/restriktiertes Gerät, Playback und Queue, URI-Validierung.
- Bestehende Kern- und Karten-Tests waren vor der Änderung auf `main` im Push-CI-Lauf #41281459769 erfolgreich. Der PR-CI-Lauf #41281860384 war erfolgreich: Python 32 passed in 2.05s (21 bestehende + 11 neue P0-Tests), npm ci und JavaScript-Karten-Smoke-Test erfolgreich. Der abschließende PR-CI-Lauf #41281912338 auf Commit `c17b7c7` war ebenfalls erfolgreich (32 Python-Tests, JavaScript-Smoke-Test). Nach der zusätzlichen P0-Randfallabdeckung war der [PR-CI-Lauf #41282246964](https://github.com/fab242/spotify-flex/actions/runs/41282246964) auf Commit `d1bf79ce4570521527d3f44bb08d6c8cb74f92fa` erfolgreich: 35 Python-Tests bestanden, 2 erwartete XFAILs (`strict xfail`), JavaScript-Karten-Smoke-Test erfolgreich.
- Offene Grenzen: Stub-Tests ersetzen keine echten HA-Lebenszyklus- oder Spotify-End-to-End-Tests. Beobachtete Risikostelle: Ein explizit ausgewähltes bekanntes, aber eingeschränktes Gerät wird in `resolve_device` nicht vorab verworfen; kein Produktivcode geändert.

- Nachbesserung zu PR #10: Zwei bekannte Varianten eingeschränkter Zielgeräte werden als `strict xfail` dokumentiert, weil `resolve_device` diese aktuell akzeptiert; kein Produktivcode-Fix genehmigt. Drei zusätzliche Offline-Tests prüfen Play/Transfer-Fallback, fehlgeschlagenen Transfer und fehlgeschlagenen zweiten Play-Aufruf. Der abschließende CI-Lauf #41282246964 bestätigt 35 bestandene Python-Tests und 2 erwartete XFAILs; der JavaScript-Karten-Smoke-Test war erfolgreich. Die bekannten Fehler bleiben offen.

## Eingeschränkte Spotify-Connect-Geräte (Fix-PR, noch nicht in main)

- Auf dem Entwicklungsbranch `fix/restricted-connect-devices-20261101` weist `resolve_device()` bekannte Geräte mit `is_restricted=True` vor dem Play-/Queue-Aufruf zurück; das gilt vor und nach dem Refresh der Geräteliste. Unbekannte Zielgeräte behalten die bestehende Refresh-/Fallback-Behandlung.
- Die zwei zuvor erwarteten XFAILs sind reguläre Tests; fünf zusätzliche Offline-Regressionstests decken eingeschränkte Geräte nach Refresh, gültige explizite Auswahl, automatische Auswahl und unbekannte IDs ab.
- Der [PR-CI-Lauf #41284762286](https://github.com/fab242/spotify-flex/actions/runs/41284762286) auf Commit `afe44293020dabe7f25214fd869f20d939e2f22b` war erfolgreich: 42 Python-Tests bestanden, 0 XFAILs; JavaScript-Karten-Smoke-Test erfolgreich. Dies ist der Prüfstand vor dieser reinen Dokumentationskorrektur; nach dem Dokumentations-Commit den neuen PR-CI-Lauf separat prüfen. Keine echten Spotify-API- oder HA-Live-Tests; kein Merge oder Deployment.

## P1-Offline-Vertragstests (Entwicklungsbranch, nicht in main)

- Auf `test/p1-ha-contracts-20261101` ergänzt `tests/test_ha_p1.py` isolierte Verträge für Config-Entry-Setup/Unload/Options-Reload, Kontoauswahl, Service-Registrierung/Fehlerübersetzung, WebSocket-Routing/Fehlercodes und Diagnose-Datenminimierung. Keine Produktivcodeänderungen.
- Tests nutzen simulierte Home-Assistant-Grenzen; insbesondere werden echte HA-Dispatcher-Schemavalidierung, Admin-Rechteprüfung, Lebenszyklus einer laufenden HA-Instanz und echte Spotify-Antworten damit nicht bewiesen.
- PR #12: Erster [CI-Lauf #41286165542](https://github.com/fab242/spotify-flex/actions/runs/41286165542) scheiterte an der P1-Test-Fixture (`Vol.Range` akzeptierte keine Positionsargumente); ausschließlich die Test-Fixture wurde korrigiert. [CI-Lauf #41286209866](https://github.com/fab242/spotify-flex/actions/runs/41286209866) auf `34084363905d29db97d45cc70fdbde85bdb587a9` war erfolgreich: 67 Python-Tests bestanden, JavaScript-Karten-Smoke-Test erfolgreich. Keine Produktivcodeänderung, keine echten HA-/Spotify-Live-Tests. Nach diesem Dokumentations-Commit neuen CI-Lauf separat verifizieren.
