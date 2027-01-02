// Rendu des contenus publiés (contrat : FORMAT.md).
// Tout le texte passe par textContent : aucun HTML venu des données n'est interprété.
// Les liens ne sont posés que vers des adresses https (la publication le vérifie déjà ; double garde ici).
// Chaque bloc rendu porte data-bloc="<type>", ce qui permet de compter l'affiché contre le publié.
// Textes de l'interface : textes.js, selon le profil choisi.

import { t } from "./textes.js";

function el(balise, classe, texte) {
  const n = document.createElement(balise);
  if (classe) n.className = classe;
  if (texte != null) n.textContent = texte;
  return n;
}

// Adresse https absolue, ou null.
function urlSure(url) {
  try {
    const u = new URL(url);
    return u.protocol === "https:" ? u.href : null;
  } catch {
    return null;
  }
}

function lien(source, texte) {
  const nom = texte ?? source.titre ?? "";
  const url = urlSure(source.url);
  if (!url) return el("span", null, nom);
  const a = el("a", null, nom);
  a.href = url;
  a.target = "_blank";
  a.rel = "noopener noreferrer";
  return a;
}

// Un média ou une institution n'apparaît qu'une fois, sous son nom court (lien vers le premier article cité).
function sourcesUniques(sources) {
  const vus = new Set();
  return (Array.isArray(sources) ? sources : []).filter((s) => {
    const nom = (s?.titre || "").trim().toLowerCase();
    if (!nom || vus.has(nom)) return false;
    vus.add(nom);
    return true;
  });
}

// "Sources : A, B." dans un nœud existant.
function ajouterSources(n, toutes) {
  const sources = sourcesUniques(toutes);
  if (!sources.length) return false;
  n.append(sources.length === 1 ? t("source") : t("sources"));
  sources.forEach((s, i) => {
    if (i) n.append(", ");
    n.append(lien(s));
  });
  return true;
}

function ligneSources(toutes, apres) {
  const p = el("p", "note");
  if (ajouterSources(p, toutes) && apres) p.append(`. ${apres}`);
  return p;
}

function legende(element) {
  if (!element.legende && !element.credit && !element.lien) return null;
  const c = el("figcaption", "note", element.legende || "");
  if (element.lien && urlSure(element.lien)) {
    if (c.textContent) c.append(" ");
    c.append(lien({ url: element.lien }, t("versionInteractive")), ".");
  }
  if (element.credit) {
    if (c.textContent) c.append(" ");
    c.append(lien(element.credit), ".");
  }
  return c;
}

// Graphique Our World in Data : la version interactive s'ouvre à l'agrandissement.
function interactif(url) {
  try {
    const u = new URL(url);
    return u.protocol === "https:" && (u.hostname === "ourworldindata.org" || u.hostname.endsWith(".ourworldindata.org"));
  } catch {
    return false;
  }
}

function agrandissable(img) {
  img.tabIndex = 0;
  img.dataset.zoom = "";
}

function image(element, { zoom = true } = {}) {
  const img = el("img");
  if (zoom && element.lien && interactif(element.lien)) img.dataset.interactif = element.lien;
  img.src = element.src || element.url;
  img.alt = element.type === "carte" && element.ville ? `${t("carte")}${element.ville}` : (element.legende || "");
  img.loading = "lazy";
  img.decoding = "async";
  if (zoom) agrandissable(img);
  return img;
}

// Portraits et logos petits ; cartes de lieu à la largeur de la colonne.
function genre(element) {
  if (element.type === "carte" || element.nature === "carte_lieu") return "carte";
  if (element.nature === "portrait" || element.nature === "logo") return "photo portrait";
  if (!element.nature && (element.largeur ?? 552) <= 400) return "photo portrait";
  return "photo";
}

function figure(element, classe) {
  const f = el("figure", [genre(element), classe].filter(Boolean).join(" "));
  const img = image(element);
  img.addEventListener("error", () => f.remove(), { once: true });
  f.append(img);
  const l = legende(element);
  if (l) f.append(l);
  return f;
}

// Visuels de données dessinés en PNG à la publication (FORMAT.md, "Visuels de données").
// Au-delà de cette largeur d'écran, la colonne dépasse 600 pt : image grand écran.
const MEDIA_LARGE = "(min-width: 640px)";

function ratioValide(r) {
  return typeof r === "number" && Number.isFinite(r) && r > 0 && r < 10;
}

function visuel(b) {
  const src = typeof b.src === "string" && b.src ? b.src : null;
  if (!src) return null; // pas encore dessiné : rien
  const f = el("figure", "visuel");
  // Les PNG de l'ancienne chaîne (sans "ratio") portent leur titre dans l'image.
  if (b.titre && ratioValide(b.ratio)) f.append(el("p", "visuel-titre", b.titre));

  const img = el("img");
  img.src = src;
  img.alt = b.titre || b.legende || (b.ville ? `${t("carte")}${b.ville}` : "");
  img.decoding = "async";
  img.loading = "lazy";
  agrandissable(img);
  if (ratioValide(b.ratio)) img.style.setProperty("--ratio", String(b.ratio));
  if (ratioValide(b.ratio_tel ?? b.ratio)) img.style.setProperty("--ratio-tel", String(b.ratio_tel ?? b.ratio));
  let media = img;
  if (typeof b.src_large === "string" && b.src_large) {
    // Deux mises en page distinctes (texte lisible à 350 pt ou à 680 pt) : choix par largeur d'écran.
    media = el("picture");
    const s = el("source");
    s.media = MEDIA_LARGE;
    s.srcset = `${b.src_large} 1360w`;
    img.srcset = `${src} 1050w`;
    media.append(s, img);
  }
  img.addEventListener("error", () => f.remove(), { once: true });
  f.append(media);

  const c = el("figcaption", "note", b.legende || "");
  const sources = sourcesUniques(b.sources);
  if (sources.length) {
    if (c.textContent) c.append(" ");
    ajouterSources(c, sources);
    c.append(".");
  }
  if (c.childNodes.length) f.append(c);
  return f;
}

function etapes(b) {
  const d = el("div", "etapes");
  if (b.titre) d.append(el("h3", "sous-titre", b.titre));
  const ol = el("ol", "etapes-liste");
  for (const pas of Array.isArray(b.pas) ? b.pas : []) {
    const li = el("li");
    if (pas?.titre) li.append(el("p", "etape-titre", pas.titre));
    if (pas?.detail) li.append(el("p", "texte", pas.detail));
    ol.append(li);
  }
  d.append(ol);
  return d;
}

// Approfondissement replié derrière "Lire la suite".
function suite(b) {
  const d = el("details", "suite");
  const resume = el("summary");
  if (b.titre) resume.append(el("span", "suite-titre", b.titre));
  const ouvrir = el("span", "note ouvrir");
  const libelle = () => {
    ouvrir.textContent = d.open ? t("replier")
      : Number.isFinite(b.minutes) && b.minutes > 0 ? `${t("lireSuite")}, ${t("minutes")(b.minutes)}` : t("lireSuite");
  };
  libelle();
  resume.append(ouvrir);
  const contenu = el("div", "suite-corps");
  for (const sb of Array.isArray(b.blocs) ? b.blocs : []) {
    const n = bloc(sb, { dansSuite: true });
    if (n) contenu.append(n);
  }
  d.append(resume, contenu);
  d.addEventListener("toggle", libelle);
  return d;
}

function construireBloc(b, { dansSuite }) {
  switch (b.type) {
    case "p":
      return el("p", "texte", b.texte);
    case "sous_titre":
      return el("h3", "sous-titre", b.texte);
    case "liste": {
      const d = el("div");
      for (const item of b.items ?? []) d.append(el("p", "texte liste", `- ${item}`));
      return d;
    }
    case "chiffre": {
      // Chiffre en exergue : la valeur en grand, sa légende dessous.
      const d = el("div", "exergue");
      d.append(el("p", "exergue-valeur", b.valeur), el("p", "exergue-texte", b.texte));
      return d;
    }
    case "etapes":
      return etapes(b);
    case "suite":
      return dansSuite ? null : suite(b); // pas de suite dans une suite
    case "image":
      return figure(b, (b.largeur ?? 552) >= 500 && genre(b) === "photo" ? "large" : null);
    case "duo": {
      const d = el("div", "duo");
      for (const e of b.elements ?? []) d.append(figure(e));
      return d;
    }
    case "courbe": case "barres": case "ecart": case "cascade": case "points": case "echelle":
    case "surfaces": case "empile": case "chronologie": case "carte": case "choroplethe": case "matrice":
    case "tableau":
      return visuel(b);
    default:
      return null;
  }
}

function bloc(b, options = {}) {
  if (!b || typeof b !== "object") return null;
  const n = construireBloc(b, { dansSuite: Boolean(options.dansSuite) });
  if (n) n.dataset.bloc = b.type;
  return n;
}

// Modèle d'article (FORMAT.md) : « Pourquoi ça compte », faits en tirets, « Oui, mais ».
function etiquetee(classe, libelle, texte) {
  const p = el("p", classe);
  p.append(el("span", "libelle", `${libelle}\u00a0: `), document.createTextNode(texte));
  return p;
}

function resume(r) {
  const frag = document.createDocumentFragment();
  if (r.pourquoi) frag.append(etiquetee("pourquoi", t("pourquoi"), r.pourquoi));
  const faits = Array.isArray(r.faits) ? r.faits.filter((x) => typeof x === "string" && x) : [];
  if (faits.length) {
    const d = el("div", "faits");
    d.append(el("p", "libelle", t("faits")));
    for (const f of faits) d.append(el("p", "fait", `- ${f}`));
    frag.append(d);
  }
  return frag;
}

function corps(r) {
  const frag = document.createDocumentFragment();
  for (const b of Array.isArray(r.blocs) ? r.blocs : []) {
    const n = bloc(b);
    if (n) frag.append(n);
  }
  if (r.limites) frag.append(etiquetee("limites", t("limites"), r.limites));
  // Ancien champ, plus publié : affiché seulement s'il est présent.
  if (r.a_retenir) frag.append(el("h3", "sous-titre", t("aRetenir")), el("p", "texte", r.a_retenir));
  const fin = ligneSources(r.sources, r.note_sources);
  fin.classList.add("sources");
  frag.append(fin);
  return frag;
}

function une(u, ia) {
  const s = el("section", "une encart");
  s.id = "une";
  s.setAttribute("aria-labelledby", "une-titre");
  const nom = el("h2", "rubrique-nom", ia ? t("alaUne") : t("actu"));
  nom.id = "une-titre";
  s.append(nom);
  if (u.titre) s.append(el("p", "titre une-titre", u.titre));
  s.append(el("p", "une-texte", u.texte));
  if (u.image) s.append(bloc({ type: "image", largeur: 360, ...u.image }));
  const fin = ligneSources(u.sources);
  fin.dataset.fin = "une";
  s.append(fin);
  return s;
}

const CHIFFRE = new Set(["Le chiffre du jour", "O número do dia", "Le chiffre", "O número"]);

function entete(r) {
  const frag = document.createDocumentFragment();
  // Photo en tête (modèle d'article) : grande pour une photo, petite pour un portrait ou un logo.
  if (r.couverture && (r.couverture.src || r.couverture.url) && !r.couverture.ratio) {
    frag.append(figure(r.couverture, genre(r.couverture) === "photo" ? "large tete" : "tete"));
  }
  frag.append(el("p", "rubrique-nom", r.etiquette), el("h2", "titre", r.titre));
  if (r.chapo) frag.append(el("p", "chapo", r.chapo));
  if (Number.isFinite(r.minutes) && r.minutes > 0) frag.append(el("p", "note minutes", t("minutes")(r.minutes)));
  frag.append(resume(r));
  return frag;
}

function rubrique(r, id) {
  const chiffre = CHIFFRE.has(r.etiquette);
  const s = el("article", ["rubrique", chiffre && "chiffre", r.id === "voix" && "voix"].filter(Boolean).join(" "));
  s.id = id;
  const contenu = entete(r);
  contenu.append(corps(r));
  if (chiffre) {
    // Le chiffre du jour : encart grisé, le chiffre en grand.
    const e = el("div", "encart");
    e.append(contenu);
    e.querySelector(".titre").classList.add("chiffre-titre");
    s.append(e);
  } else {
    s.append(contenu);
  }
  s.querySelector(".sources").dataset.fin = id;
  return s;
}

// Quiz de fin d'édition : un choix par question, réponse et explication aussitôt.
function quiz(questions, etat) {
  const s = el("section", "quiz encart");
  s.id = "quiz";
  s.append(el("h2", "titre", t("quiz")));
  const reponses = etat.reponses.slice();
  const score = el("p", "note quiz-score");
  score.dataset.fin = "quiz";
  const majScore = () => {
    const faites = reponses.filter((r) => r >= 0).length;
    const justes = questions.filter((q, i) => reponses[i] === q.reponse).length;
    score.textContent = faites === questions.length ? t("sur")(justes, questions.length) : "";
  };
  questions.forEach((q, i) => {
    const bloc = el("div", "question");
    bloc.append(el("p", "texte question-texte", q.question));
    const liste = el("div", "choix");
    const reponse = el("div", "reponse");
    const montrer = () => {
      const r = reponses[i];
      if (r < 0) return;
      [...liste.children].forEach((b, j) => {
        b.disabled = true;
        b.classList.toggle("juste", j === q.reponse);
        b.classList.toggle("faux", j === r && r !== q.reponse);
      });
      const verdict = el("p", "texte");
      verdict.append(el("strong", null, r === q.reponse ? t("exact") : t("non")));
      if (q.explication) verdict.append(" ", q.explication);
      reponse.replaceChildren(verdict);
    };
    (q.choix ?? []).forEach((c, j) => {
      const b = el("button", "choix-bouton", `${"ABCD"[j] ?? j + 1}. ${c}`);
      b.type = "button";
      b.addEventListener("click", () => {
        if (reponses[i] >= 0) return;
        reponses[i] = j;
        etat.enregistrer(reponses);
        montrer();
        majScore();
      });
      liste.append(b);
    });
    bloc.append(liste, reponse);
    s.append(bloc);
    montrer();
  });
  // Historique : scores des 30 derniers jours, dépliés sous le score du jour.
  const voir = el("button", "action-discrete", t("historiqueQuiz"));
  voir.type = "button";
  voir.setAttribute("aria-expanded", "false");
  const liste = el("div", "quiz-historique");
  liste.hidden = true;
  voir.addEventListener("click", () => {
    liste.hidden = !liste.hidden;
    voir.setAttribute("aria-expanded", String(!liste.hidden));
    if (liste.hidden) return;
    const jours = etat.historique?.() ?? [];
    liste.replaceChildren(...(jours.length
      ? jours.map((j) => el("p", "note", t("scoreDu")(j.date_texte, t("sur")(j.justes, j.total))))
      : [el("p", "note", t("aucunScore"))]));
  });
  majScore();
  s.append(score, voir, liste);
  return s;
}

function breves(liste) {
  const s = el("section", "breves");
  s.id = "breves";
  s.append(el("h2", "titre", t("enBref")));
  const l = el("div", "breves-liste");
  for (const br of liste) {
    const d = el("div", "breve");
    d.append(el("h3", "rubrique-nom", br.rubrique));
    for (const item of br.items ?? []) d.append(el("p", "texte", `- ${item}`));
    d.append(ligneSources(br.sources));
    l.append(d);
  }
  s.append(l);
  (l.lastElementChild?.lastElementChild ?? s).dataset.fin = "breves";
  return s;
}

// Dossiers de la semaine : repliés, représentés par leur image, ouverts au toucher.
function semaine(heb) {
  const s = el("section", "semaine");
  s.append(el("h2", "titre semaine-entete", t("dossiersSemaine")));
  heb.sujets.forEach((sujet, i) => {
    const id = `s${i + 1}`;
    const d = el("details", "dossier");
    d.id = id;
    const resume = el("summary");
    if (sujet.couverture?.src || sujet.couverture?.url) {
      const c = image(sujet.couverture, { zoom: false });
      c.className = "couverture";
      c.alt = "";
      c.addEventListener("error", () => c.remove(), { once: true });
      resume.append(c);
    }
    const textes = el("div", "dossier-entete");
    textes.append(el("p", "rubrique-nom", sujet.etiquette), el("h3", "titre", sujet.titre));
    if (sujet.chapo) textes.append(el("p", "chapo", sujet.chapo));
    textes.append(el("p", "note ouvrir", t("lireDossier")));
    resume.append(textes);
    const contenu = el("div", "dossier-corps");
    const l = sujet.couverture ? legende(sujet.couverture) : null;
    if (l) contenu.append(l);
    contenu.append(resume(sujet), corps(sujet));
    contenu.lastElementChild.dataset.fin = id;
    d.append(resume, contenu);
    d.addEventListener("toggle", (e) => {
      if (e.target === d) d.querySelector(".dossier-entete .ouvrir").textContent = d.open ? t("replier") : t("lireDossier");
    });
    s.append(d);
  });
  return s;
}

// Date sans le jour de la semaine : "27 octobre 2026", "27 de outubro de 2026".
export function sansJour(dateTexte) {
  return (dateTexte || "").replace(/^[^\s,]+,?\s+/, "");
}

// Affiche une vue : "jour", "semaine" ou "ia".
// donnees : contenu publié de la vue, ou null s'il n'y en a pas.
// options : { quiz: { reponses, enregistrer, historique }, videIa: clé du texte affiché sans édition IA }
export function rendre(conteneur, vue, donnees, options = {}) {
  const frag = document.createDocumentFragment();
  const ed = donnees;
  if ((vue === "jour" || vue === "ia") && ed && (ed.une || ed.rubriques?.length)) {
    if (ed.une) frag.append(une(ed.une, vue === "ia"));
    (ed.rubriques ?? []).forEach((r, i) => frag.append(rubrique(r, `r${i + 1}`)));
    if (vue === "jour" && ed.breves?.length) frag.append(breves(ed.breves));
    if (ed.quiz?.length && options.quiz) frag.append(quiz(ed.quiz, options.quiz));
  } else if (vue === "semaine" && ed?.sujets?.length) {
    frag.append(semaine(ed));
  } else {
    frag.append(el("p", "note vide", t({ jour: "videJour", semaine: "videSemaine", ia: options.videIa ?? "videIa" }[vue] ?? "videJour")));
  }
  frag.append(el("footer", "pied"));
  conteneur.replaceChildren(frag);
}

// Entrées de la barre de rubriques pour la vue affichée : { id, nom } dans l'ordre de lecture.
export function ancres(vue, donnees) {
  const ed = donnees;
  if ((vue === "jour" || vue === "ia") && ed) {
    return [
      ...(ed.une ? [{ id: "une", nom: vue === "ia" ? t("alaUne") : t("actu") }] : []),
      ...(ed.rubriques ?? []).map((r, i) => ({ id: `r${i + 1}`, nom: r.etiquette })),
      ...(vue === "jour" && ed.breves?.length ? [{ id: "breves", nom: t("enBref") }] : []),
      ...(ed.quiz?.length ? [{ id: "quiz", nom: t("quiz") }] : []),
    ];
  }
  if (vue === "semaine" && ed?.sujets) {
    return ed.sujets.map((s, i) => ({ id: `s${i + 1}`, nom: s.etiquette || s.titre }));
  }
  return [];
}

export function message(conteneur, texte) {
  conteneur.replaceChildren(el("p", "note vide", texte));
}

// Agrandissement d'une image au toucher ou au clic (cartes, graphiques, portraits).
// Graphique Our World in Data en ligne : sa version interactive (pays, années) remplace l'image.
export function activerZoom(racine, dialogue) {
  const vue = dialogue.querySelector("img");
  const texte = dialogue.querySelector("p");
  const cadre = dialogue.querySelector("iframe");
  const ouvrir = (img) => {
    const url = img.dataset.interactif;
    const enLigne = Boolean(url && interactif(url) && navigator.onLine);
    dialogue.classList.toggle("interactif", enLigne);
    cadre.src = enLigne ? url : "about:blank";
    vue.src = img.currentSrc || img.src;
    vue.alt = img.alt;
    const f = img.closest("figure");
    texte.textContent = [f?.querySelector(".visuel-titre")?.textContent, f?.querySelector("figcaption")?.textContent]
      .filter(Boolean).join(" ");
    dialogue.showModal();
  };
  dialogue.addEventListener("close", () => { cadre.src = "about:blank"; });
  dialogue.querySelector(".fermer-zoom").addEventListener("click", (e) => {
    e.stopPropagation();
    dialogue.close();
  });
  racine.addEventListener("click", (e) => {
    const img = e.target.closest?.("img[data-zoom]");
    if (img) ouvrir(img);
  });
  racine.addEventListener("keydown", (e) => {
    if ((e.key === "Enter" || e.key === " ") && e.target.matches?.("img[data-zoom]")) {
      e.preventDefault();
      ouvrir(e.target);
    }
  });
  // Hors graphique interactif, toucher n'importe où referme ; sinon seulement le bouton Fermer.
  dialogue.addEventListener("click", () => { if (!dialogue.classList.contains("interactif")) dialogue.close(); });
}
