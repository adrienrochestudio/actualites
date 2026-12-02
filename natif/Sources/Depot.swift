import Foundation
import CryptoKit
import SwiftUI

/// Récupère les éditions publiées sur GitHub Pages et les garde sur l'appareil.
/// En ligne : {profil}/edition/edition.json, {profil}/hebdo/hebdo.json, et {profil}/ia/ia.json si le profil a une veille IA.
/// Sur l'appareil : Application Support/Actualites/{profil}/{edition,hebdo,ia}/ (fichier JSON + img/).
/// Un seul exemplaire de chaque, pour le seul profil choisi. L'édition s'affiche dès que son JSON est reçu,
/// les images arrivent ensuite : changer de langue ne fait attendre qu'un fichier de quelques dizaines de Ko.
/// Articles gardés : Application Support/Actualites/gardes/{profil}/ (gardes.json + img/), conservés d'une édition à l'autre.
/// Rubriques lues et réponses au quiz : UserDefaults, par contenu (jour, IA), profil et date (quiz gardés 30 jours).
@MainActor
final class Depot: ObservableObject {
    enum Etat: Equatable {
        case vide, chargement, aJour, horsLigne, rien
    }

    @Published private(set) var profil: Profil
    @Published private(set) var edition: Edition? {
        didSet { chargerEtats(.jour) }
    }
    @Published private(set) var semaine: Semaine?
    /// Veille IA de la semaine (profil fr seulement).
    @Published private(set) var ia: Edition? {
        didSet { chargerEtats(.ia) }
    }
    @Published private(set) var etat: Etat = .vide
    /// Vrai pendant une vérification réseau (le globe du logo accélère).
    @Published private(set) var enChargement = false
    /// Articles gardés du profil affiché, le plus récent en premier.
    @Published private(set) var gardes: [ArticleGarde] = []
    /// Rubriques lues et quiz de l'édition du jour, et de la veille IA : états séparés.
    @Published private(set) var suiviJour = EtatSuivi()
    @Published private(set) var suiviIA = EtatSuivi()
    /// Nombre d'images arrivées depuis le lancement : change à chaque image enregistrée, pour redessiner les vues.
    @Published private(set) var images = 0

    nonisolated static let base = URL(string: "https://adrienrochestudio.github.io/actualites/")!
    private static let cleProfil = "profil"
    private let agent = "ActualitesApp/1.0 (+https://github.com/adrienrochestudio/actualites)"
    private var derniereVerif = Date.distantPast
    private var chargements = 0

    private let racine: URL = FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask)[0]
        .appendingPathComponent("Actualites", isDirectory: true)

    private lazy var session: URLSession = {
        let c = URLSessionConfiguration.default
        c.requestCachePolicy = .reloadIgnoringLocalCacheData
        c.timeoutIntervalForRequest = 20
        c.httpAdditionalHeaders = ["User-Agent": agent]
        return URLSession(configuration: c)
    }()

    init() {
        let p = Profil(rawValue: UserDefaults.standard.string(forKey: Self.cleProfil) ?? "") ?? .fr
        profil = p
        // Ancienne organisation (un seul profil, sans sous-dossier) : supprimée au premier lancement.
        let fm = FileManager.default
        for ancien in ["edition", "hebdo", "edition-tmp", "hebdo-tmp"] {
            let u = racine.appendingPathComponent(ancien, isDirectory: true)
            if fm.fileExists(atPath: u.path) { try? fm.removeItem(at: u) }
        }
        edition = lire(Edition.self, p, "edition", "edition.json")
        semaine = lire(Semaine.self, p, "hebdo", "hebdo.json")
        ia = p.aVeilleIA ? lire(Edition.self, p, "ia", "ia.json") : nil
        gardes = lireGardes(p)
        if edition != nil || semaine != nil || ia != nil { etat = .horsLigne }
        // Les observateurs de propriété ne sont pas appelés dans init.
        chargerEtats(.jour)
        chargerEtats(.ia)
    }

    /// Change de langue : affiche ce qui est déjà enregistré pour ce profil, puis télécharge.
    /// Les dossiers de l'autre profil sont supprimés une fois le nouveau téléchargé (voir actualiser).
    func changerProfil(_ p: Profil) {
        guard p != profil else { return }
        UserDefaults.standard.set(p.rawValue, forKey: Self.cleProfil)
        withAnimation(.easeInOut(duration: 0.3)) {
            profil = p
            edition = lire(Edition.self, p, "edition", "edition.json")
            semaine = lire(Semaine.self, p, "hebdo", "hebdo.json")
            ia = p.aVeilleIA ? lire(Edition.self, p, "ia", "ia.json") : nil
            gardes = lireGardes(p)
            // Dans la même transaction : la page bascule directement sur le signe de chargement, sans état intermédiaire.
            etat = (edition == nil && semaine == nil) ? .chargement : .horsLigne
        }
        Task { await actualiser(force: true) }
    }

    /// Copie locale d'une image du profil affiché (nil si absente).
    func imageLocale(_ chemin: String) -> URL? {
        let nom = Self.nomLocal(chemin)
        for dossier in Self.dossiers {
            let u = dossierProfil(profil).appendingPathComponent(dossier).appendingPathComponent("img").appendingPathComponent(nom)
            if FileManager.default.fileExists(atPath: u.path) { return u }
        }
        let g = dossierGardes(profil).appendingPathComponent("img").appendingPathComponent(nom)
        return FileManager.default.fileExists(atPath: g.path) ? g : nil
    }

    // MARK: - Articles gardés

    func estGarde(_ a: Article, date: String) -> Bool {
        let id = ArticleGarde.cle(profil.rawValue, date, a)
        return gardes.contains { $0.id == id }
    }

    /// Enregistre l'article complet et copie ses images, pour qu'il reste lisible après le remplacement de l'édition.
    func garder(_ a: Article, _ p: Provenance) {
        guard !estGarde(a, date: p.date) else { return }
        let fm = FileManager.default
        let img = dossierGardes(profil).appendingPathComponent("img", isDirectory: true)
        try? fm.createDirectory(at: img, withIntermediateDirectories: true)
        for chemin in a.images {
            let dest = img.appendingPathComponent(Self.nomLocal(chemin))
            if fm.fileExists(atPath: dest.path) { continue }
            if let src = imageLocale(chemin) { try? fm.copyItem(at: src, to: dest) }
        }
        gardes.insert(ArticleGarde(article: a, date: p.date, date_texte: p.dateTexte, profil: profil.rawValue), at: 0)
        enregistrerGardes()
    }

    func retirer(_ a: Article, date: String) {
        retirer(id: ArticleGarde.cle(profil.rawValue, date, a))
    }

    /// Retire un article gardé et les images qu'aucun autre article gardé n'utilise.
    func retirer(id: String) {
        guard let i = gardes.firstIndex(where: { $0.id == id }) else { return }
        let ancien = gardes.remove(at: i)
        let encore = Set(gardes.flatMap { $0.article.images })
        let img = dossierGardes(profil).appendingPathComponent("img", isDirectory: true)
        for chemin in ancien.article.images where !encore.contains(chemin) {
            try? FileManager.default.removeItem(at: img.appendingPathComponent(Self.nomLocal(chemin)))
        }
        enregistrerGardes()
    }

    private func dossierGardes(_ p: Profil) -> URL {
        racine.appendingPathComponent("gardes", isDirectory: true).appendingPathComponent(p.rawValue, isDirectory: true)
    }

    private func lireGardes(_ p: Profil) -> [ArticleGarde] {
        let u = dossierGardes(p).appendingPathComponent("gardes.json")
        guard let data = try? Data(contentsOf: u) else { return [] }
        return (try? JSONDecoder().decode([ArticleGarde].self, from: data)) ?? []
    }

    private func enregistrerGardes() {
        let dossier = dossierGardes(profil)
        try? FileManager.default.createDirectory(at: dossier, withIntermediateDirectories: true)
        guard let data = try? JSONEncoder().encode(gardes) else { return }
        try? data.write(to: dossier.appendingPathComponent("gardes.json"), options: .atomic)
    }

    // MARK: - Rubriques lues et quiz (édition du jour, veille IA)

    /// État de lecture d'un contenu.
    func suivi(_ c: ContenuSuivi) -> EtatSuivi { c == .jour ? suiviJour : suiviIA }

    private func publication(_ c: ContenuSuivi) -> Edition? { c == .jour ? edition : ia }

    private func modifier(_ c: ContenuSuivi, _ changement: (inout EtatSuivi) -> Void) {
        if c == .jour { changement(&suiviJour) } else { changement(&suiviIA) }
    }

    /// "{profil}.{date}" du contenu affiché, à la suite du préfixe de clé (ContenuSuivi).
    private func cleDe(_ c: ContenuSuivi) -> String? {
        publication(c).map { "\(profil.rawValue).\($0.date)" }
    }

    func marquerLu(_ id: String, _ c: ContenuSuivi) {
        guard let cle = cleDe(c), !suivi(c).lus.contains(id) else { return }
        modifier(c) { $0.lus.insert(id) }
        UserDefaults.standard.set(Array(suivi(c).lus).sorted(), forKey: c.prefixeLus + cle)
    }

    func repondre(_ c: ContenuSuivi, _ question: Int, _ choix: Int) {
        let r = suivi(c).reponses
        guard let ed = publication(c), let cle = cleDe(c), r.indices.contains(question), r[question] < 0 else { return }
        modifier(c) { $0.reponses[question] = choix }
        enregistrerQuiz(ed, c, cle: cle)
        let h = lireHistoriqueQuiz(c)
        modifier(c) { $0.historique = h }
    }

    /// Enregistre les réponses du contenu affiché avec sa date en toutes lettres et son score.
    private func enregistrerQuiz(_ ed: Edition, _ c: ContenuSuivi, cle: String) {
        let questions = ed.quiz ?? []
        let r = suivi(c).reponses
        let justes = questions.indices.filter { r.indices.contains($0) && r[$0] == questions[$0].reponse }.count
        let s = ScoreQuiz(date: ed.date, reponses: r, date_texte: ed.date_texte, justes: justes, total: questions.count)
        UserDefaults.standard.set(s.dictionnaire, forKey: c.prefixeQuiz + cle)
    }

    /// Quiz terminés du profil affiché sur les 30 derniers jours, du plus récent au plus ancien.
    private func lireHistoriqueQuiz(_ c: ContenuSuivi) -> [ScoreQuiz] {
        let prefixe = "\(c.prefixeQuiz)\(profil.rawValue)."
        let limite = Self.limiteQuiz
        var liste: [ScoreQuiz] = []
        for (k, v) in UserDefaults.standard.dictionaryRepresentation() where k.hasPrefix(prefixe) {
            let date = String(k.dropFirst(prefixe.count))
            guard date >= limite, let d = v as? [String: Any], let s = ScoreQuiz(date: date, dictionnaire: d), s.termine else { continue }
            liste.append(s)
        }
        return liste.sorted { $0.date > $1.date }
    }

    /// Date ISO d'il y a 30 jours : les quiz plus anciens sont supprimés.
    private static var limiteQuiz: String {
        let f = DateFormatter()
        f.calendar = Calendar(identifier: .gregorian)
        f.locale = Locale(identifier: "en_US_POSIX")
        f.dateFormat = "yyyy-MM-dd"
        return f.string(from: Date().addingTimeInterval(-30 * 86_400))
    }

    /// Relit l'état du contenu affiché. Rubriques lues : celles des autres dates sont supprimées.
    /// Quiz : gardés 30 jours, pour l'historique des scores. Les clés du jour sont celles d'avant la veille IA
    /// ("lus." et "quiz.") : rien n'est perdu ; l'IA a ses propres clés ("lus-ia." et "quiz-ia.").
    private func chargerEtats(_ c: ContenuSuivi) {
        guard let ed = publication(c), let cle = cleDe(c) else {
            let h = lireHistoriqueQuiz(c)
            modifier(c) { $0 = EtatSuivi(lus: [], reponses: [], historique: h) }
            return
        }
        let d = UserDefaults.standard
        let lus = Set(d.stringArray(forKey: c.prefixeLus + cle) ?? [])
        let n = ed.quiz?.count ?? 0
        // Format actuel (dictionnaire), sinon ancien format (tableau d'Int) repris et réenregistré.
        var r: [Int] = []
        var ancien = false
        if let dict = d.dictionary(forKey: c.prefixeQuiz + cle), let s = ScoreQuiz(date: ed.date, dictionnaire: dict) {
            r = s.reponses
        } else if let a = d.array(forKey: c.prefixeQuiz + cle) as? [Int] {
            r = a
            ancien = true
        }
        if r.count < n { r += Array(repeating: -1, count: n - r.count) }
        let reponses = Array(r.prefix(n))
        modifier(c) {
            $0.lus = lus
            $0.reponses = reponses
        }
        if ancien { enregistrerQuiz(ed, c, cle: cle) }
        // Clés "{prefixe lus}{profil}.{date}" : autres dates du profil affiché, et dates plus anciennes de l'autre profil.
        // Clés "{prefixe quiz}{profil}.{date}" : dates de plus de 30 jours, tous profils.
        let limite = Self.limiteQuiz
        for k in d.dictionaryRepresentation().keys where k.hasPrefix(c.prefixeLus) || k.hasPrefix(c.prefixeQuiz) {
            let parties = k.split(separator: ".", maxSplits: 2).map(String.init)
            guard parties.count == 3, Profil(rawValue: parties[1]) != nil else { continue }
            let (p, date) = (parties[1], parties[2])
            if k.hasPrefix(c.prefixeQuiz) {
                if date < limite { d.removeObject(forKey: k) }
            } else if (p == profil.rawValue && date != ed.date) || (p != profil.rawValue && date < ed.date) {
                d.removeObject(forKey: k)
            }
        }
        let h = lireHistoriqueQuiz(c)
        modifier(c) { $0.historique = h }
    }

    /// À l'ouverture, au retour au premier plan, avec le bouton Actualiser (⌘R).
    /// `force` ignore le délai minimal de 10 min entre deux vérifications.
    func actualiser(force: Bool = false) async {
        if !force, Date().timeIntervalSince(derniereVerif) < 600 { return }
        derniereVerif = Date()
        let p = profil
        if edition == nil && semaine == nil && ia == nil { etat = .chargement }
        chargements += 1
        enChargement = true
        defer {
            chargements -= 1
            enChargement = chargements > 0
        }
        async let j: Edition? = recuperer(Edition.self, p, "edition", "edition.json")
        async let s: Semaine? = recuperer(Semaine.self, p, "hebdo", "hebdo.json")
        async let i: Edition? = recupererIA(p)
        let (nj, ns, ni) = await (j, s, i)
        guard p == profil else { return } // profil changé pendant le chargement : un autre appel s'en charge

        // Nouvelle édition : fondu. Même version : rien ne bouge.
        let jourChange = nj.map { $0.version != edition?.version } ?? false
        let semaineChange = ns.map { $0.version != semaine?.version } ?? false
        let iaChange = ni.map { $0.version != ia?.version } ?? false
        if jourChange || semaineChange || iaChange {
            withAnimation(.easeInOut(duration: 0.35)) {
                if jourChange { edition = nj }
                if semaineChange { semaine = ns }
                if iaChange { ia = ni }
            }
        }
        if nj != nil || ns != nil || ni != nil {
            etat = .aJour
            supprimerAutresProfils(que: p)
        } else {
            etat = (edition == nil && semaine == nil && ia == nil) ? .rien : .horsLigne
        }
    }

    /// Veille IA : demandée seulement pour un profil qui en a une (absente en ligne pour les autres).
    /// Pas encore publiée : nil, et la copie enregistrée reste affichée.
    private func recupererIA(_ p: Profil) async -> Edition? {
        guard p.aVeilleIA else { return nil }
        return await recuperer(Edition.self, p, "ia", "ia.json")
    }

    /// Dossiers d'un profil sur l'appareil, un par publication.
    private static let dossiers = ["edition", "hebdo", "ia"]

    private func dossierProfil(_ p: Profil) -> URL {
        racine.appendingPathComponent(p.rawValue, isDirectory: true)
    }

    /// On ne garde hors ligne que les éditions du profil choisi.
    /// Seuls les dossiers d'édition de l'autre profil sont supprimés : gardes/ reste intact.
    private func supprimerAutresProfils(que p: Profil) {
        let fm = FileManager.default
        for autre in Profil.allCases where autre != p {
            let u = dossierProfil(autre)
            guard fm.fileExists(atPath: u.path) else { continue }
            for dossier in Self.dossiers + ["edition-tmp", "hebdo-tmp"] {
                let d = u.appendingPathComponent(dossier, isDirectory: true)
                if fm.fileExists(atPath: d.path) { try? fm.removeItem(at: d) }
            }
            if let reste = try? fm.contentsOfDirectory(atPath: u.path), reste.allSatisfy({ $0.hasPrefix(".") }) {
                try? fm.removeItem(at: u)
            }
        }
    }

    private func lire<T: Decodable>(_ type: T.Type, _ p: Profil, _ dossier: String, _ fichier: String) -> T? {
        let u = dossierProfil(p).appendingPathComponent(dossier).appendingPathComponent(fichier)
        guard let data = try? Data(contentsOf: u) else { return nil }
        return try? JSONDecoder().decode(T.self, from: data)
    }

    /// Télécharge une publication et l'enregistre dès réception du JSON, pour l'afficher sans attendre les images.
    /// Les images manquantes sont ensuite téléchargées une à une (voir completerImages), et apparaissent au fil de l'eau.
    private func recuperer<T: Publication>(_ type: T.Type, _ p: Profil, _ dossier: String, _ fichier: String) async -> T? {
        do {
            let url = Self.base.appendingPathComponent(p.rawValue).appendingPathComponent(dossier).appendingPathComponent(fichier)
            let (data, rep) = try await session.data(from: url)
            guard (rep as? HTTPURLResponse)?.statusCode == 200 else { return nil }
            let nouvelle = try JSONDecoder().decode(T.self, from: data)
            let cible = dossierProfil(p).appendingPathComponent(dossier, isDirectory: true)
            if nouvelle.version != lire(T.self, p, dossier, fichier)?.version {
                try FileManager.default.createDirectory(at: cible.appendingPathComponent("img"), withIntermediateDirectories: true)
                try data.write(to: cible.appendingPathComponent(fichier), options: .atomic)
            }
            Task { await completerImages(nouvelle, p, dossier) }
            return nouvelle
        } catch {
            return nil
        }
    }

    /// Blocs dont les images sont en cours de téléchargement ("fr/edition"), pour ne pas les télécharger deux fois.
    private var enCours: Set<String> = []

    /// Télécharge les images manquantes d'une publication, quatre à la fois, puis retire celles des éditions précédentes.
    /// Chaque image arrivée incrémente `images`, ce qui redessine les vues qui l'attendaient.
    private func completerImages<T: Publication>(_ pub: T, _ p: Profil, _ dossier: String) async {
        let cle = "\(p.rawValue)/\(dossier)"
        guard !enCours.contains(cle) else { return }
        enCours.insert(cle)
        defer { enCours.remove(cle) }

        let fm = FileManager.default
        let img = dossierProfil(p).appendingPathComponent(dossier).appendingPathComponent("img", isDirectory: true)
        try? fm.createDirectory(at: img, withIntermediateDirectories: true)
        let attendus = Set(pub.images.map(Self.nomLocal))
        let manquants = pub.images.filter { !fm.fileExists(atPath: img.appendingPathComponent(Self.nomLocal($0)).path) }

        let session = session
        // Redessin au plus toutes les 0,5 s pendant le téléchargement, puis une fois à la fin.
        var dernierRedessin = Date.distantPast
        var enAttente = false
        await withTaskGroup(of: Bool.self) { groupe in
            var suivants = manquants.makeIterator()
            func lancer() {
                guard let chemin = suivants.next() else { return }
                groupe.addTask {
                    guard let url = URL(string: chemin, relativeTo: Self.base)?.absoluteURL,
                          let reponse = try? await session.data(from: url),
                          (reponse.1 as? HTTPURLResponse)?.statusCode == 200 else { return false }
                    return (try? reponse.0.write(to: img.appendingPathComponent(Self.nomLocal(chemin)), options: .atomic)) != nil
                }
            }
            for _ in 0..<4 { lancer() }
            for await ok in groupe {
                if ok && p == profil {
                    enAttente = true
                    if Date().timeIntervalSince(dernierRedessin) > 0.5 {
                        images += 1
                        dernierRedessin = Date()
                        enAttente = false
                    }
                }
                lancer()
            }
        }
        if enAttente && p == profil { images += 1 }

        // Images qui n'appartiennent plus à l'édition enregistrée : supprimées.
        guard lire(T.self, p, dossier, fichierDe(dossier))?.version == pub.version,
              let presents = try? fm.contentsOfDirectory(atPath: img.path) else { return }
        for nom in presents where !attendus.contains(nom) && !nom.hasPrefix(".") {
            try? fm.removeItem(at: img.appendingPathComponent(nom))
        }
    }

    private func fichierDe(_ dossier: String) -> String {
        switch dossier {
        case "hebdo": return "hebdo.json"
        case "ia": return "ia.json"
        default: return "edition.json"
        }
    }

    nonisolated static func nomLocal(_ chemin: String) -> String {
        let h = SHA256.hash(data: Data(chemin.utf8)).prefix(8).map { String(format: "%02x", $0) }.joined()
        let ext = (chemin.split(separator: "?").first.map { ($0 as NSString).pathExtension } ?? "").lowercased()
        return ext.isEmpty ? h : "\(h).\(ext)"
    }
}

/// Rubriques lues et réponses au quiz d'un contenu (édition du jour ou veille IA).
struct EtatSuivi: Equatable {
    /// Ancres des rubriques lues ("une", "r1"..., "breves", "quiz").
    var lus: Set<String> = []
    /// Réponses au quiz : index du choix fait, -1 si pas répondu.
    var reponses: [Int] = []
    /// Quiz terminés du profil affiché sur les 30 derniers jours, le plus récent en premier.
    var historique: [ScoreQuiz] = []
}
