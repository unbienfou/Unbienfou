#!/usr/bin/env node
/**
 * Robot réseaux sociaux — Un bien fou
 * MODE=prepare : génère 3 visuels du jour (1080x1350) + kit.json (légendes 3 réseaux), committés.
 * MODE=publish : publie les visuels sur les réseaux actifs (v2 : LinkedIn uniquement, volonté Tony 13/12).
 * Aucune invention de contenu : titre/extrait exacts du bloc AUTO-ARTICLES (règle Lebrun).
 */
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';

const W = 1080, H = 1350;
const CREME = '#fffaf2', CACAO = '#6b4a35', CORAIL = '#e88a6a', PECHE = '#f0a56a', VERT = '#059669';
const SITE = 'https://www.unbienfou.fr';
const CAT_LABELS = {
  regions: 'RÉGIONS', sport: 'SPORT', innovation: 'INNOVATION', solidarite: 'SOLIDARITÉ',
  culture: 'CULTURE', europe: 'EUROPE', ecologie: 'ÉCOLOGIE', sante: 'SANTÉ', insolite: 'INSOLITE'
};
const HASHTAGS = '#BonnesNouvelles #MédiaPositif #France';

// ---------- Lecture des articles ----------
function extraireArticles() {
  const html = fs.readFileSync('index.html', 'utf8');
  const i0 = html.indexOf('AUTO-ARTICLES:START');
  const i1 = html.indexOf('AUTO-ARTICLES:END');
  if (i0 < 0 || i1 < 0) throw new Error('Marqueurs AUTO-ARTICLES introuvables');
  const bloc = html.slice(i0, i1);
  const ai = bloc.indexOf('const ARTICLES');
  if (ai < 0) throw new Error('const ARTICLES introuvable');
  const reste = bloc.slice(ai);
  const debut = reste.indexOf('[');
  const fin = reste.lastIndexOf(']');
  const articles = JSON.parse(reste.slice(debut, fin + 1).replace(/,\s*(\])$/, "$1"));
  if (!Array.isArray(articles) || articles.length === 0) throw new Error('ARTICLES vide');
  return articles;
}

// v2 (Tony 13/12 : « au moins 3 visuels ») : la une + 2 articles.
// Règle : hero d'abord ; puis priorité aux articles vérifiés AVEC photo, en variant la rubrique.
const NB_VISUELS = 3;
function choisirArticles(articlesTous) {
  const articles = filtrerExclusions(articlesTous);
  const pris = [];
  const rubriquesPrises = new Set();
  const hero = articles.find(a => a.hero === true) || articles[0];
  pris.push(hero); rubriquesPrises.add(hero.cat);
  const reste = articles.filter(a => a !== hero);
  const score = a => ((a.verified ? 2 : 0) + (a.photo ? 2 : 0) + (rubriquesPrises.has(a.cat) ? 0 : 1));
  for (const a of reste.slice().sort((x, y) => score(y) - score(x))) {
    if (pris.length >= NB_VISUELS) break;
    pris.push(a); rubriquesPrises.add(a.cat);
  }
  return pris.slice(0, NB_VISUELS);
}

// ---------- Exclusions crédibilité (règle Tony 14/12 : jamais diffuser une mauvaise information) ----------
// reseaux/exclusions.txt : 1 mot-clé par ligne (insensible à la casse, lignes # = commentaires).
// Tout article dont le TITRE contient un mot-clé est écarté du kit, AVANT même le choix du hero.
function chargerExclusions() {
  try {
    return fs.readFileSync('reseaux/exclusions.txt', 'utf8')
      .split(/\r?\n/).map(l => l.trim())
      .filter(l => l && !l.startsWith('#'));
  } catch { return []; }
}
function filtrerExclusions(articles) {
  const exclus = chargerExclusions();
  if (!exclus.length) return articles;
  const gardes = articles.filter(a => !exclus.some(k => String(a.title || '').toLowerCase().includes(k.toLowerCase())));
  if (!gardes.length) throw new Error('Tous les articles exclus par exclusions.txt');
  return gardes;
}

// ---------- Texte ----------
const esc = s => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const majuscule = s => s ? s.charAt(0).toUpperCase() + s.slice(1) : s;
const premierePhrase = s => String(s ?? '').split(/(?<=[.!?])\s/)[0].trim();

// Découpe : max caractères par ligne (Gelasio BoldItalic 62px ≈ 0,50 em moyen → ~31 c/l pour 950px)
function couper(titre, maxLignes, maxCarLigne) {
  const mots = titre.split(/\s+/); const lignes = []; let cur = '';
  for (const m of mots) {
    if ((cur + ' ' + m).trim().length > maxCarLigne && cur) { lignes.push(cur.trim()); cur = m; }
    else cur = (cur + ' ' + m).trim();
    if (lignes.length >= maxLignes) break;
  }
  if (cur && lignes.length < maxLignes) lignes.push(cur.trim());
  return lignes.slice(0, maxLignes);
}

// ---------- Visuel (SVG de marque composité par sharp) ----------
function svgTexteComplet(article, avecPhoto) {
  const cat = CAT_LABELS[article.cat] || article.cat.toUpperCase();
  const titre = majuscule(article.title);
  const lignes = couper(titre, 4, 30);
  const yTitre = 930;
  const date = article.date || '';
  const couleurTitre = avecPhoto ? '#ffffff' : CACAO;
  const couleurChipTxt = '#ffffff';
  const chipW = Math.max(180, cat.length * 20 + 60);

  // fond sans photo : dégradé de marque
  const fond = avecPhoto ? '' : `
  <defs>
    <linearGradient id="fondg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="${CREME}"/>
      <stop offset="0.55" stop-color="#fde8d8"/>
      <stop offset="1" stop-color="${PECHE}"/>
    </linearGradient>
  </defs>
  <rect x="0" y="0" width="${W}" height="${H}" fill="url(#fondg)"/>
  <circle cx="880" cy="180" r="220" fill="${CORAIL}" opacity="0.14"/>`;

  const lignesSvg = lignes.map((l, i) =>
    `<text x="70" y="${yTitre + 74 * i}" font-family="Gelasio" font-weight="bold" font-style="italic" font-size="62" fill="${couleurTitre}">${esc(l)}</text>`
  ).join('\n  ');

  const basBadge = yTitre + 74 * lignes.length + 40;

  return `<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}">
  ${fond}
  ${avecPhoto ? `<defs><linearGradient id="voile" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0.45" stop-color="#3a2a20" stop-opacity="0"/>
    <stop offset="0.75" stop-color="#3a2a20" stop-opacity="0.45"/>
    <stop offset="1" stop-color="#3a2a20" stop-opacity="0.72"/>
  </linearGradient></defs>
  <rect x="0" y="0" width="${W}" height="${H}" fill="url(#voile)"/>` : ''}
  <!-- bandeau date -->
  <text x="70" y="80" font-family="Archivo Black" font-size="28" fill="${avecPhoto ? '#ffffff' : CACAO}" opacity="0.9">UN BIEN FOU · ${esc(date.toUpperCase())}</text>
  <!-- chip rubrique -->
  <rect x="70" y="${yTitre - 96}" rx="27" ry="27" width="${chipW}" height="54" fill="${CORAIL}"/>
  <text x="${70 + chipW / 2}" y="${yTitre - 58}" font-family="Archivo" font-weight="bold" font-size="27" fill="${couleurChipTxt}" text-anchor="middle" letter-spacing="2">${esc(cat)}</text>
  <!-- titre -->
  ${lignesSvg}
  <!-- badge vérifié -->
  <circle cx="94" cy="${basBadge}" r="24" fill="${VERT}"/>
  <path d="M 83 ${basBadge} l 8 9 l 15 -17" stroke="#ffffff" stroke-width="5" fill="none" stroke-linecap="round" stroke-linejoin="round"/>
  <text x="130" y="${basBadge + 10}" font-family="Archivo" font-weight="bold" font-size="30" fill="${avecPhoto ? '#ffffff' : CACAO}">VÉRIFIÉ · SOURCÉ</text>
  <!-- footer marque -->
  <rect x="0" y="${H - 96}" width="${W}" height="96" fill="${CACAO}"/>
  <text x="${W / 2}" y="${H - 55}" font-family="Gelasio" font-style="italic" font-size="34" fill="#ffe9d6" text-anchor="middle">unbienfou.fr · LE MÉDIA POSITIF</text>
</svg>`;
}

async function genererVisuel(article, sortie) {
  const svg = svgTexteComplet(article, !!article.photo);
  const sharp = (await import('sharp')).default;
  let base;
  if (article.photo) {
    const rep = await fetch(article.photo);
    if (!rep.ok) throw new Error('photo illisible: HTTP ' + rep.status);
    const buf = Buffer.from(await rep.arrayBuffer());
    base = sharp(buf).resize(W, H, { fit: 'cover', position: 'attention' });
  } else {
    base = sharp(Buffer.from(svg));
    // sans photo, le SVG EST le fond : composite seulement le badge ne rien ajouter
    await base.jpeg({ quality: 86 }).toFile(sortie);
    return sortie;
  }
  const overlay = Buffer.from(svg);
  await base.composite([{ input: overlay }]).jpeg({ quality: 86 }).toFile(sortie);
  return sortie;
}

// ---------- Légendes (contenu exact du site, zéro invention) ----------
function kitLégendes(a) {
  const titre = majuscule(a.title);
  const phrase = premierePhrase(a.excerpt);
  const cat = (CAT_LABELS[a.cat] || a.cat).toLowerCase();
  const lien = m => `${SITE}/?utm_source=reseaux-robot&utm_medium=${m}&utm_campaign=quotidien`;
  return {
    linkedin: `☀️ ${cat[0].toUpperCase() + cat.slice(1)} — une bonne nouvelle vérifiée.\n\n« ${titre} »\n\n${phrase}\n\nLa suite et toutes les bonnes nouvelles du jour : ${lien('linkedin')}\n\nUn bien fou · le média positif, sourcé et vérifié. Deux éditions par jour, 7 h et 17 h.`,
    x: `${titre}\n\n${lien('x')} ☀️`,
    instagram: `☀️ ${titre}\n\n${phrase}\n\nToutes les bonnes nouvelles du jour sur unbienfou.fr (lien dans la bio)\n\n${HASHTAGS}`
  };
}

// ---------- Publication X (OAuth 1.0a) ----------
// Encodage RFC 3986 strict : encodeURIComponent laisse !*'() non encodés (piège vérifié sur le vecteur officiel Twitter)
const encRfc = s => encodeURIComponent(String(s)).replace(/!/g, '%21').replace(/'/g, '%27').replace(/\(/g, '%28').replace(/\)/g, '%29').replace(/\*/g, '%2A');

function oauth1Header(method, url, params, creds) {
  const oauthParams = {
    oauth_consumer_key: creds.key,
    oauth_nonce: crypto.randomBytes(16).toString('hex'),
    oauth_signature_method: 'HMAC-SHA1',
    oauth_timestamp: Math.floor(Date.now() / 1000),
    oauth_token: creds.token,
    oauth_version: '1.0'
  };
  const all = { ...oauthParams, ...params };
  const baseStr = Object.keys(all).sort().map(k =>
    encRfc(k) + '=' + encRfc(all[k])).join('&');
  const base = [method.toUpperCase(), encRfc(url), encRfc(baseStr)].join('&');
  const sign = crypto.createHmac('sha1', encRfc(creds.secret) + '&' + encRfc(creds.tokenSecret))
    .update(base).digest('base64');
  const header = Object.keys(oauthParams).map(k => `${k}="${encRfc(oauthParams[k])}"`).join(', ')
    + `, oauth_signature="${encRfc(sign)}"`;
  return 'OAuth ' + header;
}

async function publierX(kit, creds) {
  const img = fs.readFileSync(kit.imagePath);
  // INIT
  const initUrl = 'https://upload.twitter.com/1.1/media/upload.json';
  const initParams = { command: 'INIT', media_type: 'image/jpeg', total_bytes: String(img.length), media_category: 'tweet_image' };
  let r = await fetch(initUrl + '?' + new URLSearchParams(initParams), { method: 'POST', headers: { Authorization: oauth1Header('POST', initUrl, initParams, creds) } });
  if (!r.ok) throw new Error('X INIT ' + r.status + ' ' + (await r.text()).slice(0, 200));
  const mediaId = (await r.json()).media_id_string;
  // APPEND
  const appParams = { command: 'APPEND', media_id: mediaId, segment_index: '0' };
  r = await fetch(initUrl + '?' + new URLSearchParams(appParams), {
    method: 'POST',
    headers: { Authorization: oauth1Header('POST', initUrl, appParams, creds), 'Content-Type': 'application/octet-stream' },
    body: img
  });
  if (!r.ok) throw new Error('X APPEND ' + r.status);
  // FINALIZE
  const finParams = { command: 'FINALIZE', media_id: mediaId };
  r = await fetch(initUrl + '?' + new URLSearchParams(finParams), { method: 'POST', headers: { Authorization: oauth1Header('POST', initUrl, finParams, creds) } });
  if (!r.ok) throw new Error('X FINALIZE ' + r.status);
  // TWEET (v2, OAuth 1.0a user context accepté)
  const tweetUrl = 'https://api.twitter.com/2/tweets';
  r = await fetch(tweetUrl, {
    method: 'POST',
    headers: { Authorization: oauth1Header('POST', tweetUrl, {}, creds), 'Content-Type': 'application/json' },
    body: JSON.stringify({ text: kit.legendes.x.slice(0, 275), media: { media_ids: [mediaId] } })
  });
  const corps = await r.text();
  if (!r.ok) throw new Error('X tweet ' + r.status + ' ' + corps.slice(0, 300));
  return JSON.parse(corps).data?.id;
}

// ---------- Publication LinkedIn ----------
async function publierLinkedIn(kit, token, authorUrn) {
  // v2.3 (Tony 14/12) : résolution automatique du member URN via userinfo.
  // L'ancien URN du secret avait été construit avec le Client ID (erreur 404 registerUpload).
  let diag = 'userinfo non appelé';
  try {
    const ui = await fetch('https://api.linkedin.com/v2/userinfo', {
      headers: { Authorization: 'Bearer ' + token }
    });
    if (ui.ok) {
      const u = await ui.json();
      if (u && u.sub) {
        diag = 'userinfo OK, URN resolu';
        console.log('userinfo OK — URN résolu automatiquement.');
        authorUrn = 'urn:li:person:' + u.sub;
      } else diag = 'userinfo 2xx mais sans sub';
    } else {
      diag = 'userinfo HTTP ' + ui.status;
      console.log('userinfo indisponible (' + ui.status + ') — URN du secret conservé.');
    }
  } catch (e) {
    diag = 'userinfo exception';
    console.log('userinfo en échec — URN du secret conservé.');
  }
  const jpeg = fs.readFileSync(kit.imagePath);
  const headers = {
    Authorization: 'Bearer ' + token,
    'LinkedIn-Version': '202603',
    'X-Restli-Protocol-Version': '2.0.0',
    'Content-Type': 'application/json'
  };
  // v2.4 (Tony 14/12) : nouvelle API images 2026 — initializeUpload remplace registerUpload.
  const reg = await fetch('https://api.linkedin.com/rest/images?action=initializeUpload', {
    method: 'POST', headers,
    body: JSON.stringify({
      initializeUploadRequest: {
        owner: authorUrn
      }
    })
  });
  const regTxt = await reg.text();
  if (!reg.ok) throw new Error('LinkedIn initializeUpload ' + reg.status + ' [' + diag + '] ' + regTxt.slice(0, 300));
  const val = JSON.parse(regTxt).value || JSON.parse(regTxt);
  const uploadUrl = val.uploadUrl;
  const asset = val.image;
  if (!uploadUrl || !asset) throw new Error('LinkedIn initializeUpload : reponse incomplete ' + regTxt.slice(0, 200));
  const up = await fetch(uploadUrl, { method: 'PUT', headers: { Authorization: 'Bearer ' + token, 'Content-Type': 'application/octet-stream' }, body: jpeg });
  if (!up.ok) throw new Error('LinkedIn upload binaire ' + up.status + ' ' + (await up.text()).slice(0, 200));
  // traitement asynchrone côté LinkedIn : petite pause avant le post
  await new Promise(res => setTimeout(res, 8000));
  const post = await fetch('https://api.linkedin.com/rest/posts', {
    method: 'POST', headers,
    body: JSON.stringify({
      author: authorUrn,
      commentary: kit.legendes.linkedin,
      visibility: 'PUBLIC',
      distribution: { feedDistribution: 'MAIN_FEED', targetEntities: [], thirdPartyDistributionChannels: [] },
      lifecycleState: 'PUBLISHED',
      isReshareDisabledByAuthor: false,
      content: { media: { id: asset, altText: 'Illustration Un bien fou : ' + kit.titre } }
    })
  });
  const postTxt = await post.text();
  if (!post.ok) throw new Error('LinkedIn posts ' + post.status + ' ' + postTxt.slice(0, 300));
  // v2.4.2 (Tony 14/12) : 201 Created renvoie un corps VIDE — l'id du post est dans l'en-tête x-restli-id.
  let idPost = post.headers.get('x-restli-id');
  if (!idPost && postTxt) { try { idPost = JSON.parse(postTxt).id; } catch { idPost = null; } }
  if (!idPost) throw new Error('LinkedIn posts ' + post.status + ' sans id (corps: ' + postTxt.slice(0, 150) + ')');
  return idPost;
}

// ---------- Publication Instagram ----------
async function attendreUrlPublique(url, maxSec = 360) {
  const t0 = Date.now();
  while (Date.now() - t0 < maxSec * 1000) {
    try { const r = await fetch(url); if (r.ok) return true; } catch {}
    await new Promise(res => setTimeout(res, 15000));
  }
  throw new Error('URL image pas encore en ligne après ' + maxSec + 's : ' + url);
}

async function publierInstagram(kit, igUserId, igToken) {
  const urlImg = kit.imageUrl;
  await attendreUrlPublique(urlImg);
  const params = new URLSearchParams({ image_url: urlImg, caption: kit.legendes.instagram, access_token: igToken });
  const r = await fetch(`https://graph.facebook.com/v21.0/${igUserId}/media`, { method: 'POST', body: params });
  const t = await r.text();
  if (!r.ok) throw new Error('IG container ' + r.status + ' ' + t.slice(0, 300));
  const creationId = JSON.parse(t).id;
  // v2.6 (Tony 17/12) : « Media ID is not available » (code 9007) = conteneur pas prêt — retry 3x avec pause.
  let idPublie = null, derniereErreur = '';
  for (let essai = 1; essai <= 3 && !idPublie; essai++) {
    await new Promise(res => setTimeout(res, essai === 1 ? 20000 : 30000));
    const r2 = await fetch(`https://graph.facebook.com/v21.0/${igUserId}/media_publish`, {
      method: 'POST', body: new URLSearchParams({ creation_id: creationId, access_token: igToken })
    });
    const t2 = await r2.text();
    if (r2.ok) { idPublie = JSON.parse(t2).id; }
    else {
      derniereErreur = 'IG publish ' + r2.status + ' ' + t2.slice(0, 300);
      if (!t2.includes('"code":9007')) break;
    }
  }
  if (!idPublie) throw new Error(derniereErreur);
  return idPublie;
}

// ---------- Orchestration ----------
async function preparer() {
  const articles = extraireArticles();
  const choisis = choisirArticles(articles);
  const cejour = new Date().toISOString().slice(0, 10);
  fs.mkdirSync('static/reseaux', { recursive: true });
  const visuels = [];
  for (let i = 0; i < choisis.length; i++) {
    const a = choisis[i];
    const suffixe = i === 0 ? '' : '-' + (i + 1);
    const fichier = `${cejour}${suffixe}.jpg`;
    const sortie = path.join('static/reseaux', fichier);
    await genererVisuel(a, sortie);
    visuels.push({
      titre: a.title,
      rubrique: a.cat,
      source: a.source,
      imagePath: sortie,
      imageUrl: `${SITE}/static/reseaux/${fichier}`,
      altText: 'Illustration Un bien fou : ' + majuscule(a.title),
      legendes: kitLégendes(a),
      publie: false
    });
    console.log('KIT VISUEL ' + (i + 1) + '/' + choisis.length + ' —', a.title);
    console.log('Image:', visuels[i].imageUrl);
  }
  // v2.6 (Tony 17/12) : une réédition du jour (ex. 16h) régénère le kit — on PRÉSERVE l'état de
  // publication des visuels déjà envoyés (comparaison par titre) pour éviter tout doublon LinkedIn/Instagram.
  try {
    if (fs.existsSync('reseaux/kit.json')) {
      const ancien = JSON.parse(fs.readFileSync('reseaux/kit.json', 'utf8'));
      if (ancien && ancien.date === cejour && Array.isArray(ancien.visuels)) {
        const deja = new Map(ancien.visuels.map(x => [x.titre, x]));
        for (const nv of visuels) {
          const av = deja.get(nv.titre);
          if (av) {
            nv.publie = !!av.publie;
            if (Array.isArray(av.publieReseaux)) nv.publieReseaux = av.publieReseaux;
          }
        }
      }
    }
  } catch {}
  const kit = { date: cejour, visuels };
  fs.mkdirSync('reseaux', { recursive: true });
  fs.writeFileSync('reseaux/kit.json', JSON.stringify(kit, null, 2));
  return kit;
}

// v2 (Tony 13/12 : « dans un premier temps on va essayer sur LinkedIn ») :
// liste blanche des réseaux actifs. X et Instagram restent codés mais inactifs.
const RESEAUX_ACTIFS = ['linkedin', 'instagram'];

async function publier() {
  const aujourdhui = new Date().toISOString().slice(0, 10);
  let kit = null;
  if (fs.existsSync('reseaux/kit.json')) {
    kit = JSON.parse(fs.readFileSync('reseaux/kit.json', 'utf8'));
  }
  if (!kit || kit.date !== aujourdhui || !Array.isArray(kit.visuels)) {
    console.log('Kit du jour absent — préparation avant publication.');
    kit = await preparer();
  }
  const resultats = [];
  const erreurs = [];
  for (const v of kit.visuels) {
    // v2.5 (Tony 17/12) : suivi de publication PAR RÉSEAU (kit.publieReseaux) — un échec Instagram
    // ne verrouille plus le visuel après un succès LinkedIn ; un re-GO rattrape le réseau manqué.
    // Compatibilité : ancien kit avec publie=true (tout publié) → tous les réseaux marqués faits.
    const faits = Array.isArray(v.publieReseaux) ? v.publieReseaux.slice()
      : (v.publie ? ['x', 'linkedin', 'instagram'] : []);
    if (RESEAUX_ACTIFS.every(r => faits.includes(r))) { console.log('Déjà publié :', v.titre); continue; }
    const regler = reseau => {
      faits.push(reseau);
      v.publieReseaux = faits;
      v.publie = RESEAUX_ACTIFS.every(r => faits.includes(r));
    };
    // X (inactif v2 : RESEAUX_ACTIFS ne contient pas 'x')
    if (RESEAUX_ACTIFS.includes('x') && !faits.includes('x') && process.env.X_API_KEY && process.env.X_ACCESS_TOKEN) {
      try {
        const id = await publierX(v, {
          key: process.env.X_API_KEY, secret: process.env.X_API_SECRET,
          token: process.env.X_ACCESS_TOKEN, tokenSecret: process.env.X_ACCESS_SECRET
        });
        resultats.push({ titre: v.titre, reseau: 'x', id }); console.log('X OK —', id);
      } catch (e) { erreurs.push('X (' + v.titre + '): ' + e.message); }
    }
    // LinkedIn (actif, suivi par réseau v2.5)
    if (RESEAUX_ACTIFS.includes('linkedin') && !faits.includes('linkedin') && process.env.LINKEDIN_ACCESS_TOKEN && process.env.LINKEDIN_AUTHOR) {
      try {
        const id = await publierLinkedIn(v, process.env.LINKEDIN_ACCESS_TOKEN, process.env.LINKEDIN_AUTHOR);
        regler('linkedin');
        resultats.push({ titre: v.titre, reseau: 'linkedin', id }); console.log('LinkedIn OK —', id);
      } catch (e) { erreurs.push('LinkedIn (' + v.titre + '): ' + e.message); }
    } else if (RESEAUX_ACTIFS.includes('linkedin') && !faits.includes('linkedin')) {
      console.log('LinkedIn : secrets absents, ignoré.');
    }
    // Instagram (actif, suivi par réseau v2.5)
    if (RESEAUX_ACTIFS.includes('instagram') && !faits.includes('instagram') && process.env.IG_USER_ID && process.env.IG_TOKEN) {
      try {
        const id = await publierInstagram(v, process.env.IG_USER_ID, process.env.IG_TOKEN);
        regler('instagram');
        resultats.push({ titre: v.titre, reseau: 'instagram', id }); console.log('Instagram OK —', id);
      } catch (e) { erreurs.push('Instagram (' + v.titre + '): ' + e.message); }
    }
    fs.writeFileSync('reseaux/kit.json', JSON.stringify(kit, null, 2));
  }
  fs.writeFileSync('reseaux/publish-log.json', JSON.stringify({ date: new Date().toISOString(), resultats, erreurs }, null, 2));
  if (erreurs.length) { console.error('ERREURS:', erreurs); process.exit(2); }
}

const mode = process.env.MODE || 'prepare';
if (mode === 'prepare') {
  await preparer();
  // hygiène : ne garder que 15 jours d'images (45 fichiers à 3 visuels/jour)
  const fichiers = fs.readdirSync('static/reseaux').filter(f => f.endsWith('.jpg')).sort();
  for (const vieux of fichiers.slice(0, Math.max(0, fichiers.length - 45))) {
    fs.unlinkSync(path.join('static/reseaux', vieux));
    console.log('Nettoyage image ancienne:', vieux);
  }
}
else if (mode === 'publish') await publier();
else throw new Error('MODE inconnu: ' + mode);
