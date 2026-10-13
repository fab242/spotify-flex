# Spotify Flex für Home Assistant

Version 0.1.0 · entwickelt für Home Assistant 2026.10.

Eine eigenständige Spotify-Web-API-Integration mit direkter JSON-Verarbeitung,
OAuth-Anmeldung und einer responsiven Dashboard-Kachel im Neumorph-Stil.
Sie verwendet weder Music Assistant noch Soloist noch `spotifyaio`.

## Funktionen

- Spotify-Player mit Wiedergabe, Pause, Vor/Zurück, Suchen im Titel, Lautstärke,
  Zufallswiedergabe und Wiederholung.
- Spotify-Connect-Geräte anzeigen, auswählen und Wiedergabe übertragen.
- Bibliothek: eigene/gespeicherte Playlists, Lieblingstitel, Alben, Künstler,
  Podcasts, Episoden, Hörbücher, zuletzt gehörte Medien und Top-Medien.
- Titel von Playlists und Alben, Podcast-Episoden und Hörbuchkapitel öffnen;
  Seiten gezielt über „Weitere anzeigen“ laden.
- Suche nach Titeln, Alben, Künstlern, Playlists, Podcasts, Episoden und Hörbüchern.
- Playlist erstellen, umbenennen, bearbeiten, befüllen, Titel entfernen und
  umsortieren; Aktionen für Bibliothek und Wiedergabewarteschlange.
- 96 benannte API-Aufrufe über `spotify_flex.api_operation`, zusätzlich beliebige
  GET/POST/PUT/DELETE-Aufrufe innerhalb der offiziellen Spotify-Web-API über
  `spotify_flex.api_request`. Antworten sind als `response_variable` nutzbar.
- Dashboard: Covers, Suche, Gerätewahl, Wiedergabe, Lautstärke, Bibliothek,
  Playlist-Aktionen und ausklappbarer API-Funktionskatalog.
- Kontosensor, API-Statussensor, Geräte-Auswahlentität und Aktualisieren-Button.
- OAuth-Token-Erneuerung durch Home Assistant, Reauth, mehrere Konten,
  datensparsame Diagnosen und einstellbares Abfrageintervall.
- Gemeinsame Retry-After-Sperre pro Konto, keine automatischen Wiederholungen
  schreibender Requests, begrenzter Lesecache und kontrollierte Seitennavigation.

## Grenzen der Spotify-API

Das Paket macht die dokumentierten Web-API-Funktionen erreichbar. Spotify kann
einzelne Endpunkte aufgrund des Development-Modus, Kontotyps, OAuth-Berechtigungen,
Region, Besitz einer Playlist oder Quoten sperren. Der Endpunkt-Katalog enthält
auch ältere/deprecated Endpunkte für Konten, bei denen Spotify diese noch zulässt.
Ein vorhandener Katalogeintrag garantiert deshalb keine Freigabe durch Spotify.

Die Web API steuert vorhandene Spotify-Geräte. Sie liefert keinen vollständigen
Audiostream zum eigenen Abspielen auf AirPlay-Lautsprechern. Sie ersetzt daher
nicht die Audioausgabe von Music Assistant und behebt keinen Soloist-Timeout.
Spotify-Connect-Geräte müssen erreichbar sein; ein offline befindliches Gerät
kann die Web API nicht aufwecken. Lautstärke wird nur auf unterstützten Geräten
gesetzt. Eine eigene virtuelle Spotify-Audioausgabe oder Offline-Downloads sind
nicht Bestandteil dieser Web-API-Integration.

Playlist-Inhalte fremder Playlists kann Spotify verweigern, obwohl die Playlist
abspielbar bleibt. In diesem Fall zeigt der Browser einen Hinweis statt zu
abstürzen. Lieblingstitel können direkt einzeln oder als aktuell geladene Seite
(bis 50 Titel) gestartet werden. Weitere Seiten lassen sich öffnen und starten.

## Installation

1. Den Ordner `custom_components/spotify_flex` aus diesem Paket nach
   `/config/custom_components/spotify_flex` kopieren.
2. Home Assistant neu starten, damit die neue Integration erkannt wird.
3. **Einstellungen → Geräte & Dienste → Integration hinzufügen → Spotify Flex**.
4. Spotify-Anwendungszugangsdaten hinterlegen. Dafür sind **Client ID** und
   **Client Secret** deiner Spotify-Developer-App erforderlich. Ein Soloist-Key
   ist hierfür ungeeignet. Eine vorhandene Spotify-Developer-App kann verwendet
   werden; die neue Integration führt einen eigenen OAuth-Login aus.
5. Die Developer-App muss als Redirect-URI exakt
   `https://my.home-assistant.io/redirect/oauth` enthalten. Im Browser den
   angezeigten OAuth-Dialog abschließen und die Berechtigungen erteilen.
6. Die alte Spotify-Integration zunächst behalten. Erst nachdem Spotify Flex
   funktioniert, die alte Integration bei Bedarf deaktivieren, um doppelte
   Hintergrundabfragen zu vermeiden.

Das Paket nimmt keine Änderungen an Home Assistants internen `.storage`-Dateien
oder an der bestehenden Spotify-Bibliothek vor. Erst ein ausdrücklich gestarteter
Player-/Playlist-/Bibliotheksbefehl verändert Spotify.

## Home Flex Dashboard

Nach dem Einrichten wird das Frontend-Modul unter
`/spotify_flex/spotify-flex-card.js?v=0.1.0` bereitgestellt. Als Dashboard-Ressource
vom Typ **JavaScript-Modul** hinzufügen und die folgende Karte verwenden:

```yaml
type: custom:spotify-flex-card
```

Bei genau einem Spotify-Flex-Konto findet die Karte ihren Player selbst. Bei
mehreren Konten `entity` auf die gewünschte Spotify-Flex-Player-Entität oder
`entry_id` auf dessen Konfigurationseintrag setzen. Keine geratenen Entitätsnamen
übernehmen: die tatsächlich erzeugte Entität aus HA auswählen.

Die Linkeingabe aus dem früheren Workaround wird für diese Karte nicht benötigt.
Die Karte verändert die Größe ihrer Bibliothek nicht durch lange Einträge und
begrenzt den scrollbaren Inhaltsbereich auf Mobilgeräten.

Bibliotheksänderungen über den allgemeinen Dashboard-API-Zugang benötigen einen
HA-Administrator. Reguläre Mediensteuerung nutzt die normalen HA-Medienaktionen.

## API-Aktionen

Die gesamten benannten Aufrufe stehen in `API-Funktionen.md`. Parameter gehören
in `params`, JSON-Anfrageinhalt in `body`, ein Pfadparameter in `identifier`.
Die Integration normalisiert Antwortdaten nur im Medienbrowser, nicht in der
allgemeinen API-Antwort; diese bleibt möglichst unverändert.

```yaml
action: spotify_flex.api_operation
data:
  operation: get_my_playlists
  params:
    limit: 50
response_variable: spotify_playlists
```

```yaml
action: spotify_flex.create_playlist
data:
  name: Meine neue Playlist
  public: false
response_variable: neue_playlist
```

```yaml
action: spotify_flex.api_request
data:
  method: GET
  endpoint: /me/player/queue
response_variable: spotify_queue
```

Playlist-Cover können über `api_operation` mit `operation: upload_playlist_image`,
`identifier` der Playlist, Base64-JPEG in `raw_body` und
`content_type: image/jpeg` hochgeladen werden. Spotify validiert Bildgröße und
Inhalt. Mutationen werden nicht automatisch wiederholt, auch nicht bei einem
Netzwerkfehler mit unklarem Ausgang.

## Prüfung und Status

- Regressionstest für das neue Playlist-Format mit 13 synthetischen Einträgen.
- Alte/neue Playlist-Wrapper, null-Einträge und lokale Dateien geprüft.
- HTTP-Fehler, Timeouts, Rate-Limits, Cache, Playlist-Fallback, Queue,
  Seitennavigation und API-Zielvalidierung geprüft.
- Python- und JavaScript-Syntax geprüft; HA-Schnittstellen mit dem Quellstand
  2026.10.1 abgeglichen.
- Konto-OAuth und echte Spotify-Wiedergabe müssen nach Installation noch mit
  deinem Konto getestet werden. Nicht alle 96 Endpunkte wurden live ausgeführt;
  schreibende Tests würden deine Spotify-Daten verändern.

Tests:

```bash
python -m pip install -r requirements-test.txt
python -m unittest discover -s tests -v
```

## Rückbau

Den Spotify-Flex-Konfigurationseintrag über Geräte & Dienste entfernen, die
Spotify-Flex-Karte und deren Ressource aus dem Dashboard entfernen und den Ordner
`/config/custom_components/spotify_flex` löschen. Danach HA neu starten. Die
ursprüngliche Spotify-Integration bleibt unabhängig davon erhalten. Spotify-Daten,
die du mit den Playlist-Aktionen geändert hast, werden dadurch nicht zurückgesetzt.

## Quellen

- https://developer.spotify.com/documentation/web-api/reference
- https://developer.spotify.com/documentation/web-api/concepts/scopes
- https://developer.spotify.com/documentation/web-api/tutorials/february-2026-migration-guide
- https://developers.home-assistant.io/docs/core/entity/media-player/
- https://github.com/joostlek/python-spotify/issues/774

