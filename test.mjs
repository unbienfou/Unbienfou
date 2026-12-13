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
// Round 4 : l outil image_generation retourne une URL signee dans tool.execution.info.result
const findImgUrl = (conv) => {
  const urls = [];
  for (const out of (conv?.outputs || [])){
    if (out?.type !== 'tool.execution' || out?.name !== 'image_generation') continue;
    let res = out?.info?.result;
    try { res = JSON.parse(res); } catch (e) {}
    if (res?.url) urls.push(res.url);
    else if (typeof res === 'string' && res.startsWith('http')) urls.push(res);
    // message.output en markdown ![...](url)
    const txt = out?.content;
    if (typeof txt === 'string') { const m = txt.match(/!\[[^\]]*\]\((https?:\/\/[^)]+)\)/); if (m) urls.push(m[1]); }
  }
  return [...new Set(urls)];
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
    const urls = findImgUrl(conv);
    console.log('URLs d image detectees : ' + urls.length);
    if (urls.length){
      const url = urls[0];
      try {
        const dl = await fetch(url, { headers: { 'Accept': 'image/*' } });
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
