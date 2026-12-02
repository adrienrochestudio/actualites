import Foundation

/// Profil de lecture = langue de l'interface et des éditions : fr (Adrien), pt (Ana, portugais du Brésil).
/// Publications : {profil}/edition/edition.json, {profil}/hebdo/hebdo.json, et fr/ia/ia.json pour le seul profil fr.
enum Profil: String, CaseIterable, Identifiable {
    case fr, pt
    var id: String { rawValue }
    var textes: Textes { self == .pt ? .pt : .fr }
    /// La veille IA est publiée en français seulement : l'onglet IA n'apparaît pas pour pt.
    var aVeilleIA: Bool { self == .fr }
}

/// Textes de l'interface, une table par profil (même contenu que textes.js de l'app web).
/// Le titre "Actualités" est le nom du journal : il ne se traduit pas.
struct Textes {
    let nomLangue: String
    let quotidien: String
    let hebdomadaire: String
    let ia: String
    let edition: String
    let langue: String
    let rubriques: String
    let actu: String
    /// Une de la veille IA.
    let aLaUne: String
    let enBref: String
    let aRetenir: String
    let source: String
    let sources: String
    let versionInteractive: String
    let carte: String
    let dossiersSemaine: String
    let lireDossier: String
    let lireLaSuite: String
    /// "{n}" est remplacé par le nombre de minutes.
    let dureeModele: String
    let replier: String
    let ouvrirLeDossier: String
    let replierLeDossier: String
    let actualiser: String
    let chargement: String
    /// "{date}" est remplacé par la date de l'édition.
    let piedJourModele: String
    let piedSemaine: String
    let videJour: String
    let videSemaine: String
    let videIA: String
    let rien: String
    let horsLigne: String
    let enregistrees: String
    let garder: String
    let garde: String
    let retirer: String
    let gardes: String
    let articlesGardes: String
    let aucunGarde: String
    let quiz: String
    let exact: String
    let non: String
    let fermer: String
    let scoresTrenteJours: String
    /// Mot entre deux nombres : "7 sur 11", "7 de 11".
    let sur: String

    func compte(_ n: Int, _ total: Int) -> String { "\(n) \(sur) \(total)" }

    func piedJour(_ date: String) -> String { piedJourModele.replacingOccurrences(of: "{date}", with: date) }

    /// "4 min de lecture".
    func dureeLecture(_ minutes: Int) -> String { dureeModele.replacingOccurrences(of: "{n}", with: "\(minutes)") }

    static let fr = Textes(
        nomLangue: "Français",
        quotidien: "Quotidien",
        hebdomadaire: "Hebdomadaire",
        ia: "IA",
        edition: "Édition",
        langue: "Langue",
        rubriques: "Rubriques",
        actu: "Actu",
        aLaUne: "À la une",
        enBref: "En bref",
        aRetenir: "À retenir",
        source: "Source : ",
        sources: "Sources : ",
        versionInteractive: "Version interactive",
        carte: "Carte : ",
        dossiersSemaine: "Dossiers de la semaine",
        lireDossier: "Lire le dossier",
        lireLaSuite: "Lire la suite",
        dureeModele: "{n} min de lecture",
        replier: "Replier",
        ouvrirLeDossier: "Ouvrir le dossier",
        replierLeDossier: "Replier le dossier",
        actualiser: "Actualiser",
        chargement: "Chargement de l'édition…",
        piedJourModele: "Rédigé par Claude à partir de sources publiques consultées le {date}.",
        piedSemaine: "Dossiers rédigés par Claude à partir de sources publiques, publiés chaque dimanche.",
        videJour: "Pas encore d'édition du jour sur cet appareil.",
        videSemaine: "Pas encore d'édition de la semaine sur cet appareil.",
        videIA: "Pas encore de veille IA sur cet appareil. Elle paraît le samedi.",
        rien: "Aucune édition enregistrée sur cet appareil. Ouvrir l'app une fois avec une connexion.",
        horsLigne: "Hors ligne : dernières éditions enregistrées.",
        enregistrees: "Éditions enregistrées pour la lecture hors ligne.",
        garder: "Garder",
        garde: "Gardé",
        retirer: "Retirer",
        gardes: "Gardés",
        articlesGardes: "Articles gardés",
        aucunGarde: "Aucun article gardé.",
        quiz: "Quiz",
        exact: "Exact.",
        non: "Non.",
        fermer: "Fermer",
        scoresTrenteJours: "Scores des 30 derniers jours",
        sur: "sur"
    )

    static let pt = Textes(
        nomLangue: "Português",
        quotidien: "Diário",
        hebdomadaire: "Semanal",
        ia: "IA",
        edition: "Edição",
        langue: "Idioma",
        rubriques: "Seções",
        actu: "Destaque",
        aLaUne: "Manchete",
        enBref: "Em resumo",
        aRetenir: "Para guardar",
        source: "Fonte: ",
        sources: "Fontes: ",
        versionInteractive: "Versão interativa",
        carte: "Mapa: ",
        dossiersSemaine: "Dossiês da semana",
        lireDossier: "Ler o dossiê",
        lireLaSuite: "Continuar lendo",
        dureeModele: "{n} min de leitura",
        replier: "Recolher",
        ouvrirLeDossier: "Abrir o dossiê",
        replierLeDossier: "Recolher o dossiê",
        actualiser: "Atualizar",
        chargement: "Carregando a edição…",
        piedJourModele: "Escrito por Claude a partir de fontes públicas consultadas em {date}.",
        piedSemaine: "Dossiês escritos por Claude a partir de fontes públicas, publicados todo domingo.",
        videJour: "Ainda não há edição do dia neste aparelho.",
        videSemaine: "Ainda não há edição da semana neste aparelho.",
        videIA: "Ainda não há panorama de IA neste aparelho. Ele sai aos sábados.",
        rien: "Nenhuma edição salva neste aparelho. Abra o app uma vez com conexão.",
        horsLigne: "Sem conexão: últimas edições salvas.",
        enregistrees: "Edições salvas para leitura sem conexão.",
        garder: "Guardar",
        garde: "Guardado",
        retirer: "Remover",
        gardes: "Guardados",
        articlesGardes: "Artigos guardados",
        aucunGarde: "Nenhum artigo guardado.",
        quiz: "Quiz",
        exact: "Certo.",
        non: "Não.",
        fermer: "Fechar",
        scoresTrenteJours: "Pontuação dos últimos 30 dias",
        sur: "de"
    )
}
