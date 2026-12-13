#!/usr/bin/env node
/**
 * Robot réseaux sociaux — Un bien fou
 * MODE=prepare : génère le visuel du jour (1080x1350) + kit.json (légendes 3 réseaux), committés.
 * MODE=publish : publie le kit sur X, LinkedIn, Instagram (les réseaux dont les secrets existent).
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
  const articles = JSON.parse(reste.slice(debut, fin + 1));
  if (!Array.isArray(articles) || articles.length === 0) throw new Error('ARTICLES vide');
  return articles;
}

function choisirArticle(articles) {
  return articles.find(a => a.hero === true) || articles[0];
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
  const jpeg = fs.readFileSync(kit.imagePath);
  const headers = {
    Authorization: 'Bearer ' + token,
    'LinkedIn-Version': '202603',
    'X-Restli-Protocol-Version': '2.0.0',
    'Content-Type': 'application/json'
  };
  const reg = await fetch('https://api.linkedin.com/rest/images?action=registerUpload', {
    method: 'POST', headers,
    body: JSON.stringify({
      registerUploadRequest: {
        owner: authorUrn,
        recipes: ['urn:li:digitalmediaRecipe:feedshare-image'],
        lifeCycleStateType: 'PERSISTENT'
      }
    })
  });
  const regTxt = await reg.text();
  if (!reg.ok) throw new Error('LinkedIn registerUpload ' + reg.status + ' ' + regTxt.slice(0, 300));
  const val = JSON.parse(regTxt).value || JSON.parse(regTxt);
  const uploadUrl = val.uploadInstructions[0].uploadUrl;
  const asset = val.asset;
  const up = await fetch(uploadUrl, { method: 'PUT', headers: { Authorization: 'Bearer ' + token, 'Content-Type': 'application/octet-stream' }, body: jpeg });
  if (!up.ok) throw new Error('LinkedIn upload binaire ' + up.status);
  const post = await fetch('https://api.linkedin.com/rest/posts', {
    method: 'POST', headers,
    body: JSON.stringify({
      author: authorUrn,
      commentary: kit.legendes.linkedin,
      visibility: 'PUBLIC',
      lifecycleState: 'PUBLISHED',
      isReshareDisabledByAuthor: false,
      content: { media: { id: asset, altText: 'Illustration Un bien fou : ' + kit.titre } }
    })
  });
  const postTxt = await post.text();
  if (!post.ok) throw new Error('LinkedIn posts ' + post.status + ' ' + postTxt.slice(0, 300));
  return (JSON.parse(postTxt).id) || post.headers.get('x-restli-id');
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
  const r2 = await fetch(`https://graph.facebook.com/v21.0/${igUserId}/media_publish`, {
    method: 'POST', body: new URLSearchParams({ creation_id: creationId, access_token: igToken })
  });
  const t2 = await r2.text();
  if (!r2.ok) throw new Error('IG publish ' + r2.status + ' ' + t2.slice(0, 300));
  return JSON.parse(t2).id;
}

// ---------- Orchestration ----------
async function preparer() {
  const articles = extraireArticles();
  const a = choisirArticle(articles);
  const cejour = new Date().toISOString().slice(0, 10);
  fs.mkdirSync('static/reseaux', { recursive: true });
  const fichier = `${cejour}.jpg`;
  const sortie = path.join('static/reseaux', fichier);
  await genererVisuel(a, sortie);
  const legendes = kitLégendes(a);
  const kit = {
    date: cejour,
    titre: a.title,
    rubrique: a.cat,
    source: a.source,
    imagePath: sortie,
    imageUrl: `${SITE}/static/reseaux/${fichier}`,
    altText: 'Illustration Un bien fou : ' + majuscule(a.title),
    legendes,
    publie: false
  };
  fs.mkdirSync('reseaux', { recursive: true });
  fs.writeFileSync('reseaux/kit.json', JSON.stringify(kit, null, 2));
  console.log('KIT PRÊT — Une:', a.title);
  console.log('Image:', kit.imageUrl);
  return kit;
}

async function publier() {
  const aujourdhui = new Date().toISOString().slice(0, 10);
  let kit = null;
  if (fs.existsSync('reseaux/kit.json')) {
    kit = JSON.parse(fs.readFileSync('reseaux/kit.json', 'utf8'));
  }
  if (!kit || kit.date !== aujourdhui) {
    console.log('Kit du jour absent — préparation avant publication.');
    kit = await preparer();
  }
  if (kit.publie) { console.log('Kit déjà publié aujourd’hui, rien à faire.'); return; }
  const resultats = {};
  const erreurs = [];
  // X
  if (process.env.X_API_KEY && process.env.X_ACCESS_TOKEN) {
    try {
      resultats.x = await publierX(kit, {
        key: process.env.X_API_KEY, secret: process.env.X_API_SECRET,
        token: process.env.X_ACCESS_TOKEN, tokenSecret: process.env.X_ACCESS_SECRET
      });
      console.log('X OK —', resultats.x);
    } catch (e) { erreurs.push('X: ' + e.message); }
  } else { console.log('X : secrets absents, ignoré.'); }
  // LinkedIn
  if (process.env.LINKEDIN_ACCESS_TOKEN && process.env.LINKEDIN_AUTHOR) {
    try {
      resultats.linkedin = await publierLinkedIn(kit, process.env.LINKEDIN_ACCESS_TOKEN, process.env.LINKEDIN_AUTHOR);
      console.log('LinkedIn OK —', resultats.linkedin);
    } catch (e) { erreurs.push('LinkedIn: ' + e.message); }
  } else { console.log('LinkedIn : secrets absents, ignoré.'); }
  // Instagram
  if (process.env.IG_USER_ID && process.env.IG_TOKEN) {
    try {
      resultats.instagram = await publierInstagram(kit, process.env.IG_USER_ID, process.env.IG_TOKEN);
      console.log('Instagram OK —', resultats.instagram);
    } catch (e) { erreurs.push('Instagram: ' + e.message); }
  } else { console.log('Instagram : secrets absents, ignoré.'); }
  if (Object.keys(resultats).length > 0) {
    kit.publie = true;
    kit.resultats = resultats;
    fs.writeFileSync('reseaux/kit.json', JSON.stringify(kit, null, 2));
  }
  fs.writeFileSync('reseaux/publish-log.json', JSON.stringify({ date: new Date().toISOString(), resultats, erreurs }, null, 2));
  if (erreurs.length) { console.error('ERREURS:', erreurs); process.exit(2); }
}

const mode = process.env.MODE || 'prepare';
if (mode === 'prepare') {
  await preparer();
  // hygiène : ne garder que 15 jours d'images
  const fichiers = fs.readdirSync('static/reseaux').filter(f => f.endsWith('.jpg')).sort();
  for (const vieux of fichiers.slice(0, Math.max(0, fichiers.length - 15))) {
    fs.unlinkSync(path.join('static/reseaux', vieux));
    console.log('Nettoyage image ancienne:', vieux);
  }
}
else if (mode === 'publish') await publier();
else throw new Error('MODE inconnu: ' + mode);
