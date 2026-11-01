# Projektstatus – Spotify Flex Integration

**Stand: 2026-11-01** (`main` live geprüft @ `e5ac23ce2cb322e93fa1326f38796e633545b49d`; PR #13 gemergt; PR #14 als separater Diagnose-Datenschutz-Fix offen; ältere Prüfstände unten sind historisch)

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

## P0-Integrationstests (in `main`; historische Entwicklungsbranch-Prüfungen)

- Isolierte Offline-Testbasis in `tests/test_ha_p0.py` ergänzt: Home-Assistant-Imports als Stubs, Spotify-Antworten ausschließlich simuliert; keine Tokens, keine realen API-Aufrufe und keine HA-Instanz.
- Testfälle: OAuth-Scopes und Reauth-Kontobindung, Coordinator-401/403/429, Gerätewahl und Grace-Period, doppelte Namen, kein/restriktiertes Gerät, Playback und Queue, URI-Validierung.
- Bestehende Kern- und Karten-Tests waren vor der Änderung auf `main` im Push-CI-Lauf #41281459769 erfolgreich. Der PR-CI-Lauf #41281860384 war erfolgreich: Python 32 passed in 2.05s (21 bestehende + 11 neue P0-Tests), npm ci und JavaScript-Karten-Smoke-Test erfolgreich. Der abschließende PR-CI-Lauf #41281912338 auf Commit `c17b7c7` war ebenfalls erfolgreich (32 Python-Tests, JavaScript-Smoke-Test). Nach der zusätzlichen P0-Randfallabdeckung war der [PR-CI-Lauf #41282246964](https://github.com/fab242/spotify-flex/actions/runs/41282246964) auf Commit `d1bf79ce4570521527d3f44bb08d6c8cb74f92fa` erfolgreich: 35 Python-Tests bestanden, 2 erwartete XFAILs (`strict xfail`), JavaScript-Karten-Smoke-Test erfolgreich.
- Offene Grenzen: Stub-Tests ersetzen keine echten HA-Lebenszyklus- oder Spotify-End-to-End-Tests. Beobachtete Risikostelle: Ein explizit ausgewähltes bekanntes, aber eingeschränktes Gerät wird in `resolve_device` nicht vorab verworfen; kein Produktivcode geändert.

- Nachbesserung zu PR #10: Zwei bekannte Varianten eingeschränkter Zielgeräte werden als `strict xfail` dokumentiert, weil `resolve_device` diese aktuell akzeptiert; kein Produktivcode-Fix genehmigt. Drei zusätzliche Offline-Tests prüfen Play/Transfer-Fallback, fehlgeschlagenen Transfer und fehlgeschlagenen zweiten Play-Aufruf. Der abschließende CI-Lauf #41282246964 bestätigt 35 bestandene Python-Tests und 2 erwartete XFAILs; der JavaScript-Karten-Smoke-Test war erfolgreich. Die bekannten Fehler bleiben offen.

## Eingeschränkte Spotify-Connect-Geräte (PR #11 – inzwischen in `main`)

- Die Änderung entstand auf `fix/restricted-connect-devices-20261101` und ist durch [PR #11](https://github.com/fab242/spotify-flex/pull/11) inzwischen in `main`. `resolve_device()` weist bekannte Geräte mit `is_restricted=True` vor dem Play-/Queue-Aufruf zurück; das gilt vor und nach dem Refresh der Geräteliste. Unbekannte Zielgeräte behalten die bestehende Refresh-/Fallback-Behandlung.
- Die zwei zuvor erwarteten XFAILs sind reguläre Tests; fünf zusätzliche Offline-Regressionstests decken eingeschränkte Geräte nach Refresh, gültige explizite Auswahl, automatische Auswahl und unbekannte IDs ab.
- Der [PR-CI-Lauf #41284762286](https://github.com/fab242/spotify-flex/actions/runs/41284762286) auf Commit `afe44293020dabe7f25214fd869f20d939e2f22b` war erfolgreich: 42 Python-Tests bestanden, 0 XFAILs; JavaScript-Karten-Smoke-Test erfolgreich. Dies war der historische Prüfstand vor dem Merge. PR #11 wurde als Merge-Commit `c80ff695874a04de74d27c025a384cf3abbdec75` übernommen; [Push-CI #41285851474](https://github.com/fab242/spotify-flex/actions/runs/41285851474) erfolgreich (42 Python-Tests, JavaScript-Smoke-Test). Keine echten Spotify-API- oder HA-Live-Tests; kein HA-Deployment.

## P1-Offline-Vertragstests (Entwicklungsbranch, nicht in main)

- Auf `test/p1-ha-contracts-20261101` ergänzt `tests/test_ha_p1.py` isolierte Verträge für Config-Entry-Setup/Unload/Options-Reload, Kontoauswahl, Service-Registrierung/Fehlerübersetzung, WebSocket-Routing/Fehlercodes und Diagnose-Datenminimierung. Keine Produktivcodeänderungen.
- Tests nutzen simulierte Home-Assistant-Grenzen; insbesondere werden echte HA-Dispatcher-Schemavalidierung, Admin-Rechteprüfung, Lebenszyklus einer laufenden HA-Instanz und echte Spotify-Antworten damit nicht bewiesen.
- PR #12: Erster [CI-Lauf #41286165542](https://github.com/fab242/spotify-flex/actions/runs/41286165542) scheiterte an der P1-Test-Fixture (`Vol.Range` akzeptierte keine Positionsargumente); ausschließlich die Test-Fixture wurde korrigiert. [CI-Lauf #41286209866](https://github.com/fab242/spotify-flex/actions/runs/41286209866) auf `34084363905d29db97d45cc70fdbde85bdb587a9` war erfolgreich: 67 Python-Tests bestanden, JavaScript-Karten-Smoke-Test erfolgreich. Keine Produktivcodeänderung, keine echten HA-/Spotify-Live-Tests. Der abschließende [CI-Lauf #41286271859](https://github.com/fab242/spotify-flex/actions/runs/41286271859) war auf `bb52c7034beea3e010d42841b0da51da9d3fb56f` ebenfalls erfolgreich (67 Python-Tests, JavaScript-Smoke-Test).


## P1-PR #12 – Nachbesserung und dokumentierte Grenzen (Entwicklungsbranch)

- Im bestehenden Branch `test/p1-ha-contracts-20261101` wurde ausschließlich `tests/test_ha_p1.py` nachgebessert: Fixture prüft Wiederherstellung der `sys.modules`-Einträge und `sfcore`-Paketattribute, zwei verschiedene Modulimport-Reihenfolgen; deklarierte Admin- und Schema-Verdrahtung wird überprüft, aber keine echte HA-Berechtigungsprüfung oder Laufzeit-Schemavalidierung behauptet. `tests/conftest.py` und Produktivcode bleiben unverändert.
- [PR-CI #41287145684](https://github.com/fab242/spotify-flex/actions/runs/41287145684) für Commit `4e46fc20d161acbe10c84d72450d7d2a3ce6dd06` erfolgreich: **75 Python-Tests bestanden, 5 erwartete `strict xfail`**, JavaScript-Karten-Smoke-Test erfolgreich. Die fünf XFAILs sind keine bestandenen Sicherheitsprüfungen. Der nach den damaligen Dokumentationscommits abschließend geprüfte [PR-CI-Lauf #41287245808](https://github.com/fab242/spotify-flex/actions/runs/41287245808) auf `d6d9d4b9ca0e5e64f2dc74fcfc014538843a9fc1` war erfolgreich (75 Python-Tests bestanden, 5 erwartete `strict xfail`, JavaScript-Karten-Smoke-Test erfolgreich). Die anschließende ausschließlich lesende Review bestätigte den auf drei Dateien begrenzten Diff, keine Produktivcodeänderung und technische Mergefähigkeit (`clean`); die fünf Datenschutz-XFAILs sowie die Grenzen der simulierten HA-Admin-/Schemavalidierung bleiben offen. Ein neuer CI-Lauf nach dieser reinen Dokumentationskorrektur ist gesondert zu prüfen.
- Kein Test gegen eine echte HA-Instanz, tatsächliche Admin-Rechte, reale HA-Schemavalidierung oder Spotify-Web-API durchgeführt.

### Separater Datenschutzbefund (kein Produktivcode-Fix genehmigt)

- Fünf parametrisierte synthetische Negativfälle zeigen im unveränderten `diagnostics.py` den derzeit unbereinigten Export von `entry.options.access_token`, verschachteltem `entry.options.oauth.refresh_token`, `api.last_error`, `player_error` und `device_error`, sofern diese Felder Test-Geheimnisse enthalten. Die Fälle sind mit `strict xfail` markiert, damit spätere unerwartete Erfolge auffallen; sie verwenden ausschließlich erfundene Sentinels, keine realen Zugangsdaten.
- Befund gilt für den getesteten Datenpfad mit simuliertem HA-Diagnose-Redaktor. Ob solche Werte im realen HA-Betrieb auftreten, ist damit nicht nachgewiesen. `entry.data`-Redaktion und echte HA-Admin-Durchsetzung benötigen HA-nahe Tests. Keine Produktivcodeänderung ohne eigene Fehleranalyse und ausdrückliche Freigabe.

 
## Diagnose-Datenschutz – Fix-PR #13 (in `main`; historischer Entwicklungsstand)

- Ausgangsstand `main`: `edaa3d357702e2cd56ada8c3b41548f290086123` nach bestätigtem Merge von [PR #12](https://github.com/fab242/spotify-flex/pull/12). [Push-CI #41288020623](https://github.com/fab242/spotify-flex/actions/runs/41288020623) erfolgreich: 75 Python-Tests bestanden, fünf erwartete XFAILs, JavaScript-Karten-Smoke-Test erfolgreich.
- Auf Branch `fix/diagnostics-sensitive-data-20261101` beschränkt [PR #13](https://github.com/fab242/spotify-flex/pull/13) den Export von `entry.options` auf bekannte ganzzahlige `player_interval`, `device_interval` und `poll_interval`; unbekannte Werte, Boolesche Werte und Strings werden nicht exportiert. Die bisherigen Freitexte in `api.last_error`, `player_error` und `device_error` werden bei vorhandenen Fehlern durch `**REDACTED**` ersetzt, `None` bleibt erhalten. Unveränderte Struktur, Status-/Zählerdaten, Gerätetypen und die bestehende HA-Redaktion von `entry.data` bleiben erhalten. Weitere Produktivdateien wurden nicht geändert.
- Die fünf bisherigen `strict xfail` sind reguläre Regressionstests. Zusätzliche synthetische Sicherheitsfälle prüfen Options-Positivliste, Fehlertexte und -objekte, Nichtmutation, Ergebnisstruktur und nicht-sensitive Diagnosedaten. [PR-CI #41288638095](https://github.com/fab242/spotify-flex/actions/runs/41288638095) auf `cf803a49d92915448a04bf62da42eb885ee97913` erfolgreich: **94 Python-Tests bestanden, 0 XFAILs**, JavaScript-Karten-Smoke-Test erfolgreich. Nach den Dokumentationscommits abschließende CI separat verifizieren.
- Bekannte Grenzen: Nur Offline-Tests mit simuliertem HA-Diagnose-Redaktor; echte HA-Diagnosedownloads, Admin-Berechtigungen, Spotify-API und laufende HA-Instanzen nicht geprüft. Gerätnamen und weitere potenziell identifizierende Diagnose-Metadaten wurden nicht in diesen fünf XFAIL-Fix einbezogen; gesonderte Datenschutzprüfung sinnvoll. Zum damaligen Stand kein Merge autorisiert; [PR #13](https://github.com/fab242/spotify-flex/pull/13) ist inzwischen über Commit `e5ac23ce2cb322e93fa1326f38796e633545b49d` in `main` gemergt; [Push-CI #41304837884](https://github.com/fab242/spotify-flex/actions/runs/41304837884) erfolgreich (94 Python-Tests, JavaScript-Smoke-Test). Kein HA-Live-Deployment.


## Konto-, Geräte- und Metadatenschutz – PR #14 (Entwicklungsbranch, nicht in `main`)

- Ausgangsstand `main` `e5ac23ce2cb322e93fa1326f38796e633545b49d`, keine anderen Repositories geändert. [PR #14](https://github.com/fab242/spotify-flex/pull/14) auf `fix/diagnostics-identifiers-20261101` betrifft ausschließlich `custom_components/spotify_flex/diagnostics.py`, `tests/test_ha_p1.py`, `STATUS.md` und `NEXT_STEPS.md`.
- Sicherheitsfix: `entry.data` enthält im Export nur feste, bekannte Konfigurationsschlüssel mit redigierten Werten (u. a. `name`, `token`, `user_id`, `unique_id`); unbekannte und verschachtelte Zusatzfelder werden nicht exportiert. `devices[].name` wird bei vorhandenem Wert pauschal redigiert, Geräte-IDs bleiben ausgeschlossen. Gerätetypen und Medientypen werden nur als bekannte Kategorien weitergegeben; unbekannte Zeichenketten werden zu `Unknown` bzw. `unknown`. Boolesche und numerische Diagnosefelder werden typ- und bereichsgeprüft, ohne Player-, OAuth- oder Geräte-Zustände zu ändern.
- Die fünf erfolgreichen Datenschutzregressionen aus PR #13 bleiben erhalten. Neue synthetische Negativtests prüfen Kontonamen/-IDs, verschachtelte und unbekannte Daten, Gerätebezeichner, Provider-Metadaten, Wertebereichsgrenzen, Nichtmutation und das bestehende Diagnose-Ausgabeformat.
- Die abschließende Test-Review erkannte die frühere Abweichung des flachen P1-Diagnose-Stubs: Er ersetzte fälschlich auch leere Strings und `None`. Die P1-Fixture nutzt jetzt eine fest eingebettete, unveränderte Kopie der originalen `async_redact_data`-Funktion von Home Assistant 2026.6.0 (offizieller Quelltext-Blob `5dd6085e2df0bacf55bf8c19676f0b8737f03f72`, Apache-2.0; Testumgebung Python 3.13). Die Erwartung für `email: ""` und `auth_implementation: None` wurde korrigiert. Zwei neue Offline-Tests prüfen verschachtelte Schlüssel in Listen/Dictionaries, unbekannte Schlüssel, Nichtmutation und die Übergabe an `diagnostics.py`. Dies ist reproduzierbar in der PR-CI, aber weiterhin kein vollständiger Home-Assistant-Laufzeittest.
- Nach der eng begrenzten Nachbesserung: [PR-CI #41314439647](https://github.com/fab242/spotify-flex/actions/runs/41314439647) auf Test-Head `4d1ac17828dd23dc92cb74e3357eb16a583fa814` erfolgreich: **123 Python-Tests bestanden, 0 XFAILs** und JavaScript-Karten-Smoke-Test erfolgreich. Der originale HA-2026.6-Redaktor wird damit isoliert in der CI getestet. Nach den Dokumentationscommits wurde [PR-CI #41314584942](https://github.com/fab242/spotify-flex/actions/runs/41314584942) auf `8a428b01f631fa76fedc28da8323ee9940fd8ee5` ebenfalls erfolgreich geprüft: **123 Python-Tests, 0 XFAILs**, JavaScript-Smoke-Test erfolgreich. Der vollständige PR-Diff umfasst ausschließlich `custom_components/spotify_flex/diagnostics.py`, `tests/test_ha_p1.py`, `STATUS.md` und `NEXT_STEPS.md`; PR #14 war bei der Review offen und technisch mergefähig (`clean`). Kein Merge erfolgt; nach dieser reinen Dokumentationspräzisierung ist der neue Head separat gegen die CI zu prüfen.
- Offene Grenzen: Keine vollständige echte HA-Instanz und kein echter Spotify-Zugriff getestet; Redaktionslogik neuerer HA-Versionen nicht isoliert ausgeführt. HA-Downloadcontainer enthält auch Plattform-Metadaten außerhalb dieses Integrations-Exports. Kein Merge/Deployment autorisiert.
