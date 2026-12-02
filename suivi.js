// État de lecture propre à cet appareil : rubriques lues, réponses au quiz, articles gardés.
// Rangé dans le stockage local, par vue et par profil ; chaque accès est protégé (stockage parfois indisponible).
//
// Clés (v = "j" jour, "s" semaine, "i" IA) :
//   lus.{v}.{profil}.{date}   identifiants des rubriques lues de cette édition
//   quiz.{v}.{profil}.{date}  réponses au quiz de cette édition
//   gardes.{profil}           articles gardés, toutes vues confondues ; cle "{v}|{date}|{id}"

import { imagesDe } from "./edition.js";

const CACHE_GARDES = "gardes";
const VERSION_SUIVI = 2;
export const VUES = { jour: "j", semaine: "s", ia: "i" };

function lire(cle, defaut) {
  try {
    const v = localStorage.getItem(cle);
    return v ? JSON.parse(v) : defaut;
  } catch {
    return defaut;
  }
}

function ecrire(cle, valeur) {
  try {
    localStorage.setItem(cle, JSON.stringify(valeur));
  } catch {}
}

function cles() {
  try {
    return Array.from({ length: localStorage.length }, (_, i) => localStorage.key(i)).filter(Boolean);
  } catch {
    return [];
  }
}

// Version 1 (avant l'onglet IA) : lus.{profil}.{date}, quiz.{profil}.{date}, cle gardée "{date}|r3" ou "{date}|s2".
// Tout était l'édition du jour, sauf les dossiers gardés (identifiant en "s").
function migrer() {
  try {
    if (Number(localStorage.getItem("suivi.version")) >= VERSION_SUIVI) return;
    for (const k of cles()) {
      const m = /^(lus|quiz)\.(fr|pt)\.(\d{4}-\d{2}-\d{2})$/.exec(k);
      if (!m) continue;
      const nouvelle = `${m[1]}.j.${m[2]}.${m[3]}`;
      if (localStorage.getItem(nouvelle) == null) localStorage.setItem(nouvelle, localStorage.getItem(k));
      localStorage.removeItem(k);
    }
    for (const p of ["fr", "pt"]) {
      const liste = lire(`gardes.${p}`, null);
      if (!Array.isArray(liste)) continue;
      ecrire(`gardes.${p}`, liste.map((g) => {
        const parties = String(g.cle ?? "").split("|");
        if (parties.length !== 2) return g;
        return { ...g, cle: `${parties[1].startsWith("s") ? "s" : "j"}|${parties[0]}|${parties[1]}` };
      }));
    }
    localStorage.setItem("suivi.version", String(VERSION_SUIVI));
  } catch {}
}
migrer();

// Ne garde que la clé de l'édition affichée pour un préfixe donné ("lus.j.fr.").
function nettoyer(prefixe, garder) {
  try {
    for (const k of cles()) if (k.startsWith(prefixe) && k !== garder) localStorage.removeItem(k);
  } catch {}
}

// Identifiant d'article gardé : "{v}|{date}|{id}".
export function cleGarde(vue, date, id) {
  return date ? `${VUES[vue]}|${date}|${id}` : null;
}

export function lireCleGarde(cle) {
  const [v, date, id] = String(cle).split("|");
  const vue = Object.keys(VUES).find((k) => VUES[k] === v);
  return vue && date && id ? { vue, date, id } : null;
}

// Rubriques lues : { ids: Set, marquer(id) } pour une édition donnée.
export function lus(vue, profil, date) {
  const prefixe = `lus.${VUES[vue]}.${profil}.`;
  const cle = prefixe + date;
  nettoyer(prefixe, cle);
  const ids = new Set(lire(cle, []));
  return {
    ids,
    marquer(id) {
      if (ids.has(id)) return false;
      ids.add(id);
      ecrire(cle, [...ids]);
      return true;
    },
  };
}

// Quiz : une entrée par édition, gardée 30 jours pour l'historique des scores.
// { reponses: [index ou -1], date_texte, justes, total }
const JOURS_QUIZ = 30;

export function reponsesQuiz(vue, profil, edition, dateTexte) {
  const prefixe = `quiz.${VUES[vue]}.${profil}.`;
  const cle = prefixe + edition.date;
  const limite = new Date(Date.now() - JOURS_QUIZ * 864e5).toISOString().slice(0, 10);
  try {
    for (const k of cles()) if (k.startsWith(prefixe) && k.slice(-10) < limite) localStorage.removeItem(k);
  } catch {}
  const brut = lire(cle, {});
  const r = Array.isArray(brut) ? brut : brut.reponses ?? []; // ancien format : tableau seul
  const questions = edition.quiz;
  return {
    reponses: questions.map((_, i) => (Number.isInteger(r[i]) ? r[i] : -1)),
    enregistrer: (liste) => ecrire(cle, {
      reponses: liste,
      date_texte: dateTexte,
      total: questions.length,
      justes: questions.filter((q, i) => liste[i] === q.reponse).length,
    }),
    historique: () => historiqueQuiz(prefixe),
  };
}

// Quiz terminés des 30 derniers jours pour un préfixe, du plus récent au plus ancien.
function historiqueQuiz(prefixe) {
  const jours = [];
  for (const k of cles()) {
    if (!k.startsWith(prefixe)) continue;
    const v = lire(k, null);
    if (v && !Array.isArray(v) && v.reponses?.every((x) => x >= 0)) jours.push({ date: k.slice(-10), ...v });
  }
  return jours.sort((a, b) => b.date.localeCompare(a.date));
}

// Articles gardés : [{ cle, date, date_texte, article }], du plus récent au plus ancien.
export function gardes(profil) {
  return lire(`gardes.${profil}`, []);
}

export function estGarde(profil, cle) {
  return gardes(profil).some((g) => g.cle === cle);
}

export async function garder(profil, cle, edition, article) {
  const liste = gardes(profil).filter((g) => g.cle !== cle);
  liste.unshift({ cle, date: edition.date, date_texte: edition.date_texte, article });
  ecrire(`gardes.${profil}`, liste);
  // Images de l'article : copie dans un cache à part, qui survit au remplacement de l'édition.
  if (!("caches" in self)) return;
  try {
    const cache = await caches.open(CACHE_GARDES);
    await Promise.all(imagesDe({ rubriques: [article] }).map(async (url) => {
      if (await cache.match(url)) return;
      const rep = (await caches.match(url)) || (await fetch(url, { mode: "no-cors" }));
      await cache.put(url, rep.clone());
    }));
  } catch {}
}

export async function retirer(profil, cle) {
  const liste = gardes(profil);
  const g = liste.find((x) => x.cle === cle);
  const reste = liste.filter((x) => x.cle !== cle);
  ecrire(`gardes.${profil}`, reste);
  if (!g || !("caches" in self)) return;
  // Retirer les images qui ne servent plus à aucun article gardé (tous profils).
  try {
    const utiles = new Set(["fr", "pt"].flatMap((p) => gardes(p)).flatMap((x) => imagesDe({ rubriques: [x.article] })));
    const cache = await caches.open(CACHE_GARDES);
    await Promise.all(imagesDe({ rubriques: [g.article] }).filter((u) => !utiles.has(u)).map((u) => cache.delete(u)));
  } catch {}
}
