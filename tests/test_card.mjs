// Smoke test for the dashboard card. Run: node tests/test_card.mjs (needs happy-dom)
import { Window } from "happy-dom";
import { readFileSync } from "node:fs";
import assert from "node:assert/strict";

const win = new Window();
for (const k of ["HTMLElement", "customElements", "document", "window"]) globalThis[k] = k === "window" ? win : win[k];
new win.Function(readFileSync(new URL("../custom_components/spotify_flex/spotify-flex-card.js", import.meta.url), "utf8"))();
const Card = win.customElements.get("spotify-flex-card");
assert.ok(Card, "card registered");

const calls = [];
const pages = {
  playlists: { node: "playlists", title: "Playlists", context_uri: null, next_offset: null, items: [
    { id: "P1", node: "playlist:P1", uri: "spotify:playlist:P1", type: "playlist", name: "Sport", subtitle: "Fab242 · 12 Titel", image: null, playable: true, expandable: true },
  ] },
  "playlist:P1": { node: "playlist:P1", title: "Sport", context_uri: "spotify:playlist:P1", next_offset: 50, items: [
    { id: "T1", uri: "spotify:track:T1", type: "track", name: "Song <b>1</b>", subtitle: "A", image: null, playable: true, expandable: false, context_uri: "spotify:playlist:P1", duration_ms: 61000 },
  ] },
};
const hass = {
  states: { "media_player.spotify_flex_fab242_player": { state: "idle", attributes: { config_entry_id: "E1", devices: [] } } },
  callWS: async (msg) => {
    calls.push(msg);
    if (msg.type === "spotify_flex/browse") return pages[msg.node];
    if (msg.type === "spotify_flex/play") return { device_id: "d", device: "iPhone" };
    throw new Error("unexpected " + msg.type);
  },
  callService: async () => {},
};

const el = new Card();
el.setConfig({ entity: "media_player.spotify_flex_fab242_player" });
win.document.body.appendChild(el);
el.hass = hass;
const tick = () => new Promise((r) => setTimeout(r, 20));
await tick();
const root = el.shadowRoot;
assert.equal(calls[0].type, "spotify_flex/browse");
assert.equal(calls[0].entry_id, "E1");
assert.match(root.querySelector(".browser").textContent, /Sport/);
assert.match(root.querySelector(".nowwrap").textContent, /Kein Gerät gemeldet/);

root.querySelector(".row").click();
await tick();
assert.equal(calls.at(-1).node, "playlist:P1");
assert.ok(root.innerHTML.includes("Song &lt;b&gt;1&lt;/b&gt;"), "names are escaped");
assert.ok(root.querySelector('[data-act="more"]'), "pagination button");

root.querySelector(".row").click();
await tick();
const play = calls.at(-1);
assert.equal(play.type, "spotify_flex/play");
assert.equal(play.uri, "spotify:track:T1");
assert.equal(play.context_uri, "spotify:playlist:P1");
assert.match(root.querySelector(".toastwrap").textContent, /iPhone/);

root.querySelector('[data-act="back"]').click();
await tick();
assert.equal(calls.at(-1).node, "playlists");
el.remove();
console.log("card smoke test OK");
await win.happyDOM.close();
