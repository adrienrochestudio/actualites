import SwiftUI

/// Quotidien, Hebdomadaire, IA, ou articles gardés (aucun onglet actif).
enum Vue: String { case jour, semaine, ia, gardes }

/// Entrée de la barre de rubriques ; `id` est l'ancre de défilement dans la colonne de lecture.
struct Rubrique: Identifiable, Hashable {
    let id: String
    let nom: String
}

/// Position du haut de chaque rubrique dans la colonne de lecture, pour savoir laquelle est en cours.
struct PositionsRubriques: PreferenceKey {
    static let defaultValue: [String: CGFloat] = [:]
    static func reduce(value: inout [String: CGFloat], nextValue: () -> [String: CGFloat]) {
        value.merge(nextValue(), uniquingKeysWith: { $1 })
    }
}

/// Position du bas de chaque rubrique : passé dans la fenêtre de lecture, la rubrique est lue.
struct BasRubriques: PreferenceKey {
    static let defaultValue: [String: CGFloat] = [:]
    static func reduce(value: inout [String: CGFloat], nextValue: () -> [String: CGFloat]) {
        value.merge(nextValue(), uniquingKeysWith: { $1 })
    }
}

extension View {
    /// Ancre de défilement (ScrollViewReader) qui signale aussi sa position (haut et bas) à la barre de rubriques.
    func ancre(_ id: String) -> some View {
        self
            .background(GeometryReader { g in
                let cadre = g.frame(in: .named("lecture"))
                Color.clear
                    .preference(key: PositionsRubriques.self, value: [id: cadre.minY])
                    .preference(key: BasRubriques.self, value: [id: cadre.maxY])
            })
            .id(id)
    }
}

/// Fenêtre de lecture : manchette (globe, titre, onglets, date), puis barre de rubriques collée en haut
/// pendant la lecture (rubrique en cours en bordeaux, rubriques lues en gris, Gardés et langue à droite),
/// puis le contenu sur presque toute la largeur.
struct Journal: View {
    @EnvironmentObject var depot: Depot
    @Environment(\.accessibilityReduceMotion) private var reduit
    @State private var agrandie: Element?
    @AppStorage("vue") private var vue: Vue = .jour
    /// Rubrique demandée dans la barre (défilement), et rubrique en cours de lecture.
    @State private var cible: String?
    @State private var active: String?

    private var t: Textes { depot.profil.textes }

    /// Vue affichée : l'onglet IA n'existe pas pour un profil sans veille IA, le Quotidien le remplace.
    private var vueCourante: Vue { vue == .ia && (!depot.profil.aVeilleIA || depot.ia == nil) ? .jour : vue }

    var body: some View {
        lecture
            .toolbar {
                ToolbarItem(placement: .primaryAction) {
                    Button {
                        Task { await depot.actualiser(force: true) }
                    } label: {
                        // Vérification en cours (édition déjà affichée) : petit indicateur à la place du libellé.
                        if depot.enChargement {
                            ProgressView().controlSize(.small)
                        } else {
                            Text(t.actualiser).font(Style.serif(14))
                        }
                    }
                    .help(t.actualiser + " (⌘R)")
                    .disabled(depot.enChargement)
                }
            }
            .overlay {
                if let e = agrandie {
                    VueZoom(e: e, fermer: { withAnimation(.easeOut(duration: 0.15)) { agrandie = nil } })
                        .id(e)
                        .transition(.opacity)
                }
            }
            .environment(\.textes, t)
            .environment(\.colorScheme, .light)
            .preferredColorScheme(.light)
            .environment(\.zoom, { e in withAnimation(.easeOut(duration: 0.15)) { agrandie = e } })
    }

    // MARK: - Navigation

    private func changerVue(_ v: Vue) {
        guard v != vueCourante else { return }
        vue = v
        active = nil
    }

    private func ancreGarde(_ g: ArticleGarde) -> String { "g|" + g.id }

    /// Rubriques de la vue en cours, dans l'ordre de lecture.
    private var rubriques: [Rubrique] {
        switch vueCourante {
        case .jour:
            guard let ed = depot.edition else { return [] }
            return rubriquesEdition(ed, une: t.actu)
        case .ia:
            guard let ed = depot.ia else { return [] }
            return rubriquesEdition(ed, une: t.aLaUne)
        case .semaine:
            guard let s = depot.semaine else { return [] }
            return s.sujets.enumerated().map { i, sujet in
                Rubrique(id: "s\(i + 1)", nom: sujet.etiquette.isEmpty ? sujet.titre : sujet.etiquette)
            }
        case .gardes:
            return depot.gardes.map { g in
                let nom = g.article.titre.count > 42 ? String(g.article.titre.prefix(40)) + "…" : g.article.titre
                return Rubrique(id: ancreGarde(g), nom: nom)
            }
        }
    }

    private func rubriquesEdition(_ ed: Edition, une: String) -> [Rubrique] {
        var l: [Rubrique] = []
        if ed.une != nil { l.append(Rubrique(id: "une", nom: une)) }
        for (i, r) in ed.rubriques.enumerated() { l.append(Rubrique(id: "r\(i + 1)", nom: r.etiquette)) }
        if let b = ed.breves, !b.isEmpty { l.append(Rubrique(id: "breves", nom: t.enBref)) }
        if let q = ed.quiz, !q.isEmpty { l.append(Rubrique(id: "quiz", nom: t.quiz)) }
        return l
    }

    /// Contenu dont l'état de lecture est suivi (rubriques lues) : jour et IA seulement.
    private var suiviCourant: ContenuSuivi? {
        switch vueCourante {
        case .jour: return .jour
        case .ia: return .ia
        case .semaine, .gardes: return nil
        }
    }

    private func estLue(_ id: String) -> Bool {
        guard let c = suiviCourant else { return false }
        return depot.suivi(c).lus.contains(id)
    }

    /// Rubrique en cours : la dernière dont le haut est passé au-dessus du premier quart de la colonne.
    private func majActive(_ positions: [String: CGFloat], hauteur: CGFloat) {
        let liste = rubriques.map(\.id)
        var courante = liste.first
        for id in liste {
            if let y = positions[id], y < hauteur / 4 { courante = id }
        }
        if courante != active { active = courante }
    }

    /// Jour et IA : une rubrique est lue quand le bas de son contenu est passé dans la fenêtre de lecture.
    private func majLus(_ bas: [String: CGFloat], hauteur: CGFloat) {
        guard let c = suiviCourant else { return }
        for r in rubriques where !depot.suivi(c).lus.contains(r.id) {
            if let y = bas[r.id], y <= hauteur { depot.marquerLu(r.id, c) }
        }
    }

    // MARK: - Barre de rubriques

    /// Barre collée en haut de la lecture : rubriques défilant à l'horizontale, Gardés et langue à droite.
    private var barre: some View {
        VStack(spacing: 0) {
            HStack(alignment: .center, spacing: 24) {
                ScrollViewReader { proxy in
                    ScrollView(.horizontal, showsIndicators: false) {
                        HStack(spacing: 26) {
                            ForEach(rubriques) { r in
                                entree(r).id("barre|" + r.id)
                            }
                        }
                        .padding(.vertical, 12)
                    }
                    .onChange(of: active) { a in
                        guard let a else { return }
                        if reduit {
                            proxy.scrollTo("barre|" + a, anchor: .center)
                        } else {
                            withAnimation(.easeInOut(duration: 0.25)) { proxy.scrollTo("barre|" + a, anchor: .center) }
                        }
                    }
                }
                reglages
            }
            Rectangle().fill(Color(white: 0.89)).frame(height: 1)
        }
        .background(Style.fond)
    }

    /// Entrée de la barre : en cours en bordeaux et soulignée, lue en gris, sinon en encre.
    private func entree(_ r: Rubrique) -> some View {
        let actif = active == r.id
        return Button { cible = r.id } label: {
            VStack(spacing: 5) {
                Text(r.nom)
                    .font(Style.serif(15, gras: actif))
                    .foregroundStyle(actif ? Style.marque : (estLue(r.id) ? Style.note : Style.encre))
                    .lineLimit(1)
                Rectangle().fill(actif ? Style.marque : Color.clear).frame(height: 2)
            }
            .fixedSize()
            .contentShape(Rectangle())
        }
        .buttonStyle(.plain)
        .accessibilityAddTraits(actif ? .isSelected : [])
    }

    /// Gardés et choix de la langue : petits libellés discrets.
    private var reglages: some View {
        HStack(spacing: 20) {
            if !depot.gardes.isEmpty || vueCourante == .gardes {
                let actif = vueCourante == .gardes
                Button { changerVue(.gardes) } label: {
                    Text(t.gardes)
                        .font(Style.serif(14, gras: actif))
                        .foregroundStyle(actif ? Style.encre : Style.note)
                        .contentShape(Rectangle())
                }
                .buttonStyle(.plain)
                .help(t.articlesGardes)
                .accessibilityAddTraits(actif ? .isSelected : [])
            }
            HStack(spacing: 10) {
                ForEach(Profil.allCases) { p in
                    boutonLangue(p)
                }
            }
            .accessibilityElement(children: .contain)
            .accessibilityLabel(t.langue)
        }
        .fixedSize()
    }

    private func boutonLangue(_ p: Profil) -> some View {
        let actif = depot.profil == p
        return Button { depot.changerProfil(p) } label: {
            Text(p.rawValue.uppercased())
                .font(Style.serif(13, gras: actif))
                .foregroundStyle(actif ? Style.encre : Style.note)
                .padding(.vertical, 4)
                .padding(.horizontal, 2)
                .contentShape(Rectangle())
        }
        .buttonStyle(.plain)
        .help(p.textes.nomLangue)
        .accessibilityLabel(p.textes.nomLangue)
        .accessibilityAddTraits(actif ? .isSelected : [])
        // Position du bouton pour la mesure du changement de langue (--diagnostic).
        .background(GeometryReader { g in
            Color.clear
                .onAppear { Diagnostic.cadres[p] = g.frame(in: .global) }
                .onChange(of: g.frame(in: .global)) { Diagnostic.cadres[p] = $0 }
        })
    }

    // MARK: - Colonne de lecture

    /// Identifie ce qui est affiché : un changement (nouvelle édition, autre langue, autre vue) remplace le contenu en fondu.
    private var cleContenu: String {
        let p = depot.profil.rawValue
        switch vueCourante {
        case .jour: return "jour|\(p)|\(depot.edition?.version ?? "")"
        case .semaine: return "semaine|\(p)|\(depot.semaine?.version ?? "")"
        case .ia: return "ia|\(p)|\(depot.ia?.version ?? "")"
        case .gardes: return "gardes|\(p)"
        }
    }

    private var lecture: some View {
        ZStack {
            Style.fond.ignoresSafeArea()
            GeometryReader { geo in
                let grand = geo.size.width >= 960
                let marge = grand ? Style.marge : 24
                ScrollViewReader { proxy in
                    ScrollView {
                        VStack(spacing: 0) {
                            manchette.padding(.horizontal, marge)
                            // Pile paresseuse : seules les rubriques visibles sont construites. Une édition entière
                            // construite d'un coup bloquait l'app 1,5 à 3 s à chaque changement de langue.
                            // L'en-tête de section (barre de rubriques) reste collé en haut pendant la lecture.
                            LazyVStack(alignment: .leading, spacing: 0, pinnedViews: [.sectionHeaders]) {
                                Section {
                                    contenu
                                    pied
                                } header: {
                                    barre
                                }
                            }
                            // Lecture sur presque toute la largeur de la fenêtre, marges latérales seulement.
                            .frame(maxWidth: .infinity, alignment: .leading)
                            .padding(.horizontal, marge)
                            .padding(.bottom, 56)
                            .id(cleContenu)
                            .transition(.opacity)
                        }
                        .frame(maxWidth: .infinity)
                        .id("haut")
                    }
                    .coordinateSpace(name: "lecture")
                    .onPreferenceChange(PositionsRubriques.self) { positions in
                        let hauteur = geo.size.height
                        Task { @MainActor in majActive(positions, hauteur: hauteur) }
                    }
                    .onPreferenceChange(BasRubriques.self) { bas in
                        let hauteur = geo.size.height
                        Task { @MainActor in majLus(bas, hauteur: hauteur) }
                    }
                    .onChange(of: vue) { _ in proxy.scrollTo("haut", anchor: .top) }
                    .onChange(of: depot.profil) { _ in proxy.scrollTo("haut", anchor: .top) }
                    .onChange(of: depot.edition?.version) { _ in
                        if vueCourante == .jour { proxy.scrollTo("haut", anchor: .top) }
                    }
                    .onChange(of: depot.semaine?.version) { _ in
                        if vueCourante == .semaine { proxy.scrollTo("haut", anchor: .top) }
                    }
                    .onChange(of: depot.ia?.version) { _ in
                        if vueCourante == .ia { proxy.scrollTo("haut", anchor: .top) }
                    }
                    .onChange(of: cible) { c in
                        guard let c else { return }
                        if reduit {
                            proxy.scrollTo(c, anchor: .top)
                        } else {
                            withAnimation(.easeInOut(duration: 0.35)) { proxy.scrollTo(c, anchor: .top) }
                        }
                        cible = nil
                    }
                }
                .environment(\.grandEcran, grand)
                .environment(\.largeurColonne, max(geo.size.width - 2 * marge, 0))
            }
        }
    }

    /// Globe et titre du journal centrés, onglets, filet, date.
    private var manchette: some View {
        VStack(spacing: 0) {
            HStack(spacing: 12) {
                Globe(taille: 42, rapide: depot.enChargement)
                Text("Actualités").font(Style.manchette()).foregroundStyle(Style.encre)
            }
            .padding(.top, 40)
            // Onglets Quotidien, Hebdomadaire et IA (profil avec veille IA), comme l'app web.
            HStack(spacing: 32) {
                onglet(t.quotidien, .jour)
                onglet(t.hebdomadaire, .semaine)
                if depot.profil.aVeilleIA, depot.ia != nil { onglet(t.ia, .ia) }
            }
            .padding(.top, 16)
            Rectangle().fill(Color(white: 0.89)).frame(height: 1)
            Note(ligneDate).padding(.top, 14).padding(.bottom, 6)
        }
        .frame(maxWidth: .infinity)
    }

    private func onglet(_ texte: String, _ v: Vue) -> some View {
        let actif = vueCourante == v
        return Button { changerVue(v) } label: {
            VStack(spacing: 8) {
                Text(texte).font(Style.serif(16, gras: actif)).foregroundStyle(actif ? Style.encre : Style.note)
                Rectangle().fill(actif ? Style.encre : Color.clear).frame(height: 2)
            }
            .fixedSize()
            .contentShape(Rectangle())
        }
        .buttonStyle(.plain)
        .accessibilityAddTraits(actif ? .isSelected : [])
    }

    private var ligneDate: String {
        switch vueCourante {
        case .jour: return depot.edition?.date_texte ?? ""
        case .semaine: return depot.semaine?.date_texte_semaine ?? depot.semaine?.date_texte ?? ""
        case .ia: return depot.ia?.semaine_texte ?? depot.ia?.date_texte ?? ""
        case .gardes: return t.articlesGardes
        }
    }

    @ViewBuilder
    private var contenu: some View {
        switch vueCourante {
        case .jour:
            if let ed = depot.edition {
                edition(ed, nomUne: t.actu, suivi: .jour)
            } else {
                vide(t.videJour)
            }
        case .ia:
            if let ed = depot.ia {
                edition(ed, nomUne: t.aLaUne, suivi: .ia)
            } else {
                vide(t.videIA)
            }
        case .semaine:
            if let s = depot.semaine, !s.sujets.isEmpty {
                VueSemaine(semaine: s)
            } else {
                vide(t.videSemaine)
            }
        case .gardes:
            if depot.gardes.isEmpty {
                Note(t.aucunGarde).padding(.top, 28)
            } else {
                ForEach(depot.gardes) { g in
                    VueGarde(g: g).ancre(ancreGarde(g))
                }
            }
        }
    }

    /// Édition du jour ou veille IA : une, rubriques, brèves, quiz.
    @ViewBuilder
    private func edition(_ ed: Edition, nomUne: String, suivi: ContenuSuivi) -> some View {
        if let une = ed.une {
            VStack(alignment: .leading, spacing: 10) {
                NomRubrique(t: nomUne)
                if let titre = une.titre, !titre.isEmpty {
                    Text(titre).font(Style.titre(30)).foregroundStyle(Style.encre).fixedSize(horizontal: false, vertical: true)
                }
                Paragraphe(t: une.texte, taille: 18)
                if let i = une.image {
                    // Portrait ou logo : petit par défaut, comme dans l'app web.
                    Figure(element: Element(type: i.type, url: i.url, src: i.src, largeur: i.largeur ?? 360,
                                            legende: i.legende, lien: i.lien, credit: i.credit, ville: i.ville, nature: i.nature))
                }
                if let s = ligneSources(une.sources, t) { Note(attribue: s) }
            }
            .encart()
            .padding(.top, 30)
            .ancre("une")
        }
        ForEach(Array(ed.rubriques.enumerated()), id: \.offset) { i, r in
            VueRubrique(r: r, provenance: Provenance(date: ed.date, dateTexte: ed.date_texte)).ancre("r\(i + 1)")
        }
        if let b = ed.breves, !b.isEmpty { VueBreves(breves: b).ancre("breves") }
        if let q = ed.quiz, !q.isEmpty { VueQuiz(questions: q, contenu: suivi).ancre("quiz") }
    }

    private func vide(_ texte: String) -> some View {
        Group {
            switch depot.etat {
            case .chargement:
                // Changement de langue ou premier lancement : signe de chargement bien visible au centre de la page.
                VStack(spacing: 14) {
                    ProgressView().controlSize(.large)
                    Text(t.chargement).font(Style.serif(17)).foregroundStyle(Style.note)
                }
                .frame(maxWidth: .infinity)
                .padding(.top, 90)
            case .rien: Note(t.rien).padding(.top, 28)
            default: Note(texte).padding(.top, 28)
            }
        }
    }

    /// Marge de fin de lecture.
    private var pied: some View {
        Color.clear.frame(height: 64)
    }
}
