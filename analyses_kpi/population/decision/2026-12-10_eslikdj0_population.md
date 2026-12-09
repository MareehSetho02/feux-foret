# Interprétation · population · 2026-12-10_eslikdj0_population

## Hypothèse et question
Plus une commune a d'habitants, plus elle compte de départs de feu ? Population brute, testée pour comparaison : le README rappelle qu'elle suit la taille de la commune et demande aussi une densité ou un ratio.

## Données et période
Une ligne par commune ({{lignes}} communes, {{feux}} feux de juin à septembre, saisons 2006 à 2025, exposition = nombre de saisons). KPI : population légale. Contrôle : 3 strates de taux de boisement.

## Ce que montrent les chiffres et les graphiques
- Escalier parfait : {{taux:1}} dans les plus petites communes (moins de {{csv:taux-par-classe.csv:1:kpi_max}} habitants), {{taux:5}} dans les plus peuplées (rapport {{rapport_classe_extreme}}, monotonie {{monotonie}}, rho {{rho_spearman}} ; {{fig:taux-par-classe.png}}).
- Même sens dans les trois départements (rapport {{rapport_dep_33}} en Gironde, {{rapport_dep_40}} dans les Landes, {{rapport_dep_47}} en Lot-et-Garonne).
- À boisement comparable ({{fig:taux-par-classe-strate-boisement.png}}), le taux monte dans chaque strate (rho {{rho_boisement T1}}, {{rho_boisement T2}}, {{rho_boisement T3}}, monotonie 1 dans les trois).
- Mais rapportée à la surface (analyse `densite-population`), la population ne montre plus de lien d'ensemble : le gradient de la population brute suit surtout la taille de la commune.
- Le nuage par commune : {{fig:nuage-communes.png}}.

## Leviers de décision
- **Retenu.** Pour : tous les critères communs passent, y compris à boisement comparable. Contre : le README demande une densité ou un ratio, et la densité est rejetée ; une commune plus peuplée est souvent plus grande. Conséquence : un facteur qui ferait double emploi avec la taille de la commune.
- **À creuser.** Pour : séparer l'effet « nombre d'habitants » de l'effet « taille », par une cible rapportée à la surface (feux par km² de forêt). Contre : aucun critère commun n'échoue. Conséquence : facteur en attente.
- **Rejeté.** Pour : le critère propre du README (densité) échoue. Contre : le lien de la population brute est très régulier. Conséquence : la population sort de l'indice.

## Recommandation
1. **Option recommandée : à creuser**, alors que le verdict proposé est retenu. Le critère propre du README demande une mesure qui ne suive pas la taille de la commune ; la densité, qui en est une, n'est pas liée aux feux (analyse `densite-population`).
2. **Rôle** : aucun facteur propre tant que l'effet de taille n'est pas séparé ; ne pas cumuler avec la longueur de routes et le taux de boisement, qui suivent eux aussi la taille de la commune.
3. **Seuil** : aucun.
4. **Pour lever la réserve principale** (effet de taille) : refaire le test avec une cible rapportée à la surface de forêt (feux par km² de forêt) ou à surface de commune comparable.
5. **Confiance : moyenne** : le désaccord entre population brute et densité est net, mais la densité couvre toute la commune, pas seulement les abords de la forêt.

## Réserves
- Population légale récente appliquée à 2006-2025.
- Grain commune : rho non comparable aux autres grains.
- Association n'est pas causalité.

## Questions à trancher
- Accepte-t-on un facteur qui suit la taille de la commune, ou exige-t-on une cible par km² pour tous les facteurs structurels ?

## Décision à prendre (synthèse)
Décider si la population brute peut entrer dans l'indice alors que la densité est rejetée.

## Recommandation (synthèse)
À creuser (≠ verdict proposé) : effet de taille de commune, la densité ne suit pas ; confiance moyenne.
