#!/usr/bin/env python3
"""Baut die Song-Übersicht für Tim aus allen songs/*/meta.json.

Schreibt zwei Fassungen:
  1. songs/index.html im Projektordner (Audio per relativem Pfad, Download-Links)
  2. /tmp/songs-seite/ (index.html + audio/*.mp3) zum Veröffentlichen als Artifact
     (Player + "MP3 speichern" über die downloads-Fähigkeit).

Aufruf: python3 songs_uebersicht.py [/mnt/project-files/songs] [/tmp/songs-seite]
Gibt am Ende die Dateiliste für publish_files als JSON aus.
"""
import html
import json
import re
import shutil
import sys
from pathlib import Path

SONGS = Path(sys.argv[1] if len(sys.argv) > 1 else "/mnt/project-files/songs")
OUT = Path(sys.argv[2] if len(sys.argv) > 2 else "/home/claude/songs-seite")
STILE = {"rap-punk": "Rap-Punk", "punk": "Punk", "rap-techno": "Rap-Techno", "tanz-rap": "Tanz-Rap"}
RX = re.compile(r"^(\d{4}-\d\d-\d\d)_([a-z0-9-]+?)_(rap-punk|punk|rap-techno|tanz-rap)$")


def suno_links(m):
    out = []
    if m.get("suno_link"):
        out.append(m["suno_link"])
    for c in m.get("suno_clips") or []:
        u = c if str(c).startswith("https://") else f"https://suno.com/song/{c}"
        if u not in out:
            out.append(u)
    return out


def sammeln():
    gruppen = {}
    for meta in sorted(SONGS.glob("*/meta.json")):
        d = meta.parent
        m = json.loads(meta.read_text())
        r = RX.match(d.name)
        if r:
            datum, slug, stil = r.groups()
            key = f"{datum}_{slug}"
        else:
            datum, key, stil = d.name[:10], d.name, m.get("stilrichtung", "")
        lyr = (d / "lyrics.txt").read_text() if (d / "lyrics.txt").exists() else ""
        mp3s = []
        if m.get("audio_mp3"):
            mp3s.append(m["audio_mp3"])
        for a in m.get("audio") or []:
            if isinstance(a, str) and a.endswith(".mp3") and a not in mp3s:
                mp3s.append(a)
        wav = m.get("audio") if isinstance(m.get("audio"), str) and m["audio"].endswith(".wav") else None
        if not wav and m.get("status") == "freigegeben":
            w = sorted(d.glob("*.wav"))
            wav = w[0].name if w else None
        status = m.get("status", "")
        if status == "audio_fertig":
            status = "test"
        g = gruppen.setdefault(key, {"titel": m.get("titel", key), "datum": datum,
                                      "thema": (m.get("thema") or {}).get("titel", ""), "versionen": []})
        links = suno_links(m)
        g["versionen"].append({
            "ordner": d.name, "stil": STILE.get(stil, stil or "Version"), "status": status,
            "suno": links[0] if links else "", "suno_alle": links,
            "mp3": [f"{d.name}/{x}" for x in mp3s if (d / x).exists()],
            "wav": f"{d.name}/{wav}" if wav and (d / wav).exists() else "",
            "dauer": m.get("dauer_s"), "text": lyr,
            "wav_spaeter": status == "freigegeben" and not (wav and (d / wav).exists()),
        })
    liste = sorted(gruppen.values(), key=lambda g: g["datum"], reverse=True)
    for g in liste:
        st = {v["status"] for v in g["versionen"]}
        g["gruppe"] = ("frei" if "freigegeben" in st else "offen" if "wartet_auf_freigabe" in st
                       else "test" if st == {"test"} else "verworfen")
        g["versionen"].sort(key=lambda v: (v["status"] != "freigegeben", v["stil"]))
    return liste


INSTA = SONGS.parent / "instagram"


def slugify(s):
    t = s.lower()
    for a, b in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss")):
        t = t.replace(a, b)
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


def sammeln_insta():
    posts = []
    if not INSTA.exists():
        return posts
    for d in sorted(INSTA.iterdir(), key=lambda x: x.stat().st_mtime, reverse=True):
        if not d.is_dir():
            continue
        t = d.name
        reel, text, cover = d / f"{t} - Reel.mp4", d / f"{t} - Text.txt", d / f"{t} - Cover.jpg"
        if not (reel.exists() and text.exists()):
            continue
        posts.append({"titel": t, "slug": slugify(t), "text": text.read_text(),
                      "reel_ordner": f"../instagram/{t}/{reel.name}",
                      "cover_ordner": f"../instagram/{t}/{cover.name}" if cover.exists() else "",
                      "_reel": str(reel), "_cover": str(cover) if cover.exists() else ""})
    return posts


def seite(liste, modus, insta=()):
    daten = json.dumps({"modus": modus, "songs": liste, "insta": [{k: v for k, v in x.items() if not k.startswith("_")} for x in insta]}, ensure_ascii=False).replace("<", "\\u003c")
    return VORLAGE.replace("/*DATEN*/", daten)


VORLAGE = r"""<!DOCTYPE html>
<html lang="de"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Die Ki-Putten Songs</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Archivo+Black&family=Archivo:wght@400;600&display=swap" rel="stylesheet">
<style>
/* VOICE: rau, direkt, Bandkeller statt Büro
   IDEA: eine Setlist, mit Klebeband an die Wand geklebt
   PICTURE: der Player jedes freigegebenen Songs ist das Bild, groß und oben
   COLOUR and TYPE: Papierweiß, Schwarz, Signalrot; Archivo Black + Archivo
   LAYOUT: eine Spalte, freigegebene Songs zuerst, dann Auswahl, dann Archiv */
:root{color-scheme:light dark;--bg:light-dark(#f2efe8,#141313);--card:light-dark(#fff,#1f1d1c);--ink:light-dark(#141313,#f2efe8);--mut:light-dark(#5b5650,#a8a29a);--red:light-dark(#d4161c,#ff4b4b);--line:light-dark(#d9d3c8,#34302d);--tape:light-dark(#e9dfa8,#5a5330)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 Archivo,system-ui,sans-serif;overflow-x:clip}
.wrap{max-width:760px;margin:0 auto;padding:clamp(20px,4vw,48px) 16px 64px}
h1{font:400 clamp(34px,8vw,52px)/1.05 "Archivo Black",Impact,sans-serif;margin:0 0 6px;text-wrap:balance}
h1 span{color:var(--red)}
.lead{color:var(--mut);margin:0 0 28px}
h2{font:400 22px/1.2 "Archivo Black",Impact,sans-serif;margin:36px 0 12px}
.song{position:relative;background:var(--card);border:2px solid var(--ink);padding:18px 16px 14px;margin:0 0 18px;box-shadow:5px 5px 0 var(--ink)}
.song.frei::before{content:"";position:absolute;top:-10px;right:22px;width:92px;height:22px;background:var(--tape);opacity:.9;transform:rotate(4deg)}
.song h3{font:400 24px/1.1 "Archivo Black",Impact,sans-serif;margin:0 0 4px}
.meta{color:var(--mut);font-size:14px;margin:0 0 10px}
.v{border-top:1px solid var(--line);padding:10px 0 4px}
.v:first-of-type{border-top:0}
.vk{display:flex;flex-wrap:wrap;gap:8px;align-items:center;justify-content:space-between}
.stil{font-weight:600}
.tag{font-size:13px;padding:2px 8px;border:1.5px solid currentColor;white-space:nowrap}
.tag.frei{color:var(--red)}.tag.offen{color:var(--ink)}
audio{width:100%;margin:8px 0 4px;height:44px}
.btns{display:flex;flex-wrap:wrap;gap:8px;margin:6px 0}
.b{display:inline-flex;align-items:center;min-height:44px;padding:0 14px;border:2px solid var(--ink);background:var(--card);color:var(--ink);font:600 15px Archivo,sans-serif;text-decoration:none;cursor:pointer}
.b.rot{background:var(--red);border-color:var(--red);color:#fff}
.b:focus-visible{outline:3px solid var(--red);outline-offset:2px}
.hint{font-size:13px;color:var(--mut);margin:4px 0 0}
details{margin:6px 0}summary{cursor:pointer;color:var(--red);font-weight:600;min-height:32px}
pre{white-space:pre-wrap;font:14px/1.5 Archivo,sans-serif;margin:6px 0 0;color:var(--ink)}
video{width:100%;max-width:300px;aspect-ratio:9/16;background:#000;display:block;margin:8px 0}
.wahl{gap:8px}.wahl input{width:22px;height:22px;accent-color:var(--red);margin:0}
.bar{position:sticky;bottom:0;background:var(--ink);color:var(--bg);padding:10px 16px;display:flex;flex-wrap:wrap;gap:10px;align-items:center;justify-content:space-between;z-index:2}
.bar[hidden]{display:none}.bar .b{border-color:var(--bg)}
.msg{font-size:14px;margin:4px 0 0;color:var(--red)}
.leer{color:var(--mut)}
</style></head><body><div class="wrap">
<h1><span style="white-space:nowrap;color:inherit">Die Ki&#8209;Putten</span> <span>Songs</span></h1>
<p class="lead" id="lead">Alle Songs zum Anhören. Freigegebene Songs kannst du hier direkt abspielen, einzeln als MP3 speichern oder mehrere auswählen und zusammen als ZIP speichern. Die anderen hörst du über Suno.</p>
<h2>Instagram-Posts</h2><p class="hint" style="margin:-6px 0 12px">Posts auswählen und auf „Auswahl teilen“ tippen: Die Texte mit Hashtags landen in der Zwischenablage, dann öffnet sich für jeden Reel das Teilen-Menü deines Handys (WhatsApp, Instagram, Mail …).</p><div id="insta"></div>
<div class="btns" id="ibtns"><button class="b" id="ialle">Alle auswählen</button><button class="b rot" id="ishare">Auswahl teilen</button><button class="b" id="icopy">Texte kopieren</button><button class="b" id="izip">Als ZIP</button></div><p class="msg" id="imsg" role="status"></p>
<h2>Freigegeben</h2><div id="frei"></div>
<h2>Warten auf deine Auswahl</h2><div id="offen"></div>
<h2>Tests</h2><p class="hint" style="margin:-6px 0 12px">Die ersten Probesongs vom 4.12., bevor der tägliche Ablauf stand. Je zwei Takes.</p><div id="tests"></div>
<h2>Nicht gewählte Versionen</h2><div id="rest"></div>
</div>
<div class="bar" id="bar" hidden><span id="anz">0 ausgewählt</span><span class="btns" style="margin:0"><button class="b" id="alle">Alle auswählen</button><button class="b rot" id="zip">Als ZIP speichern</button></span><span class="msg" id="zmsg" role="status" style="color:inherit;width:100%"></span></div>
<script src="https://cdnjs.cloudflare.com/ajax/libs/jszip/3.10.1/jszip.min.js"></script>
<script id="daten" type="application/json">/*DATEN*/</script>
<script>{
const D=JSON.parse(document.getElementById('daten').textContent);
const ORDNER=D.modus==='ordner';
const e=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const mmss=s=>s?Math.floor(s/60)+':'+String(Math.round(s%60)).padStart(2,'0'):'';
const datum=d=>{const [y,m,t]=d.split('-');return `${+t}.${+m}.${y}`};
const takeName=(p,i,n)=>n>1?'Take '+(i+1):'';
const src=p=>ORDNER?p:'audio/'+p.split('/').pop();
const lab={freigegeben:['frei','Freigegeben'],wartet_auf_freigabe:['offen','Wartet auf dich'],nicht_gewaehlt:['','Nicht gewählt'],test:['','Test']};
function version(v,i,gi){
  const [k,t]=lab[v.status]||['',v.status];
  let h=`<div class="v"><div class="vk"><span class="stil">${e(v.stil)}${v.dauer?' · '+mmss(v.dauer):''}</span><span class="tag ${k}">${e(t)}</span></div>`;
  for(const [j,p] of v.mp3.entries()){
    if(v.mp3.length>1)h+=`<p class="hint" style="margin:8px 0 0">${takeName(p,j,v.mp3.length)}</p>`;
    h+=`<audio controls preload="none" src="${e(src(p))}"></audio><div class="btns"><label class="b wahl"><input type="checkbox" class="pick" data-p="${e(src(p))}"> Auswählen</label>`;
    h+=ORDNER?`<a class="b rot" href="${e(p)}" download>MP3 speichern</a>`:`<button class="b rot dl" data-p="${e(src(p))}">MP3 speichern</button>`;
    if(j===0&&v.wav&&(ORDNER||!v.wav_gross))h+=ORDNER?`<a class="b" href="${e(v.wav)}" download>WAV speichern</a>`:`<button class="b dl" data-p="wav/${e(v.wav.split('/').pop())}">WAV speichern</button>`;
    h+=`</div><p class="msg" role="status"></p>`;
  }
  const links=v.mp3.length?v.suno_alle.slice(0,1):v.suno_alle;
  if(links.length){h+='<div class="btns">'+links.map((u,n)=>u.startsWith('https://')?`<a class="b" href="${e(u)}">${links.length>1?'Take '+(n+1)+' bei Suno':'Bei Suno anhören'}</a>`:'').join('')+'</div>';}
  if(!v.mp3.length&&links.length)h+='<p class="hint">In der Suno-App kannst du den Song auch herunterladen.</p>';
  if(v.wav&&!v.mp3.length)h+=ORDNER?`<div class="btns"><a class="b" href="${e(v.wav)}" download>WAV speichern</a></div>`:`<div class="btns"><button class="b dl" data-p="wav/${e(v.wav.split('/').pop())}">WAV speichern</button></div><p class="msg" role="status"></p>`;
  if(v.wav&&v.wav_gross&&!ORDNER)h+='<p class="hint">Die WAV ist zu groß für diese Seite. Du findest sie in der Projekt-Bibliothek unter songs/'+e(v.ordner)+'.</p>';
  else if(v.wav)h+='<p class="hint">WAV ist die verlustfreie Datei für DistroKid. Sie kommt als ZIP (ca. 30 MB, Laden dauert etwas), in der Dateien-App antippen zum Entpacken.</p>';
  else if(v.wav_spaeter)h+='<p class="hint">WAV kommt nach dem 30.12., wenn es wieder Download-Credits gibt.</p>';
  if(v.text)h+=`<details><summary>Text</summary><pre>${e(v.text)}</pre></details>`;
  return h+'</div>';
}
function karte(g,gi){
  return `<article class="song ${g.gruppe==='frei'?'frei':''}"><h3>${e(g.titel)}</h3><p class="meta">${e(datum(g.datum))}${g.thema?' · '+e(g.thema):''}</p>${g.versionen.map((v,i)=>version(v,i,gi)).join('')}</article>`;
}
const fill=(id,arr)=>{document.getElementById(id).innerHTML=arr.length?arr.map(karte).join(''):'<p class="leer">Gerade nichts.</p>'};
{
  const I=D.insta||[];const box=document.getElementById('insta');
  const rp=x=>ORDNER?x.reel_ordner:'insta/'+x.slug+'.mp4', cp=x=>ORDNER?x.cover_ordner:(x.cover_ordner?'insta/'+x.slug+'.jpg':'');
  box.innerHTML=I.length?I.map((x,i)=>`<article class="song"><h3>${e(x.titel)}</h3><video controls preload="none" playsinline src="${e(rp(x))}" ${cp(x)?`poster="${e(cp(x))}"`:''}></video><div class="btns"><label class="b wahl"><input type="checkbox" class="ipick" data-i="${i}"> Auswählen</label><button class="b rot ione" data-i="${i}">Teilen</button></div><details><summary>Text und Hashtags</summary><pre>${e(x.text)}</pre></details></article>`).join(''):'<p class="leer">Noch keine fertigen Posts.</p>';
  document.getElementById('ibtns').hidden=!I.length;
  const ip=[...document.querySelectorAll('.ipick')],im=document.getElementById('imsg');
  const sel=()=>ip.filter(c=>c.checked).map(c=>I[+c.dataset.i]);
  document.getElementById('ialle').addEventListener('click',()=>ip.forEach(c=>c.checked=true));
  document.getElementById('icopy').addEventListener('click',async()=>{
    const s=sel().length?sel():I;
    const txt=s.map(x=>'=== '+x.titel+' ===\n'+x.text.trim()).join('\n\n');
    try{await navigator.clipboard.writeText(txt);im.textContent=s.length+' Texte kopiert.'}catch(_){im.textContent='Kopieren ging nicht, öffne die Texte einzeln.'}
  });
  const dlp=()=>window.claude?.use?window.claude.use('downloads'):Promise.resolve(null);
  const fehler=err=>err&&err.code==='declined'?'Abgebrochen.':err&&err.code==='host_unavailable'?'Die App kann hier nicht teilen. Öffne die Seite im Browser.':'Das hat nicht geklappt.';
  async function teilen(list){
    const txt=list.map(x=>'=== '+x.titel+' ===\n'+x.text.trim()).join('\n\n');
    try{await navigator.clipboard.writeText(txt)}catch(_){}
    const dl=await dlp();
    if(!dl){im.textContent=ORDNER?'Teilen geht nur in der Claude-App.':'Teilen geht hier nicht.';return}
    let n=0;
    for(const x of list){im.textContent=`Reel ${++n} von ${list.length}: ${x.titel} …`;
      const blob=await (await fetch(rp(x))).blob();
      try{await dl.save({filename:x.titel+' - Reel.mp4',data:blob})}
      catch(err){if(err&&err.code==='rate_limited'){await new Promise(r=>setTimeout(r,1500));try{await dl.save({filename:x.titel+' - Reel.mp4',data:blob})}catch(e2){im.textContent=fehler(e2);return}}else{im.textContent=fehler(err);return}}
    }
    im.textContent=list.length+(list.length>1?' Reels geteilt. ':' Reel geteilt. ')+'Die Texte sind in der Zwischenablage.';
  }
  document.getElementById('ishare').addEventListener('click',()=>{const s=sel();if(!s.length){im.textContent='Erst Posts auswählen.';return}teilen(s)});
  document.querySelectorAll('.ione').forEach(b=>b.addEventListener('click',()=>teilen([I[+b.dataset.i]])));
  document.getElementById('izip').addEventListener('click',async()=>{
    const s=sel();if(!s.length){im.textContent='Erst Posts auswählen.';return}
    if(!window.JSZip){im.textContent='ZIP geht gerade nicht.';return}
    try{const zip=new JSZip();let n=0;
      for(const x of s){im.textContent=`Lade ${++n} von ${s.length} …`;
        zip.file(x.titel+' - Reel.mp4',await (await fetch(rp(x))).blob());
        if(cp(x))zip.file(x.titel+' - Cover.jpg',await (await fetch(cp(x))).blob());
        zip.file(x.titel+' - Text.txt',x.text);}
      zip.file('Alle Texte.txt',s.map(x=>'=== '+x.titel+' ===\n'+x.text.trim()).join('\n\n'));
      im.textContent='Packe ZIP …';const blob=await zip.generateAsync({type:'blob'});const name='Ki-Putten-Instagram.zip';
      if(ORDNER){const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download=name;a.click();im.textContent='Fertig.';return}
      const dl=window.claude?.use?await window.claude.use('downloads'):null;
      if(!dl){im.textContent='Speichern geht hier nicht.';return}
      await dl.save({filename:name,data:blob});im.textContent='Gespeichert.';
    }catch(err){im.textContent=err&&err.code==='declined'?'Abgebrochen.':err&&err.code==='host_unavailable'?'Die App kann hier nicht speichern. Öffne die Seite im Browser.':'Das hat nicht geklappt.'}
  });
}
fill('frei',D.songs.filter(g=>g.gruppe==='frei').map(g=>({...g,versionen:g.versionen.filter(v=>v.status==='freigegeben')})));
fill('offen',D.songs.filter(g=>g.gruppe==='offen'));
fill('tests',D.songs.filter(g=>g.gruppe==='test'));
fill('rest',D.songs.filter(g=>g.gruppe==='verworfen').map(g=>({...g,versionen:g.versionen.filter(v=>v.status!=='freigegeben')})).concat(D.songs.filter(g=>g.gruppe==='frei').map(g=>({...g,versionen:g.versionen.filter(v=>v.status!=='freigegeben')})).filter(g=>g.versionen.length)));
{
  const picks=[...document.querySelectorAll('.pick')],bar=document.getElementById('bar'),anz=document.getElementById('anz'),zmsg=document.getElementById('zmsg');
  const upd=()=>{const n=picks.filter(c=>c.checked).length;anz.textContent=n+' ausgewählt';bar.hidden=!picks.length};
  picks.forEach(c=>c.addEventListener('change',upd));upd();
  document.getElementById('alle').addEventListener('click',()=>{picks.forEach(c=>c.checked=true);upd()});
  document.getElementById('zip').addEventListener('click',async()=>{
    const sel=[...new Set(picks.filter(c=>c.checked).map(c=>c.dataset.p))];
    if(!sel.length){zmsg.textContent='Erst Songs auswählen.';return}
    if(!window.JSZip){zmsg.textContent='ZIP geht gerade nicht, speichere die Songs einzeln.';return}
    try{
      const zip=new JSZip();let i=0;
      for(const p of sel){zmsg.textContent=`Lade ${++i} von ${sel.length} …`;zip.file(p.split('/').pop(),await (await fetch(p)).blob())}
      zmsg.textContent='Packe ZIP …';
      const blob=await zip.generateAsync({type:'blob'});
      const name='Die-Ki-Putten-Songs.zip';
      if(ORDNER){const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download=name;a.click();zmsg.textContent='Fertig.';return}
      const dl=window.claude?.use?await window.claude.use('downloads'):null;
      if(!dl){zmsg.textContent='Speichern geht hier nicht.';return}
      await dl.save({filename:name,data:blob});zmsg.textContent='Gespeichert.';
    }catch(err){zmsg.textContent=err&&err.code==='declined'?'Abgebrochen.':err&&err.code==='host_unavailable'?'Die App kann hier nicht speichern. Öffne die Seite im Browser.':'Das hat nicht geklappt.'}
  });
}
const CRCT=(()=>{const t=new Uint32Array(256);for(let n=0;n<256;n++){let c=n;for(let k=0;k<8;k++)c=c&1?0xEDB88320^(c>>>1):c>>>1;t[n]=c>>>0}return t})();
async function zipStore(name,blob){
  const d=new Uint8Array(await blob.arrayBuffer());let c=0xFFFFFFFF;for(let i=0;i<d.length;i++)c=CRCT[(c^d[i])&255]^(c>>>8);c=(c^0xFFFFFFFF)>>>0;
  const nm=new TextEncoder().encode(name),L=d.length;
  const lh=new DataView(new ArrayBuffer(30));[[0,0x04034b50,4],[4,20,2],[6,0x0800,2],[8,0,2],[10,0,2],[12,0x21,2],[14,c,4],[18,L,4],[22,L,4],[26,nm.length,2],[28,0,2]].forEach(([o,v,s])=>s===4?lh.setUint32(o,v,true):lh.setUint16(o,v,true));
  const ch=new DataView(new ArrayBuffer(46));[[0,0x02014b50,4],[4,20,2],[6,20,2],[8,0x0800,2],[10,0,2],[12,0,2],[14,0x21,2],[16,c,4],[20,L,4],[24,L,4],[28,nm.length,2],[30,0,2],[32,0,2],[34,0,2],[36,0,2],[38,0,4],[42,0,4]].forEach(([o,v,s])=>s===4?ch.setUint32(o,v,true):ch.setUint16(o,v,true));
  const off=30+nm.length+L,cl=46+nm.length;
  const ed=new DataView(new ArrayBuffer(22));[[0,0x06054b50,4],[4,0,2],[6,0,2],[8,1,2],[10,1,2],[12,cl,4],[16,off,4],[20,0,2]].forEach(([o,v,s])=>s===4?ed.setUint32(o,v,true):ed.setUint16(o,v,true));
  return new Blob([lh,nm,d,ch,nm,ed],{type:'application/zip'});
}
if(!ORDNER){
  const btns=[...document.querySelectorAll('.dl')];
  const dlp=window.claude?.use?window.claude.use('downloads'):Promise.resolve(null);
  dlp.then(dl=>{
    if(!dl){btns.forEach(b=>{b.hidden=true;b.parentElement.insertAdjacentHTML('beforeend','<span class="hint">Speichern geht hier nicht, nimm den Suno-Link.</span>')});return}
    btns.forEach(b=>b.addEventListener('click',async()=>{
      const msg=b.parentElement.nextElementSibling;msg.textContent='Lade …';
      try{let blob=await (await fetch(b.dataset.p)).blob();let name=b.dataset.p.split('/').pop();
        if(name.endsWith('.wav')){
          // .wav ist im Speichern-Dialog nicht erlaubt, .zip schon: WAV ungepackt in ein ZIP legen.
          msg.textContent='Packe WAV in ZIP …';blob=await zipStore(name,blob);name=name.replace(/\.wav$/,'-wav.zip');}
        await dl.save({filename:name,data:blob});msg.textContent=name.endsWith('.zip')?'Gespeichert. Tipp in der Dateien-App auf das ZIP, dann liegt die WAV daneben.':'Gespeichert.';}
      catch(err){msg.textContent=err&&err.code==='declined'?'Abgebrochen.':err&&err.code==='host_unavailable'?'Die App kann hier nicht speichern. Öffne die Seite im Browser.':'Speichern hat nicht geklappt'+(err&&err.code?' ('+err.code+').':'.');}
    }));
  }).catch(()=>btns.forEach(b=>b.hidden=true));
}
}</script></body></html>
"""


def main():
    liste = sammeln()
    insta = sammeln_insta()
    (SONGS / "index.html").write_text(seite(liste, "ordner", insta))
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "audio").mkdir(parents=True)
    dateien = [{"as": "index.html", "path": str(OUT / "index.html")}]
    for g in liste:
        for v in g["versionen"]:
            for p in v["mp3"]:
                ziel = OUT / "audio" / Path(p).name
                shutil.copy2(SONGS / p, ziel)
                dateien.append({"as": f"audio/{ziel.name}", "path": str(ziel)})
    (OUT / "wav").mkdir()
    for g in liste:
        for v in g["versionen"]:
            if v["wav"]:
                quelle = SONGS / v["wav"]
                if quelle.stat().st_size > 32 * 1024 * 1024:
                    v["wav_gross"] = True  # zu groß für die Seite, liegt im Projektordner
                    continue
                ziel = OUT / "wav" / quelle.name
                shutil.copy2(quelle, ziel)
                dateien.append({"as": f"wav/{ziel.name}", "path": str(ziel)})
    (OUT / "insta").mkdir()
    for x in insta:
        for src, ext in ((x["_reel"], "mp4"), (x["_cover"], "jpg")):
            if src:
                ziel = OUT / "insta" / f"{x['slug']}.{ext}"
                shutil.copy2(src, ziel)
                dateien.append({"as": f"insta/{ziel.name}", "path": str(ziel)})
    (OUT / "index.html").write_text(seite(liste, "artifact", insta))
    print(json.dumps(dateien, ensure_ascii=False))


if __name__ == "__main__":
    main()
