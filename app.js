import { charger, enregistrer, vuesDuProfil } from "./edition.js";
import { rendre, message, activerZoom, ancres, sansJour } from "./rendu.js";
import { t, PROFILS, profilActuel, changerProfil, nomLangue, codeLangue, retirerParametreLangue } from "./textes.js";
import { globe, pendantChargement } from "./globe.js";
import * as suivi from "./suivi.js";

const journal = document.getElementById("journal");
const barre = document.getElementById("barre");
const listeBarre = barre.querySelector("ol");
const ligneDate = document.getElementById("date");
const boutonsVue = [...document.querySelectorAll(".onglets [data-vue]")];
const boutonGardes = document.getElementById("voir-gardes");
const groupeLangues = document.getElementById("langues");
const zoom = document.getElementById("zoom");

const RELECTURE_MIN_MS = 10 * 60 * 1000;
const VUES_LISIBLES = ["jour", "semaine", "ia"];
const reduit = matchMedia("(prefers-reduced-motion: reduce)");
const installee = matchMedia("(display-mode: standalone)").matches || navigator.standalone === true;

const vide = () => ({ jour: null, semaine: null, ia: null });
let contenus = vide(); // { donnees, source: "reseau" | "cache" } par vue
let affiche = vide(); // date du contenu affiché, par vue
let derniereVerif = 0;
// Vues sans contenu publié (ex. onglet IA avant la première édition) : onglet masqué.
let vuesVides = new Set();
let vue = "jour";
try {
  const retenue = localStorage.getItem("vue");
  if (VUES_LISIBLES.includes(retenue)) vue = retenue;
} catch {}
if (!vuesDuProfil(profilActuel()).includes(vue)) vue = "jour";

// Textes fixes de la page (attributs data-t et data-t-label), dans la langue du profil.
function traduirePage() {
  document.documentElement.lang = t("htmlLang");
  for (const n of document.querySelectorAll("[data-t]")) n.textContent = t(n.dataset.t);
  for (const n of document.querySelectorAll("[data-t-label]")) n.setAttribute("aria-label", t(n.dataset.tLabel));
}

const donneesVue = () => (vue === "gardes" ? null : contenus[vue]?.donnees ?? null);

// Rubriques lues de la vue affichée.
// Une rubrique est lue quand sa fin (élément data-fin : sources, dernière brève, score du quiz) est passée à l'écran.
let lecture = null;
const observateur = "IntersectionObserver" in window ? new IntersectionObserver((entrees) => {
  for (const e of entrees) {
    // Fin visible, ou déjà passée au-dessus de l'écran (lecture rapide, saut par la barre).
    const id = e.target.dataset.fin;
    if (e.target.closest("details:not([open])")) continue; // dossier replié : rien de lu
    if ((e.isIntersecting || e.boundingClientRect.bottom < 0) && lecture?.marquer(id)) {
      observateur.unobserve(e.target);
      listeBarre.querySelector(`[data-cible="${CSS.escape(id)}"]`)?.classList.add("lu");
    }
  }
}, { rootMargin: "0px 0px -10% 0px" }) : null;

function suivreLecture() {
  observateur?.disconnect();
  lecture = null;
  const d = donneesVue();
  if (!d?.date || !observateur) return;
  lecture = suivi.lus(vue, profilActuel(), d.date);
  for (const fin of journal.querySelectorAll("[data-fin]")) {
    if (!lecture.ids.has(fin.dataset.fin)) observateur.observe(fin);
  }
}

// Barre de rubriques : une ligne qui défile, collée en haut pendant la lecture.
let courante = null;

function remplirBarre() {
  const liste = ancres(vue, donneesVue(), suivi.gardes(profilActuel()));
  const lues = lecture?.ids ?? new Set();
  listeBarre.replaceChildren(...liste.map(({ id, nom }) => {
    const li = document.createElement("li");
    const b = Object.assign(document.createElement("button"), { type: "button", textContent: nom });
    b.dataset.cible = id;
    if (lues.has(id)) b.classList.add("lu");
    li.append(b);
    return li;
  }));
  barre.hidden = !liste.length;
  courante = null;
  listeBarre.scrollLeft = 0;
}

// Hauteur couverte par la barre une fois collée (marge de sécurité de l'iPhone comprise).
function hauteurBarre() {
  return barre.hidden ? 0 : barre.offsetHeight + (parseFloat(getComputedStyle(barre).top) || 0);
}

function marquerCourante(id) {
  if (id === courante) return;
  courante = id;
  let active = null;
  for (const b of listeBarre.querySelectorAll("button")) {
    const oui = b.dataset.cible === id;
    if (oui) { b.setAttribute("aria-current", "location"); active = b; } else b.removeAttribute("aria-current");
  }
  if (!active) return;
  // La liste défile seule (position: relative : offsetLeft est mesuré depuis son bord).
  const gauche = active.offsetLeft + active.offsetWidth / 2 - listeBarre.clientWidth / 2;
  listeBarre.scrollTo({ left: Math.max(0, gauche), behavior: reduit.matches ? "auto" : "smooth" });
}

// Rubrique en cours : la dernière dont le haut est passé sous la barre (plus une marge) ;
// en bas de page, la dernière.
function majCourante() {
  if (barre.hidden) return;
  const boutons = [...listeBarre.querySelectorAll("button")];
  if (!boutons.length) return;
  const seuil = hauteurBarre() + innerHeight * 0.2;
  let id = boutons[0].dataset.cible;
  for (const b of boutons) {
    const n = document.getElementById(b.dataset.cible);
    if (n && n.getBoundingClientRect().top <= seuil) id = b.dataset.cible;
  }
  if (innerHeight + scrollY >= document.documentElement.scrollHeight - 2 && scrollY > 0) id = boutons.at(-1).dataset.cible;
  marquerCourante(id);
}

let image = 0;
addEventListener("scroll", () => {
  if (!image) image = requestAnimationFrame(() => { image = 0; majCourante(); });
}, { passive: true });
addEventListener("resize", majCourante, { passive: true });

listeBarre.addEventListener("click", (e) => {
  const b = e.target.closest?.("button[data-cible]");
  const n = b && document.getElementById(b.dataset.cible);
  if (!n) return;
  const haut = n.getBoundingClientRect().top + scrollY - hauteurBarre() - 12;
  scrollTo({ top: Math.max(0, haut), behavior: "auto" });
  marquerCourante(b.dataset.cible);
});

// Bouton de langue : un code par profil, le profil affiché est marqué.
function remplirLangues() {
  groupeLangues.replaceChildren(...PROFILS.map((p) => {
    const b = Object.assign(document.createElement("button"), { type: "button", textContent: codeLangue(p) });
    b.className = "discret";
    b.lang = p === "pt" ? "pt-BR" : p;
    b.title = nomLangue(p);
    b.setAttribute("aria-label", nomLangue(p));
    b.setAttribute("aria-pressed", String(p === profilActuel()));
    b.addEventListener("click", () => choisirProfil(p));
    return b;
  }));
}

function choisirProfil(p) {
  if (p === profilActuel()) return;
  changerProfil(p);
  traduirePage();
  contenus = vide();
  affiche = vide();
  vuesVides = new Set();
  if (!vuesDuProfil(p).includes(vue) && vue !== "gardes") vue = "jour";
  message(journal, t("chargement"));
  barre.hidden = true;
  ligneDate.textContent = "";
  majEntete();
  scrollTo(0, 0);
  afficher();
}

const etiqueterGarde = (b) => {
  const garde = suivi.estGarde(profilActuel(), b.dataset.garder);
  b.textContent = garde ? t("retirerGarde") : t("garder");
  b.setAttribute("aria-pressed", String(garde));
};

function majEntete() {
  const vues = vuesDuProfil(profilActuel());
  for (const b of boutonsVue) {
    b.hidden = !vues.includes(b.dataset.vue) || vuesVides.has(b.dataset.vue);
    b.setAttribute("aria-pressed", String(b.dataset.vue === vue));
  }
  boutonGardes.setAttribute("aria-pressed", String(vue === "gardes"));
  remplirLangues();
}

function texteDate(d) {
  if (vue === "gardes") return t("articlesGardes");
  if (vue === "semaine") return d?.date_texte_semaine ?? d?.date_texte ?? "";
  if (vue === "ia") return d?.semaine_texte ?? d?.date_texte ?? "";
  return d?.date_texte ?? "";
}

function dessiner() {
  if (vuesVides.has(vue)) vue = "jour";
  majEntete();
  const d = donneesVue();
  const profil = profilActuel();
  ligneDate.textContent = texteDate(d);
  rendre(journal, vue, d, {
    garder: { etiqueter: etiqueterGarde },
    cle: (id) => suivi.cleGarde(vue, d?.date, id),
    gardes: suivi.gardes(profil),
    quiz: d?.quiz?.length && d.date ? suivi.reponsesQuiz(vue, profil, d, sansJour(d.date_texte)) : null,
  });
  suivreLecture();
  remplirBarre();
  majCourante();
  document.title = { semaine: t("titreSemaine"), ia: t("titreIa") }[vue] ?? "Actualités";
}

// Garder ou retirer un article (bouton en fin de rubrique ou de dossier).
journal.addEventListener("click", async (e) => {
  const b = e.target.closest?.("button[data-garder]");
  if (!b) return;
  const cle = b.dataset.garder;
  const profil = profilActuel();
  if (suivi.estGarde(profil, cle)) {
    await suivi.retirer(profil, cle);
    if (vue === "gardes") return dessiner();
  } else {
    const c = suivi.lireCleGarde(cle);
    const source = c && contenus[c.vue]?.donnees;
    if (!source || source.date !== c.date) return;
    const liste = c.vue === "semaine" ? source.sujets : source.rubriques;
    const article = liste?.[Number(c.id.slice(1)) - 1];
    if (!article) return;
    await suivi.garder(profil, cle, source, article);
  }
  etiqueterGarde(b);
});

function changerVue(v) {
  if (v === vue) return;
  vue = v;
  try { if (VUES_LISIBLES.includes(v)) localStorage.setItem("vue", v); } catch {}
  dessiner();
  scrollTo(0, 0);
}

for (const b of boutonsVue) b.addEventListener("click", () => changerVue(b.dataset.vue));
boutonGardes.addEventListener("click", () => changerVue(vue === "gardes" ? "jour" : "gardes"));

// Charge les contenus du profil. silencieux : ne redessine que si un contenu a changé.
// Renvoie true si l'affichage a changé.
async function afficher({ silencieux = false } = {}) {
  derniereVerif = Date.now();
  const profil = profilActuel();
  const vues = vuesDuProfil(profil);
  const charges = await pendantChargement(Promise.all(vues.map((v) => charger(v, profil))));
  if (profil !== profilActuel()) return false; // profil changé pendant le chargement
  const nouveaux = vide();
  vues.forEach((v, i) => { nouveaux[v] = charges[i]; });
  if (!vues.some((v) => nouveaux[v])) {
    if (!vues.some((v) => affiche[v])) message(journal, t("rien"));
    return false;
  }
  const dates = vide();
  for (const v of vues) dates[v] = nouveaux[v]?.donnees.date ?? null;
  if (silencieux && vues.every((v) => dates[v] === affiche[v])) return false;

  // Garder les dossiers ouverts quand on réaffiche la même semaine.
  const ouverts = vue === "semaine" && dates.semaine === affiche.semaine
    ? [...journal.querySelectorAll("details.dossier[open]")].map((d) => d.id) : [];
  const nouveauJour = affiche.jour && affiche.jour !== dates.jour;
  contenus = nouveaux;
  affiche = dates;
  vuesVides = new Set(vues.filter((v) => v !== "jour" && !nouveaux[v]));

  dessiner();
  for (const id of ouverts) document.getElementById(id)?.setAttribute("open", "");
  if (nouveauJour && vue === "jour") scrollTo(0, 0);

  const manquees = (await Promise.all(vues.map((v) =>
    nouveaux[v]?.source === "reseau" ? enregistrer(v, profil, nouveaux[v].donnees) : 0,
  ))).reduce((a, b) => a + b, 0);
  if (manquees) console.info(`${manquees} image(s) non enregistrée(s) pour la lecture hors ligne`);
  return true;
}

// Tirer vers le bas en haut de page pour actualiser (téléphone).
const tirer = document.getElementById("tirer");
const tirerTexte = tirer.querySelector("p");
const SEUIL = 72;
let depart = null;
let distance = 0;
let actualisation = false;

function poserTirage(d) {
  document.documentElement.style.setProperty("--decalage", `${d}px`);
  tirer.classList.toggle("visible", d > 24 || actualisation);
}

addEventListener("touchstart", (e) => {
  if (actualisation || scrollY > 0 || zoom.open || e.touches.length !== 1 || e.target.closest?.(".barre")) return;
  depart = e.touches[0].clientY;
  distance = 0;
}, { passive: true });

addEventListener("touchmove", (e) => {
  if (depart == null) return;
  const brut = e.touches[0].clientY - depart;
  if (brut <= 0 || scrollY > 0) { distance = 0; poserTirage(0); return; }
  distance = Math.min(120, brut * 0.5); // résistance
  document.documentElement.classList.add("glisse");
  tirerTexte.textContent = distance >= SEUIL ? t("relacher") : t("tirer");
  poserTirage(distance);
}, { passive: true });

addEventListener("touchend", async () => {
  if (depart == null) return;
  depart = null;
  document.documentElement.classList.remove("glisse");
  if (distance < SEUIL) { poserTirage(0); return; }
  actualisation = true;
  tirerTexte.textContent = t("actualisation");
  poserTirage(SEUIL);
  const debut = Date.now();
  const change = await afficher({ silencieux: true });
  if (!change) tirerTexte.textContent = t("aJour");
  // Laisser le globe tourner au moins un instant, pour que l'actualisation se voie.
  await new Promise((r) => setTimeout(r, Math.max(0, 700 - (Date.now() - debut))));
  actualisation = false;
  poserTirage(0);
});

// Retour au premier plan (app restée ouverte depuis la veille) : chercher l'édition du jour.
document.addEventListener("visibilitychange", () => {
  if (document.visibilityState === "visible" && Date.now() - derniereVerif > RELECTURE_MIN_MS) {
    afficher({ silencieux: true });
  }
});

activerZoom(journal, zoom);

// Mise à jour de l'app elle-même (nouveau service worker).
if ("serviceWorker" in navigator) {
  navigator.serviceWorker.register("./sw.js").then((reg) => {
    const proposer = (sw) => {
      document.getElementById("maj").hidden = false;
      document.getElementById("maj-bouton").onclick = () => sw.postMessage("activer");
    };
    if (reg.waiting && navigator.serviceWorker.controller) proposer(reg.waiting);
    reg.addEventListener("updatefound", () => {
      const nouveau = reg.installing;
      nouveau?.addEventListener("statechange", () => {
        if (nouveau.state === "installed" && navigator.serviceWorker.controller) proposer(nouveau);
      });
    });
  }).catch(() => {});
  // Rechargement seulement quand une version remplace l'autre, pas à la toute première installation.
  let recharge = !navigator.serviceWorker.controller;
  navigator.serviceWorker.addEventListener("controllerchange", () => {
    if (!recharge) { recharge = true; location.reload(); }
  });
}

// Demande à garder les données (accordé plus facilement à une app installée).
if (installee) navigator.storage?.persist?.();

traduirePage();
majEntete();
retirerParametreLangue();
globe(document.getElementById("logo"), matchMedia("(min-width: 960px)").matches ? 42 : 34);
globe(tirer.querySelector("canvas"), 28);
afficher();
