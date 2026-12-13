# Décision transversale · points communs aux sous-KPI

> **Document historique (10/12/2026, avant l'indice).** Ces recommandations ont servi à construire l'arbre des KPI ; plusieurs ont été dépassées le jour même :
> - la MDF n'est plus la règle de pilotage mais la **référence de validation** ([arbre](../docs/cadrage/arbre_kpi.md)) ;
> - l'indice n'est pas un produit « composante structurelle × composante météo » mais une **régression logistique** sur cinq sous-KPI, population et interface forêt-habitation comprises ([`indice/`](indice/README.md), D-INDICE-4) ;
> - le seuil est fixé à **0,302** ([`analyses_seuil/`](../analyses_seuil/README.md), D-SEUIL-12) ;
> - les analyses `*_eslikdj0_*` citées par balises ont été retirées du dépôt : le rapport ne peut plus être régénéré tel quel.
>
> Le texte ci-dessous est gardé tel qu'il a été écrit.

Texte lu par `_commun/rapport_decision.py` (sections « Points transversaux » et « Recommandations d'ensemble »). Les chiffres viennent des fiches, par balises, ou du fichier cité.

## Points transversaux

**Faits.**

- **Trois grains différents.** La Météo des forêts et l'IFM sont testés à la commune × jour, les combustibles à la commune × saison, les routes, la population et l'interface forêt-habitation à la commune (feux cumulés sur 20 saisons). Un rho ne se compare qu'à grain égal : le rho de {{2026-12-10_eslikdj0_longueur-routes-foret:rho_spearman}} des routes (grain commune) n'est pas « plus fort » que le rho de {{2026-12-10_eslikdj0_taux-boisement:rho_spearman}} du taux de boisement (grain commune × saison).
- **Recouvrement forêt, routes, population et OLD.** Les facteurs structurels montent tous avec la taille de la commune et de sa forêt :
  - la part OLD perd tout gradient à taux de boisement comparable (rapport {{2026-12-10_eslikdj0_part-old:rapport_référence T1}}, {{2026-12-10_eslikdj0_part-old:rapport_référence T2}}, {{2026-12-10_eslikdj0_part-old:rapport_référence T3}} ; {{fig:2026-12-10_eslikdj0_part-old/taux-par-classe-strate-boisement.png}}) ;
  - la population brute a un escalier parfait (rapport {{2026-12-10_eslikdj0_population:rapport_classe_extreme}}), mais la densité n'a plus de lien (p-value {{2026-12-10_eslikdj0_densite-population:p_value}}) ;
  - la longueur de routes près de la forêt garde son gradient à surface boisée comparable (rho {{2026-12-10_eslikdj0_longueur-routes-foret:rho_forêt T1}}, {{2026-12-10_eslikdj0_longueur-routes-foret:rho_forêt T2}}, {{2026-12-10_eslikdj0_longueur-routes-foret:rho_forêt T3}} dans les trois strates), mais les strates de surface boisée ne retirent pas la taille de la commune.
  Aucune analyse ne teste encore deux facteurs ensemble, ni une cible rapportée à la surface (feux par km²).
- **MDF ou IFM.** Sur les mêmes jours (2024-2025), les deux classent les jours : rho {{2026-12-09_eslikdj0_niveau-j1-feux-2:rho_mdf_memes_jours}} pour la MDF J1, {{2026-12-09_eslikdj0_niveau-j1-feux-2:ifm_rho_spearman}} pour l'IFM ; rapport {{2026-12-09_eslikdj0_niveau-j1-feux-2:rapport_classe_extreme}} entre niveaux extrêmes de la MDF (3 niveaux), {{2026-12-09_eslikdj0_niveau-j1-feux-2:ifm_rapport_classe_extreme}} entre quintiles extrêmes de l'IFM (5 classes) : les deux rapports ne portent pas sur le même nombre de classes ({{fig:2026-12-09_eslikdj0_niveau-j1-feux-2/comparaison-ifm-memes-jours.png}}). L'IFM couvre 20 saisons ({{2026-12-09_eslikdj0_ifm-feux:feux}} feux) ; la MDF 2 saisons ({{2026-12-09_eslikdj0_niveau-j1-feux-2:feux}} feux). La MDF est le niveau officiel publié ; l'IFM est approché depuis SIM2.
- **Référence actuelle de déclenchement** (`docs/resultats/indicateurs.md` § 4, commune × jour, 2024-2025) : la règle MDF J1 ≥ 2 couvre 62,2 % des feux pour 23,1 % de communes-jours déclenchés en Gironde, 41,0 % pour 8,8 % dans les Landes, 58,3 % pour 18,5 % en Lot-et-Garonne ; la part de fausses alertes dépasse 99 % partout, parce que l'événement est rare. Aucune référence n'est encore calculée au grain département × jour.
- **Ce qui manque.**
  - une cible par km² (forêt ou commune) pour les facteurs structurels ;
  - un test à plusieurs facteurs (boisement et routes ensemble, conifères à boisement comparable) ;
  - le bâti au contact de la forêt (BD TOPO bâtiments, non ingéré) ;
  - le trafic des départementales forestières ;
  - plus de 2 saisons de MDF ;
  - la référence de fausses alertes au grain département × jour ;
  - la certitude réelle des causes (56 % de causes inconnues).

## Recommandations d'ensemble

1. **Arbre de KPI proposé après élagage.**
   - Météo (composante quotidienne) : IFM pour construire et calibrer l'indice sur 20 saisons ; MDF J1 ≥ 2 comme référence officielle de décision, MDF J2 ≥ 2 comme pré-alerte.
   - Combustible (composante structurelle) : taux de boisement et part de conifères fusionnés en un seul sous-indice.
   - Voies au contact de la forêt (composante structurelle) : longueur de routes revêtues à moins de 50 m de la forêt, ou chemins, pas les deux.
   - En attente (hors indice tant que les réserves ne sont pas levées) : trafic national, population brute, lits touristiques par habitant, zonage OLD.
   - Écarté : densité de population.
2. **MDF ou IFM pour le pilotage.** Piloter avec la MDF J1 ≥ 2 : c'est le niveau officiel, et la règle à battre. Construire la composante météo de l'indice avec l'IFM, seul disponible sur toute la période pour fixer un seuil ; l'indice n'est adopté que s'il fait mieux que la MDF J1 ≥ 2 sur les mêmes jours.
3. **Ordre des prochaines étapes.**
   1. Trancher en groupe les verdicts, puis les enregistrer avec `_commun/verdict.py`.
   2. Lever les réserves qui changent l'arbre : cible par km² ; boisement et routes testés ensemble ; conifères à boisement comparable.
   3. Construire l'indice : composante structurelle (combustible, voies) × composante météo (IFM), par commune × jour.
   4. Fixer le seuil sur l'historique IFM, en gardant 2024-2025 pour l'évaluation.
   5. Évaluer avant / après sur 2024-2025 contre la règle MDF J1 ≥ 2, aux deux mailles : commune × jour (référence de `docs/resultats/indicateurs.md` § 4 : rappel et charge, la part de fausses alertes restant au-dessus de 99 %) et département × jour (référence à calculer d'abord avec la même règle).
4. **Confiance d'ensemble : moyenne.** Les deux composantes météo et le combustible reposent sur des chiffres nets ; la place des facteurs humains dépend de tests qui restent à faire.
