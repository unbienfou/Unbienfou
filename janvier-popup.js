(function () {
  "use strict";
  var DEBUT = "2027-01-01", FIN = "2027-01-31";
  function aujourdhui() { try { return new Intl.DateTimeFormat("sv-SE", { timeZone: "Europe/Paris" }).format(new Date()); } catch (e) { return new Date().toISOString().slice(0, 10); } }
  var jour = aujourdhui();
  if (jour < DEBUT || jour > FIN) return;
  try { if (localStorage.getItem("ubfPopupJanvier") === jour) return; } catch (e) {}
  function gc(p) { try { if (window.goatcounter && window.goatcounter.count) window.goatcounter.count({ path: p }); } catch (e) {} }
  var une = null;
  try { if (window.ARTICLES && window.ARTICLES.length) une = window.ARTICLES[0]; } catch (e) {}
  var titre = une && une.title ? une.title : "La première bonne nouvelle de 2027 est en ligne";
  var lien = une && une.sourceUrl ? une.sourceUrl : null;
  var rubrique = une && une.cat ? une.cat : "";
  function fermer() { var o = document.getElementById("ubfJanvier"); if (o) o.remove(); }
  function abonnement(ev) {
    if (ev) { ev.preventDefault(); ev.stopPropagation(); }
    gc("/popup_clic_abonnement"); fermer();
    try { if (typeof window.__ubfNlModal === "function") { window.__ubfNlModal(); return; } } catch (e) {}
    try { if (typeof window.go === "function") { window.go("newsletter"); return; } } catch (e) {}
    window.location.href = "/#nlBanner";
  }
  var wrap = document.createElement("div");
  wrap.id = "ubfJanvier"; wrap.setAttribute("role", "dialog"); wrap.setAttribute("aria-label", "Bonne année 2027 — Un bien fou");
  wrap.style.cssText = "position:fixed;inset:0;z-index:9999;background:rgba(28,25,23,.45);display:flex;align-items:center;justify-content:center;padding:16px;";
  wrap.addEventListener("click", fermer);
  var card = document.createElement("div");
  card.style.cssText = "background:#fffaf2;border:2px solid #f0dfc2;border-radius:20px;max-width:380px;width:100%;overflow:hidden;box-shadow:0 18px 50px rgba(28,25,23,.35);position:relative;";
  card.addEventListener("click", function (e) { e.stopPropagation(); });
  var close = document.createElement("button");
  close.setAttribute("aria-label", "Fermer"); close.innerHTML = "&#10005;";
  close.style.cssText = "position:absolute;top:8px;right:8px;background:rgba(28,25,23,.55);color:#fffaf2;border:none;border-radius:999px;width:30px;height:30px;font-size:15px;cursor:pointer;z-index:2;";
  close.addEventListener("click", function (e) { e.stopPropagation(); fermer(); });
  var hero = document.createElement("img");
  hero.src = "/static/newsletter/kiosque-2027.jpg";
  hero.alt = "Le kiosque Un bien fou sous les feux d'artifice, bonne année 2027";
  hero.style.cssText = "display:block;width:100%;height:190px;object-fit:cover;";
  var body = document.createElement("div");
  body.style.cssText = "padding:16px 18px 18px;font-family:Georgia,serif;color:#1c1917;text-align:center;";
  var kick = document.createElement("div");
  kick.textContent = "BONNE ANNÉE 2027";
  kick.style.cssText = "font-family:Helvetica,Arial,sans-serif;font-size:11px;letter-spacing:.18em;color:#e88a6a;font-weight:bold;";
  var bonj = document.createElement("div");
  bonj.textContent = "Le kiosque ouvre ses vitrines : une bonne nouvelle vous attend chaque matin.";
  bonj.style.cssText = "margin:8px 0 4px;font-size:14.5px;line-height:1.45;";
  var carte = document.createElement("div");
  carte.style.cssText = "margin:10px 0;padding:10px 12px;border:1.5px solid #e8a06a;border-radius:12px;background:#fff;";
  var ck = document.createElement("div");
  ck.textContent = "La bonne nouvelle du jour" + (rubrique ? " · " + rubrique : "");
  ck.style.cssText = "font-family:Helvetica,Arial,sans-serif;font-size:10.5px;letter-spacing:.08em;color:#e88a6a;text-transform:uppercase;margin-bottom:4px;";
  var ct = document.createElement("div");
  ct.textContent = titre; ct.style.cssText = "font-size:14px;line-height:1.4;";
  carte.appendChild(ck); carte.appendChild(ct);
  var lire = document.createElement("a");
  lire.textContent = "La lire →";
  lire.style.cssText = "display:inline-block;margin:6px 0 12px;color:#e8a06a;font-size:13.5px;text-decoration:underline;cursor:pointer;";
  if (lien) { lire.href = lien; lire.target = "_blank"; lire.rel = "noopener"; } else { lire.href = "/"; }
  lire.addEventListener("click", function () { gc("/popup_clic_nouvelle"); fermer(); });
  var abo = document.createElement("button");
  abo.textContent = "S'abonner gratuitement";
  abo.style.cssText = "display:block;width:100%;padding:11px 0;border:none;border-radius:999px;cursor:pointer;background:linear-gradient(90deg,#e88a6a,#e8a06a);color:#fffaf2;font-family:Helvetica,Arial,sans-serif;font-size:14px;font-weight:bold;";
  abo.addEventListener("click", abonnement);
  var foot = document.createElement("div");
  foot.textContent = "UN BIEN FOU · LE MÉDIA POSITIF · unbienfou.fr";
  foot.style.cssText = "margin-top:10px;font-family:Helvetica,Arial,sans-serif;font-size:10px;letter-spacing:.14em;color:#6b5f52;";
  body.appendChild(kick); body.appendChild(bonj); body.appendChild(carte); body.appendChild(lire); body.appendChild(abo); body.appendChild(foot);
  card.appendChild(close); card.appendChild(hero); card.appendChild(body); wrap.appendChild(card);
  document.body.appendChild(wrap); gc("/popup_vue");
  try { localStorage.setItem("ubfPopupJanvier", jour); } catch (e) {}
})();
