# Spotify Flex Integration – Projektkontext

## Kurzbeschreibung
Home-Assistant-Integration für Spotify mit eigener Mediensteuerung und Dashboard-Komponenten.

## Verbindliche technische Dokumentation
Die bestehende [README.md](README.md) und weitere bereits vorhandene Dateien sind für technische Details maßgeblich. Diese Datei ersetzt keine Projektdokumentation und ändert keine Laufzeitkonfiguration.

## Ziele und Umfang
Weiterentwicklung und Fehlersuche der Home-Assistant-Integration `spotify_flex` (Version 1.0.2, Home Assistant ab 2026.6.0, HACS). Gearbeitet wird ausschließlich an der Integration.

**Im Umfang:** `custom_components/spotify_flex/` inklusive der mitgelieferten Karte `spotify-flex-card.js`, `tests/`, Dokumentation und Changelog dieses Repositories.

**Nicht im Umfang:** `fab242/ha-spotify-flex-app`, `fab242/spotify-flex-flow-card` und `fab242/flex-lyrics-aligner` (nur lesend als Schnittstelle).

**Rahmenbedingungen:**
- Entitäts-IDs und Konfigurationseintrag von 0.x bleiben erhalten.
- Spotify-Web-API-Stand Feb./März 2026 beachten.
- API-Client-Regeln: HTTP 429 respektieren, Schreibzugriffe nie automatisch wiederholen, keine Redirects.
- OAuth-, HACS- und Player-Konventionen einhalten.

## Zusammenarbeit
Code, Status, Entscheidungen und Aufgaben werden in `fab242/spotify-flex` gepflegt; Codeänderungen per Branch/Pull Request. Zentrale KI-Regeln werden separat verwaltet.

**Arbeitsweise:** Analyse vor Änderung (bei Fehlern mit Ursache und Reproduktion). Änderungen per Branch/PR mit Tests (`pytest tests`, `node tests/test_card.mjs`). Merge nach `main` und Eingriffe in ein laufendes Home Assistant nur nach eigener ausdrücklicher Freigabe.
