# État des lieux du pipeline (branche `databreak`, 08/12/2026)

> **Instantané du 08/12/2026, gardé tel quel.** Depuis :
> - l'« indicateur de causalité » (Poisson, `gold_indice_causalite`) n'est plus le KPI : il est remplacé par l'**indice de risque** par commune et par jour, une régression logistique sur cinq sous-KPI ([`analyses_kpi/indice/`](../../analyses_kpi/indice/README.md), journal § 8) ; `gold_indice_causalite` reste produit pour comparaison ;
> - le **seuil de déclenchement** est fixé à 0,302 ([`analyses_seuil/`](../../analyses_seuil/README.md), D-SEUIL-12) ;
> - la Météo des forêts sert de **référence de validation** ([arbre des KPI](../cadrage/arbre_kpi.md)) ;
> - le **tableau de bord Streamlit** est en service ([récapitulatif](../cadrage/recapitulatif_streamlit.md)) ;
> - qualité : 208 contrôles déclarés et génériques conformes au 10/12, 2 avertissements d'actualité ([`qualite.md`](qualite.md)) ; consolidation, étoile et historisation : [`recapitulatif_consolidation.md`](../cadrage/recapitulatif_consolidation.md).
>
> L'état actuel du dépôt est décrit dans le [README](../../README.md).

Ce document fait le point sur l'exécution de la conception décrite dans le [modèle de données](../../livrables/modelisation-pipeline-donnee/2026-11-20_modele-donnees.md) et le [cadrage](../../livrables/datavisualisation-decisionnel/2026-11-20_cadrage.md), pour les indicateurs demandés. Les chiffres cités viennent des deux rapports générés par le pipeline : [`qualite.md`](qualite.md) et [`indicateurs.md`](indicateurs.md).

## 1. Ce qui tourne

Une seule commande reconstruit tout, des téléchargements au rapport :

```bash
python -m scripts.pipeline
```

| Étape | Ce qui est fait | Volume |
| --- | --- | --- |
| Bronze | 9 sources téléchargées automatiquement, horodatées, avec manifeste (`sha256`, licence) et registre global. Relancer ne retélécharge pas. | ≈ 1,4 Go compressés |
| Silver | 10 tables : codes INSEE ramenés au COG 2026, `num_dep` sur 2 caractères, heure de Paris, Lambert 93 | 985 000 tronçons, 122 000 polygones forestiers, 5 948 feux |
| Gold | 9 tables d'indicateurs (commune, commune × saison, commune × jour) | 281 000 communes-jours |
| Qualité | 23 contrôles ISO 25012 avec seuil ; le pipeline s'arrête sur un échec bloquant | 23 conformes, 0 échec |
| Analyse | Indicateur MDF, causes et certitude, indicateur de causalité, évaluation de 6 règles de déclenchement | — |

Les chiffres de référence du dépôt sont **retrouvés par le calcul** : 5 948 feux (3 555 en Gironde, dont 2 323 de juin à septembre), 56,3 % de causes inconnues, jours MDF par niveau en Gironde (106/13/1 en 2024, 79/37/4 en 2025, 56/61/14 en 2026).

## 2. Les indicateurs demandés

| Indicateur | Code | Sources | Table Gold | État |
| --- | --- | --- | --- | --- |
| Indice Météo des forêts | P3.1 | Archives MDF 2024-2026 | `gold_mdf_jour`, `gold_commune_jour` | ✅ Calculé. Niveaux J1 et J2, révision J1/J2, fréquence des feux par niveau. |
| Type de combustible : essences, sous-bois, biomasse, coupes récentes | P3.2 | BD Forêt V2 | `gold_commune_combustible` | ⚠️ Partiel. Surface boisée, conifères, pin maritime, landes, « forêt sans couvert » (proxy des coupes récentes). **Sous-bois et biomasse : aucune source publique exploitable.** |
| Infrastructures sources de départs, avec leur trafic (routes) | P4.5 | BD TOPO v3.5, TMJA 2019 | `gold_commune_route` | ✅ Calculé. Km de routes, chemins et sentiers à moins de 50 m de la forêt ; véhicules × km par jour en zone forestière (réseau national seulement). |
| Antécédents de malveillance | P4.9 | BDIFF | `gold_commune_saison` | ✅ Calculé. Feux de malveillance sur les 5 et 10 saisons **strictement antérieures**. |
| Cause de chaque feu, avec un degré de certitude | P1.2 | BDIFF | `gold_feu_cause` | ⚠️ Proxy pour la certitude. La cause est calculée ; la BDIFF publique n'a pas de champ de certitude, d'où un degré à 3 niveaux construit sur le remplissage et la validité de la fiche. |
| Population touristique | P4.2 | INSEE : hébergement touristique 2025, comparateur de territoires 2023 | `gold_commune_tourisme` | ✅ Calculé. Capacité en lits (hôtels × 2, campings × 3, autres hébergements, résidences secondaires × 5), taux de fonction touristique, population estivale maximale. |
| **Indicateur de causalité** | — | Les 5 ci-dessus | `gold_indice_causalite` | ✅ Calculé. Régression de Poisson commune × saison, validée sur 2020-2025 ; indice 0-1, classe 1-5, sous-indice par famille, matrice facteurs × causes. |

## 3. Ce que disent les premiers résultats

1. **La MDF discrimine, mais avec trop peu de niveaux.** En Gironde (2024-2025), on compte 0,49 feu pour 1 000 communes-jours au niveau 1, 2,66 au niveau 2 et 3,0 au niveau 3. Le niveau 4 n'a jamais été atteint. Les 3 saisons d'archives restent insuffisantes pour caler un seuil.
2. **L'indicateur de causalité classe bien les communes.** Sur les saisons de test 2020-2025, les 20 % de communes qu'il juge les plus exposées concentrent **79 % des feux**, contre 72 % pour la simple répétition des feux passés. Le D² est de 0,33.
3. **Les familles de facteurs se recouvrent.** Combustible et routes expliquent chacun environ un tiers de la déviance quand ils sont seuls, mais retirer l'un ou l'autre ne coûte presque rien : la forêt et ses routes vont ensemble. Il ne faut donc pas lire les poids comme des parts de responsabilité.
4. **La matrice facteurs × causes est cohérente avec les définitions officielles de la BDIFF** :
   - les feux **naturels** (foudre) sont liés aux conifères (× 1,96 par écart-type) et à la forêt sans couvert (× 1,66) ;
   - les feux **accidentels** (véhicules, lignes) sont liés aux chemins (× 1,51) et aux routes (× 1,26) en forêt ;
   - la **malveillance** est liée aux routes en forêt (× 1,50) ;
   - les feux **involontaires de particuliers** sont liés à la capacité touristique (× 1,26) et aux landes (× 1,31) ;
   - les **antécédents de malveillance** n'apportent presque rien (≈ × 1,0) : à ce grain, la malveillance passée ne prédit pas la malveillance future.
5. **La combinaison MDF × classe divise la charge par deux.** En Gironde, sur 2024-2025, « MDF J1 ≥ 2 » couvre 62 % des feux en déclenchant 23 % des communes-jours. « MDF J1 ≥ 2 et classe ≥ 4 » en couvre 54 % pour 10 % de communes-jours. C'est la piste du seuil par zone, mais sur deux saisons seulement, dont une très calme.

## 4. Écarts à la conception, et pourquoi

| Conception | Réalisé | Raison |
| --- | --- | --- |
| Facteurs au **carreau DFCI de 2 km** | Facteurs à la **commune** | La cible (BDIFF) est communale, et l'indicateur de causalité se valide là où les feux se comptent. Le passage au carreau (DFCI + `CarreauCommune`) reste à faire pour la carte. |
| Admin Express (téléchargement IGN) | geo.api.gouv.fr | Même source (ADMIN EXPRESS COG), mais en JSON léger, interrogeable par département. |
| BD Forêt masquée par les surfaces brûlées EFFIS | Pas de masque | EFFIS n'est pas encore ingéré. La BD Forêt de 2017-2018 ignore les feux de 2022 en Gironde. |
| TMJA (dernier millésime) | TMJA **2019** | Le millésime 2024 ne couvre pas les autoroutes concédées (38 tronçons contre 136). |
| Indice continu SIM2 pour allonger l'historique | Non fait | Hors des indicateurs demandés à ce stade ; c'est la prochaine étape pour fixer le seuil. |
| Tableau de bord Streamlit | Non fait | Non demandé à ce stade. Les tables Gold sont prêtes à être lues. |

## 5. Limites à garder en tête

- **La certitude des causes est un proxy.** Seules 10 fiches sont « partielles ou non valides » : le degré 2 est presque vide. La vraie certitude (le « degré de connaissance » de la BDIFF interne) est à demander.
- **56 % des causes sont inconnues** (61 % en Gironde l'été). La matrice facteurs × causes ne porte que sur les causes connues, et rien ne garantit que les causes inconnues se répartissent de la même façon.
- **Le trafic ne couvre que le réseau national.** Les routes départementales forestières, où partent beaucoup de feux, n'ont pas de comptage public. C'est pourquoi `vehicules_km` pèse ≈ × 1,0.
- **Les couches statiques sont anachroniques.** BD TOPO (2026), BD Forêt (2017-2018) et la population (2023) sont appliquées à 2006-2025.
- **La zone d'influence de 50 m autour de la forêt est une hypothèse,** à valider avec le SDIS 33.
- **Les règles de déclenchement ne sont évaluées que sur 2 saisons** (2024 et 2025). La part de fausses alertes reste au-dessus de 99 % quelle que soit la règle, parce que l'événement est rare (≈ 0,1 % des communes-jours). Les indicateurs utiles sont le rappel et la charge.
- **Association n'est pas causalité.** Le modèle relie des facteurs à des feux ; il ne prouve pas qu'un facteur cause un feu.

## 6. Suite proposée

1. SIM2 → IFM continu depuis 2006, pour caler le seuil sur 20 saisons au lieu de 2.
2. Carroyage DFCI et `CarreauCommune` pondérée par la forêt, pour la carte au carreau.
3. Masque EFFIS des surfaces brûlées (2022) sur la BD Forêt.
4. Demandes au SDIS 33 : registre des déclenchements, interventions géolocalisées, degré de certitude des causes.
5. Tableau de bord lisant `gold_commune_jour` et `gold_indice_causalite`.
