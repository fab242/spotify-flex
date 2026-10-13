/* Spotify Flex: dependency-free, responsive Lovelace library card. */
class SpotifyFlexCard extends HTMLElement {
  constructor() {
    super(); this.attachShadow({mode:'open'}); this.history=[]; this.nodes=[];
    this.page=null; this.loading=false; this.generation=0;
  }
  setConfig(config) { this.config=config; if(this.shadowRoot.childElementCount) this.mount(); }
  getCardSize() { return 8; }
  getGridOptions() { return {columns:12, rows:8, min_columns:6, min_rows:5}; }
  set hass(hass) {
    this._hass=hass;
    if(!this.shadowRoot.childElementCount) this.mount();
    this.updatePlayer();
    if(!this.started && !this.initializing) this.initialize();
  }
  el(selector) { return this.shadowRoot.querySelector(selector); }
  async initialize() {
    this.initializing=true;
    try {
      const accounts=await this._hass.callWS({type:'spotify_flex/accounts'});
      const state=this.config.entity && this._hass.states[this.config.entity];
      this.entryId=this.config.entry_id || state?.attributes.spotify_flex_entry_id || (accounts.length===1 ? accounts[0].entry_id : null);
      if(!this.entryId) throw new Error('Spotify Flex zuerst unter Geräte & Dienste einrichten. Bei mehreren Konten entry_id in der Karte festlegen.');
      this.started=true; this.updatePlayer(); await this.load('flex:root');
    } catch(error) { this.message(error.code==='unknown_command' ? 'Spotify Flex ist noch nicht aktiv. Home Assistant neu starten und Spotify Flex unter Geräte & Dienste einrichten.' : error.message||String(error)); }
    finally { this.initializing=false; }
  }
  get player() {
    if(this.config.entity) return this._hass.states[this.config.entity];
    return Object.values(this._hass.states).find(state=>state.entity_id.startsWith('media_player.') && state.attributes.spotify_flex_entry_id===this.entryId);
  }
  mount() {
    this.shadowRoot.innerHTML=`
    <style>
      :host{display:block;min-width:0;--sf-bg:#e9edf1;--sf-dark:#c6cbd1;--sf-text:#293545;--sf-muted:#667488;--sf-green:#16a65c}
      *{box-sizing:border-box}ha-card{background:var(--sf-bg);border:0;border-radius:28px;box-shadow:-7px -7px 14px #fff,7px 7px 14px var(--sf-dark);padding:20px;color:var(--sf-text);overflow:hidden}
      header,.now,.controls,.search,.bar,.row,.actions{display:flex;align-items:center;gap:10px}header{justify-content:space-between;margin-bottom:16px}h2{font-size:21px;margin:0}ha-icon{--mdc-icon-size:22px;flex:0 0 22px}
      button,select,input,textarea{font:inherit;color:inherit;border:0;outline:0}button,select{background:var(--sf-bg);border-radius:14px;box-shadow:-4px -4px 8px #fff,4px 4px 8px var(--sf-dark);cursor:pointer;padding:10px}button{min-height:42px}button:focus-visible,input:focus-visible,select:focus-visible{outline:2px solid var(--sf-green);outline-offset:2px}button:active{box-shadow:inset 3px 3px 6px var(--sf-dark),inset -3px -3px 6px #fff}button:disabled{opacity:.5;cursor:wait}.circle{border-radius:50%;width:44px;height:44px;display:grid;place-items:center;padding:0}
      .now img{width:72px;height:72px;object-fit:cover;border-radius:18px;box-shadow:4px 4px 8px var(--sf-dark)}.now img:not([src]){display:none}.meta{min-width:0;flex:1}.title{font-weight:700;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.artist,.muted{font-size:13px;color:var(--sf-muted)}.artist{margin-top:5px}.device{width:100%;margin-top:10px;min-width:0}.controls{justify-content:center;margin:17px 0;flex-wrap:wrap}.play{width:56px;height:56px;color:var(--sf-green)}input,textarea{width:100%;min-width:0;background:var(--sf-bg);padding:12px 14px;border-radius:16px;box-shadow:inset 4px 4px 8px var(--sf-dark),inset -4px -4px 8px #fff}.search{margin:14px 0}.search input{flex:1}.bar{justify-content:space-between;margin:15px 0 10px}.bar strong{font-size:15px;min-width:0;overflow-wrap:anywhere}
      .library{border-radius:20px;padding:10px;background:var(--sf-bg);box-shadow:inset 5px 5px 10px var(--sf-dark),inset -5px -5px 10px #fff;max-height:440px;min-height:150px;overflow:auto;scrollbar-width:thin}.row{padding:9px 5px;border-bottom:1px solid #c6cbd155}.row:last-child{border:0}.row img{width:42px;height:42px;object-fit:cover;border-radius:10px}.row .label{flex:1;min-width:0;cursor:pointer;background:transparent;box-shadow:none;text-align:left;padding:0}.row .label span{display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.row .small{font-size:12px;color:var(--sf-muted);margin-top:3px}.row .circle{width:36px;height:36px;min-height:36px}.row .cover-icon{width:42px;color:var(--sf-green);display:grid;place-items:center}.actions{flex-wrap:wrap;margin-top:12px}.actions button{font-size:12px;min-height:36px;padding:8px 10px}.message{font-size:13px;color:var(--sf-muted);white-space:pre-wrap;margin-top:10px;overflow-wrap:anywhere}.volume{box-shadow:none;padding:0;height:22px;accent-color:var(--sf-green)}.volume-wrap{display:flex;align-items:center;gap:8px;margin-top:10px}.volume-wrap input{flex:1}.active{color:var(--sf-green);box-shadow:inset 3px 3px 6px var(--sf-dark),inset -3px -3px 6px #fff}
      details{margin-top:15px;font-size:12px}summary{cursor:pointer;color:var(--sf-muted)}.advanced{display:grid;gap:10px;padding-top:12px}.advanced textarea{min-height:65px;font-family:monospace;font-size:12px}.advanced select{width:100%}.api-result{max-height:200px;overflow:auto;white-space:pre-wrap;overflow-wrap:anywhere;font-size:11px;margin:0}
      @media(max-width:480px){ha-card{padding:15px;border-radius:24px}.controls{gap:8px}.circle{width:40px;height:40px;min-height:40px}.library{max-height:360px}.now img{width:60px;height:60px}.row{gap:8px}.actions{gap:7px}}
    </style>
    <ha-card>
      <header><h2>Spotify</h2><button class="circle" id="refresh" title="Aktualisieren" aria-label="Aktualisieren"><ha-icon icon="mdi:refresh"></ha-icon></button></header>
      <div class="now"><img id="cover" alt="Albumcover"><div class="meta"><div class="title" id="track">Keine Wiedergabe</div><div class="artist" id="artist"></div></div><button class="circle" id="like" title="Aktuellen Titel speichern" aria-label="Aktuellen Titel speichern"><ha-icon icon="mdi:heart-outline"></ha-icon></button></div>
      <select class="device" id="device" aria-label="Spotify-Wiedergabegerät"></select>
      <div class="controls">
        <button class="circle" id="shuffle" title="Zufallswiedergabe" aria-label="Zufallswiedergabe"><ha-icon icon="mdi:shuffle"></ha-icon></button>
        <button class="circle" id="previous" title="Vorheriger Titel" aria-label="Vorheriger Titel"><ha-icon icon="mdi:skip-previous"></ha-icon></button>
        <button class="circle play" id="play" title="Wiedergabe/Pause" aria-label="Wiedergabe/Pause"><ha-icon icon="mdi:play"></ha-icon></button>
        <button class="circle" id="next" title="Nächster Titel" aria-label="Nächster Titel"><ha-icon icon="mdi:skip-next"></ha-icon></button>
        <button class="circle" id="repeat" title="Wiederholung" aria-label="Wiederholung"><ha-icon icon="mdi:repeat"></ha-icon></button>
      </div>
      <div class="volume-wrap"><ha-icon icon="mdi:volume-medium"></ha-icon><input id="volume" class="volume" type="range" min="0" max="100" step="1" aria-label="Lautstärke"></div>
      <div class="search"><input id="query" placeholder="Titel, Künstler, Alben oder Playlists suchen" aria-label="Spotify durchsuchen"><button class="circle" id="search" title="Suchen" aria-label="Suchen"><ha-icon icon="mdi:magnify"></ha-icon></button></div>
      <div class="bar"><button class="circle" id="back" title="Zurück" aria-label="Zurück"><ha-icon icon="mdi:arrow-left"></ha-icon></button><strong id="folder">Bibliothek</strong><button class="circle" id="home" title="Bibliothek" aria-label="Bibliothek"><ha-icon icon="mdi:bookshelf"></ha-icon></button></div>
      <div class="library" id="library"></div>
      <div class="actions"><button id="new-playlist">Neue Playlist</button><button id="playlist-edit" hidden>Playlist bearbeiten</button><button id="playlist-play" hidden>Playlist abspielen</button></div>
      <div class="message" id="message" role="status" aria-live="polite"></div>
      <details id="api-details"><summary>API-Funktionen</summary><div class="advanced"><select id="operation" aria-label="API-Funktion"></select><input id="identifier" placeholder="Spotify-ID (falls erforderlich)" aria-label="Spotify-ID"><textarea id="params" placeholder="Abfrageparameter als JSON, z. B. {}" aria-label="Abfrageparameter"></textarea><textarea id="body" placeholder="Anfrageinhalt als JSON (falls erforderlich)" aria-label="Anfrageinhalt"></textarea><button id="api-run">API-Funktion ausführen</button><pre class="api-result" id="api-result"></pre></div></details>
    </ha-card>`;
    const bind=(id,fn)=>this.el('#'+id).addEventListener('click',()=>this.guard(fn));
    bind('refresh',async()=>{await this._hass.callService('spotify_flex','refresh',{entry_id:this.entryId});await this.load(this.currentId||'flex:root',false);});
    bind('home',()=>{this.history=[];return this.load('flex:root',false);});
    bind('back',()=>this.load(this.history.pop()||'flex:root',false));
    bind('search',()=>this.search());this.el('#query').addEventListener('keydown',e=>{if(e.key==='Enter')this.guard(()=>this.search());});
    bind('play',()=>this.control(this.player?.state==='playing'?'media_pause':'media_play'));
    bind('previous',()=>this.control('media_previous_track'));bind('next',()=>this.control('media_next_track'));
    bind('shuffle',()=>this.control('shuffle_set',{shuffle:!this.player?.attributes.shuffle}));
    bind('repeat',()=>{const values=['off','all','one'];const current=this.player?.attributes.repeat||'off';return this.control('repeat_set',{repeat:values[(values.indexOf(current)+1)%3]});});
    bind('like',()=>this._hass.callService('spotify_flex','like_current',{entry_id:this.entryId}));
    this.el('#device').addEventListener('change',e=>this.guard(()=>this.control('select_source',{source:e.target.value})));
    this.el('#volume').addEventListener('change',e=>this.guard(()=>this.control('volume_set',{volume_level:Number(e.target.value)/100})));
    bind('new-playlist',async()=>{const name=window.prompt('Name der neuen Playlist');if(!name)return;await this.request('create_playlist',{body:{name,public:false}});await this.load('flex:playlists:0:',false);});
    bind('playlist-edit',()=>this.editPlaylist());bind('playlist-play',()=>this.playNode(this.page));
    this.el('#api-details').addEventListener('toggle',()=>{if(this.el('#api-details').open&&!this.catalogLoaded)this.guard(()=>this.loadCatalog());});
    bind('api-run',async()=>{const body=this.el('#body').value.trim();const params=this.el('#params').value.trim();const result=await this.request(this.el('#operation').value,{identifier:this.el('#identifier').value.trim()||undefined,params:params?JSON.parse(params):undefined,body:body?JSON.parse(body):undefined});this.el('#api-result').textContent=JSON.stringify(result.result,null,2);});
  }
  updatePlayer() {
    const state=this.player,a=state?.attributes||{};
    this.el('#track').textContent=a.media_title||'Keine Wiedergabe';this.el('#artist').textContent=a.media_artist||'';
    if(a.entity_picture)this.el('#cover').src=a.entity_picture;else this.el('#cover').removeAttribute('src');
    this.el('#play ha-icon').setAttribute('icon',state?.state==='playing'?'mdi:pause':'mdi:play');
    this.el('#shuffle').classList.toggle('active',!!a.shuffle);this.el('#repeat').classList.toggle('active',a.repeat&&a.repeat!=='off');
    this.el('#repeat ha-icon').setAttribute('icon',a.repeat==='one'?'mdi:repeat-once':'mdi:repeat');
    const options=a.source_list||[], device=this.el('#device'), signature=JSON.stringify(options);
    if(signature!==this.deviceSignature){device.replaceChildren();const placeholder=document.createElement('option');placeholder.value='';placeholder.textContent=options.length?'Wiedergabegerät auswählen':'Spotify zuerst auf einem Wiedergabegerät öffnen';device.append(placeholder);for(const name of options){const option=document.createElement('option');option.value=name;option.textContent=name;device.append(option);}this.deviceSignature=signature;}
    device.value=a.source||'';
    if(this.shadowRoot.activeElement!==this.el('#volume'))this.el('#volume').value=Math.round((a.volume_level||0)*100);
    const devices=a.devices||[];const current=devices.find(item=>item.is_active);this.el('#volume').disabled=current?.supports_volume===false;
    for(const id of ['play','previous','next','shuffle','repeat','like'])this.el('#'+id).disabled=!state||state.state==='unavailable';
  }
  async control(service,data={}) {if(!this.player)throw new Error('Spotify-Player noch nicht eingerichtet.');await this._hass.callService('media_player',service,{entity_id:this.player.entity_id,...data});}
  async request(operation,extra={}) {const payload={type:'spotify_flex/request',entry_id:this.entryId,operation};for(const [key,value] of Object.entries(extra))if(value!==undefined)payload[key]=value;return this._hass.callWS(payload);}
  async guard(fn) {try{this.message('');await fn();}catch(error){this.message(error.message||String(error));}}
  message(value) {if(this.el('#message'))this.el('#message').textContent=value;}
  async search(){const query=this.el('#query').value.trim();if(query)await this.load('flex:search:0:'+encodeURIComponent(query));}
  async load(contentId,push=true){
    const generation=++this.generation;this.loading=true;this.message('Wird geladen …');
    try{const page=await this._hass.callWS({type:'spotify_flex/browse',entry_id:this.entryId,content_id:contentId});if(generation!==this.generation)return;
      if(push&&this.currentId&&this.currentId!==contentId)this.history.push(this.currentId);
      this.currentId=contentId;this.page=page;this.nodes=page.children||[];this.renderRows();this.message(page.notice||'');
    }finally{if(generation===this.generation)this.loading=false;}
  }
  renderRows(){
    this.el('#folder').textContent=this.page?.title||'Bibliothek';this.el('#back').disabled=!this.history.length;
    const playlist=(this.page?.media_content_id||'').startsWith('spotify:playlist:');this.el('#playlist-edit').hidden=!playlist;this.el('#playlist-play').hidden=!this.page?.can_play;
    const library=this.el('#library');library.replaceChildren();
    if(!this.nodes.length){const text=document.createElement('p');text.className='muted';text.textContent='Keine Einträge verfügbar.';library.append(text);return;}
    for(const node of this.nodes){
      const row=document.createElement('div');row.className='row';
      if(node.thumbnail){const img=document.createElement('img');img.src=node.thumbnail;img.alt='';img.loading='lazy';row.append(img);}else{const div=document.createElement('div');div.className='cover-icon';const icon=document.createElement('ha-icon');icon.setAttribute('icon',node.can_expand?'mdi:folder-music-outline':'mdi:music-note');div.append(icon);row.append(div);}
      const label=document.createElement('button');label.className='label';const title=document.createElement('span');title.textContent=node.title;label.append(title);if(node.subtitle){const sub=document.createElement('span');sub.className='small';sub.textContent=node.subtitle;label.append(sub);}label.addEventListener('click',()=>this.guard(()=>node.can_expand?this.load(node.media_content_id):this.playNode(node)));row.append(label);
      if(node.can_play){const play=this.iconButton('mdi:play','Abspielen',()=>this.playNode(node));row.append(play);}
      if(node.uri){row.append(this.iconButton('mdi:dots-horizontal','Weitere Aktionen',()=>this.itemActions(node)));}
      library.append(row);
    }
  }
  iconButton(icon,label,fn){const button=document.createElement('button');button.className='circle';button.title=label;button.setAttribute('aria-label',label);const element=document.createElement('ha-icon');element.setAttribute('icon',icon);button.append(element);button.addEventListener('click',()=>this.guard(fn));return button;}
  async playNode(node){if(!node?.can_play)return;await this.control('play_media',{media_content_id:node.media_content_id,media_content_type:node.media_content_type});}
  async itemActions(node){
    const action=window.prompt('1 = In Bibliothek speichern\n2 = Aus Bibliothek entfernen\n3 = Zur Warteschlange hinzufügen\n4 = Zu einer Playlist hinzufügen\n5 = Aus aktueller Playlist entfernen');if(!action)return;
    if(action==='1'||action==='2'){if(action==='2'&&!window.confirm('Aus deiner Spotify-Bibliothek entfernen?'))return;
      if(node.uri.startsWith('spotify:artist:'))await this.request(action==='1'?'follow_artists_or_users':'unfollow_artists_or_users',{params:{type:'artist',ids:node.id}});
      else await this.request(action==='1'?'save_library_items':'remove_library_items',{params:{uris:node.uri}});}
    else if(action==='3'){await this._hass.callService('spotify_flex','queue_add',{entry_id:this.entryId,uri:node.uri});}
    else if(action==='4'){const data=await this.request('get_my_playlists',{params:{limit:50}});const lists=data.result?.items||[];const chosen=window.prompt(lists.map((item,index)=>(index+1)+' · '+item.name).join('\n')+'\nNummer der Zielplaylist:');if(!chosen)return;const playlist=lists[Number(chosen)-1];if(!playlist)throw new Error('Keine gültige Playlist ausgewählt.');await this.request('add_playlist_items',{identifier:playlist.id,body:{uris:[node.uri]}});}
    else if(action==='5'){const uri=this.page?.media_content_id||'';if(!uri.startsWith('spotify:playlist:'))throw new Error('Zuerst eine Playlist öffnen.');if(!window.confirm('Titel aus dieser Playlist entfernen?'))return;await this.request('remove_playlist_items',{identifier:uri.split(':')[2],body:{items:[{uri:node.uri}]}});await this.load(uri,false);}
    else throw new Error('Bitte eine Aktion zwischen 1 und 5 auswählen.');
    this.message('Spotify aktualisiert.');
  }
  async editPlaylist(){const identifier=this.page.media_content_id.split(':')[2];const name=window.prompt('Neuer Playlist-Name',this.page.title);if(!name)return;await this.request('edit_playlist',{identifier,body:{name}});await this.load(this.page.media_content_id,false);}
  async loadCatalog(){const response=await this._hass.callWS({type:'spotify_flex/catalog'});const select=this.el('#operation');select.replaceChildren();for(const [name,data]of Object.entries(response)){const option=document.createElement('option');option.value=name;option.textContent=name.replaceAll('_',' ')+' · '+data.method+' '+data.endpoint;select.append(option);}this.catalogLoaded=true;}
}
if(!customElements.get('spotify-flex-card'))customElements.define('spotify-flex-card',SpotifyFlexCard);
window.customCards=window.customCards||[];window.customCards.push({type:'spotify-flex-card',name:'Spotify Flex',description:'Spotify-Bibliothek, Playlists, Suche und Geräte im Neumorph-Stil.'});
