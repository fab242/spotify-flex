# Projektentscheidungen – spotify-flex

| Datum | Entscheidung | Begründung |
| --- | --- | --- |
| 2026-10-24 | Projektspezifische Fakten und Arbeitsstände werden im eigenen Repository dokumentiert | Keine konkurrierenden Kopien im zentralen KI-Verwaltungs-Repository |
| 2026-10-24 | Codeänderungen werden per Branch/Pull Request vorgeschlagen | Nachvollziehbare Prüfung vor Merge nach `main` |
| 2026-10-28 | Bidirektionale GitHub-Übergabe v1.2.1 zwischen ChatGPT und Claude (PR #3) | KI-Systeme übernehmen Stand erst beim nächsten aktiven GitHub-Lesezugriff; Merge nach `main` nur nach separater Freigabe |
| 2026-11-13 | Releases werden nach dem Delivery-Muster signiert (Release Contract v1): deterministisches ZIP, externe Ed25519-Freigabe, Sigstore-Signatur per `release.yml` | Erprobtes Verfahren (Delivery `v0.13.3`); Voraussetzung für Updates über die Release-Bridge |
| 2026-11-13 | Ein gemeinsamer Freigabeschlüssel für alle Release-Projekte, ohne feste Rotation (nur anlassbezogen); Domäne und Zweck der Freigabe sind projektspezifisch | Entscheidung des Eigentümers; ein Schlüssel ist einfacher zu schützen, die Domänentrennung verhindert projektübergreifende Wiederverwendung. Restrisiko (ein Leck betrifft alle Projekte) bewusst akzeptiert |
| 2026-11-13 | Der manuelle Release `v1.0.1` (ohne Assets) bleibt unverändert; der erste signierte Release bekommt eine neue Version | Der Tag `v1.0.1` enthält den Release-Workflow nicht; veröffentlichte Releases werden nicht nachträglich umgebaut |
| 2026-11-14 | Der erste signierte Release ist `v1.0.2`; die öffentliche Sigstore-Protokollierung (unwiderruflicher Rekor-Eintrag) erfolgte nach ausdrücklicher Zustimmung | Erster Echtlauf des Release-Verfahrens; Zustimmung des Eigentümers vor dem Lauf |
| 2026-11-14 | Die Copilot-Einstellung bleibt unverändert | Entscheidung des Eigentümers nach Prüfung der Option |
| 2026-11-14 | spotify-flex wird über Bridge, Planer und HA-Ausführer an die signierte Release-Pipeline angebunden; `v1.0.2` wurde über die HA-App installiert, HA anschließend neu gestartet | Welle-1-Pilot; je Schritt eigene Live-Freigabe des Eigentümers |

Weitere Entscheidungen nur mit belastbarem Kontext, Datum und Begründung ergänzen.
