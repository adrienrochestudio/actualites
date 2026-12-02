// Accès aux contenus publiés : réseau d'abord, copie locale ensuite.
// Contenus indépendants par profil (fr, pt) : l'édition du jour, l'édition de la semaine et,
// pour fr seulement, la veille IA, publiés dans {profil}/edition/edition.json, {profil}/hebdo/hebdo.json
// et fr/ia/ia.json (voir FORMAT.md).
// Hors ligne, un seul exemplaire de chacun et pour le seul profil choisi : enregistrer() supprime
// les précédents, ceux de l'autre profil et ceux de l'ancienne organisation (caches "edition-AAAA-MM-JJ").

const CHEMINS = { jour: ["edition", "edition.json"], semaine: ["hebdo", "hebdo.json"], ia: ["ia", "ia.json"] };

// Vues proposées pour un profil : l'onglet IA n'existe que pour fr.
export function vuesDuProfil(profil) {
  return profil === "fr" ? ["jour", "semaine", "ia"] : ["jour", "semaine"];
}

// Première édition IA : avant cette date (incluse), l'onglet IA vide l'annonce.
const PREMIERE_IA = "2026-12-05";

export function avantPremiereIa(maintenant = new Date()) {
  const j = (n) => String(n).padStart(2, "0");
  const aujourdhui = `${maintenant.getFullYear()}-${j(maintenant.getMonth() + 1)}-${j(maintenant.getDate())}`;
  return aujourdhui <= PREMIERE_IA;
}

function contenu(cle, profil) {
  const [dossier, fichier] = CHEMINS[cle];
  return {
    url: new URL(`./${profil}/${dossier}/${fichier}`, location.href).href,
    prefixe: `${dossier}-`,
    nom: (date) => `${dossier}-${profil}-${date}`,
  };
}
const DELAI_RESEAU_MS = 8000;

async function depuisReseau(url) {
  const ctrl = new AbortController();
  const minuteur = setTimeout(() => ctrl.abort(), DELAI_RESEAU_MS);
  try {
    const rep = await fetch(url, { cache: "no-store", signal: ctrl.signal });
    if (!rep.ok) return null;
    return await rep.json();
  } catch {
    return null;
  } finally {
    clearTimeout(minuteur);
  }
}

async function depuisCache(url) {
  if (!("caches" in self)) return null;
  const rep = await caches.match(url);
  return rep ? rep.json() : null;
}

// Renvoie { donnees, source: "reseau" | "cache" } ou null si rien n'est disponible.
export async function charger(cle, profil) {
  const { url } = contenu(cle, profil);
  const enLigne = await depuisReseau(url);
  if (enLigne) return { donnees: enLigne, source: "reseau" };
  const locale = await depuisCache(url);
  return locale ? { donnees: locale, source: "cache" } : null;
}

// Toutes les images citées : blocs (y compris dans les blocs "suite"), éléments de duo,
// couvertures des sujets de la semaine, et les deux tailles des visuels dessinés.
function imagesDe(donnees) {
  const urls = new Set();
  const visiter = (bloc) => {
    if (!bloc || typeof bloc !== "object") return;
    if (Array.isArray(bloc.elements)) bloc.elements.forEach(visiter);
    if (Array.isArray(bloc.blocs)) bloc.blocs.forEach(visiter);
    for (const src of [bloc.src || bloc.url, bloc.src_large]) if (typeof src === "string" && src) urls.add(src);
  };
  visiter(donnees.une?.image);
  for (const r of [...(donnees.rubriques ?? []), ...(donnees.sujets ?? [])]) {
    visiter(r.couverture);
    (r.blocs ?? []).forEach(visiter);
  }
  return [...urls].flatMap((u) => {
    try {
      const url = new URL(u, location.href);
      return url.protocol === "https:" || url.origin === location.origin ? [url.href] : [];
    } catch {
      return [];
    }
  });
}

// Enregistre le contenu et ses images pour la lecture hors ligne. Renvoie le nombre d'images manquées.
export async function enregistrer(cle, profil, donnees) {
  if (!("caches" in self) || !donnees?.date) return 0;
  const { url, prefixe, nom: nommer } = contenu(cle, profil);
  const nom = nommer(donnees.date);
  const cache = await caches.open(nom);
  await cache.put(url, new Response(JSON.stringify(donnees), {
    headers: { "Content-Type": "application/json; charset=utf-8" },
  }));

  let manquees = 0;
  await Promise.all(imagesDe(donnees).map(async (img) => {
    try {
      if (await cache.match(img)) return;
      // CORS d'abord (Wikimedia et Our World in Data l'acceptent) pour vérifier le statut.
      // Repli no-cors : réponse opaque, statut invisible, gardée faute de mieux.
      let rep;
      try {
        rep = await fetch(img, { mode: "cors" });
      } catch {
        rep = await fetch(img, { mode: "no-cors" });
      }
      if (rep.type !== "opaque" && !rep.ok) throw new Error(String(rep.status));
      await cache.put(img, rep);
    } catch {
      manquees += 1;
    }
  }));

  const noms = await caches.keys();
  await Promise.all(noms.filter((n) => n.startsWith(prefixe) && n !== nom).map((n) => caches.delete(n)));
  return manquees;
}
