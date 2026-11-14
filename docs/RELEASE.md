# Signierter Release (Release Contract v1)

Stand 2026-11-14: Der erste signierte Release `v1.0.2` ist veröffentlicht (siehe „Erster signierter Release v1.0.2“). Tag-Schutz und Schutz von `main` sind eingerichtet. Bridge-Policy, Planer-Eintrag und Home-Assistant-Aktualisierung sind **nicht** erfolgt und bleiben eigene Live-Schritte.

Herkunft: Die Werkzeuge stammen aus `fab242/Delivery` (Stand `c28d153`), wo damit der Release `v0.13.3` signiert wurde. Angepasst wurden Repository, Integrationsordner, Asset-Name, Freigabe-Domäne und die zusätzliche Prüfung von `const.py`; neu ist der Befehl `approval-payload`.

## Bestandteile
- `release_tools/` – Offline-Werkzeuge (ZIP bauen, Freigabe-Nutzlast erzeugen, Manifest erzeugen, Freigabe und Signatur prüfen). Kein Zugriff auf GitHub-Schreibfunktionen.
- `.github/workflows/release.yml` – nur `workflow_dispatch` auf einem Tag `v<MAJOR.MINOR.PATCH>`; vier Jobs: `snapshot` (liest den Draft genau einmal), `authorize` (ohne OIDC), `sign` (einziger Job mit `id-token: write`), `verify` (ohne OIDC).
- `.github/workflows/release-checks.yml` – Offline-Tests bei Pull Requests, die Release-Dateien oder den Integrationsordner berühren (Check `release-tools`).
- `requirements-release-signing.lock` – hash-gepinnte Wheels (sigstore, jsonschema, cryptography; Python 3.12, Linux x86_64), unveränderte Kopie des in Delivery geprüften Locks.
- `tests_release/` – Offline-Tests für alles oben.

## Artefakte je Release
- `spotify-flex-<version>.zip`: Inhalt von `custom_components/spotify_flex/` aus den **committeten Git-Objekten** des Tags (nie aus dem Arbeitsverzeichnis; Symlinks, Submodule, `.env`/`*.pem`/`secrets.yaml` u. Ä. werden abgelehnt), unkomprimiert und deterministisch. Die Dateien liegen im ZIP-Wurzelverzeichnis (HACS-Layout, ohne Präfix `custom_components/spotify_flex/`). **Das hochzuladende ZIP muss mit diesem Befehl entstehen:**
  `python3 -m release_tools.cli build-zip --tag v<version> --rev refs/tags/v<version> --commit <voller-40-stelliger-SHA> --output spotify-flex-<version>.zip`
  Der Befehl gibt den Digest `sha256:…` aus. Nur stabile Tags `vMAJOR.MINOR.PATCH` sind zulässig (keine Vorabversionen, kein `+build`).
- `release-manifest.json` (Release Contract v1, Ziel `ha_integration`, `restart_required: true`, `rollback.supported: false`, `requires_backup: true`) und `release-manifest.sigstore.json` (Sigstore-Bundle).
- Der Tag, die Version in `custom_components/spotify_flex/manifest.json` und `VERSION` in `const.py` müssen übereinstimmen; `min_ha_version` kommt aus `hacs.json`.

## Identität (muss später zur Bridge-Policy passen)
`repository = fab242/spotify-flex`, `workflow = .github/workflows/release.yml`, `event = workflow_dispatch`, Ref `refs/tags/v<version>`, Commit = Tag-Commit, Projektschlüssel `spotify-flex`. Bridge-Policy und Planer-Eintrag gehören in eine eigene Live-Stufe.

## Vertrauensanker
`TRUSTED_APPROVER_ED25519_PUBLIC_KEY_SHA256` in `release_tools/lib.py` pinnt den SHA-256 des rohen öffentlichen Ed25519-Freigabeschlüssels (Fingerprint `f24125d2c0e4cc744b293690f9223664d97496c3336824b783e93bc1c36c2162`). Nach Entscheidung des Eigentümers vom 2026-11-13 ist das **ein gemeinsamer Schlüssel für alle Release-Projekte** (ohne feste Rotation, nur anlassbezogen). Damit eine Freigabe trotzdem nie projektübergreifend gilt, sind Domäne (`SPOTIFY-FLEX-RELEASE-EXTERNAL-APPROVAL-V1`) und Zweck projektspezifisch; Tests weisen nach, dass Freigaben mit den Domänen von Delivery und flex-lyrics-aligner hier abgelehnt werden.

Der private Schlüssel liegt nur verschlüsselt beim Eigentümer, nie in diesem Repository, einem Workflow oder einem Chat. Der gepinnte Wert darf nie aus Workflow-Eingaben, Variablen oder der Umgebung kommen; eine Änderung braucht einen eigenen PR. Das Pinnen ist keine Signatur- oder Veröffentlichungsfreigabe: Jeder Lauf braucht eine frische, höchstens 15 Minuten gültige Freigabe.

## Harte Voraussetzung: Tag-Schutz und Schutz von `main` (eingerichtet am 2026-11-14)
GitHub führt den Workflow in der Fassung des Tag-Commits aus. Wer ein Tag `v*` auf einen Commit mit manipuliertem `release.yml` setzen und den Workflow starten kann, erhält ein Sigstore-Zertifikat mit der erwarteten Identität. Deshalb müssen **vor dem ersten Lauf** aktiv sein:
- ein Tag-Ruleset für `refs/tags/v*` (Erstellen, Ändern, Löschen gesperrt; Ausnahme nur für den Deploy-Key des Tag-Verfahrens, keine Ausnahme für Agenten oder Connectoren),
- ein Schutz für `main` (Pull-Request-Pflicht, Pflicht-Checks, keine Umgehung).

Beides sind Repository-Einstellungen mit jeweils eigener ausdrücklicher Freigabe. Eingerichtet sind die Rulesets `release-tags` (Tags `v*`: Erstellen, Ändern, Löschen gesperrt; Ausnahme nur für den Deploy-Key `spotify-flex-release-tag`) und `main-protection` (Pull-Request-Pflicht, Pflicht-Checks „Python tests“ und „JavaScript card smoke test“, Force-Push und Löschen gesperrt, kein Bypass). „Sigstore-verifiziert“ allein ist keine Autorisierung; die Freigabe liegt zusätzlich im gepinnten Ed25519-Schlüssel und später im Digest-Pin des Planers.

Hinweis für Pflicht-Checks: `release-tools` läuft nur bei Pull Requests, die Release-Dateien oder den Integrationsordner berühren. Als Pflicht-Check für `main` eignen sich deshalb die beiden Jobs aus `ci.yml`, die bei jedem Pull Request laufen.

## Voraussetzungen am Draft-Release (werden vom Workflow erzwungen)
- Das Tag ist ein leichtgewichtiges Commit-Tag auf genau dem Lauf-Commit (wird live über den Tag-Ref geprüft). `target_commitish` des Drafts darf der volle 40-stellige SHA oder `main` sein; die Commit-Bindung hängt nicht an diesem Feld.
- `draft: true`, `prerelease: false`, genau ein Asset `spotify-flex-<version>.zip` im Zustand `uploaded` mit serverseitigem SHA-256-Digest.
- Draft-Sichtbarkeit: Ein `GITHUB_TOKEN` mit nur Lesezugriff auf `contents` bekommt für Drafts HTTP 403 (in `fab242/Delivery` gemessen, Probe-Lauf 42829661696). Deshalb liest der Job `snapshot` den Draft **einmal** per GET (Schreibscope auf `contents`, nur dieser Job; kein Checkout, kein OIDC, keine Secrets, keine Schreibaufrufe, Größenlimit 1 MiB) und gibt das JSON als Artefakt (1 Tag) an die anderen Jobs weiter, die nur Lesezugriff haben. Der Probe-Workflow aus Delivery wurde nicht übernommen.
- Restrisiko: Der Draft-Snapshot entsteht vor `authorize` und wird von `sign`/`verify` wiederverwendet. Ändert jemand mit Schreibrechten das Asset danach, bleibt das Manifest an Asset-ID und Digest gebunden und das ZIP wird unabhängig aus dem Tag nachgebaut. Beim Veröffentlichen und später in Bridge/Installer ist das Asset erneut gegen das Manifest zu prüfen.

## Ablauf für einen Release (jeder Schritt mit eigener Freigabe, siehe Freigabeleiter)
1. Version in `manifest.json` und `const.py` anheben, Changelog ergänzen, per Pull Request nach `main`.
2. Leichtgewichtiges Tag `v<version>` auf den gemergten Commit setzen (Tag-Verfahren mit Deploy-Key).
3. ZIP mit dem Befehl oben bauen, Digest notieren.
4. Draft-Release für das Tag anlegen und genau dieses ZIP hochladen; Draft-ID und Asset-ID notieren.
5. Freigabe-Nutzlast erzeugen (signiert nichts, 15 Minuten gültig):
   `python3 -m release_tools.cli approval-payload --tag v<version> --commit <SHA> --digest sha256:<…> --release-id <Draft-ID> --asset-id <Asset-ID> --output approval.json --sign-input approval-to-sign.bin`
   Die Ausgabe ist der Wert für `approval_payload_b64`.
6. Offline mit dem Freigabeschlüssel signieren und lokal prüfen:
   `openssl pkeyutl -sign -inkey <approver.pem> -rawin -in approval-to-sign.bin -out approval.sig`
   `openssl pkeyutl -verify -pubin -inkey <approver.pub.pem> -rawin -in approval-to-sign.bin -sigfile approval.sig`
   Werte für die beiden übrigen Eingaben:
   `python3 -c "import base64,sys;print(base64.urlsafe_b64encode(open(sys.argv[1],'rb').read()).decode().rstrip('='))" approval.sig`
   `python3 -c "import base64,subprocess,sys;d=subprocess.run(['openssl','pkey','-pubin','-in',sys.argv[1],'-outform','DER'],capture_output=True,check=True).stdout;print(base64.urlsafe_b64encode(d[-32:]).decode().rstrip('='))" <approver.pub.pem>`
7. Workflow „Signed release“ auf dem Tag starten: Draft-ID, Asset-ID, die drei Freigabewerte und `I_AUTHORIZE_PUBLIC_SIGSTORE_LOG`. Der Eintrag im öffentlichen Rekor-Log ist unumkehrbar.
8. Manifest und Bundle aus dem Artefakt `spotify-flex-release-signed-verified` in den Draft hochladen und den Release veröffentlichen.

Der Freigabe-Helfer `tools/release_approve.py` aus `fab242/MCP` fasst die Schritte 5 und 6 zusammen und unterstützt seit MCP PR #63 auch ZIP-Releases: `--release-id` und `--asset-id` sind dort Pflicht und werden mitsigniert. Er wurde für `v1.0.2` benutzt. Die manuellen Befehle oben bleiben als Rückfallweg gültig.

**Achtung beim Probelauf:** Der Helfer fragt vor der Passphrase nach dem Tag. Wer ihn eintippt und die Passphrase eingibt, erzeugt eine echte, 15 Minuten gültige Freigabe. Für einen Abbruch ohne Signatur bei der Tag-Abfrage nur Enter drücken.

**Browser-Schritte (Stand 2026-11-14):** Das Anlegen und Ändern von Releases per API ist in Claude-Code-Sitzungen gesperrt, und das Artefakt lässt sich dort nicht herunterladen. Draft anlegen (bestehendes Tag wählen, ZIP anhängen, „Save draft“), Artefakt `spotify-flex-release-signed-verified` herunterladen, Manifest und Bundle in den Draft hochladen und Veröffentlichen erfolgen im Browser. Die Adresse zum Bearbeiten eines Drafts (`…/releases/edit/untagged-<id>`) ändert sich nach jedem Speichern; die aktuelle Adresse steht auf der Releases-Seite.

## Freigabe-Nonce
Die Nonce der externen Freigabe ist kein Replay-Speicher. Ein Wiederholen innerhalb der 15 Minuten erzeugt bei identischem Draft dasselbe Manifest. Der `verify`-Job prüft Scope und Signatur erneut, aber nicht mehr das Ablaufdatum (eine bereits ins Rekor-Log geschriebene Signatur soll nicht verworfen werden).

## Freigabeleiter (jeweils eigene ausdrückliche Freigabe)
1. Merge des Pull Requests mit Werkzeugen und Workflow nach `main` (enthält das Pinnen des Fingerprints).
2. Deploy-Key, Tag-Ruleset und Schutz von `main`.
3. Versions-PR, Tag `v<version>` und Draft-Release mit ZIP.
4. Workflow-Start inkl. öffentlicher Offenlegung im Rekor-Log mit extern signierter Freigabe (an Tag, Commit, Draft-ID, Asset-ID und ZIP-SHA-256 gebunden).
5. Hochladen von Manifest und Bundle, Veröffentlichung des Releases.
6. Bridge-Policy, Planer-Eintrag und Home-Assistant-Aktualisierung (separate Live-Freigaben).

## Erster signierter Release v1.0.2
- Tag `v1.0.2` (leichtgewichtig, per Deploy-Key) auf Commit `ad8e7734af630ce48b65736bdb2ccdadb14df8f4`.
- Draft-Release `445184449`, Asset `747002628` (`spotify-flex-1.0.2.zip`, `sha256:efd7a445cafe9838239fffb8b0dd9f30de4f17bb8c132e28c96dd2960cdbb5c6`).
- Workflow-Lauf `43582866740` (2026-11-14, `snapshot`, `authorize`, `sign`, `verify` erfolgreich), öffentlicher Sigstore-Eintrag.
- Veröffentlicht am 2026-11-14 mit `release-manifest.json` und `release-manifest.sigstore.json`.
- Bridge-Policy, Planer-Eintrag und Home-Assistant-Aktualisierung stehen aus.

## Bestehender Release v1.0.1
Der Tag `v1.0.1` und der manuell angelegte Release „Spotify Flex 1.0.1“ (ohne Assets) bleiben unverändert. Der Tag zeigt auf einen Commit ohne `release.yml`, deshalb kann der Workflow darauf nicht laufen. Der erste signierte Release ist deshalb `v1.0.2`.

## Nicht Teil dieses Verfahrens
Ein GitHub-Release ist keine Installation: HACS-Download, Dateiänderungen, Reload oder Neustart in Home Assistant sind eigene Schritte mit eigener Live-Freigabe. `hacs.json` wurde nicht geändert (kein `zip_release`).

## Datenschutz
ZIP und Manifest enthalten nur den Integrationscode; der Build bricht bei erkennbaren Zugangsdaten ab. Keine OAuth-Secrets, Spotify-Tokens oder Kontodaten einchecken.

## Tests
`python3 -m unittest discover -s tests_release -t .` (benötigt `cryptography` und `jsonschema`; keine Home-Assistant-Testumgebung nötig). Die bestehenden Tests unter `tests/` und `ha_tests/` sind davon unabhängig.
