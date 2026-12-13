const KEY = process.env.MISTRAL_API_KEY;
const H = { 'Content-Type': 'application/json', 'Accept': 'application/json', 'Authorization': 'Bearer ' + KEY };
const api = async (path, opts) => {
  const r = await fetch('https://api.mistral.ai' + path, opts);
  const txt = await r.text();
  console.log('>> ' + opts?.method + ' ' + path + ' -> ' + r.status);
  let j = null; try { j = JSON.parse(txt); } catch (e) {}
  if (!r.ok) { console.log('ERREUR HTTP: ' + txt.slice(0, 800)); throw new Error(path + ' -> ' + r.status); }
  return j ?? txt;
};
const STYLE = 'Warm flat vector illustration in a consistent editorial style: cream background (#fffaf2), sage green (#6d8f68), coral (#e88a6a), peach (#f0a56a) and cocoa brown (#6b4a35) accents, soft rounded organic shapes, gentle sunlight, minimal detail, cozy optimistic mood, absolutely no text, no words, no letters, no logos, no photorealism, landscape card format 16:9.';
const INSTR = 'You are the illustration generator for the French good-news website Un bien fou (unbienfou.fr). For each user message describing a news article (title, excerpt, category), use the image generation tool to produce EXACTLY ONE image: a concrete, positive scene derived from the article description. Fixed style, never change it: ' + STYLE + ' Absolutely never include text, words, letters, logos or photorealism. Never depict real identifiable people.';
const fs = await import('node:fs');
// Round 3 : file_id est un UUID simple (ex. 933c5b5a-1c47-4cdd-84f6-f32526bd161b)
const findFileIds = (o, acc) => {
  if (!o || typeof o !== 'object') return acc;
  if (Array.isArray(o)) { o.forEach(x => findFileIds(x, acc)); return acc; }
  for (const [k, v] of Object.entries(o)) {
    if (typeof v === 'string' && k === 'file_id') acc.push(v);
    else if (typeof v === 'string' && (k === 'image' || k === 'file') && /^(myfi|file-|img|fal|[0-9a-f]{8}-[0-9a-f]{4}-)/i.test(v)) acc.push(v);
    else findFileIds(v, acc);
  }
  return acc;
};
(async () => {
  const scenes = [
    'Article a illustrer. Categorie: regions. Titre: Rennes : une nouvelle serre urbaine offerte aux habitants du quartier. Extrait: La ville de Rennes vient d inaugurer une grande serre de quartier ou les habitants peuvent jardiner ensemble toute l annee, un projet porte par une association locale.',
    'Article a illustrer. Categorie: sport. Titre: Natation : une nageuse de 14 ans signe le meilleur temps francais du 200 m papillon. Extrait: En finale du meeting de Nancy, la jeune nageuse a realise la meilleure performance nationale de sa categorie, sous les ovations du public.'
  ];
  for (let i = 0; i < scenes.length; i++){
    console.log('ETAPE ' + (i+1) + ' : conversation directe avec outil image_generation, scene ' + (i+1));
    const conv = await api('/v1/conversations', { method: 'POST', headers: H, body: JSON.stringify({
      model: 'mistral-medium-latest',
      stream: false, store: false,
      tools: [{ type: 'image_generation' }],
      inputs: [{ role: 'user', content: INSTR + '\n\n' + scenes[i] }]
    })});
    fs.writeFileSync('test-imagegen-out/conv-' + (i+1) + '.json', JSON.stringify(conv, null, 2));
    const ids = [...new Set(findFileIds(conv, []))];
    console.log('IDs de fichier detectes : ' + JSON.stringify(ids));
    if (ids.length){
      const fid = ids[0];
      try {
        const dl = await fetch('https://api.mistral.ai/v1/files/' + fid + '/content', { headers: { 'Authorization': 'Bearer ' + KEY, 'Accept': 'application/octet-stream' } });
        console.log('Download -> ' + dl.status + ' (' + (dl.headers.get('content-type') || '?') + ')');
        if (dl.ok){
          const buf = Buffer.from(await dl.arrayBuffer());
          const ext = (dl.headers.get('content-type') || '').includes('jpeg') ? 'jpg' : 'png';
          fs.writeFileSync('test-imagegen-out/illustration-' + (i+1) + '.' + ext, buf);
          console.log('Illustration ' + (i+1) + ' sauvee : ' + buf.length + ' octets (' + ext + ')');
        } else {
          console.log('Download KO: ' + (await dl.text()).slice(0, 300));
        }
      } catch (eD) { console.log('Download exception : ' + eD.message); }
    }
  }
  console.log('TERMINE OK');
})().catch(e => { console.log('ECHEC GENERAL : ' + (e.stack || e.message)); process.exit(1); });
