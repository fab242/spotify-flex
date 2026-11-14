# Changelog

## 1.0.2

Versionsanhebung als Vorbereitung des ersten signierten Release. Keine Funktionsänderung.

- Versionsangaben in `manifest.json`, `const.py` und `PROJECT.md` auf `1.0.2`

## 1.0.1

Fehlerkorrektur-Release auf Basis der bereits nach `main` gemergten PRs:

- **Spotify-API / HTTP 429 (PR #22):** Ungültige oder nicht endliche
  `Retry-After`-Werte (`Infinity`, `NaN` usw.) fallen kontrolliert auf
  30 Sekunden zurück; kein endloser oder unwirksamer Sperrzeitraum.
- **Geräteauswahl (PR #23):** Spotify-Connect-Geräte mit gleichen Namen und Typen
  bleiben alle auswählbar; die erzeugten Quellenbezeichnungen kollidieren
  nicht mit echten Gerätenamen und erscheinen konsistent im Media Player.
- **Bibliothek / Künstler (PR #24):** Gefolgte Künstler werden mit dem Spotify-
  `after`-Cursor über mehrere Seiten geladen. Numerische `offset`/
  `next_offset`-Schnittstellen bleiben erhalten; fehlende bzw. wiederholte
  Cursor, GET-Cache und HTTP-429-Sperren werden berücksichtigt.
- Versionsangaben in `manifest.json` und `const.py` auf `1.0.1`
  vereinheitlicht. Home Assistant ab 2026.6.0 bleibt Voraussetzung.
- Keine neuen Spotify-OAuth-Berechtigungen, keine Migration von
  Konfigurationseinträgen und keine Änderungen an verwandten Repositories.

Die Freigabe dieses Changelog-Eintrags ist **keine** Veröffentlichung als
GitHub-Release und keine Installation in Home Assistant.

## 1.0.0 – 2026-10-13
Kompletter Neuaufbau.

- Neuer HA-unabhängiger API-Client: harte Zeitgrenzen, keine Redirects, ein gemeinsames 429-Limit
  (`Retry-After` wird respektiert, währenddessen wird nichts gesendet; Cache dient als Fallback),
  Schreibzugriffe werden nie automatisch wiederholt, GETs nur einmal bei Netz-/5xx-Fehlern.
- Spotify-Änderungen Feb./März 2026 umgesetzt: `/playlists/{id}/items`, `item`-Wrapper,
  `PUT/DELETE /me/library`, `POST /me/playlists`, Suche max. 10 Treffer, keine
  `country/product/email`-Felder mehr.
- Robuste Normalisierung: echte Medienobjekte vor Wrappern, boolesche `track`/`episode`-Flags,
  lokale Dateien, fehlender `type`.
- Bibliothek unabhängig von Wiedergabe/Geräten. Leere Geräteliste ist kein Fehler.
- Wiedergabe nur auf von Spotify gemeldeten Geräten; bei „No active device“ einmal übertragen, dann starten.
- Neue Dashboard-Karte (helles Neumorph): Wiedergabe, Geräte, Playlists, Lieblingssongs, Alben,
  Bibliothek, Suche, Seitenweise laden.
- Neue Aktionen `play`, `transfer`, `browse`, `devices`; `api_request` nur für Admins.
- Entitäts-IDs und Konfigurationseintrag von 0.x bleiben erhalten.
- Entfernt: Katalog `api_operation`, `edit_playlist`, `playlist_reorder` (über `api_request` weiterhin möglich).
