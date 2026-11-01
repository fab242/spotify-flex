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
- [x] PR #12 nach separater Freigabe in `main` gemergt: Commit `edaa3d357702e2cd56ada8c3b41548f290086123`, [Push-CI #41288020623](https://github.com/fab242/spotify-flex/actions/runs/41288020623) erfolgreich (75 Python-Tests, fünf erwartete XFAILs, JavaScript-Smoke-Test).
- [x] Diagnose-Datenschutz-Fix auf Branch `fix/diagnostics-sensitive-data-20261101` in [PR #13](https://github.com/fab242/spotify-flex/pull/13) umgesetzt und nach separater Freigabe in `main` gemergt (`e5ac23ce2cb322e93fa1326f38796e633545b49d`): Optionen-Positivliste, sichere Fehlerplatzhalter, fünf frühere XFAILs zu regulären Tests umgestellt. [Push-CI #41304837884](https://github.com/fab242/spotify-flex/actions/runs/41304837884) erfolgreich: 94 Python-Tests bestanden, 0 XFAILs, Karten-Smoke-Test erfolgreich.
- [x] PR #13 abschließend lesend reviewed, [CI #41288750427](https://github.com/fab242/spotify-flex/actions/runs/41288750427) erfolgreich (94 Python-Tests, Karten-Smoke-Test); Merge und Push-CI durch GitHub bestätigt.
- [x] Konto-/Gerätenamen und Metadaten separat analysiert und in [PR #14](https://github.com/fab242/spotify-flex/pull/14) auf `fix/diagnostics-identifiers-20261101` umgesetzt (noch nicht gemergt): bekannte `entry.data`-Schlüssel maskiert, unbekannte Felder ausgeschlossen, Gerätenamen redigiert und externe Typ-/Zahlwerte begrenzt; die fünf Schutzmaßnahmen aus PR #13 bleiben erhalten.
- [x] Offiziellen `async_redact_data`-Funktionskörper aus Home Assistant 2026.6.0 (Git-Blob `5dd6085e2df0bacf55bf8c19676f0b8737f03f72`) fest und reproduzierbar in `tests/test_ha_p1.py` als isolierte Offline-Referenz eingebettet: rekursive Redaktion, unbekannte Schlüssel, Nichtmutation und die unveränderte Behandlung von `None`/leeren Strings werden jetzt durch PR-CI geprüft. Kein laufendes Home Assistant berührt.
- [x] Kleine PR-#14-Testnachbesserung nach lesender Review: flache HA-Redaktor-Simulation durch authentischen HA-2026.6-Funktionskörper ersetzt; Assertion für leere Strings/`None` korrigiert, zwei Offline-Verifikationstests ergänzt. [PR-CI #41314439647](https://github.com/fab242/spotify-flex/actions/runs/41314439647) auf `4d1ac17828dd23dc92cb74e3357eb16a583fa814` erfolgreich: **123 Python-Tests, 0 XFAILs**, JavaScript-Smoke-Test erfolgreich.
- [x] Nach der Test- und Dokumentationsnachbesserung vollständigen PR-#14-Diff auf vier genehmigte Dateien begrenzt geprüft; [finale PR-CI #41314584942](https://github.com/fab242/spotify-flex/actions/runs/41314584942) auf `8a428b01f631fa76fedc28da8323ee9940fd8ee5` erfolgreich: **123 Python-Tests, 0 XFAILs**, JavaScript-Karten-Smoke-Test erfolgreich. Technische Mergefähigkeit `clean`, PR offen.
- [x] PR #14 nach separater ausdrücklicher Freigabe in `main` gemergt: Commit `415082bc08c8530460ebb6259d5c84a7b1ea80be`; [Push-CI #41316586940](https://github.com/fab242/spotify-flex/actions/runs/41316586940) erfolgreich (123 Python-Tests, 0 XFAILs, JavaScript-Smoke-Test). Kein HA-Live-Deployment.
- [x] HA-nahe Diagnose-Tests separat geplant und auf Entwicklungsbranch in [PR #15](https://github.com/fab242/spotify-flex/pull/15) umgesetzt: echte HA-HTTP-/WebSocket-Diagnoserouten, Adminrechte, vollständige JSON-Hülle und `issues`-Risikobefund mit synthetischen Daten; eigenständige Matrix HA 2026.6.0/2026.10.4, Python 3.14.9. Kein produktives HA berührt.
- [x] Erste HA-/Fixture-Kompatibilitätsfehler anhand CI belegt und nur in neuen Tests/Dependencies korrigiert; [HA-Matrix #41326924701](https://github.com/fab242/spotify-flex/actions/runs/41326924701) auf Code-Head `74466cbca0d60738cb62c09666fcb16e93d404bc` erfolgreich mit **6 HA-Tests pro Version**. [Bestehende CI #41326924745](https://github.com/fab242/spotify-flex/actions/runs/41326924745) erfolgreich: **123 Offline-Python-Tests**, JavaScript-Smoke-Test.
- [x] [PR #15](https://github.com/fab242/spotify-flex/pull/15) abschließend lesend geprüft und nach separater ausdrücklicher Freigabe in `main` gemergt: `395d686d4f90aed1f946033432874f2b81904bfd`. [HA-Push-CI #41328300652](https://github.com/fab242/spotify-flex/actions/runs/41328300652) und [Bestands-Push-CI #41328300658](https://github.com/fab242/spotify-flex/actions/runs/41328300658) erfolgreich.
- [ ] Plattformrisiko `issues[].data` und `issues[].translation_placeholders` sowie HA-Dateinamen/Metadaten bei Diagnoseweitergabe separat bewerten; kein Eingriff in HA-Core oder ein laufendes HA ohne gesonderte Freigabe.
- [x] `NOT_LOADED`-Diagnosefehler vor Fix reproduziert: echter HTTP-Dispatcher HA 2026.6.0 und 2026.10.4 lieferte HTTP 500 (je 7 Tests, [HA-CI #41336305906](https://github.com/fab242/spotify-flex/actions/runs/41336305906)); kein Live-HA verwendet.
- [x] Sicherer Fallback bei fehlendem `runtime_data` in [PR #16](https://github.com/fab242/spotify-flex/pull/16) auf `fix/diagnostics-not-loaded-20261101` mit separat autorisierter Phase 2 umgesetzt: unveränderte Diagnose-Schlüssel und Redaktion, unbekannte API-/Playback-Werte `None`, leere Geräte; normaler `LOADED`-Pfad bleibt erhalten. [HA-CI #41336731209](https://github.com/fab242/spotify-flex/actions/runs/41336731209): je **14 Tests** auf 2026.6.0/2026.10.4 bestanden; [Bestands-CI #41336731225](https://github.com/fab242/spotify-flex/actions/runs/41336731225): **128 Offline-Python-Tests** und JS-Smoke-Test bestanden, auf Code-Head `f80c95204247fa69f038c1ddb97121308ac6e0b4`.
- [ ] Finalen PR-#16-Diff und beide CI-Läufe auf dem finalen Dokumentations-Head erneut prüfen. Merge ausschließlich nach eigener ausdrücklicher Freigabe.
- [ ] HA-nahe Integrationstests für echte Schema-/Admin-Dispatcher und Config-Entry-Lifecycle getrennt planen; keine HA-Live-Eingriffe ohne Freigabe.
- [ ] Echte HA-/Spotify-End-to-End-Tests ausschließlich mit separater Freigabe und isoliertem Testkonto durchführen.

- [x] PR #16 in `main` gemergt: `6aee502219fb593b11feb6c005d663526939b042` (2026-11-01). Frühere offene PR-#16-Aufgaben sind historisch; neuen `main`-Push-CI-Status bei Bedarf separat prüfen.
- [x] Zusätzlichen vollständigen HA-Diagnosehüllen-Datenschutztest in Draft-[PR #17](https://github.com/fab242/spotify-flex/pull/17) auf eigenem Branch ergänzt; Code-Commit `704c2c8b6bc5e0110f02e76eda92b04183fbfb98`. Nur synthetische Daten, keine Produktivcodeänderung.
- [ ] CI-Ergebnisse PR #17 nachprüfen: [HA-Matrix #41340932988](https://github.com/fab242/spotify-flex/actions/runs/41340932988) und [Bestands-CI #41340932963](https://github.com/fab242/spotify-flex/actions/runs/41340932963). Status zum Dokumentationszeitpunkt: Beide PR-CI-Läufe gestartet; Ergebnisse noch ausstehend.
- [ ] PR #17 final lesend prüfen und Merge ausschließlich nach separater ausdrücklicher Freigabe.
