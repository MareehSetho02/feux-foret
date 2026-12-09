# Interprétation · interface_foret_habitation · 2026-12-10_eslikdj0_part-old

## Hypothèse et question
Plus une commune a de terrains au contact de la forêt (zonage des obligations légales de débroussaillement, OLD), plus elle compte de départs de feu ? Critère propre du README : l'OLD doit apporter plus que le seul taux de boisement, sinon « à creuser ».

## Données et période
Une ligne par commune ({{lignes}} communes, {{feux}} feux de juin à septembre, saisons 2006 à 2025, exposition = nombre de saisons). KPI : surface OLD / surface de la commune (zonage 2026). Référence : taux de boisement de l'édition BD Forêt, sur les mêmes communes. Le critère propre est rendu opérationnel par le script (règle écrite avant les résultats) : dans chacune des 3 strates de taux de boisement, l'OLD doit garder un gradient positif avec un rapport ≥ 1,5, dans au moins 2 strates sur 3.

## Ce que montrent les chiffres et les graphiques
- Seule, la part OLD a un escalier parfait : {{taux:1}} dans le quintile le plus bas, {{taux:5}} dans le plus haut (rapport {{rapport_classe_extreme}}, monotonie {{monotonie}}, rho {{rho_spearman}} ; {{fig:taux-par-classe.png}}).
- Le taux de boisement, sur les mêmes communes, fait mieux : rapport {{ref_rapport_classe_extreme}}, rho {{ref_rho_spearman}} ({{fig:comparaison-boisement.png}}).
- À boisement comparable ({{fig:taux-par-classe-strate-boisement.png}}), le gradient disparaît : rapport {{rapport_référence T1}}, {{rapport_référence T2}}, {{rapport_référence T3}} dans les trois strates (rho {{rho_référence T1}}, {{rho_référence T2}}, {{rho_référence T3}}, p-value ≥ 0,05 partout). Dans la strate la plus boisée, le taux baisse même quand la part OLD monte, à partir de la classe 2.
- Le critère propre n'est rempli que dans 1 strate sur 3 : verdict plafonné à « à creuser ».

## Leviers de décision
- **À creuser.** Pour : c'est la règle du README ; l'OLD suit le boisement sans rien y ajouter. Contre : le lien d'ensemble est très régulier. Conséquence : pas de facteur OLD distinct ; le combustible porte l'information.
- **Retenu.** Pour : tous les critères communs passent. Contre : contredit le critère propre ; doublon du combustible. Conséquence : la même forêt compterait deux fois dans l'indice.
- **Rejeté.** Pour : rien à boisement comparable. Contre : le zonage OLD reste l'outil réglementaire du SDIS. Conséquence : l'OLD sort de l'indice, il reste un outil de prévention.

## Recommandation
1. **Option recommandée : à creuser** (identique au verdict proposé).
2. **Rôle** : pas de facteur distinct dans l'indice ; l'OLD sert à la prévention (contrôles de débroussaillement) dans les communes déjà repérées par le combustible.
3. **Seuil** : aucun.
4. **Pour lever la réserve principale** (le zonage mesure une obligation, pas des maisons) : une mesure du bâti à moins de 200 m de la forêt (BD TOPO bâtiments, nouvelle source à ajouter selon `docs/modelisation/ajouter_une_source.md`).
5. **Confiance : forte** : à boisement comparable, le gradient disparaît dans les trois strates ({{fig:taux-par-classe-strate-boisement.png}}).

## Réserves
- Zonage 2026 appliqué à toutes les saisons ; il mesure une obligation, ni la présence réelle de maisons ni la conformité.
- Le premier quintile contient des parts OLD nulles à l'arrondi près (de {{csv:taux-par-classe.csv:1:kpi_min}} à {{csv:taux-par-classe.csv:1:kpi_max}}) : les zéros ne forment donc pas une classe 0 à part.
- Grain commune : rho non comparable aux autres grains.
- Association n'est pas causalité.

## Questions à trancher
- L'OLD reste-t-il hors de l'indice tant qu'il n'existe pas de mesure du bâti ?
- Faut-il ajouter la source BD TOPO bâtiments ?

## Décision à prendre (synthèse)
Écarter la part OLD comme facteur distinct (doublon du boisement), ou attendre une mesure du bâti.

## Recommandation (synthèse)
À creuser ; aucun apport à boisement comparable ; confiance forte.
