# Interprétation · population · 2026-12-10_eslikdj0_densite-population

## Hypothèse et question
Plus une commune accueille de monde, plus elle compte de départs de feu ? Le README demande de tester une densité (population / surface), car la population brute suit la taille de la commune.

## Données et période
Une ligne par commune ({{lignes}} communes, {{feux}} feux de juin à septembre, saisons 2006 à 2025, exposition = nombre de saisons). KPI : population légale / surface de la commune (hab/km²). Contrôle : 3 strates de taux de boisement (forêt de l'édition BD Forêt / surface de la commune).

## Ce que montrent les chiffres et les graphiques
- Pas d'escalier : {{taux:1}} dans les communes les moins denses, {{taux:3}} au milieu, {{taux:5}} dans les plus denses ; la courbe est en creux (rapport {{rapport_classe_extreme}}, monotonie {{monotonie}}, rho {{rho_spearman}}, p-value {{p_value}} ; {{fig:taux-par-classe.png}}).
- Les départements ne vont pas dans le même sens : rho {{rho_dep_33}} en Gironde, {{rho_dep_40}} dans les Landes, {{rho_dep_47}} en Lot-et-Garonne.
- À boisement comparable ({{fig:taux-par-classe-strate-boisement.png}}), le taux dépend d'abord de la strate : la strate la plus boisée est loin au-dessus des deux autres à toute densité. Dans les deux strates peu boisées, le taux monte avec la densité (rho {{rho_boisement T1}} et {{rho_boisement T2}}), à un niveau bas ; dans la strate la plus boisée, il ne monte pas (rho {{rho_boisement T3}}).
- Le nuage par commune : {{fig:nuage-communes.png}}.

## Leviers de décision
- **Rejeté.** Pour : p-value {{p_value}}, rapport sous 1, sens différent selon les départements. Contre : un lien positif existe dans les communes peu boisées. Conséquence : pas de facteur « densité » dans l'indice.
- **À creuser.** Pour : l'effet positif dans les strates peu boisées. Contre : il porte sur peu de feux ({{csv:resume-par-strate-boisement.csv:boisement T1:feux}} et {{csv:resume-par-strate-boisement.csv:boisement T2:feux}} feux sur {{feux}}). Conséquence : un éventuel facteur limité aux communes peu boisées.
- **Retenu.** Pour : aucun argument tiré des chiffres d'ensemble. Contre : aucun critère commun ne passe. Conséquence : facteur sans gradient.

## Recommandation
1. **Option recommandée : rejeté** (identique au verdict proposé).
2. **Rôle** : aucun dans l'indice sous cette forme ; la présence humaine pourrait passer par l'interface forêt-habitation, qui croise habitat et forêt.
3. **Seuil** : aucun.
4. **Pour lever la réserve principale** (densité mesurée sur toute la commune, pas près de la forêt) : une densité de population au contact de la forêt, si une source la permet.
5. **Confiance : moyenne** : le rejet d'ensemble est net, mais le lien dans les strates peu boisées ({{fig:taux-par-classe-strate-boisement.png}}) montre que la forêt masque une partie de l'effet.

## Réserves
- Population légale récente appliquée à 2006-2025 ; pas de population estivale journalière.
- Grain commune : le rho ne se compare pas aux analyses commune × saison ou commune × jour.
- 3 strates de boisement seulement.
- Association n'est pas causalité.

## Questions à trancher
- La pression humaine entre-t-elle dans l'indice par la densité, par l'interface forêt-habitation, ou pas du tout ?

## Décision à prendre (synthèse)
Rejeter la densité de population comme facteur de l'indice.

## Recommandation (synthèse)
Rejeté ; effet positif seulement en commune peu boisée ; confiance moyenne.
