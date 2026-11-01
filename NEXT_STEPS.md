# Nächste Schritte – spotify-flex

- [x] Onboarding-PR prüfen und mergen (PR #1).
- [x] Reale fachliche Ziele und Rahmenbedingungen in `PROJECT.md` ergänzen (PR #6 gemergt).
- [x] Bestätigten Arbeitsstand aus vorhandenen Issues, Tests und Dokumentation in `STATUS.md` ergänzen (PR #5 gemergt).
- [x] Kleine Änderung von ChatGPT/Codex über Branch/PR (PR #2 gemergt).
- [x] Eine kleine Änderung von Claude/Claude Code über Branch/PR verifizieren (PR #4 gemergt).
- [ ] Nach Merge die aktuellen GitHub-Inhalte in beiden KI-Systemen erneut lesen.

## CI-Einführung (in `main`)

- [x] npm-Lockfile reproduzierbar auf GitHub Actions erzeugen und Artifact prüfen (Lauf #41280128037).
- [x] Temporären Bootstrap-Workflow aus dem Entwicklungsbranch entfernen und regulären CI-Workflow vorbereiten.
- [x] Ersten PR-CI-Lauf geprüft: 21 Python-Tests und Karten-Smoke-Test erfolgreich (#41280355504).
- [x] Abschließenden CI-Lauf mit aktualisierten Actions-Versionen geprüft (#41280439795; beide Jobs erfolgreich).
- [x] CI-PR #8 geprüft und am 2026-11-01 in `main` gemergt (Merge-Commit `58151f24a05ca7def1193e991f40127b50915ea2`).
- [x] Push-Lauf auf `main` geprüft (#41280645587; beide Jobs erfolgreich).
- [ ] Bei Bedarf Home-Assistant-Integrationstests und Spotify-API-Tests in einer getrennt freigegebenen Aufgabe planen.

## P0-Testpaket (Entwicklungsbranch)

- [x] Isolierte HA-Import-Stubs und Spotify-API-Fakes für P0-Tests ergänzen (`tests/test_ha_p0.py`).
- [x] Offline-P0-Testfälle für OAuth-Kontobindung, Geräte-/Player-Zustände und API-Fehler ergänzen.
- [x] PR-CI #41281860384 und abschließenden PR-CI-Lauf #41281912338 geprüft: jeweils 32 Python-Tests und JavaScript-Karten-Smoke-Test erfolgreich.
- [x] Offline-P0-Randfalltests für eingeschränkte bekannte Geräte (2 `strict xfail`) und Play/Transfer-Fallback (3 Testfälle) ergänzt.
- [x] CI nach der P0-Nachbesserung geprüft: [PR-Lauf #41282246964](https://github.com/fab242/spotify-flex/actions/runs/41282246964) auf `d1bf79ce4570521527d3f44bb08d6c8cb74f92fa` erfolgreich (35 Python-Tests bestanden, 2 erwartete `strict xfail`, JavaScript-Karten-Smoke-Test erfolgreich).
- [x] Produktivcode-Fix für eingeschränkte bekannte Zielgeräte separat geplant, auf Entwicklungsbranch umgesetzt und über PR #11 nach `main` gemergt.
- [x] PR #11 lesend geprüft: Diff auf vier genehmigte Dateien begrenzt, mergefähig (`clean`); [PR-CI #41284762286](https://github.com/fab242/spotify-flex/actions/runs/41284762286) auf `afe44293020dabe7f25214fd869f20d939e2f22b` erfolgreich (42 Python-Tests bestanden, 0 XFAILs, JavaScript-Karten-Smoke-Test erfolgreich).
- [x] PR #11 mit separater ausdrücklicher Freigabe gemergt: Merge-Commit `c80ff695874a04de74d27c025a384cf3abbdec75`; [Push-CI #41285851474](https://github.com/fab242/spotify-flex/actions/runs/41285851474) erfolgreich (42 Python-Tests, Karten-Smoke-Test). Keine Live-HA-/Spotify-Tests.
- [x] P1-Offline-Vertragstests für Config Entries, Dienste, WebSocket, Kontentrennung und Diagnose-Datenschutz auf eigenem Entwicklungsbranch ergänzt; kein Merge.
- [x] P1-PR #12: Fehler im Test-Stub `Vol.Range` nach erstem fehlgeschlagenem CI-Lauf behoben; [CI #41286209866](https://github.com/fab242/spotify-flex/actions/runs/41286209866) erfolgreich (67 Python-Tests, JavaScript-Karten-Smoke-Test).
- [x] PR #12 lesend reviewed; [CI #41286271859](https://github.com/fab242/spotify-flex/actions/runs/41286271859) auf dem damaligen PR-Head erfolgreich (67 Python-Tests, Karten-Smoke-Test). Begrenzte Isolation/Admin-/Schema-/Diagnose-Abdeckung als Review-Befunde erfasst.
- [x] P1-Nachbesserung auf PR-Branch: Fixture-Isolation, zwei Importreihenfolgen, deklarative Admin-/Schema-Verdrahtung sowie fünf synthetische Diagnose-Sicherheitsfälle ergänzt; [CI #41287145684](https://github.com/fab242/spotify-flex/actions/runs/41287145684) erfolgreich (75 bestanden, 5 erwartete `strict xfail`, Karten-Smoke-Test).
- [x] PR #12 auf Head `d6d9d4b9ca0e5e64f2dc74fcfc014538843a9fc1` abschließend lesend geprüft: [PR-CI #41287245808](https://github.com/fab242/spotify-flex/actions/runs/41287245808) erfolgreich (75 Python-Tests, 5 erwartete `strict xfail`, JavaScript-Karten-Smoke-Test); Diff nur `tests/test_ha_p1.py`, `STATUS.md` und `NEXT_STEPS.md`, keine Produktivcodeänderung, Mergefähigkeit `clean`. Datenschutz-XFAILs und HA-Testgrenzen bleiben ausdrücklich offen.
- [ ] Nach dieser reinen Dokumentationskorrektur erneute PR-CI und den dann aktuellen Diff prüfen; Merge von PR #12 nach `main` ausschließlich nach separater ausdrücklicher Freigabe.
- [ ] Datenschutzbefund aus fünf `strict xfail` gesondert untersuchen und einen möglichen Fix für `diagnostics.py` neu planen/freigeben; keinen Produktivcode in PR #12 ändern.
- [ ] HA-nahe Integrationstests für echte Schema-/Admin-Dispatcher und Config-Entry-Lifecycle getrennt planen; keine HA-Live-Eingriffe ohne Freigabe.
- [ ] Echte HA-/Spotify-End-to-End-Tests ausschließlich mit separater Freigabe und isoliertem Testkonto durchführen.
