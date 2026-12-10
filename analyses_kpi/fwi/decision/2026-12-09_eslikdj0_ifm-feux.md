# Interprétation · fwi · 2026-12-09_eslikdj0_ifm-feux

## Hypothèse et question
Les jours où l'indice forêt météo (IFM) d'une commune est élevé, y a-t-il plus de départs de feu dans cette commune ?

## Données et période
Commune × jour de juin à septembre, saisons 2006 à 2025 (saisons BDIFF publiées) : {{lignes}} commune-jours et {{feux}} feux de saison. L'IFM est calculé par le projet à partir de la météo SIM2 de Météo-France (maille de 8 km), sur la maille où la commune a le plus de forêt.

## Ce que montrent les chiffres et les graphiques
- Le taux de feux monte à chaque quintile d'IFM, sans exception : {{taux:1}} dans le quintile le plus bas, {{taux:5}} dans le plus haut (rapport {{rapport_classe_extreme}}, monotonie {{monotonie}}). Le quintile le plus haut (IFM de {{csv:taux-par-classe.csv:5:kpi_min}} à {{csv:taux-par-classe.csv:5:kpi_max}}) regroupe {{csv:taux-par-classe.csv:5:part_feux|%}} des feux ({{fig:taux-par-classe.png}}).
- Le même escalier se voit dans chaque département ({{fig:taux-par-classe-departement.png}}) : rapport {{rapport_dep_33}} en Gironde, {{rapport_dep_40}} dans les Landes, {{rapport_dep_47}} en Lot-et-Garonne, monotonie 1 partout. Les Landes ont déjà beaucoup de feux les jours d'IFM faible, d'où un rapport plus petit.
- Saison par saison ({{fig:stabilite-par-saison.png}}), le lien va dans le bon sens dans {{part_saisons_meme_sens|%}} des saisons, mais l'escalier n'est parfait que dans {{part_saisons_monotonie_1|%}} des saisons. Deux saisons s'écartent : 2006 (rapport {{csv:resume-par-saison.csv:2006:rapport_classe_extreme}}, {{csv:resume-par-saison.csv:2006:feux}} feux) et 2023 (rapport {{csv:resume-par-saison.csv:2023:rapport_classe_extreme}}, p-value {{csv:resume-par-saison.csv:2023:p_value}}).

## Leviers de décision
- **Retenu.** Pour : tous les critères communs et le critère durci du README passent dans les 3 départements ; 20 saisons d'historique, contre 2 pour la Météo des forêts. Contre : IFM approché, pas l'officiel ; escalier irrégulier dans la plupart des saisons prises seules ; Landes juste au-dessus du seuil durci de 3. Conséquence : l'IFM devient la branche « danger météorologique » de l'arbre, en continu dans l'indice ; le seuil se calibre sur ses quintiles ou ses valeurs.
- **À creuser.** Pour : prudence tant que l'IFM officiel n'est pas comparé ; 2006 et 2023 ne sont pas expliquées. Contre : aucun critère n'échoue ; on se priverait du seul facteur météo à long historique. Conséquence : la branche météo reste portée par la Météo des forêts seule (2 saisons) ; pas de calibration de seuil possible sur l'historique.
- **Rejeté.** Pour : aucun argument tiré des chiffres. Contre : contredit toutes les mesures. Conséquence : l'indice n'aurait plus de composante météo quotidienne historique.

## Recommandation
1. **Option recommandée : retenu** (identique au verdict proposé).
2. **Rôle** : facteur de décision météo principal de l'indice, en continu ; il complète la Météo des forêts (référence officielle) et sert à la recalibrer sur 20 saisons.
3. **Seuil** : partir du quintile haut (IFM ≥ {{csv:taux-par-classe.csv:5:kpi_min}}, {{taux:5}}) pour la pré-alerte, à confirmer par l'évaluation avant / après contre la référence MDF J1 ≥ 2.
4. **Pour lever la réserve principale** (IFM approché) : obtenir l'IFM officiel (EWDS, clé d'API à demander) ou les valeurs départementales de Météo-France, et refaire cette analyse ; regarder pourquoi 2006 et 2023 s'écartent (feux hors forêt, causes, météo atypique).
5. **Confiance : forte** sur le sens et la régularité du lien (3 départements, 20 saisons, {{fig:taux-par-classe-departement.png}}) ; moyenne sur la valeur exacte du seuil (indice approché).

## Réserves
- IFM approché (formules canadiennes appliquées à SIM2, maille 8 km) : pas l'IFM officiel EWDS ou EFFIS.
- Les jours qui se suivent se ressemblent : la p-value est trop optimiste, d'où le poids donné à la stabilité par saison et par département.
- 2006 et 2023 ne suivent pas le lien ; l'analyse ne dit pas pourquoi.

## Questions à trancher
- Accepte-t-on un IFM approché comme facteur de décision en attendant l'officiel ?
- L'IFM remplace-t-il la Météo des forêts dans l'indice, ou la complète-t-il (pré-alerte, recalibrage) ?
- Quel seuil d'IFM tester dans l'évaluation avant / après ?

## Décision à prendre (synthèse)
Retenir l'IFM approché comme facteur météo continu de l'indice, et décider s'il remplace ou complète la Météo des forêts.

## Recommandation (synthèse)
Retenu ; facteur météo principal, seuil de pré-alerte à partir du quintile haut (IFM ≥ {{csv:taux-par-classe.csv:5:kpi_min}}) ; confiance forte.
