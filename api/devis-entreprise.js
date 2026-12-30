// Fonction Vercel — formulaire « Entreprises » : réception du devis et envoi par e-mail via l'API Brevo.
// Configuration nécessaire dans Vercel (Projet unbienfou > Settings > Environment Variables) :
//   BREVO_API_KEY   : clé API Brevo (droit « Transactional e-mail »), sinon la page bascule seule sur le repli e-mail.
//   BREVO_EXPEDITEUR (optionnel) : adresse d'expédition vérifiée dans Brevo (défaut : unbienfou.media@gmail.com).
// Aucune donnée n'est stockée : le contenu est uniquement transmis par e-mail à unbienfou.media@gmail.com.

const DESTINATAIRE = "unbienfou.media@gmail.com";

function json(code, obj) {
  return new Response(JSON.stringify(obj), { status: code, headers: { "Content-Type": "application/json" } });
}

function esc(s) {
  return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
    return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
  });
}

export default async function (req) {
  if (req.method !== "POST") return json(405, { erreur: "methode_non_autorisee" });

  let d;
  try { d = await req.json(); } catch (e) { return json(400, { erreur: "corps_invalide" }); }
  if (!d || typeof d !== "object") return json(400, { erreur: "corps_invalide" });

  // Piege anti-robots (champ cache du formulaire) : faire semblant de reussir, n rien envoyer.
  if (d.piege) return json(200, { ok: true });

  const nom = String(d.nom || "").trim().slice(0, 120);
  const entreprise = String(d.entreprise || "").trim().slice(0, 160);
  const email = String(d.email || "").trim().slice(0, 200);
  if (!nom || !entreprise || !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)) {
    return json(400, { erreur: "champs_manquants" });
  }

  const cle = process.env.BREVO_API_KEY;
  if (!cle) return json(503, { erreur: "brevo_non_configure", contact: DESTINATAIRE });

  const lignes = [
    ["Nom", nom],
    ["Entreprise", entreprise],
    ["Email", email],
    ["Taille", d.taille],
    ["Secteur", d.secteur],
    ["Publications", Array.isArray(d.publications) ? d.publications.join(", ") : ""],
    ["Budget indicatif", d.budget],
    ["Options choisies", Array.isArray(d.options) ? d.options.join(", ") : ""],
    ["Total indicatif", d.total],
    ["Message", d.message]
  ];

  const html =
    "<div style=\"font-family:Georgia,serif;color:#1c1917\"><h2 style=\"color:#6b4a35\">Nouvelle demande de devis « Entreprises »</h2>" +
    lignes.map(function (l) { return "<p><b>" + l[0] + " :</b> " + esc(l[1]) + "</p>"; }).join("") +
    "<p style=\"color:#8a7a6e;font-size:13px\">Envoyé depuis la page unbienfou.fr/entreprises.html — RGPD : réponse sous 48 h ouvrées, conservation 24 mois.</p></div>";
  const texte = lignes.map(function (l) { return l[0] + " : " + String(l[1] == null ? "" : l[1]); }).join("\n");

  try {
    const r = await fetch("https://api.brevo.com/v3/smtp/email", {
      method: "POST",
      headers: { "api-key": cle, "Content-Type": "application/json", accept: "application/json" },
      body: JSON.stringify({
        sender: { name: "Un bien fou — Entreprises", email: process.env.BREVO_EXPEDITEUR || DESTINATAIRE },
        to: [{ email: DESTINATAIRE }],
        replyTo: { email: email, name: nom + (entreprise ? " (" + entreprise + ")" : "") },
        subject: "Demande de devis Entreprises — " + entreprise,
        htmlContent: html,
        textContent: texte
      })
    });
    if (!r.ok) return json(502, { erreur: "brevo_refuse", statut: r.status });
  } catch (e) {
    return json(502, { erreur: "brevo_inaccessible" });
  }
  return json(200, { ok: true });
}
