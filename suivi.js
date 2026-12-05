// État de lecture propre à cet appareil : rubriques lues, réponses au quiz.
// Rangé dans le stockage local, par vue et par profil ; chaque accès est protégé (stockage parfois indisponible).
//
// Clés (v = "j" jour, "s" semaine, "i" IA) :
//   lus.{v}.{profil}.{date}   identifiants des rubriques lues de cette édition
//   quiz.{v}.{profil}.{date}  réponses au quiz de cette édition

const VERSION_SUIVI = 3;
const VUES = { jour: "j", semaine: "s", ia: "i" };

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

// Version 1 (avant l'onglet IA) : lus.{profil}.{date}, quiz.{profil}.{date}, tout pour l'édition du jour.
// Version 2 : articles gardés (clés gardes.{profil} et cache "gardes"), fonction retirée en version 3.
function migrer() {
  try {
    if (Number(localStorage.getItem("suivi.version")) >= VERSION_SUIVI) return;
    for (const k of cles()) {
      const m = /^(lus|quiz)\.(fr|pt)\.(\d{4}-\d{2}-\d{2})$/.exec(k);
      if (m) {
        const nouvelle = `${m[1]}.j.${m[2]}.${m[3]}`;
        if (localStorage.getItem(nouvelle) == null) localStorage.setItem(nouvelle, localStorage.getItem(k));
        localStorage.removeItem(k);
      } else if (k.startsWith("gardes.")) {
        localStorage.removeItem(k);
      }
    }
    localStorage.setItem("suivi.version", String(VERSION_SUIVI));
  } catch {}
  if ("caches" in self) caches.delete("gardes").catch(() => {});
}
migrer();

// Ne garde que la clé de l'édition affichée pour un préfixe donné ("lus.j.fr.").
function nettoyer(prefixe, garder) {
  try {
    for (const k of cles()) if (k.startsWith(prefixe) && k !== garder) localStorage.removeItem(k);
  } catch {}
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
