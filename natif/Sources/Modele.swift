import Foundation

// Schémas de edition.json, hebdo.json et ia.json : contrat dans FORMAT.md. Les champs inconnus sont ignorés.
// Publiés par profil : {profil}/edition/edition.json, {profil}/hebdo/hebdo.json, et fr/ia/ia.json (profil fr seulement).
// Lecture tolérante : un bloc, une rubrique ou une question d'un format inattendu est ignoré,
// au lieu de rendre toute l'édition illisible (l'app restait alors bloquée sur l'édition précédente).
// Ce fichier n'utilise que Foundation : il est compilé aussi sous Linux pour le contrôle (Controle/main.swift).

/// Élément ignoré : fait avancer la lecture d'un tableau après un élément illisible.
private struct Ignore: Decodable {
    init(from decoder: Decoder) throws {}
}

/// Texte d'une liste : chaîne simple, ou objet dont seul "texte" sert ({"texte", "valeur", "accent"} des barres).
private struct TexteSouple: Decodable {
    let texte: String?
    init(from decoder: Decoder) throws {
        let c = try decoder.singleValueContainer()
        if let s = try? c.decode(String.self) { texte = s; return }
        struct Objet: Decodable { let texte: String? }
        texte = (try? c.decode(Objet.self))?.texte
    }
}

extension KeyedDecodingContainer {
    /// Tableau dont les éléments illisibles sont ignorés ; nil si la clé manque ou n'est pas un tableau.
    func tolerant<T: Decodable>(_ type: [T].Type, _ cle: Key) -> [T]? {
        guard var u = try? nestedUnkeyedContainer(forKey: cle) else { return nil }
        var liste: [T] = []
        while !u.isAtEnd {
            if let v = try? u.decode(T.self) {
                liste.append(v)
            } else if (try? u.decode(Ignore.self)) == nil {
                break
            }
        }
        return liste
    }

    /// Liste de textes : chaînes, ou objets réduits à leur "texte".
    func textes(_ cle: Key) -> [String]? {
        tolerant([TexteSouple].self, cle)?.compactMap(\.texte)
    }

    /// Valeur facultative : absente ou d'un autre type, elle vaut nil.
    func souple<T: Decodable>(_ type: T.Type, _ cle: Key) -> T? {
        (try? decodeIfPresent(type, forKey: cle)) ?? nil
    }
}

struct Source: Codable, Hashable {
    let titre: String
    let url: String
}

struct Une: Codable {
    /// Titre de la une (veille IA seulement).
    let titre: String?
    let texte: String
    /// Portrait, logo ou photo d'une personne ou d'une organisation citée (facultatif).
    let image: Element?
    let sources: [Source]?

    init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        titre = c.souple(String.self, .titre)
        texte = try c.decode(String.self, forKey: .texte)
        image = c.souple(Element.self, .image)
        sources = c.tolerant([Source].self, .sources)
    }
}

/// Étape d'un ancien schéma en boîtes et flèches (articles gardés avant le dessin des schémas en PNG).
struct Etape: Codable, Hashable {
    let boite: String?
    let fleche: String?
}

/// Pas d'un bloc "etapes" : titre court et détail.
struct Pas: Codable, Hashable {
    let titre: String
    let detail: String?

    init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        titre = try c.decode(String.self, forKey: .titre)
        detail = c.souple(String.self, .detail)
    }
}

/// Image, carte ou élément de duo.
struct Element: Codable, Hashable {
    let type: String?
    let url: String?
    let src: String?
    let largeur: Double?
    let legende: String?
    let lien: String?
    let credit: Source?
    let ville: String?
    let nature: String?

    var estCarte: Bool { type == "carte" }
    /// Chemin publié : copie du site (src) en priorité, sinon image libre externe (url).
    var chemin: String? { src ?? url }
    /// Graphique ou photo de paysage : toute la largeur. Portrait : petit.
    var estLarge: Bool { !estCarte && (largeur ?? 552) >= 500 }
    /// Mini-carte ou carte de lieu : toute la largeur de la colonne.
    var estPlan: Bool { estCarte || nature == "carte_lieu" }
    /// Portrait ou logo : nature déclarée, ou image étroite (largeur <= 400).
    var estPortrait: Bool {
        if estPlan { return false }
        if nature == "portrait" || nature == "logo" { return true }
        return !estLarge && (largeur ?? 552) <= 400
    }
}

struct Bloc: Codable, Hashable {
    /// Visuels de données dessinés en PNG à la publication : titre, image (src, src_large), légende et sources.
    static let visuels: Set<String> = [
        "courbe", "barres", "ecart", "cascade", "points", "echelle", "surfaces", "empile",
        "chronologie", "carte", "choroplethe", "schema",
    ]

    /// Types que VueBloc affiche (FORMAT.md). Un autre type n'est pas affiché par l'app :
    /// le contrôle (Controle/main.swift) et outils/verifier_app.py échouent s'il apparaît.
    static let typesAffiches: Set<String> = [
        "p", "sous_titre", "liste", "etapes", "suite", "image", "duo",
        "courbe", "barres", "ecart", "cascade", "points", "echelle", "surfaces", "empile",
        "chronologie", "carte", "choroplethe", "schema",
    ]

    let type: String
    let texte: String?
    /// Titre d'un visuel, d'un bloc etapes ou d'une suite.
    let titre: String?
    let items: [String]?
    let elements: [Element]?
    /// Ancien schéma en boîtes et flèches.
    let etapes: [Etape]?
    /// Bloc "etapes".
    let pas: [Pas]?
    /// Bloc "suite" : blocs repliés derrière « Lire la suite ».
    let blocs: [Bloc]?
    let minutes: Int?
    let legende: String?
    let url: String?
    let src: String?
    /// PNG grand écran d'un visuel (affiché à 680 pt de large au plus).
    let src_large: String?
    /// Hauteur / largeur du PNG src_large ; ratio_tel : du PNG src.
    let ratio: Double?
    let ratio_tel: Double?
    let largeur: Double?
    let lien: String?
    let credit: Source?
    let sources: [Source]?
    let ville: String?
    let nature: String?

    var estVisuel: Bool { Bloc.visuels.contains(type) }

    var commeElement: Element {
        Element(type: type, url: url, src: src, largeur: largeur, legende: legende, lien: lien, credit: credit, ville: ville, nature: nature)
    }

    /// Image d'un visuel sur grand écran : src_large, sinon src.
    var cheminVisuel: String? { src_large ?? src }

    /// Images à télécharger pour ce bloc, blocs repliés compris. Visuel : la seule image affichée sur Mac.
    var images: [String] {
        switch type {
        case "duo": return (elements ?? []).compactMap(\.chemin)
        case "suite": return (blocs ?? []).flatMap(\.images)
        case "image": return commeElement.chemin.map { [$0] } ?? []
        default: return estVisuel ? (cheminVisuel.map { [$0] } ?? []) : []
        }
    }

    /// Ce bloc puis tous ceux qu'il contient (suite), dans l'ordre de lecture.
    var tousLesBlocs: [Bloc] { [self] + (blocs ?? []).flatMap(\.tousLesBlocs) }

    init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        type = try c.decode(String.self, forKey: .type)
        texte = c.souple(String.self, .texte)
        titre = c.souple(String.self, .titre)
        items = c.textes(.items)
        elements = c.tolerant([Element].self, .elements)
        etapes = c.tolerant([Etape].self, .etapes)
        pas = c.tolerant([Pas].self, .pas)
        blocs = c.tolerant([Bloc].self, .blocs)
        minutes = c.souple(Int.self, .minutes)
        legende = c.souple(String.self, .legende)
        url = c.souple(String.self, .url)
        src = c.souple(String.self, .src)
        src_large = c.souple(String.self, .src_large)
        ratio = c.souple(Double.self, .ratio)
        ratio_tel = c.souple(Double.self, .ratio_tel)
        largeur = c.souple(Double.self, .largeur)
        lien = c.souple(String.self, .lien)
        credit = c.souple(Source.self, .credit)
        sources = c.tolerant([Source].self, .sources)
        ville = c.souple(String.self, .ville)
        nature = c.souple(String.self, .nature)
    }
}

/// Rubrique du jour, dossier de la semaine ou rubrique de la veille IA.
/// chapo : dossiers et IA ; couverture : dossiers ; minutes : IA ; a_retenir : anciennes éditions seulement.
struct Article: Codable, Hashable, Identifiable {
    let etiquette: String
    let titre: String
    let chapo: String?
    let minutes: Int?
    let couverture: Element?
    let blocs: [Bloc]
    let a_retenir: String?
    let sources: [Source]?
    let note_sources: String?
    var id: String { etiquette + titre }

    init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        etiquette = try c.decode(String.self, forKey: .etiquette)
        titre = try c.decode(String.self, forKey: .titre)
        chapo = c.souple(String.self, .chapo)
        minutes = c.souple(Int.self, .minutes)
        couverture = c.souple(Element.self, .couverture)
        blocs = c.tolerant([Bloc].self, .blocs) ?? []
        a_retenir = c.souple(String.self, .a_retenir)
        sources = c.tolerant([Source].self, .sources)
        note_sources = c.souple(String.self, .note_sources)
    }

    /// Rubrique "Le chiffre du jour" : son titre est le chiffre lui-même.
    var estChiffreDuJour: Bool {
        let e = etiquette.trimmingCharacters(in: .whitespacesAndNewlines).lowercased()
        return ["le chiffre du jour", "o número do dia", "le chiffre", "o número"].contains(e)
    }

    var images: [String] {
        (couverture?.chemin.map { [$0] } ?? []) + blocs.flatMap(\.images)
    }
}

struct Breve: Codable, Hashable, Identifiable {
    let rubrique: String
    let items: [String]
    let sources: [Source]?
    var id: String { rubrique }

    init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        rubrique = try c.decode(String.self, forKey: .rubrique)
        items = c.textes(.items) ?? []
        sources = c.tolerant([Source].self, .sources)
    }
}

/// Question du quiz de fin d'édition ; `reponse` est l'index (à partir de 0) du bon choix.
struct Question: Codable, Hashable {
    let question: String
    let choix: [String]
    let reponse: Int
    let explication: String?
}

/// Édition du jour (edition.json) ou veille IA de la semaine (ia.json : même schéma, avec semaine_texte).
struct Edition: Codable {
    let date: String
    let publie: String?
    let langue: String?
    let date_texte: String
    /// Veille IA : "Semaine du 28 novembre au 4 décembre 2026".
    let semaine_texte: String?
    let une: Une?
    let rubriques: [Article]
    let breves: [Breve]?
    let quiz: [Question]?

    init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        date = try c.decode(String.self, forKey: .date)
        publie = c.souple(String.self, .publie)
        langue = c.souple(String.self, .langue)
        date_texte = try c.decode(String.self, forKey: .date_texte)
        semaine_texte = c.souple(String.self, .semaine_texte)
        une = c.souple(Une.self, .une)
        rubriques = c.tolerant([Article].self, .rubriques) ?? []
        breves = c.tolerant([Breve].self, .breves)
        quiz = c.tolerant([Question].self, .quiz)?.filter { $0.choix.indices.contains($0.reponse) }
    }
}

struct Semaine: Codable {
    let date: String
    let publie: String?
    let langue: String?
    let date_texte: String
    let date_texte_semaine: String?
    let sujets: [Article]

    init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        date = try c.decode(String.self, forKey: .date)
        publie = c.souple(String.self, .publie)
        langue = c.souple(String.self, .langue)
        date_texte = try c.decode(String.self, forKey: .date_texte)
        date_texte_semaine = c.souple(String.self, .date_texte_semaine)
        sujets = c.tolerant([Article].self, .sujets) ?? []
    }
}

/// Ce que l'app sait télécharger et garder : l'édition du jour, celle de la semaine, la veille IA.
protocol Publication: Codable {
    var date: String { get }
    var publie: String? { get }
    var images: [String] { get }
}

extension Publication {
    /// Identifie une publication : date et horodatage de publication (une édition corrigée le même jour compte comme nouvelle).
    var version: String { date + "|" + (publie ?? "") }
}

extension Edition: Publication {
    var images: [String] { Array(Set(rubriques.flatMap(\.images) + (une?.image?.chemin.map { [$0] } ?? []))) }
}

extension Semaine: Publication {
    var images: [String] { Array(Set(sujets.flatMap(\.images))) }
}

/// Édition d'où vient un article : date ISO et date en toutes lettres.
struct Provenance: Hashable {
    let date: String
    let dateTexte: String
}

/// Article gardé par le lecteur : enregistré complet, avec la date de son édition et le profil,
/// dans Application Support/Actualites/gardes/{profil}/gardes.json.
struct ArticleGarde: Codable, Hashable, Identifiable {
    let article: Article
    let date: String
    let date_texte: String
    let profil: String
    var id: String { Self.cle(profil, date, article) }

    static func cle(_ profil: String, _ date: String, _ article: Article) -> String {
        profil + "|" + date + "|" + article.id
    }

    /// "27 octobre 2026" : date en toutes lettres sans le jour de la semaine.
    var dateCourte: String { sansJourSemaine(date_texte) }
}

/// "mardi 27 octobre 2026" devient "27 octobre 2026" (et "terça-feira, 27 de outubro de 2026", "27 de outubro de 2026").
func sansJourSemaine(_ dateTexte: String) -> String {
    guard let i = dateTexte.firstIndex(where: \.isNumber) else { return dateTexte }
    return String(dateTexte[i...])
}

/// Contenu dont l'app garde l'état de lecture (rubriques lues, quiz) : édition du jour ou veille IA.
/// Clés UserDefaults distinctes : "lus.{profil}.{date}" et "quiz.{profil}.{date}" pour le jour (clés d'origine,
/// reprises telles quelles), "lus-ia.{profil}.{date}" et "quiz-ia.{profil}.{date}" pour l'IA.
enum ContenuSuivi: String, CaseIterable {
    case jour, ia

    var prefixeLus: String { self == .jour ? "lus." : "lus-ia." }
    var prefixeQuiz: String { self == .jour ? "quiz." : "quiz-ia." }
}

/// Quiz d'une date, gardé 30 jours dans UserDefaults (clés : voir ContenuSuivi).
/// `reponses` : index du choix fait par question, -1 si pas répondu ; `justes` et `total` calculés avec les bonnes réponses.
struct ScoreQuiz: Hashable, Identifiable {
    let date: String
    var reponses: [Int]
    var date_texte: String
    var justes: Int
    var total: Int
    var id: String { date }

    var termine: Bool { total > 0 && reponses.count >= total && !reponses.prefix(total).contains(-1) }

    init(date: String, reponses: [Int], date_texte: String, justes: Int, total: Int) {
        self.date = date
        self.reponses = reponses
        self.date_texte = date_texte
        self.justes = justes
        self.total = total
    }

    /// Relit le dictionnaire enregistré ; nil si la valeur a une autre forme.
    init?(date: String, dictionnaire d: [String: Any]) {
        guard let r = d["reponses"] as? [Int] else { return nil }
        self.init(date: date, reponses: r, date_texte: d["date_texte"] as? String ?? "",
                  justes: d["justes"] as? Int ?? 0, total: d["total"] as? Int ?? 0)
    }

    var dictionnaire: [String: Any] {
        ["reponses": reponses, "date_texte": date_texte, "justes": justes, "total": total]
    }
}
