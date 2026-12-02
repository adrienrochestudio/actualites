import Foundation

// Contrôle de lecture : décode des éditions avec le modèle de l'app Mac (Sources/Modele.swift) et échoue si
// - le fichier ne se décode pas ;
// - une rubrique, un bloc (blocs repliés d'une suite compris), un élément de duo, un pas d'etapes ou une question
//   est ignoré au décodage, signe que le modèle n'a pas suivi le format ;
// - un bloc a un type que l'app n'affiche pas (hors Bloc.typesAffiches et Bloc.typesRetires, ignorés sans erreur) ;
// - un visuel n'a pas d'image (src ou src_large), ou une suite en contient une autre.
// Usage : controle fichier.json ...   (edition.json, hebdo.json, ia.json, exemples de natif/Controle/exemples/)
// Le genre est lu dans le contenu : "sujets" pour la semaine, "rubriques" pour le jour et la veille IA.

typealias Objet = [String: Any]

func tableau(_ json: Any?, _ cle: String) -> [Any] { (json as? Objet)?[cle] as? [Any] ?? [] }

/// Blocs bruts d'une liste, blocs repliés compris.
func blocsBruts(_ liste: [Any]) -> [Objet] {
    liste.flatMap { b -> [Objet] in
        guard let o = b as? Objet else { return [[:]] }
        return [o] + blocsBruts(tableau(o, "blocs"))
    }
}

struct Bilan {
    var erreurs: [String] = []
    var blocs = 0
    var types: Set<String> = []

    mutating func controler(articlesBruts: [Any], articles: [Article], nom: String) {
        if articles.count != articlesBruts.count {
            erreurs.append("\(nom) : \(articles.count) lus sur \(articlesBruts.count)")
        }
        for (i, (brut, a)) in zip(articlesBruts, articles).enumerated() {
            let ou = "\(nom) \(i + 1) (\(a.etiquette))"
            let bruts = blocsBruts(tableau(brut, "blocs"))
            let lus = a.blocs.flatMap(\.tousLesBlocs)
            blocs += lus.count
            if lus.count != bruts.count {
                erreurs.append("\(ou) : \(lus.count) blocs lus sur \(bruts.count)")
                continue
            }
            for (b, o) in zip(lus, bruts) {
                controler(b, o, ou)
            }
        }
    }

    private mutating func controler(_ b: Bloc, _ o: Objet, _ ou: String) {
        types.insert(b.type)
        if Bloc.typesRetires.contains(b.type) { return }
        if !Bloc.typesAffiches.contains(b.type) {
            erreurs.append("\(ou) : type \"\(b.type)\" non affiché par l'app")
        }
        if b.estVisuel && b.cheminVisuel == nil {
            erreurs.append("\(ou) : visuel \"\(b.type)\" sans image (src ou src_large)")
        }
        if b.type == "duo", (b.elements ?? []).count != tableau(o, "elements").count {
            erreurs.append("\(ou) : duo, \((b.elements ?? []).count) éléments lus sur \(tableau(o, "elements").count)")
        }
        if b.type == "etapes" {
            let n = tableau(o, "pas").count
            if (b.pas ?? []).count != n || n == 0 {
                erreurs.append("\(ou) : etapes, \((b.pas ?? []).count) pas lus sur \(n)")
            }
        }
        if b.type == "suite" {
            if (b.blocs ?? []).isEmpty { erreurs.append("\(ou) : suite vide") }
            if (b.blocs ?? []).contains(where: { $0.type == "suite" }) { erreurs.append("\(ou) : suite dans une suite") }
        }
    }
}

// La liste des types affichés contient tous les visuels.
let manquants = Bloc.visuels.subtracting(Bloc.typesAffiches)
if !manquants.isEmpty {
    print("MODÈLE : visuels absents de Bloc.typesAffiches : \(manquants.sorted().joined(separator: ", "))")
    exit(1)
}

var echecs = 0
var typesVus: Set<String> = []
for chemin in CommandLine.arguments.dropFirst() {
    do {
        let data = try Data(contentsOf: URL(fileURLWithPath: chemin))
        let brut = try JSONSerialization.jsonObject(with: data)
        var bilan = Bilan()
        var resume: String
        if (brut as? Objet)?["sujets"] != nil {
            let s = try JSONDecoder().decode(Semaine.self, from: data)
            bilan.controler(articlesBruts: tableau(brut, "sujets"), articles: s.sujets, nom: "sujet")
            resume = "\(s.sujets.count) sujets"
        } else {
            let e = try JSONDecoder().decode(Edition.self, from: data)
            bilan.controler(articlesBruts: tableau(brut, "rubriques"), articles: e.rubriques, nom: "rubrique")
            let quizBrut = tableau(brut, "quiz").count
            if (e.quiz?.count ?? 0) != quizBrut {
                bilan.erreurs.append("quiz : \(e.quiz?.count ?? 0) questions lues sur \(quizBrut)")
            }
            if (brut as? Objet)?["une"] != nil && e.une == nil { bilan.erreurs.append("une illisible") }
            resume = "\(e.rubriques.count) rubriques, \(e.quiz?.count ?? 0) questions"
        }
        typesVus.formUnion(bilan.types)
        if bilan.erreurs.isEmpty {
            print("OK \(chemin) : \(resume), \(bilan.blocs) blocs (\(bilan.types.sorted().joined(separator: " ")))")
        } else {
            echecs += 1
            print("ÉCART \(chemin) :")
            for e in bilan.erreurs { print("  - \(e)") }
        }
    } catch {
        echecs += 1
        print("ILLISIBLE \(chemin) : \(error)")
    }
}
if CommandLine.arguments.count > 1 {
    print("Types rencontrés : \(typesVus.sorted().joined(separator: " "))")
}
exit(echecs == 0 ? 0 : 1)
