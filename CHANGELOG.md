# Changelog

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
