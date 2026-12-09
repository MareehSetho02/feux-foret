# Interprétation · interface_foret_habitation · 2026-12-10_eslikdj0_part-old-involontaires

## Hypothèse et question
Le README précise : « en particulier d'origine humaine involontaire ». Même test que `part-old`, sur les seuls feux involontaires de particuliers.

## Données et période
Une ligne par commune ({{lignes}} communes, seulement {{feux}} feux involontaires de particuliers de juin à septembre, saisons 2006 à 2025). KPI : surface OLD / surface de la commune. Référence : taux de boisement de l'édition. Même règle pour le critère propre que dans `part-old`.

## Ce que montrent les chiffres et les graphiques
- Escalier parfait mais faible : {{taux:1}} dans le quintile le plus bas, {{taux:5}} dans le plus haut (rapport {{rapport_classe_extreme}}, monotonie {{monotonie}}, rho {{rho_spearman}} ; {{fig:taux-par-classe.png}}).
- Le taux de boisement fait un peu moins bien en monotonie ({{ref_monotonie}}) mais a un rho plus fort ({{ref_rho_spearman}}) ; comparaison : {{fig:comparaison-boisement.png}}.
- Par département, aucun rho n'est significatif : p-value {{csv:resume-par-departement.csv:33:p_value}} en Gironde, {{csv:resume-par-departement.csv:40:p_value}} dans les Landes, {{csv:resume-par-departement.csv:47:p_value}} en Lot-et-Garonne ({{csv:resume-par-departement.csv:47:feux}} feux seulement).
- À boisement comparable ({{fig:taux-par-classe-strate-boisement.png}}) : rapport {{rapport_référence T1}} et {{rapport_référence T2}} dans les deux strates peu boisées (p-value {{csv:resume-par-strate-boisement.csv:référence T1:p_value}} et {{csv:resume-par-strate-boisement.csv:référence T2:p_value}}), mais {{rapport_référence T3}} dans la plus boisée, où se trouvent {{csv:resume-par-strate-boisement.csv:référence T3:feux}} des {{feux}} feux. La règle passe de justesse (2 strates sur 3).

## Leviers de décision
- **Retenu.** Pour : les critères passent, y compris la règle du critère propre. Contre : {{feux}} feux seulement, aucun département significatif, sens inverse dans la strate qui porte la plupart des feux. Conséquence : un facteur fragile.
- **À creuser.** Pour : trop peu de feux pour conclure ; 56 % des causes sont inconnues. Contre : aucun critère n'échoue. Conséquence : en attente d'une cible plus large.
- **Rejeté.** Pour : sens inverse là où sont les feux. Contre : les critères passent. Conséquence : l'OLD sort de l'indice.

## Recommandation
1. **Option recommandée : à creuser**, alors que le verdict proposé est retenu. La règle passe sur deux strates aux p-values non significatives, et la strate la plus boisée, qui porte la plupart des feux, va dans l'autre sens.
2. **Rôle** : aucun dans l'indice pour l'instant.
3. **Seuil** : aucun.
4. **Pour lever la réserve principale** (effectif) : élargir la cible aux feux humains (`nb_feux_humains`) ou aux accidentels, et refaire le test.
5. **Confiance : faible** : {{feux}} feux et des p-values non significatives par groupe.

## Réserves
- {{feux}} feux sur la période ; 56 % des causes sont inconnues.
- Mêmes réserves que `part-old` (zonage 2026, obligation et non bâti réel, grain commune).
- Association n'est pas causalité.

## Questions à trancher
- Retient-on une cible plus large (feux humains) pour les facteurs humains ?

## Décision à prendre (synthèse)
Ne pas retenir l'OLD sur les feux involontaires avant un test sur une cible plus large.

## Recommandation (synthèse)
À creuser (≠ verdict proposé) : 134 feux, sens inverse en strate boisée ; confiance faible.
