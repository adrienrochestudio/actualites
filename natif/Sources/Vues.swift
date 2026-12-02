import SwiftUI
#if os(macOS)
import AppKit
typealias ImagePlateforme = NSImage
func chargerImage(_ url: URL) -> ImagePlateforme? { CacheImages.image(url) { NSImage(contentsOf: $0) } }
func vueImage(_ i: ImagePlateforme) -> Image { Image(nsImage: i) }
/// Largeur et hauteur du fichier en pixels (la taille en points d'une NSImage dépend de la résolution inscrite dans le PNG).
func pixels(_ i: ImagePlateforme) -> CGSize {
    guard let r = i.representations.first, r.pixelsWide > 0, r.pixelsHigh > 0 else { return i.size }
    return CGSize(width: r.pixelsWide, height: r.pixelsHigh)
}
#else
import UIKit
typealias ImagePlateforme = UIImage
func chargerImage(_ url: URL) -> ImagePlateforme? { CacheImages.image(url) { UIImage(contentsOfFile: $0.path) } }
func vueImage(_ i: ImagePlateforme) -> Image { Image(uiImage: i) }
func pixels(_ i: ImagePlateforme) -> CGSize { CGSize(width: i.size.width * i.scale, height: i.size.height * i.scale) }
#endif

/// Images déjà lues, pour ne pas relire le disque à chaque redessin. Clé : chemin et date de modification
/// (une image remplacée sous le même nom par une nouvelle édition est relue).
enum CacheImages {
    private static let cache: NSCache<NSString, ImagePlateforme> = {
        let c = NSCache<NSString, ImagePlateforme>()
        c.countLimit = 150
        return c
    }()

    static func image(_ url: URL, lire: (URL) -> ImagePlateforme?) -> ImagePlateforme? {
        let date = (try? url.resourceValues(forKeys: [.contentModificationDateKey]))?.contentModificationDate?.timeIntervalSince1970 ?? 0
        let cle = "\(url.path)|\(date)" as NSString
        if let i = cache.object(forKey: cle) { return i }
        guard let i = lire(url) else { return nil }
        cache.setObject(i, forKey: cle)
        return i
    }
}

// Référence : apps de quotidiens de qualité (NYT, The Economist, FT), mêmes règles que styles.css :
// titres en graisse moyenne et coupe display, séparation par l'espace plutôt que par des filets.
// Coupes statiques de Source Serif 4 embarquées : Texte (taille optique 20), Titre (48), Manchette (60).
enum Style {
    static let encre = Color(red: 0x12 / 255, green: 0x12 / 255, blue: 0x12 / 255)
    static let note = Color(red: 0x66 / 255, green: 0x66 / 255, blue: 0x66 / 255)
    static let marque = Color(red: 0x6b / 255, green: 0x1d / 255, blue: 0x2a / 255)
    static let fond = Color.white
    /// Fond grisé des encarts : l'Actu, le chiffre du jour, le quiz.
    static let fondEncart = Color(red: 0xf3 / 255, green: 0xf2 / 255, blue: 0xef / 255)
    /// Marges latérales de la lecture sur grand écran : le texte prend le reste de la largeur.
    static let marge: CGFloat = 64
    /// Largeur maximale des images larges, cartes et graphiques (taille des PNG publiés, pas d'agrandissement flou).
    static let large: CGFloat = 1100
    /// Largeur des légendes dans la vue agrandie.
    static let colonne: CGFloat = 680
    /// Largeur maximale d'un visuel de données (PNG src_large de 1 360 px, affiché en Retina).
    static let visuel: CGFloat = 680
    /// En dessous de cette largeur de colonne, un visuel prend son PNG téléphone (src).
    static let colonneEtroite: CGFloat = 600
    static func serif(_ taille: CGFloat, gras: Bool = false, italique: Bool = false) -> Font {
        .custom(gras ? "ActualitesTexte-Semibold" : (italique ? "ActualitesTexte-Italic" : "ActualitesTexte-Regular"), size: taille)
    }
    static func titre(_ taille: CGFloat = 26) -> Font { .custom("ActualitesTitre-Medium", size: taille) }
    static func manchette() -> Font { .custom("ActualitesManchette-Semibold", size: 54) }
    static func sousTitre() -> Font { serif(17, gras: true) }
    /// Titre d'un visuel de données, au-dessus de l'image.
    static func titreFigure() -> Font { serif(16, gras: true) }
    static func texte() -> Font { serif(16) }
    static func petit(italique: Bool = false) -> Font { serif(13, italique: italique) }
}

// Ouverture d'une image en grand, fournie par Journal.
private struct CleZoom: EnvironmentKey { static let defaultValue: (Element) -> Void = { _ in } }
extension EnvironmentValues {
    var zoom: (Element) -> Void {
        get { self[CleZoom.self] }
        set { self[CleZoom.self] = newValue }
    }
}

private struct CleTextes: EnvironmentKey { static let defaultValue = Textes.fr }
extension EnvironmentValues {
    /// Textes de l'interface dans la langue du profil choisi.
    var textes: Textes {
        get { self[CleTextes.self] }
        set { self[CleTextes.self] = newValue }
    }
}

private struct CleGrandEcran: EnvironmentKey { static let defaultValue = false }
extension EnvironmentValues {
    /// Fenêtre d'au moins 960 pt : texte plus grand, graphiques larges débordant de la colonne, comme l'app web.
    var grandEcran: Bool {
        get { self[CleGrandEcran.self] }
        set { self[CleGrandEcran.self] = newValue }
    }
}

private struct CleLargeurColonne: EnvironmentKey { static let defaultValue: CGFloat = 1000 }
extension EnvironmentValues {
    /// Largeur de la colonne de lecture (pt) : choix entre les PNG src et src_large des visuels.
    var largeurColonne: CGFloat {
        get { self[CleLargeurColonne.self] }
        set { self[CleLargeurColonne.self] = newValue }
    }
}

extension View {
    /// Encart sur fond grisé, angles droits, sans bordure ni ombre, sur toute la largeur de la colonne.
    func encart() -> some View {
        self
            .padding(.horizontal, 24)
            .padding(.vertical, 26)
            .frame(maxWidth: .infinity, alignment: .leading)
            .background(Style.fondEncart)
    }
}

struct NomRubrique: View {
    let t: String
    var body: some View { Text(t).font(Style.serif(14, gras: true)).foregroundStyle(Style.marque) }
}

struct Filet: View {
    var body: some View { Rectangle().fill(Style.encre).frame(height: 1) }
}

struct Note: View {
    let contenu: AttributedString
    var italique = false
    init(_ t: String, italique: Bool = false) { contenu = AttributedString(t); self.italique = italique }
    init(attribue: AttributedString, italique: Bool = false) { contenu = attribue; self.italique = italique }
    var body: some View {
        Text(contenu).font(Style.petit(italique: italique)).foregroundStyle(Style.note).lineSpacing(3).tint(Style.note)
            .fixedSize(horizontal: false, vertical: true)
    }
}

struct Paragraphe: View {
    let t: String
    var taille: CGFloat = 16
    var italique = false
    var gras = false
    var body: some View {
        Text(t).font(Style.serif(taille, gras: gras, italique: italique)).foregroundStyle(Style.encre).lineSpacing(taille * 0.4)
            .fixedSize(horizontal: false, vertical: true)
            .textSelection(.enabled)
    }
}

func lien(_ s: Source, texte: String? = nil) -> AttributedString {
    var a = AttributedString(texte ?? s.titre)
    a.link = URL(string: s.url)
    a.underlineStyle = .single
    return a
}

func ligneSources(_ toutes: [Source]?, _ t: Textes, apres: String? = nil) -> AttributedString? {
    // Un média n'apparaît qu'une fois, sous son nom court (lien vers le premier article cité).
    var vus = Set<String>()
    let sources = (toutes ?? []).filter { s in
        let nom = s.titre.trimmingCharacters(in: .whitespaces).lowercased()
        return !nom.isEmpty && vus.insert(nom).inserted
    }
    guard !sources.isEmpty else { return nil }
    var r = AttributedString(sources.count == 1 ? t.source : t.sources)
    for (i, s) in sources.enumerated() {
        if i > 0 { r += AttributedString(", ") }
        r += lien(s)
    }
    if let apres, !apres.isEmpty { r += AttributedString(". \(apres)") }
    return r
}

func legende(_ e: Element, _ t: Textes) -> AttributedString? {
    var r = AttributedString(e.legende ?? "")
    if let l = e.lien {
        if !r.characters.isEmpty { r += AttributedString(" ") }
        r += lien(Source(titre: "", url: l), texte: t.versionInteractive) + AttributedString(".")
    }
    if let c = e.credit {
        if !r.characters.isEmpty { r += AttributedString(" ") }
        r += lien(c) + AttributedString(".")
    }
    return r.characters.isEmpty ? nil : r
}

/// Image enregistrée sur l'appareil, ou rien si elle manque.
struct ImageLocale: View {
    @EnvironmentObject var depot: Depot
    let chemin: String?
    var remplir = false
    var body: some View {
        if let chemin, let url = depot.imageLocale(chemin), let img = chargerImage(url) {
            vueImage(img).resizable().aspectRatio(contentMode: remplir ? .fill : .fit)
        }
    }
}

struct Figure: View {
    @EnvironmentObject var depot: Depot
    @Environment(\.zoom) var zoom
    @Environment(\.textes) var t
    let element: Element

    var body: some View {
        if let chemin = element.chemin, depot.imageLocale(chemin) != nil {
            VStack(alignment: .leading, spacing: 7) {
                ImageLocale(chemin: chemin)
                    .frame(maxWidth: largeurMax, alignment: .leading)
                    .overlay(element.estCarte ? Rectangle().stroke(Color(white: 0.9), lineWidth: 1) : nil)
                    .contentShape(Rectangle())
                    .onTapGesture { zoom(element) }
                    .accessibilityLabel(element.estCarte ? "\(t.carte)\(element.ville ?? "")" : (element.legende ?? ""))
                    .accessibilityAddTraits(.isButton)
                if let l = legende(element, t) { Note(attribue: l, italique: true) }
            }
            .padding(.vertical, 6)
        }
    }

    @Environment(\.grandEcran) var grandEcran

    private var largeurMax: CGFloat? {
        if element.estPlan { return Style.large }
        if element.estPortrait { return Figure.largeurPortrait(grandEcran) }
        return element.estLarge ? Style.large : (grandEcran ? 420 : 360)
    }

    /// Largeur maximale d'un portrait ou d'un logo.
    static func largeurPortrait(_ grandEcran: Bool) -> CGFloat { grandEcran ? 200 : 170 }
}

/// Visuel de données dessiné à la publication : titre en texte, image (place réservée par le ratio
/// avant son arrivée), légende et sources en note. Un clic l'agrandit. Sans image publiée, rien n'est affiché.
struct VueVisuel: View {
    @EnvironmentObject var depot: Depot
    @Environment(\.zoom) var zoom
    @Environment(\.textes) var t
    @Environment(\.largeurColonne) var colonne
    let b: Bloc

    /// PNG téléphone (src) sur colonne étroite, grand écran (src_large) sinon ; l'autre s'il est seul enregistré.
    private var chemins: [String] {
        (colonne < Style.colonneEtroite ? [b.src, b.src_large] : [b.src_large, b.src]).compactMap { $0 }
    }

    private var enregistre: (chemin: String, image: ImagePlateforme)? {
        for c in chemins {
            if let u = depot.imageLocale(c), let i = chargerImage(u) { return (c, i) }
        }
        return nil
    }

    var body: some View {
        let local = enregistre
        let ratio = ratioAffiche(local)
        if !chemins.isEmpty, local != nil || ratio != nil {
            VStack(alignment: .leading, spacing: 8) {
                if let titre = b.titre, !titre.isEmpty {
                    Text(titre).font(Style.titreFigure()).foregroundStyle(Style.encre)
                        .fixedSize(horizontal: false, vertical: true)
                        .accessibilityAddTraits(.isHeader)
                }
                image(local, ratio: ratio ?? 0.6)
                if let l = legende(element(local?.chemin), t) { Note(attribue: l, italique: true) }
                if let s = ligneSources(b.sources, t) { Note(attribue: s) }
            }
            .padding(.vertical, 6)
        }
    }

    /// Hauteur / largeur : celle du fichier enregistré, sinon celle publiée pour le PNG attendu.
    private func ratioAffiche(_ local: (chemin: String, image: ImagePlateforme)?) -> Double? {
        if let i = local?.image {
            let p = pixels(i)
            if p.width > 0 { return Double(p.height / p.width) }
        }
        let r = colonne < Style.colonneEtroite ? (b.ratio_tel ?? b.ratio) : (b.ratio ?? b.ratio_tel)
        return r.flatMap { $0 > 0 ? $0 : nil }
    }

    @ViewBuilder
    private func image(_ local: (chemin: String, image: ImagePlateforme)?, ratio: Double) -> some View {
        if let local {
            // Jamais au-delà de la taille du fichier (affiché en Retina : 2 pixels par point).
            let largeur = min(Style.visuel, pixels(local.image).width / 2)
            vueImage(local.image).resizable().aspectRatio(contentMode: .fit)
                .frame(maxWidth: largeur, alignment: .leading)
                .overlay(b.ville != nil ? Rectangle().stroke(Color(white: 0.9), lineWidth: 1) : nil)
                .contentShape(Rectangle())
                .onTapGesture { zoom(element(local.chemin)) }
                .accessibilityLabel(b.titre ?? b.legende ?? "")
                .accessibilityAddTraits(.isButton)
        } else {
            // Image pas encore arrivée : place réservée, pour que la page ne saute pas à son arrivée.
            Rectangle().fill(Style.fondEncart)
                .aspectRatio(CGFloat(1 / ratio), contentMode: .fit)
                .frame(maxWidth: Style.visuel, alignment: .leading)
        }
    }

    /// Élément passé à la vue agrandie : image enregistrée, légende, lien interactif et crédit.
    private func element(_ chemin: String?) -> Element {
        Element(type: "image", url: nil, src: chemin ?? b.cheminVisuel, largeur: 1100, legende: b.legende,
                lien: b.lien, credit: b.credit, ville: nil, nature: "donnees")
    }
}

/// Mécanisme en étapes : liste numérotée, titre court en gras puis détail.
struct VueEtapes: View {
    let b: Bloc

    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            if let titre = b.titre, !titre.isEmpty {
                Text(titre).font(Style.sousTitre()).foregroundStyle(Style.encre).padding(.top, 10)
                    .fixedSize(horizontal: false, vertical: true)
            }
            ForEach(Array((b.pas ?? []).enumerated()), id: \.offset) { i, p in
                HStack(alignment: .firstTextBaseline, spacing: 12) {
                    Text("\(i + 1).").font(Style.serif(16, gras: true)).foregroundStyle(Style.marque)
                        .frame(minWidth: 22, alignment: .trailing)
                    VStack(alignment: .leading, spacing: 4) {
                        Paragraphe(t: p.titre, gras: true)
                        if let d = p.detail, !d.isEmpty { Paragraphe(t: d) }
                    }
                }
            }
        }
        .padding(.vertical, 4)
    }
}

/// Approfondissement replié : bouton « Lire la suite », puis les blocs dépliés.
struct VueSuite: View {
    @Environment(\.textes) var t
    let b: Bloc
    @State private var ouverte = false

    private var libelle: String {
        if ouverte { return t.replier }
        guard let m = b.minutes, m > 0 else { return t.lireLaSuite }
        return "\(t.lireLaSuite) (\(t.dureeLecture(m)))"
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 14) {
            if ouverte {
                if let titre = b.titre, !titre.isEmpty {
                    Text(titre).font(Style.sousTitre()).foregroundStyle(Style.encre).padding(.top, 10)
                        .fixedSize(horizontal: false, vertical: true)
                }
                ForEach(Array((b.blocs ?? []).enumerated()), id: \.offset) { _, x in
                    VueBloc(b: x)
                }
            }
            Button {
                withAnimation(.easeInOut(duration: 0.2)) { ouverte.toggle() }
            } label: {
                Text(libelle).underline().font(Style.serif(15)).foregroundStyle(Style.marque)
                    .contentShape(Rectangle())
            }
            .buttonStyle(.plain)
            .accessibilityAddTraits(.isButton)
        }
        .padding(.vertical, 4)
    }
}

/// Ancien schéma en boîtes et flèches, sans image : articles gardés avant le dessin des schémas en PNG.
struct SchemaAncien: View {
    @Environment(\.textes) var t
    let b: Bloc

    var body: some View {
        VStack(spacing: 5) {
            ForEach(Array((b.etapes ?? []).enumerated()), id: \.offset) { _, e in
                if let boite = e.boite {
                    Text(boite).font(Style.serif(16)).foregroundStyle(Style.encre)
                        .multilineTextAlignment(.center).lineSpacing(4)
                        .frame(maxWidth: .infinity).padding(.vertical, 10).padding(.horizontal, 12)
                        .overlay(Rectangle().stroke(Style.encre, lineWidth: 1))
                } else if let f = e.fleche {
                    Note(f, italique: true).multilineTextAlignment(.center)
                }
            }
            if let l = legende(b.commeElement, t) { Note(attribue: l, italique: true).frame(maxWidth: .infinity, alignment: .leading) }
        }
        .frame(maxWidth: Style.visuel)
        .padding(.vertical, 8)
    }
}

/// Un bloc du contrat (FORMAT.md). Chaque type de Bloc.typesAffiches a son case ; outils/verifier_app.py le vérifie.
struct VueBloc: View {
    @Environment(\.grandEcran) var grandEcran
    @Environment(\.textes) var t
    let b: Bloc
    var body: some View {
        switch b.type {
        case "p":
            Paragraphe(t: b.texte ?? "", taille: 16)
        case "sous_titre":
            Text(b.texte ?? "").font(Style.sousTitre()).foregroundStyle(Style.encre).padding(.top, 10)
                .fixedSize(horizontal: false, vertical: true)
        case "liste":
            VStack(alignment: .leading, spacing: 8) {
                ForEach(b.items ?? [], id: \.self) { Paragraphe(t: "- \($0)").padding(.leading, 14) }
            }
        case "image":
            Figure(element: b.commeElement)
        case "duo":
            // Le portrait garde sa petite largeur ; l'autre élément prend le reste de la ligne.
            HStack(alignment: .top, spacing: 14) {
                ForEach(b.elements ?? [], id: \.self) { e in
                    if e.estPortrait {
                        Figure(element: e)
                            .frame(maxWidth: Figure.largeurPortrait(grandEcran), alignment: .leading)
                    } else {
                        Figure(element: Element(type: e.type, url: e.url, src: e.src, largeur: 1100,
                                                legende: e.legende, lien: e.lien, credit: e.credit, ville: e.ville, nature: e.nature))
                            .frame(maxWidth: .infinity, alignment: .leading)
                    }
                }
            }
        case "etapes":
            VueEtapes(b: b)
        case "suite":
            VueSuite(b: b)
        case "courbe", "barres", "ecart", "cascade", "points", "echelle", "surfaces", "empile",
             "chronologie", "carte", "choroplethe", "schema":
            if b.cheminVisuel == nil, !(b.etapes ?? []).isEmpty {
                SchemaAncien(b: b)
            } else {
                VueVisuel(b: b)
            }
        default:
            // Type inconnu de cette version : rien n'est affiché (le contrôle de la CI l'aurait signalé).
            EmptyView()
        }
    }
}

/// Corps commun aux rubriques du jour et aux dossiers de la semaine.
struct CorpsArticle: View {
    @Environment(\.grandEcran) var grandEcran
    @Environment(\.textes) var t
    let a: Article
    /// Édition d'origine : présente, elle affiche le bouton Garder sous les sources.
    var provenance: Provenance? = nil
    /// Vue des articles gardés : seulement "Retirer".
    var seulRetirer = false

    var body: some View {
        VStack(alignment: .leading, spacing: 14) {
            ForEach(Array(a.blocs.enumerated()), id: \.offset) { _, b in
                VueBloc(b: b)
            }
            if let r = a.a_retenir {
                Text(t.aRetenir).font(Style.sousTitre()).foregroundStyle(Style.encre).padding(.top, 10)
                Paragraphe(t: r, taille: 16)
            }
            if let s = ligneSources(a.sources, t, apres: a.note_sources) { Note(attribue: s).padding(.top, 6) }
            if let p = provenance { BoutonGarder(article: a, provenance: p, seulRetirer: seulRetirer) }
        }
    }
}

/// "Garder", puis "Gardé  Retirer" : petit bouton texte en fin d'article.
struct BoutonGarder: View {
    @EnvironmentObject var depot: Depot
    @Environment(\.textes) var t
    let article: Article
    let provenance: Provenance
    var seulRetirer = false

    var body: some View {
        let garde = seulRetirer || depot.estGarde(article, date: provenance.date)
        Button {
            withAnimation(.easeInOut(duration: 0.2)) {
                if garde { depot.retirer(article, date: provenance.date) } else { depot.garder(article, provenance) }
            }
        } label: {
            libelle(garde)
                .font(Style.petit())
                .foregroundStyle(Style.note)
                .contentShape(Rectangle())
        }
        .buttonStyle(.plain)
    }

    private func libelle(_ garde: Bool) -> Text {
        if seulRetirer { return Text(t.retirer).underline() }
        if garde { return Text(t.garde + "   ") + Text(t.retirer).underline() }
        return Text(t.garder).underline()
    }
}

struct VueRubrique: View {
    @Environment(\.grandEcran) var grandEcran
    @Environment(\.textes) var t
    let r: Article
    var provenance: Provenance? = nil
    var body: some View {
        Group {
            if r.estChiffreDuJour {
                // Encart : le titre de la rubrique est le chiffre lui-même.
                VStack(alignment: .leading, spacing: 16) {
                    VStack(alignment: .leading, spacing: 6) {
                        NomRubrique(t: r.etiquette)
                        Text(r.titre).font(Style.titre(grandEcran ? 40 : 34)).foregroundStyle(Style.encre).fixedSize(horizontal: false, vertical: true)
                    }
                    CorpsArticle(a: r, provenance: provenance)
                }
                .encart()
            } else {
                VStack(alignment: .leading, spacing: 16) {
                    VStack(alignment: .leading, spacing: 6) {
                        NomRubrique(t: r.etiquette)
                        Text(r.titre).font(Style.titre(grandEcran ? 28 : 26)).foregroundStyle(Style.encre).fixedSize(horizontal: false, vertical: true)
                        if let ch = r.chapo, !ch.isEmpty { Paragraphe(t: ch, italique: true) }
                        if let m = r.minutes, m > 0 { Note(t.dureeLecture(m)) }
                    }
                    CorpsArticle(a: r, provenance: provenance)
                }
            }
        }
        .padding(.top, grandEcran ? 80 : 64)
    }
}

/// Article gardé : nom de rubrique suivi de la date de son édition, et bouton Retirer.
struct VueGarde: View {
    @Environment(\.grandEcran) var grandEcran
    @Environment(\.textes) var t
    let g: ArticleGarde

    var body: some View {
        let a = g.article
        VStack(alignment: .leading, spacing: 16) {
            VStack(alignment: .leading, spacing: 6) {
                HStack(alignment: .firstTextBaseline, spacing: 14) {
                    if !a.etiquette.isEmpty { NomRubrique(t: a.etiquette) }
                    Note(g.dateCourte)
                }
                Text(a.titre).font(Style.titre(grandEcran ? 28 : 26)).foregroundStyle(Style.encre).fixedSize(horizontal: false, vertical: true)
                if let ch = a.chapo { Paragraphe(t: ch, italique: true) }
            }
            if let c = a.couverture { Figure(element: c) }
            CorpsArticle(a: a, provenance: Provenance(date: g.date, dateTexte: g.date_texte), seulRetirer: true)
        }
        .padding(.top, grandEcran ? 80 : 64)
    }
}

struct VueBreves: View {
    @Environment(\.grandEcran) var grandEcran
    @Environment(\.textes) var t
    let breves: [Breve]

    /// Répartit les brèves en colonnes de longueur proche, dans l'ordre de lecture (comme des colonnes de journal).
    private func colonnes(_ n: Int) -> [[Breve]] {
        let poids = breves.map { $0.items.reduce(60) { $0 + $1.count } }
        let cible = Double(poids.reduce(0, +)) / Double(n)
        var res: [[Breve]] = [[]]
        var cumul = 0
        for (br, p) in zip(breves, poids) {
            if Double(cumul) >= cible * Double(res.count), res.count < n { res.append([]) }
            res[res.count - 1].append(br)
            cumul += p
        }
        return res
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 0) {
            Text(t.enBref).font(Style.titre()).foregroundStyle(Style.encre).padding(.bottom, 6)
            HStack(alignment: .top, spacing: 44) {
                ForEach(Array(colonnes(1).enumerated()), id: \.offset) { _, col in
                    VStack(alignment: .leading, spacing: 0) {
                        ForEach(col) { br in
                            VStack(alignment: .leading, spacing: 10) {
                                NomRubrique(t: br.rubrique)
                                ForEach(br.items, id: \.self) { Paragraphe(t: "- \($0)", taille: 16) }
                                if let s = ligneSources(br.sources, t) { Note(attribue: s) }
                            }
                            .padding(.top, 22)
                        }
                    }
                    .frame(maxWidth: .infinity, alignment: .topLeading)
                }
            }
        }
        .padding(.top, 72)
    }
}

/// Quiz de fin d'édition (jour ou veille IA, états séparés) : un clic fige les choix, montre le bon et l'explication.
struct VueQuiz: View {
    @EnvironmentObject var depot: Depot
    @Environment(\.grandEcran) var grandEcran
    @Environment(\.textes) var t
    let questions: [Question]
    let contenu: ContenuSuivi
    @State private var historiqueOuvert = false

    private static let filet = Color(red: 0xe3 / 255, green: 0xe3 / 255, blue: 0xe3 / 255)

    private func reponse(_ i: Int) -> Int {
        let r = depot.suivi(contenu).reponses
        return r.indices.contains(i) ? r[i] : -1
    }

    private var toutesRepondues: Bool {
        !questions.isEmpty && questions.indices.allSatisfy { reponse($0) >= 0 }
    }

    private var score: Int {
        questions.indices.filter { reponse($0) == questions[$0].reponse }.count
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 0) {
            Text(t.quiz).font(Style.titre()).foregroundStyle(Style.encre).padding(.bottom, 6)
            ForEach(Array(questions.enumerated()), id: \.offset) { i, q in
                question(i, q).padding(.top, 22)
            }
            if toutesRepondues {
                Note(t.compte(score, questions.count)).padding(.top, 18)
                historique.padding(.top, 10)
            }
        }
        .encart()
        .padding(.top, 72)
    }

    /// Bouton qui déplie les scores des 30 derniers jours : "27 octobre 2026, 7 sur 10", du plus récent au plus ancien.
    private var historique: some View {
        VStack(alignment: .leading, spacing: 6) {
            Button {
                withAnimation(.easeInOut(duration: 0.2)) { historiqueOuvert.toggle() }
            } label: {
                Text(t.scoresTrenteJours).underline()
                    .font(Style.petit())
                    .foregroundStyle(Style.note)
                    .contentShape(Rectangle())
            }
            .buttonStyle(.plain)
            if historiqueOuvert {
                VStack(alignment: .leading, spacing: 4) {
                    ForEach(depot.suivi(contenu).historique) { s in
                        Note("\(sansJourSemaine(s.date_texte)), \(t.compte(s.justes, s.total))")
                    }
                }
                .padding(.top, 4)
            }
        }
    }

    @ViewBuilder
    private func question(_ i: Int, _ q: Question) -> some View {
        let taille: CGFloat = 16
        let r = reponse(i)
        VStack(alignment: .leading, spacing: 0) {
            Paragraphe(t: q.question, taille: taille, gras: true).padding(.bottom, 8)
            ForEach(Array(q.choix.enumerated()), id: \.offset) { j, c in
                if j > 0 { Rectangle().fill(Self.filet).frame(height: 1) }
                Button {
                    guard r < 0 else { return }
                    withAnimation(.easeOut(duration: 0.15)) { depot.repondre(contenu, i, j) }
                } label: {
                    choix(j, c, bon: r >= 0 && j == q.reponse, barre: r == j && j != q.reponse, taille: taille)
                }
                .buttonStyle(.plain)
            }
            if r >= 0 {
                Text(r == q.reponse ? t.exact : t.non).font(Style.serif(taille, gras: true)).foregroundStyle(Style.encre)
                    .padding(.top, 12)
                if let e = q.explication, !e.isEmpty { Paragraphe(t: e, taille: taille).padding(.top, 6) }
            }
        }
    }

    private func choix(_ j: Int, _ c: String, bon: Bool, barre: Bool, taille: CGFloat) -> some View {
        Text("\(Self.lettre(j)). \(c)")
            .strikethrough(barre)
            .font(Style.serif(taille, gras: bon))
            .foregroundStyle(bon ? Style.marque : Style.encre)
            .multilineTextAlignment(.leading)
            .lineSpacing(taille * 0.3)
            .fixedSize(horizontal: false, vertical: true)
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding(.vertical, 10)
            .contentShape(Rectangle())
    }

    private static func lettre(_ j: Int) -> String {
        String(Character(Unicode.Scalar(UInt8(65 + min(j, 25)))))
    }
}

/// Dossiers de la semaine : repliés, chacun représenté par son image, ouverts au clic.
struct VueSemaine: View {
    @Environment(\.grandEcran) var grandEcran
    @Environment(\.textes) var t
    let semaine: Semaine
    @State private var ouverts: Set<String> = []

    var body: some View {
        VStack(alignment: .leading, spacing: 0) {
            Text(t.dossiersSemaine).font(Style.titre()).foregroundStyle(Style.encre)
                .padding(.top, 36).padding(.bottom, 8)
            ForEach(Array(semaine.sujets.enumerated()), id: \.offset) { i, s in
                dossier(s).ancre("s\(i + 1)")
            }
        }
        .onChange(of: semaine.date) { _ in ouverts = [] }
    }

    @ViewBuilder
    private func dossier(_ s: Article) -> some View {
        let ouvert = ouverts.contains(s.id)
        VStack(alignment: .leading, spacing: 14) {
            Button {
                withAnimation(.easeInOut(duration: 0.2)) {
                    if ouvert { ouverts.remove(s.id) } else { ouverts.insert(s.id) }
                }
            } label: {
                HStack(alignment: .top, spacing: grandEcran ? 28 : 20) {
                    if let c = s.couverture?.chemin {
                        ImageLocale(chemin: c, remplir: true)
                            .frame(width: grandEcran ? 320 : 300, height: grandEcran ? 240 : 225)
                            .clipped()
                            .background(Color(white: 0.93))
                    }
                    VStack(alignment: .leading, spacing: 6) {
                        NomRubrique(t: s.etiquette)
                        Text(s.titre).font(Style.titre()).foregroundStyle(Style.encre)
                            .multilineTextAlignment(.leading).fixedSize(horizontal: false, vertical: true)
                        if let ch = s.chapo { Paragraphe(t: ch, italique: true) }
                        Text(ouvert ? t.replier : t.lireDossier).font(Style.petit()).foregroundStyle(Style.note)
                            .underline(!ouvert)
                    }
                }
                .frame(maxWidth: .infinity, alignment: .leading)
                .contentShape(Rectangle())
            }
            .buttonStyle(.plain)
            .accessibilityHint(ouvert ? t.replierLeDossier : t.ouvrirLeDossier)

            if ouvert {
                if let c = s.couverture, let l = legende(c, t) { Note(attribue: l, italique: true) }
                CorpsArticle(a: s, provenance: Provenance(date: semaine.date, dateTexte: semaine.date_texte))
            }
        }
        .padding(.vertical, 24)
    }
}

