# Release (Entwurf)

Status: **Entwurf, noch kein Release-Verfahren eingerichtet.** Dieses Dokument beschreibt den geplanten Ablauf. Kein Workflow, kein Tag, keine Ruleset-Änderung sind in diesem Stand vorhanden.

## Ist-Stand
- Version im Manifest `custom_components/spotify_flex/manifest.json`: 1.0.1.
- Tag `v1.0.1` vorhanden, Release „Spotify Flex 1.0.1“ (3. November 2026) ohne Assets. Der Release wurde manuell angelegt und ist nicht über einen Workflow erzeugt.
- Workflows: `ci.yml` (Tests bei Push und PR auf `main`, kein Build, kein Publish), `ha-diagnostics-e2e.yml` (HA-Diagnostics gegen zwei HA-Versionen). Keiner davon veröffentlicht ein Release.
- Branch `main` ist nicht geschützt; keine Rulesets vorhanden.

## Geplanter Ablauf (Zielzustand)
Angelehnt an das Muster aus `fab242/Delivery` (`docs/RELEASE.md`), aber ohne Home-Assistant-Live-Schritt.

1. Version im Manifest setzen und mit dem Tag abgleichen (`v<VERSION>`).
2. Tag über das Tag-Verfahren mit Deploy-Key setzen; Ruleset `v*` schützt Tags vor Änderung und Löschung.
3. Release-Workflow `release.yml` (nur manuell auslösbar) erzeugt ein ZIP des Integrationsordners `custom_components/spotify_flex/` samt Manifest und Prüfsumme.
4. Freigabe über einen gemeinsamen Freigabe-Schlüssel für alle Projekte; die Freigabe-Nutzlast bindet Repo, Tag und Commit.
5. Nachkontrolle: ZIP-Asset und Prüfsumme prüfen, Release erst danach veröffentlichen.
6. Branch-Schutz `main`: PR-Pflicht, Pflicht-Checks aus `ci.yml`, keine Umgehung außer dem Deploy-Key-Pfad für Tags.

## Nicht Teil dieses Entwurfs
- Kein Home-Assistant-Update oder Live-Eingriff. Ein GitHub-Release erzeugt keine Installation in Home Assistant.
- Kein Hintergrund-Sync, keine automatische Veröffentlichung bei Push.

## Offene Punkte
- Freigabe für den Release-Workflow (Umfang, Schlüssel-Pin, Ruleset) steht aus.
- Umgang mit dem bestehenden Release `v1.0.1` ohne Asset (unverändert lassen, bis die Pipeline steht).
- Rotation des gemeinsamen Schlüssels: nur anlassbezogen, Restrisiko bewusst akzeptiert.
