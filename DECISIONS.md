# Projektentscheidungen – spotify-flex

| Datum | Entscheidung | Begründung |
| --- | --- | --- |
| 2026-10-24 | Projektspezifische Fakten und Arbeitsstände werden im eigenen Repository dokumentiert | Keine konkurrierenden Kopien im zentralen KI-Verwaltungs-Repository |
| 2026-10-24 | Codeänderungen werden per Branch/Pull Request vorgeschlagen | Nachvollziehbare Prüfung vor Merge nach `main` |
| 2026-10-28 | Bidirektionale GitHub-Übergabe v1.2.1 zwischen ChatGPT und Claude (PR #3) | KI-Systeme übernehmen Stand erst beim nächsten aktiven GitHub-Lesezugriff; Merge nach `main` nur nach separater Freigabe |
| 2026-11-13 | Releases werden nach dem Delivery-Muster signiert (Release Contract v1): deterministisches ZIP, externe Ed25519-Freigabe, Sigstore-Signatur per `release.yml` | Erprobtes Verfahren (Delivery `v0.13.3`); Voraussetzung für Updates über die Release-Bridge |
| 2026-11-13 | Ein gemeinsamer Freigabeschlüssel für alle Release-Projekte, ohne feste Rotation (nur anlassbezogen); Domäne und Zweck der Freigabe sind projektspezifisch | Entscheidung des Eigentümers; ein Schlüssel ist einfacher zu schützen, die Domänentrennung verhindert projektübergreifende Wiederverwendung. Restrisiko (ein Leck betrifft alle Projekte) bewusst akzeptiert |
| 2026-11-13 | Der manuelle Release `v1.0.1` (ohne Assets) bleibt unverändert; der erste signierte Release bekommt eine neue Version | Der Tag `v1.0.1` enthält den Release-Workflow nicht; veröffentlichte Releases werden nicht nachträglich umgebaut |

Weitere Entscheidungen nur mit belastbarem Kontext, Datum und Begründung ergänzen.
