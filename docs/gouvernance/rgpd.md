# Conformité RGPD

Analyse demandée par le cours C4 (« Conformité RGPD appliquée au pipeline »). Décision : D-DOC-05 du [journal](../cadrage/journal_de_decisions.md).

## Conclusion

**L'entrepôt ne contient aucune donnée personnelle**, ni directe ni indirecte. Toutes les sources sont publiques et agrégées (communes, départements, mailles, objets géographiques). La seule source qui décrit des événements individuels, la BDIFF, est réduite à la commune, au jour et à la cause, et ses colonnes de victimes et de bâtiments détruits ne sont pas reprises. Le RGPD ne s'applique donc pas aux traitements actuels. Les règles ci-dessous gardent cet état si l'entrepôt évolue.

## Tableau de minimisation (un champ, une question, une décision)

| Source | Champs gardés | Question servie | Personnel ? | Décision |
| --- | --- | --- | --- | --- |
| BDIFF (feux) | identifiant de fiche, commune, date et heure de première alerte, surfaces, nature (cause), précision | Où et quand partent les feux ; cible de l'indice (départ ce jour-là dans la commune) | Non : un feu est un événement, rattaché à une commune et non à une personne. Combiné à une adresse, le nombre de décès ou de bâtiments détruits pourrait désigner un foyer | Garder à la commune ; **décès et bâtiments détruits écartés dès l'extraction** ([fiche d'identité](../../livrables/modelisation-pipeline-donnee/fiche-identite-donnees.md)) |
| BD TOPO (`batiment`) | nombre de bâtiments d'habitation dans le zonage OLD, par commune et année d'apparition | Sous-KPI interface forêt-habitation | Non tel quel ; une géométrie de maison reliée au cadastre désignerait un propriétaire | **Comptage par commune** seulement (`batiments_interface.csv`) ; aucune géométrie ni adresse gardée dans l'entrepôt ou le tableau de bord |
| BD TOPO (`troncon_de_route`), BD Forêt, OCS GE, CLC, OLD, DFCI, ADMIN, COG | longueurs, surfaces, contours | Sous-KPI routes et combustibles ; référentiels | Non (objets topographiques) | Garder |
| SIM2, Météo des forêts, EFFIS | météo par maille, niveau de danger par département, surfaces brûlées satellitaires | Sous-KPI IFM ; référence de validation | Non | Garder |
| Populations légales, INSEE tourisme et logement | effectifs par commune | Sous-KPI population | Non (agrégats publiés par l'INSEE, déjà soumis au secret statistique) | Garder |
| ISDIS (interventions des SDIS) | nombre d'interventions par département, nature et année | Contexte opérationnel | Non (agrégat départemental) | Garder |
| Vacances scolaires, jours fériés | calendrier | Contexte des départs | Non | Garder |

## Petits effectifs

Le cours rappelle qu'un comptage de 1 peut désigner quelqu'un. Ici, un « 1 feu dans la commune ce jour-là » désigne un événement et non une personne : la BDIFF ne contient ni auteur, ni témoin, ni victime. La cause « malveillance » ne désigne personne. Aucun masquage n'est donc appliqué. Il faudrait en prévoir un (effectif minimal par case) si une source sur les personnes entrait dans l'entrepôt : victimes, auteurs présumés, intervenants nommés.

## Protection dès la conception

- **Raw** (`data/raw/`) : non versionné, retéléchargeable, jamais lu par l'analyse ni par le tableau de bord.
- **Silver** : un contrat de colonnes par source (`docs/modelisation/correspondance_colonnes.csv`) ; une colonne absente du contrat n'entre pas.
- **Tableau de bord** : aucune connexion utilisateur, aucun suivi d'audience, données en lecture seule ; les feux sont affichés au point de leur commune.
- **Secrets** : la clé de l'API Météo-France (`MF_API_KEY`) reste dans `.env`, non versionné.

## Rôles

Le projet est un exercice : il n'y a ni responsable de traitement désigné ni DPO. Dans un déploiement au SDIS 33, le SDIS serait responsable de traitement ; il faudrait consulter son DPO avant d'ajouter des données internes (registre des interventions, effectifs, comptes rendus nominatifs).
