#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Generateur du site jeremjour.com

Usage :  python3 build.py

Lit  site.config.json  +  src/base.html  (charte : CSS, nav, footer, lightbox)
Produit :
    index.html                    accueil (mosaique = accueil.selection)
    albums/index.html             liste des albums
    albums/<slug>/index.html      une page par album
    sitemap.xml                   toutes les URLs

Ne touche jamais aux dossiers photos/ et evenements/.
"""
import json, os, re, sys, datetime, shutil

ROOT = os.path.dirname(os.path.abspath(__file__))
CFG = os.path.join(ROOT, 'site.config.json')
BASE = os.path.join(ROOT, 'src', 'base.html')


def load():
    with open(CFG, encoding='utf-8') as f:
        cfg = json.load(f)
    with open(BASE, encoding='utf-8') as f:
        base = f.read()
    autodetect(cfg)
    return cfg, base


EXT = ('.avif', '.jpg', '.jpeg', '.png', '.webp')


def autodetect(cfg):
    """Ajoute automatiquement les photos deposees dans photos/<slug>/ et non
    encore listees dans la config. Rien a editer a la main pour un ajout simple."""
    nouveau = 0
    for a in cfg['albums']:
        dossier = a.get('dossier', f"photos/{a['slug']}")
        chemin = os.path.join(ROOT, dossier)
        if not os.path.isdir(chemin):
            continue
        deja = {p['src'] for p in a['photos']}
        trouves = sorted(f for f in os.listdir(chemin)
                         if f.lower().endswith(EXT) and not f.startswith('.'))
        for f in trouves:
            src = f"{dossier}/{f}"
            if src in deja:
                continue
            a['photos'].append({
                'src': src,
                'label': a['titre'],
                'alt': f"{a['titre']} — {a.get('sous_titre','')}".strip(' —'),
            })
            nouveau += 1
            print(f"  + detectee : {src}  (album {a['titre']})")
    if nouveau:
        print(f"  {nouveau} photo(s) ajoutee(s) automatiquement\n")

    # evenements : meme principe
    chemin = os.path.join(ROOT, 'evenements')
    if os.path.isdir(chemin):
        deja = {p['src'] for p in cfg['evenements']}
        for f in sorted(os.listdir(chemin)):
            if not f.lower().endswith(EXT) or f.startswith('.'):
                continue
            src = f"evenements/{f}"
            if src not in deja:
                cfg['evenements'].append(
                    {'src': src, 'label': 'ÉVÉNEMENT', 'alt': 'Reportage événementiel — Jérém'})
                print(f"  + detectee : {src}  (evenements)")


def thumb(src):
    """photos/islande/x.avif -> photos/thumbs/x.avif"""
    d, n = os.path.split(src)
    top = d.split('/')[0]
    return f"{top}/thumbs/{n}"


def esc(s):
    return (s or '').replace('&', '&amp;').replace('"', '&quot;').replace('<', '&lt;').replace('>', '&gt;')


# ---------------------------------------------------------------- fragments

def nav(active, depth):
    """depth = nombre de niveaux sous la racine (0 pour /, 2 pour /albums/slug/)"""
    home = '/' if depth else './'
    items = [('albums', 'Albums', '/albums/'),
             ('videos', 'Vidéos', '/#videos' if depth else '#videos'),
             ('evenements', 'Événements', '/#evenements' if depth else '#evenements'),
             ('contact', 'Contact', '/#contact' if depth else '#contact')]
    lis, mob = [], []
    for key, txt, href in items:
        cls = ' class="active"' if key == active else ''
        onclick = ''
        if not depth and key in ('videos', 'evenements', 'contact'):
            onclick = f" onclick=\"showSection('{key}');return false;\""
        lis.append(f'<li><a href="{href}"{onclick} id="tab-{key}"{cls}>{txt}</a></li>')
        onclick_m = onclick.replace('return false;', 'closeMobileMenu();return false;') if onclick else ''
        mob.append(f'<li><a href="{href}"{onclick_m} id="mob-tab-{key}"{cls}>{txt}</a></li>')
    return f'''<nav>
  <a href="{home}" class="nav-logo">Jerem</a>
  <ul class="nav-links">{''.join(lis)}</ul>
  <button class="nav-hamburger" id="nav-hamburger" onclick="toggleMobileMenu()" aria-label="Menu"><span></span><span></span><span></span></button>
</nav>
<ul class="nav-mobile-menu" id="nav-mobile-menu">{''.join(mob)}</ul>'''


def head(cfg, titre, desc, canonical, extra_css=''):
    s = cfg['site']
    return f'''<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{esc(titre)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="author" content="Jérém — @jeremjour">
<meta name="robots" content="index, follow">
<link rel="canonical" href="{canonical}">
<meta property="og:title" content="{esc(titre)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:image" content="{s['url']}/preview.jpg">
<meta property="og:url" content="{canonical}">
<meta property="og:type" content="website">
<meta property="og:locale" content="fr_FR">
<meta property="og:site_name" content="Jérém — Photographe &amp; pilote de drone à Bordeaux">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(titre)}">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="{s['url']}/preview.jpg">
<meta name="geo.region" content="FR-NAQ">
<meta name="geo.placename" content="Bordeaux, Nouvelle-Aquitaine">
<link rel="icon" type="image/svg+xml" href="/favicon.svg">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Oswald:wght@300;400;500;600&family=Lora:ital,wght@0,400;1,400&family=Inter:wght@300;400&family=Cormorant+Garamond:wght@300;400;600&display=swap" rel="stylesheet">
<style>{CSS}{extra_css}</style>
<script async src="https://www.googletagmanager.com/gtag/js?id={s['analytics']}"></script>
<script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments);}}gtag('js',new Date());gtag('config','{s['analytics']}');</script>
</head>
<body>'''


FOOTER = '''<footer>
  <span>© <span id="year">2026</span> Jérém</span>
  <span>Photographie &amp; Vidéographie</span>
</footer>'''


LIGHTBOX = '''<div class="lightbox" id="lightbox">
  <button class="lightbox-close" onclick="closeLightbox()" aria-label="Fermer">&#10005;</button>
  <span class="lightbox-counter" id="lightbox-counter"></span>
  <div class="lightbox-img-wrap" onclick="lightboxClickNav(event)"><img id="lightbox-img" alt=""><span class="lightbox-caption" id="lightbox-caption"></span></div>
</div>'''


JS_COMMON = '''
(function(){var y=document.getElementById('year');if(y)y.textContent=new Date().getFullYear();})();
function toggleMobileMenu(){var b=document.getElementById('nav-hamburger'),m=document.getElementById('nav-mobile-menu');b.classList.toggle('open');m.classList.toggle('open');}
function closeMobileMenu(){document.getElementById('nav-hamburger').classList.remove('open');document.getElementById('nav-mobile-menu').classList.remove('open');}
var lbIdx=0,activeGal=[];
(function(){
  function estPhoto(e){var t=e.target;return t&&t.tagName==='IMG';}
  document.addEventListener('contextmenu',function(e){if(estPhoto(e))e.preventDefault();});
  document.addEventListener('dragstart',function(e){if(estPhoto(e))e.preventDefault();});
})();
function lbl(p){return p.label||'';}
function updateCtr(){document.getElementById('lightbox-counter').textContent=(lbIdx+1)+' / '+activeGal.length;}
function preload(i){[(i-1+activeGal.length)%activeGal.length,(i+1)%activeGal.length].forEach(function(j){var x=new Image();x.src='/'+activeGal[j].src;});}
function openLightbox(i,gal){activeGal=gal||activeGal;lbIdx=i;var p=activeGal[i];document.getElementById('lightbox-img').src='/'+p.src;document.getElementById('lightbox-img').alt=p.alt||'';document.getElementById('lightbox-caption').textContent=lbl(p);updateCtr();preload(i);document.getElementById('lightbox').classList.add('active');document.body.style.overflow='hidden';}
function lightboxNav(d){if(!activeGal.length)return;var w=document.getElementById('lightbox-img').parentElement;lbIdx=(lbIdx+d+activeGal.length)%activeGal.length;var p=activeGal[lbIdx];document.getElementById('lightbox-img').src='/'+p.src;document.getElementById('lightbox-img').alt=p.alt||'';document.getElementById('lightbox-caption').textContent=lbl(p);updateCtr();preload(lbIdx);w.style.transition='none';w.style.transform='';w.style.opacity='';}
function lightboxClickNav(e){lightboxNav(e.offsetX<e.currentTarget.offsetWidth/2?-1:1);}
function closeLightbox(){document.getElementById('lightbox').classList.remove('active');document.body.style.overflow='';}
document.addEventListener('keydown',function(e){if(e.key==='Escape')closeLightbox();if(e.key==='ArrowRight')lightboxNav(1);if(e.key==='ArrowLeft')lightboxNav(-1);});
(function(){var lb=document.getElementById('lightbox');if(!lb)return;var w=document.getElementById('lightbox-img').parentElement,sx=0,sy=0,ax=null;
lb.addEventListener('touchstart',function(e){sx=e.touches[0].clientX;sy=e.touches[0].clientY;ax=null;w.style.transition='none';},{passive:true});
lb.addEventListener('touchmove',function(e){var dx=e.touches[0].clientX-sx,dy=e.touches[0].clientY-sy;if(!ax&&(Math.abs(dx)>8||Math.abs(dy)>8))ax=Math.abs(dx)>Math.abs(dy)?'x':'y';if(ax==='x'){w.style.transform='translateX('+dx+'px)';w.style.opacity=String(Math.max(.3,1-Math.abs(dx)/(window.innerWidth*.8)));}else if(ax==='y'){w.style.transform='translateY('+dy*.4+'px)';w.style.opacity=String(Math.max(.3,1-Math.abs(dy)/300));}},{passive:true});
lb.addEventListener('touchend',function(e){var dx=e.changedTouches[0].clientX-sx,dy=e.changedTouches[0].clientY-sy;w.style.transition='';if(ax==='x'&&Math.abs(dx)>60){lightboxNav(dx<0?1:-1);}else if(ax==='y'&&Math.abs(dy)>90){closeLightbox();}w.style.transform='';w.style.opacity='';},{passive:true});})();
'''


def grid(items, gal_var):
    """Grille de vignettes cliquables."""
    out = []
    for i, p in enumerate(items):
        out.append(
            f'<div class="gallery-item" onclick="openLightbox({i},{gal_var})">'
            f'<img src="/{thumb(p["src"])}" alt="{esc(p.get("alt",""))}" width="500" height="667" loading="lazy">'
            f'<div class="gallery-item-overlay"><span class="gallery-label">{esc(p.get("label",""))}</span></div>'
            f'</div>')
    return ''.join(out)


# ---------------------------------------------------------------- pages

def debut(v):
    """Première image de la vidéo (videos/xxx-debut.avif), affichée le temps que la lecture démarre."""
    f = os.path.splitext(v['id'])[0] + '-debut.avif'
    return '/' + f if v.get('source') == 'fichier' and os.path.exists(f) else ''


def page_accueil(cfg):
    s = cfg['site']
    index = {p['src']: p for a in cfg['albums'] for p in a['photos']}
    sel = [index[src] for src in cfg['accueil']['selection'] if src in index]
    manquants = [src for src in cfg['accueil']['selection'] if src not in index]
    for m in manquants:
        print(f"  ! accueil: {m} n'appartient a aucun album -> ignoree")

    U = s['url']
    PERSON = {"@id": U + "/#jerem"}
    vids = cfg.get('videos', [])
    video_objs = []
    for v in vids:
        if v.get('source') != 'fichier':
            continue
        o = {"@type": "VideoObject", "name": v.get('label', ''),
             "description": f"{v.get('label', '')} — vidéo verticale de Jérém, photographe et pilote de drone à Bordeaux.",
             "thumbnailUrl": f"{U}/{v['apercu']}" if v.get('apercu') else None,
             "contentUrl": f"{U}/{v['id']}", "author": PERSON, "inLanguage": "fr"}
        if v.get('date'):
            o["uploadDate"] = v['date']
        if v.get('instagram'):
            o["sameAs"] = v['instagram']
        video_objs.append({k: x for k, x in o.items() if x is not None})
    ev = cfg['evenements']
    schema = {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "WebSite", "@id": U + "/#site", "url": U, "name": "Jérém",
             "alternateName": "Jérém — Photographe & pilote de drone à Bordeaux",
             "inLanguage": "fr-FR", "publisher": PERSON},
            {"@type": "ProfilePage", "mainEntity": PERSON},
            {"@type": "Person", "@id": U + "/#jerem", "name": "Jérém",
             "alternateName": "jeremjour",
             "description": "Photographe et pilote de drone à Bordeaux — nature, paysages, Pyrénées et événementiel.",
             "url": U, "image": U + "/preview.jpg",
             "sameAs": ["https://www.instagram.com/jeremjour", "https://www.instagram.com/jeremjour.live"],
             "jobTitle": "Photographe & pilote de drone",
             "knowsAbout": ["Photographie de nature", "Photographie de paysage", "Photographie d'événements",
                            "Vidéo par drone", "Prise de vue aérienne", "Photographie immobilière",
                            "Photographie touristique", "Pyrénées", "Sud-Ouest"],
             "address": {"@type": "PostalAddress", "addressLocality": "Bordeaux",
                         "addressRegion": "Nouvelle-Aquitaine", "addressCountry": "FR"}},
            {"@type": "ProfessionalService", "@id": U + "/#service",
             "name": "Jérém — Photographe & pilote de drone à Bordeaux", "founder": PERSON,
             "description": "Photographe et pilote de drone déclaré DGAC à Bordeaux : photo et vidéo aériennes, paysages, événementiel, immobilier et tourisme.",
             "url": U, "image": U + "/preview.jpg",
             "email": "jeremjour.drone@gmail.com", "priceRange": "$$",
             "sameAs": ["https://www.instagram.com/jeremjour"],
             "address": {"@type": "PostalAddress", "addressLocality": "Bordeaux",
                         "addressRegion": "Nouvelle-Aquitaine", "addressCountry": "FR"},
             "geo": {"@type": "GeoCoordinates", "latitude": 44.837789, "longitude": -0.57918},
             "areaServed": [{"@type": "City", "name": "Bordeaux"}] +
                           [{"@type": "AdministrativeArea", "name": n} for n in
                            ["Gironde", "Landes", "Pyrénées-Atlantiques", "Hautes-Pyrénées", "Nouvelle-Aquitaine"]],
             "hasOfferCatalog": {"@type": "OfferCatalog", "name": "Prestations", "itemListElement": [
                 {"@type": "Offer", "itemOffered": {"@type": "Service", "name": n}} for n in
                 ["Photographie de nature et de paysage", "Reportage photo et vidéo d'événements",
                  "Vidéo et photo aériennes par drone",
                  "Prises de vue aériennes immobilier et tourisme"]]}}
        ] + video_objs}

    vid_html = ('<div class="empty-note">Vidéo à venir</div>' if not vids else ''.join(
        f'<div class="video-item {"portrait" if v.get("format")=="portrait" else "landscape"}" '
        f'data-apercu="{("/"+v["apercu"]) if v.get("apercu") else ""}" data-debut="{debut(v)}" data-instagram="{v.get("instagram","")}" onclick="openVideoLightbox(\'{v["id"]}\',\'{v.get("source","youtube")}\',this)">'
        + (f'<img src="/{v["apercu"]}" alt="{esc(v.get("label",""))}" loading="lazy">' if v.get("apercu") else '')
        + f'<div class="video-inner">'
        f'<div class="video-play"><svg width="14" height="14" viewBox="0 0 14 14" fill=\"#111110\"><polygon points="3,1 13,7 3,13"/></svg></div>'
        f'<span class="video-label">{esc(v.get("label",""))}</span></div></div>' for v in vids))

    html = head(cfg, s['titre'], s['description'], s['url'] + '/')
    html += f'''
{nav(None, 0)}
<section id="photos">
  <h1 class="sr-only">Jérém — Photographe &amp; pilote de drone à Bordeaux</h1>
  <div class="gallery-grid">{grid(sel, 'PHOTOS')}</div>
  <div class="albums-cta"><a class="cta-albums" href="/albums/">Voir les albums</a></div>
</section>

<section id="videos" class="hidden">
  <h2 class="sr-only">Vidéos drone et nature</h2>
  <div class="video-grid">{vid_html}</div>
</section>

<section id="evenements" class="hidden">
  <h2 class="sr-only">Photographie d'événements</h2>
  <div class="gallery-grid">{grid(ev, 'EVENEMENTS')}</div>
</section>

{CONTACT_SECTION}
{FORM_MODAL}
{FOOTER}
{LIGHTBOX}
<div class="video-lightbox" id="video-lightbox" onmousedown="this._d=event.target" onclick="if(this._d===this&&event.target===this)closeVideoLightbox()">
  <button class="lightbox-close" onclick="event.stopPropagation();closeVideoLightbox()" aria-label="Fermer">&#10005;</button>
  <div class="video-lightbox-inner" id="vlb-inner" onclick="event.stopPropagation()"><div class="video-lightbox-ratio" id="vlb-ratio"><iframe id="vlb-iframe" allow="autoplay; encrypted-media" allowfullscreen></iframe><img class="vlb-debut" id="vlb-debut" alt=""><video id="vlb-video" playsinline loop muted preload="metadata"></video><button class="vlb-son" id="vlb-son" onclick="event.stopPropagation();basculerSon()" aria-label="Activer le son"><svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round"><path d="M11 5 6 9H2v6h4l5 4z"/><line x1="22" y1="9" x2="16" y2="15"/><line x1="16" y1="9" x2="22" y2="15"/></svg></button><input type="range" class="vlb-vol" id="vlb-vol" min="0" max="1" step="0.01" value="0.5" aria-label="Volume" oninput="reglerVolume(this.value)" onmouseenter="montrerVolume(true)" onmouseleave="montrerVolume()"><a class="vlb-insta" id="vlb-insta" href="#" target="_blank" rel="noopener noreferrer" onclick="event.stopPropagation();" aria-label="Voir sur Instagram"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="2" width="20" height="20" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.5" cy="6.5" r="0.8" fill="currentColor" stroke="none"/></svg></a></div></div>
</div>
<script type="application/ld+json">{json.dumps(schema, ensure_ascii=False, indent=1)}</script>
<script>
const PHOTOS={json.dumps(sel, ensure_ascii=False)};
const EVENEMENTS={json.dumps(ev, ensure_ascii=False)};
{JS_COMMON}
const sections=['photos','videos','evenements','contact'];
function showSection(id,updateHash){{
  if(sections.indexOf(id)===-1)id='photos';
  sections.forEach(function(sname){{
    var sec=document.getElementById(sname),tab=document.getElementById('tab-'+sname),mob=document.getElementById('mob-tab-'+sname);
    if(sname===id){{sec.classList.remove('hidden');if(tab)tab.classList.add('active');if(mob)mob.classList.add('active');
      sec.querySelectorAll('.reveal').forEach(function(el,i){{setTimeout(function(){{el.classList.add('visible');}},i*60);}});}}
    else{{sec.classList.add('hidden');if(tab)tab.classList.remove('active');if(mob)mob.classList.remove('active');}}
  }});
  if(updateHash!==false){{
    if(('#'+id)!==location.hash&&!(id==='photos'&&!location.hash))
      history.pushState({{section:id}},'',(id==='photos')?location.pathname:'#'+id);
  }}
  window.scrollTo({{top:0,behavior:'smooth'}});
}}
function sectionFromHash(){{var h=(location.hash||'').replace('#','');return sections.indexOf(h)!==-1?h:'photos';}}
var VOL_T=null,VOL_LAST=0.5;
var ICO_PRE='<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round"><path d="M11 5 6 9H2v6h4l5 4z"/>';
var ICO_MUET=ICO_PRE+'<line x1="22" y1="9" x2="16" y2="15"/><line x1="16" y1="9" x2="22" y2="15"/></svg>';
var ICO_BAS=ICO_PRE+'<path d="M15.5 8.5a5 5 0 0 1 0 7"/></svg>';
var ICO_HAUT=ICO_PRE+'<path d="M15.5 8.5a5 5 0 0 1 0 7"/><path d="M18.5 5.5a9 9 0 0 1 0 13"/></svg>';
function majSon(){{var v=document.getElementById('vlb-video'),b=document.getElementById('vlb-son'),r=document.getElementById('vlb-vol');if(!v||!b)return;
  var off=v.muted||v.volume===0;b.innerHTML=off?ICO_MUET:(v.volume<0.5?ICO_BAS:ICO_HAUT);b.setAttribute('aria-label',off?'Activer le son':'Couper le son');
  if(r){{var val=off?0:v.volume;r.value=val;r.style.setProperty('--p',(val*100)+'%');}}}}
function montrerVolume(garder){{var r=document.getElementById('vlb-vol');if(!r)return;r.classList.add('show');clearTimeout(VOL_T);if(!garder)VOL_T=setTimeout(function(){{r.classList.remove('show');}},2500);}}
function reglerVolume(x){{var v=document.getElementById('vlb-video');if(!v)return;x=parseFloat(x);try{{v.volume=x;}}catch(e){{}}v.muted=(x===0);if(x>0)VOL_LAST=x;majSon();}}
function basculerSon(){{var v=document.getElementById('vlb-video');if(!v)return;
  var r=document.getElementById('vlb-vol');
  if(r&&window.matchMedia('(hover: hover) and (pointer: fine)').matches&&!r.classList.contains('show')){{montrerVolume();return;}}
  if(v.muted||v.volume===0){{v.muted=false;if(v.volume===0){{try{{v.volume=VOL_LAST;}}catch(e){{}}}}}}else{{VOL_LAST=v.volume||VOL_LAST;v.muted=true;}}
  majSon();montrerVolume();}}
var VLB_T=null;
function openVideoLightbox(id,source,item){{if(!id)return;clearTimeout(VLB_T);
  var ip=item.classList.contains('portrait'),inn=document.getElementById('vlb-inner'),rat=document.getElementById('vlb-ratio'),
      ifr=document.getElementById('vlb-iframe'),vid=document.getElementById('vlb-video'),son=document.getElementById('vlb-son'),insta=document.getElementById('vlb-insta');
  var ig=(source==='instagram'),loc=(source==='fichier');
  inn.className='video-lightbox-inner'+(ip?' portrait':'')+(ig?' instagram':'');
  rat.className='video-lightbox-ratio'+(ip?' portrait':'')+(ig?' instagram':'');
  if(loc){{
    ifr.style.display='none'; ifr.removeAttribute('src');
    vid.style.display='block'; son.style.display='flex';
    vid.muted=false; try{{vid.volume=0.5;}}catch(e){{}} VOL_LAST=0.5; majSon();
    vid.classList.remove('pret'); vid.removeAttribute('poster'); var deb=document.getElementById('vlb-debut'),vu=function(){{if(vid.hasAttribute('src')){{vid.classList.add('pret');rat.classList.add('lance');}}}};
    if(item.dataset.debut){{deb.src=item.dataset.debut;deb.style.display='block';}}else{{deb.removeAttribute('src');deb.style.display='none';}}
    vid.onplaying=function(){{if(vid.requestVideoFrameCallback)vid.requestVideoFrameCallback(vu);setTimeout(vu,vid.requestVideoFrameCallback?250:60);}};
    vid.src='/'+id; vid.currentTime=0;
    if(item.dataset.instagram){{insta.href=item.dataset.instagram;insta.style.display='flex';}}else{{insta.style.display='none';}}
    var pr=vid.play(); if(pr&&pr.catch)pr.catch(function(){{vid.muted=true;majSon();var p2=vid.play();if(p2&&p2.catch)p2.catch(function(){{if(vid.hasAttribute('src'))vid.classList.add('pret');}});}});
  }} else {{
    vid.style.display='none'; vid.pause(); vid.removeAttribute('src');
    son.style.display='none'; insta.style.display='none'; ifr.style.display='block'; document.getElementById('vlb-debut').style.display='none';
    ifr.src=ig?('https://www.instagram.com/reel/'+id+'/embed'):('https://www.youtube.com/embed/'+id+'?autoplay=1&rel=0&playsinline=1');
  }}
  var sb=window.innerWidth-document.documentElement.clientWidth;if(sb>0)document.body.style.paddingRight=sb+'px';
  document.getElementById('video-lightbox').classList.add('active');document.body.style.overflow='hidden';}}
function closeVideoLightbox(){{var L=document.getElementById('video-lightbox');if(!L.classList.contains('active'))return;L.classList.remove('active');var v=document.getElementById('vlb-video');v.onplaying=null;v.pause();
  clearTimeout(VLB_T);VLB_T=setTimeout(function(){{document.getElementById('vlb-iframe').removeAttribute('src');v.classList.remove('pret');v.removeAttribute('src');v.load();}},360);var r=document.getElementById('vlb-vol');if(r)r.classList.remove('show');clearTimeout(VOL_T);document.body.style.overflow='';document.body.style.paddingRight='';}}
(function(){{var g=document.querySelector('.video-grid');if(!g||!('IntersectionObserver' in window))return;var o=new IntersectionObserver(function(e){{if(!e.some(function(x){{return x.isIntersecting;}}))return;o.disconnect();g.querySelectorAll('[data-debut]').forEach(function(i){{if(i.dataset.debut)(new Image()).src=i.dataset.debut;}});}});o.observe(g);}})();
document.addEventListener('keydown',function(e){{if(e.key==='Escape')closeVideoLightbox();}});
(function(){{
  var h=(location.hash||'').replace('#','');
  var direct=(h==='projet');
  var st=direct?'contact':sectionFromHash();
  showSection(st,false);
  document.querySelectorAll('#'+st+' .reveal').forEach(function(el,i){{setTimeout(function(){{el.classList.add('visible');}},100+i*60);}});
  if(direct&&typeof openForm==='function'){{setTimeout(openForm,350);}}
}})();
window.addEventListener('popstate',function(){{showSection(sectionFromHash(),false);}});
(function(){{var u='jeremjour.drone',d='gmail.com';['email-link','email-link-2'].forEach(function(id){{var a=document.getElementById(id);if(a)a.href='mailto:'+u+'@'+d;}});}})();
</script>
</body>
</html>'''
    return html


def page_albums_index(cfg):
    s = cfg['site']
    cards = []
    for a in cfg['albums']:
        cards.append(f'''<a class="album-card" href="/albums/{a['slug']}/">
      <div class="album-cover"><img src="/{thumb(a['couverture'])}" alt="{esc(a['titre'])} — {esc(a['sous_titre'])}" width="500" height="667" loading="lazy"></div>
      <div class="album-meta"><h2>{esc(a['titre'])}</h2><span class="album-sub">{esc(a['sous_titre'])}</span><span class="album-count">{len(a['photos'])} photos</span></div>
    </a>''')
    desc = "Albums photo de Jérém, photographe et pilote de drone à Bordeaux : Islande, Hautes-Pyrénées, Monténégro, Croatie. Au sol comme par drone."
    schema = {"@context": "https://schema.org", "@type": "CollectionPage",
              "name": "Albums", "description": desc, "url": s['url'] + '/albums/',
              "hasPart": [{"@type": "ImageGallery", "name": a['titre'],
                           "description": a['description'],
                           "url": f"{s['url']}/albums/{a['slug']}/"} for a in cfg['albums']]}
    html = head(cfg, "Albums — Jérém, photographe et drone à Bordeaux", desc, s['url'] + '/albums/')
    html += f'''
{nav('albums', 2)}
<section class="page">
  <h1 class="sr-only">Albums</h1>
  <div class="album-grid">{''.join(cards)}</div>
</section>
{FOOTER}
<script type="application/ld+json">{json.dumps(schema, ensure_ascii=False, indent=1)}</script>
<script>{JS_COMMON}</script>
</body>
</html>'''
    return html


def page_album(cfg, a):
    s = cfg['site']
    titre = a.get('titre_page') or f"{a['titre']} — Albums | Jérém"
    U = s['url']
    schema = {"@context": "https://schema.org", "@graph": [
        {"@type": "ImageGallery", "name": a['titre'], "description": a['description'],
         "url": f"{U}/albums/{a['slug']}/", "inLanguage": "fr",
         "author": {"@type": "Person", "name": "Jérém", "url": U},
         "image": [f"{U}/{p['src']}" for p in a['photos']]},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Accueil", "item": U + "/"},
            {"@type": "ListItem", "position": 2, "name": "Albums", "item": U + "/albums/"},
            {"@type": "ListItem", "position": 3, "name": a['titre'], "item": f"{U}/albums/{a['slug']}/"}]}]}
    html = head(cfg, titre, a['description'], f"{s['url']}/albums/{a['slug']}/")
    html += f'''
{nav('albums', 2)}
<section class="page">
  <a class="back-link" href="/albums/">← Albums</a>
  <h1 class="page-title">{esc(a['titre'])}</h1>
  <p class="page-sub">{esc(a['sous_titre'])} · {len(a['photos'])} photos</p>
  <div class="gallery-grid">{grid(a['photos'], 'GAL')}</div>
</section>
{FOOTER}
{LIGHTBOX}
<script type="application/ld+json">{json.dumps(schema, ensure_ascii=False, indent=1)}</script>
<script>
const GAL={json.dumps(a['photos'], ensure_ascii=False)};
{JS_COMMON}
activeGal=GAL;
</script>
</body>
</html>'''
    return html


def sitemap(cfg):
    s = cfg['site']
    today = datetime.date.today().isoformat()
    index = {p['src']: p for a in cfg['albums'] for p in a['photos']}
    accueil = [src for src in cfg['accueil']['selection'] if src in index] + [e['src'] for e in cfg['evenements']]
    urls = [(s['url'] + '/', '1.0', 'monthly', accueil), (s['url'] + '/albums/', '0.9', 'monthly', [a['couverture'] for a in cfg['albums']])]
    urls += [(f"{s['url']}/albums/{a['slug']}/", '0.8', 'monthly', [p['src'] for p in a['photos']]) for a in cfg['albums']]
    def imgs(lst):
        return ''.join(f"    <image:image><image:loc>{s['url']}/{src}</image:loc></image:image>\n" for src in lst)
    body = ''.join(
        f"  <url>\n    <loc>{u}</loc>\n    <lastmod>{today}</lastmod>\n"
        f"    <changefreq>{c}</changefreq>\n    <priority>{p}</priority>\n{imgs(im)}  </url>\n"
        for u, p, c, im in urls)
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
            'xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">\n' + body + '</urlset>\n')


# ---------------------------------------------------------------- main

def main():
    cfg, base = load()
    global CSS, CONTACT_SECTION
    CSS = re.search(r'<style>(.*?)</style>', base, re.DOTALL).group(1)
    m = re.search(r'<section id="contact".*?</section>', base, re.DOTALL)
    CONTACT_SECTION = m.group(0)
    # formulaire : bloc delimite par des marqueurs dans base.html
    global FORM_MODAL
    FORM_MODAL = ''
    fm = re.search(r'<!--FORM_START-->(.*?)<!--FORM_END-->', base, re.DOTALL)
    if fm:
        FORM_MODAL = fm.group(1).replace('FORMSPREE_ID', cfg['site'].get('formspree', ''))

    total_photos = sum(len(a['photos']) for a in cfg['albums'])
    print(f"Config : {len(cfg['albums'])} albums, {total_photos} photos, "
          f"{len(cfg['accueil']['selection'])} en accueil, {len(cfg['evenements'])} evenements")

    # verifie que toutes les images existent
    manquantes = []
    for a in cfg['albums']:
        for p in a['photos']:
            for f in (p['src'], thumb(p['src'])):
                if not os.path.exists(os.path.join(ROOT, f)):
                    manquantes.append(f)
    for p in cfg['evenements']:
        for f in (p['src'], thumb(p['src'])):
            if not os.path.exists(os.path.join(ROOT, f)):
                manquantes.append(f)
    if manquantes:
        print(f"\n! {len(manquantes)} fichier(s) manquant(s) :")
        for f in manquantes[:15]:
            print("   ", f)

    write(os.path.join(ROOT, 'index.html'), page_accueil(cfg))
    os.makedirs(os.path.join(ROOT, 'albums'), exist_ok=True)
    write(os.path.join(ROOT, 'albums', 'index.html'), page_albums_index(cfg))
    for a in cfg['albums']:
        d = os.path.join(ROOT, 'albums', a['slug'])
        os.makedirs(d, exist_ok=True)
        write(os.path.join(d, 'index.html'), page_album(cfg, a))
    write(os.path.join(ROOT, 'sitemap.xml'), sitemap(cfg))
    print("\nTermine.")


def write(path, content):
    with open(path, 'w', encoding='utf-8') as f:
        f.write(content)
    rel = os.path.relpath(path, ROOT)
    print(f"  ecrit  {rel:<34} {len(content.encode()):>7} octets")


if __name__ == '__main__':
    main()
