# Spotify Flex

Eigenständige Spotify-Integration für Home Assistant (Spotify Web API, eigener OAuth-Zugang)
mit Dashboard-Karte im hellen Neumorph-Stil.

- Media-Player: Abspielen, Pause, Vor/Zurück, Spulen, Lautstärke, Zufall, Wiederholen, Gerätewahl
- Medienbrowser: Playlists, Lieblingssongs, Alben, Künstler, Zuletzt gehört, Top-Titel/-Künstler,
  Podcasts, Episoden, Hörbücher – seitenweise geladen
- Karte `custom:spotify-flex-card`: Wiedergabe, Geräte, Bibliothek, Suche
- Aktionen für Automationen und Skripte (siehe unten)

## Voraussetzungen

- Home Assistant 2026.6 oder neuer
- Spotify Premium (für Wiedergabesteuerung; Bibliothek lesen geht auch ohne)
- Eine App im [Spotify Developer Dashboard](https://developer.spotify.com/dashboard)
  - Redirect-URI: `https://my.home-assistant.io/redirect/oauth`
  - API: *Web API*
  - Im Entwicklungsmodus das eigene Spotify-Konto unter *User Management* eintragen

## Installation und Aktualisierung

**HACS (bevorzugt für versionierte Updates):**

1. HACS öffnen und dieses GitHub-Repository `fab242/spotify-flex` über
   *Benutzerdefinierte Repositories* als Kategorie **Integration** hinzufügen,
   sofern es für das von HACS verwendete GitHub-Konto erreichbar ist. Bei einem
   privaten Repository müssen die notwendigen GitHub-Leserechte vorliegen;
   ein in GitHub sichtbares Repository ist nicht automatisch auch in HACS sichtbar.
2. Die Integration über HACS herunterladen bzw. eine **tatsächlich veröffentlichte**
   Version installieren. **Wichtig:** Ein gemergter PR, ein neuer `main`-Commit
   oder die Versionsangabe `1.0.1` allein erzeugt noch **kein** HACS-Update.
   GitHub-Release/Tag und HACS-Verfügbarkeit vor der Installation prüfen.
3. Vor einer Aktualisierung den vorhandenen Ordner
   `/config/custom_components/spotify_flex/` sichern; nach der Installation
   **Home Assistant Core neu starten**. Ein einfacher Integrations-Reload
   lädt bereits importierten Python-Code nicht zuverlässig neu.
4. Nach dem Neustart unter *Einstellungen → Geräte & Dienste* prüfen, ob
   Spotify Flex geladen ist; Version, Geräteauswahl, Künstlerseiten und Logs
   kontrollieren. Die separate HA-App *Spotify Flex* wird nicht mit aktualisiert.

**Manuelle Alternative:** Den vollständigen Ordner `custom_components/spotify_flex`
aus einem überprüften GitHub-Commit nach `/config/custom_components/` kopieren
und Core neu starten. Beim erstmaligen Einrichten unter
*Einstellungen → Geräte & Dienste → Integration hinzufügen → Spotify Flex*
Client-ID und Client-Secret angeben und sich bei Spotify anmelden.

## Dashboard-Karte

Die Karte wird von der Integration selbst ausgeliefert. Ressource einmalig hinzufügen
(*Einstellungen → Dashboards → ⋮ → Ressourcen*):

```
/spotify_flex/spotify-flex-card.js?v=1.0.1   (JavaScript-Modul)
```

```yaml
type: custom:spotify-flex-card
entity: media_player.spotify_flex_fab242_player
# optional:
# start: liked          # playlists | liked | albums | root
# entry_id: <config entry id, nur bei mehreren Konten>
```

Farben lassen sich über CSS-Variablen anpassen: `--spotify-flex-surface`, `--spotify-flex-light`,
`--spotify-flex-dark`, `--spotify-flex-ink`, `--spotify-flex-muted`, `--spotify-flex-accent`,
`--spotify-flex-list-height`.

## Aktionen

| Aktion | Zweck |
|---|---|
| `spotify_flex.play` | URI abspielen (`uri`, optional `context_uri`, `device_id`, `enqueue`) |
| `spotify_flex.transfer` | Wiedergabe auf anderes Gerät übertragen |
| `spotify_flex.browse` | Bibliotheksbereich lesen (Antwort per `response_variable`) |
| `spotify_flex.search` | Suche (max. 10 Treffer je Typ, Spotify-Vorgabe) |
| `spotify_flex.devices` | Geräteliste neu abrufen |
| `spotify_flex.save_item` / `remove_item` | Bibliothek ändern (`PUT/DELETE /me/library`) |
| `spotify_flex.like_current` / `unlike_current` | Laufenden Titel liken |
| `spotify_flex.queue_add` | In Warteschlange |
| `spotify_flex.playlist_add` / `playlist_remove` / `create_playlist` | Playlists bearbeiten |
| `spotify_flex.refresh` | Cache leeren, Sperren zurücksetzen |
| `spotify_flex.api_request` | Beliebiger Web-API-Aufruf (nur Admin) |

Beispiel – Lieblingssongs auf dem iPhone:

```yaml
action: spotify_flex.play
data:
  uri: spotify:user:<deine-spotify-id>:collection
```

## Grenzen (von Spotify vorgegeben)

- Wiedergabe ist nur auf Geräten möglich, die Spotify selbst als Connect-Gerät meldet.
  Ein ausgeschaltetes oder schlafendes Gerät lässt sich über die Web API nicht aufwecken:
  Spotify auf dem Gerät öffnen, kurz etwas starten, dann „Geräte aktualisieren“.
- Die Web API liefert keinen Audiostream. AirPlay-/Music-Assistant-Lautsprecher, die kein
  eigenes Spotify Connect haben, sind darüber nicht erreichbar.
- Titel fremder Playlists gibt Spotify seit Februar 2026 nicht mehr heraus (403);
  die ganze Playlist lässt sich trotzdem abspielen.
- Ratenlimits (HTTP 429) werden respektiert, nicht umgangen.

## Entwicklung

Die Tests laufen lokal und über GitHub Actions CI. Der Workflow `.github/workflows/ci.yml`
führt bei Pull Requests gegen `main`, Pushes auf `main` und manuellem Start
zwei unabhängige Jobs aus (Python 3.13 und Node.js 22). CI benötigt keine
Spotify-Zugangsdaten und verändert kein laufendes Home Assistant.

```bash
python -m pip install -r requirements-test.txt
python -m pytest -q tests
npm ci --ignore-scripts
npm test
```

`package-lock.json` ist mit npm erzeugt und wird versioniert; `npm ci` verwendet
die festgelegten Paketversionen. Die Tests prüfen Kernlogik und einen
Dashboard-Karten-Smoke-Test, jedoch weder ein laufendes Home Assistant noch
die echte Spotify-API.
