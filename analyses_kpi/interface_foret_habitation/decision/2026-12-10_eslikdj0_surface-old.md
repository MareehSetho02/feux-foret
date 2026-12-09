# Interprétation · interface_foret_habitation · 2026-12-10_eslikdj0_surface-old

## Hypothèse et question
Même hypothèse que `part-old`, avec la surface OLD brute (m²), comparée à la surface boisée brute de l'édition, comme le README le formule (« si `surface_old_m2` n'apporte rien de plus que `surface_foret_m2` »).

## Données et période
Une ligne par commune ({{lignes}} communes, {{feux}} feux de juin à septembre, saisons 2006 à 2025). KPI : surface OLD (zonage 2026). Référence et strates : surface boisée de l'édition BD Forêt.

## Ce que montrent les chiffres et les graphiques
- {{taux:1}} dans le quintile le plus bas, {{taux:5}} dans le plus haut (rapport {{rapport_classe_extreme}}, monotonie {{monotonie}}, rho {{rho_spearman}} ; {{fig:taux-par-classe.png}}). Le quintile 2 est sous le quintile 1.
- La surface boisée fait mieux sur les mêmes communes : rapport {{ref_rapport_classe_extreme}}, monotonie {{ref_monotonie}}, rho {{ref_rho_spearman}} ({{fig:comparaison-boisement.png}}).
- À surface boisée comparable ({{fig:taux-par-classe-strate-boisement.png}}), le lien tient : rapport {{rapport_référence T1}}, {{rapport_référence T2}}, {{rapport_référence T3}} ; rho {{rho_référence T1}}, {{rho_référence T2}}, {{rho_référence T3}}. La règle du critère propre passe (3 strates sur 3).
- Mais la version en part (`part-old`, rapportée à la surface de la commune) ne montre plus rien à boisement comparable : ce qui reste ici suit la taille de la commune, que les strates de surface boisée ne retirent pas.

## Leviers de décision
- **Retenu.** Pour : tous les critères passent, y compris la règle du critère propre sur les surfaces. Contre : la surface boisée seule fait mieux ; la version en part échoue ; effet de taille. Conséquence : doublon partiel du combustible et de la taille de la commune.
- **À creuser.** Pour : le désaccord entre surface et part demande une cible par km² avant de conclure. Contre : la règle passe sur les surfaces. Conséquence : pas de facteur OLD pour l'instant.
- **Rejeté.** Pour : la part OLD n'apporte rien. Contre : la surface OLD apporte quelque chose à surface boisée comparable. Conséquence : l'OLD sort de l'indice.

## Recommandation
1. **Option recommandée : à creuser**, alors que le verdict proposé est retenu. Le critère propre passe sur les surfaces brutes mais échoue sur les parts (`part-old`), et la surface boisée seule discrimine mieux ({{fig:comparaison-boisement.png}}).
2. **Rôle** : aucun facteur distinct ; le combustible porte l'information.
3. **Seuil** : aucun.
4. **Pour lever la réserve principale** (effet de taille de commune) : refaire le test avec une cible par km² ; ajouter une mesure du bâti au contact de la forêt.
5. **Confiance : moyenne** : la règle passe ici, et c'est la comparaison avec `part-old` qui fonde la recommandation.

## Réserves
- Surfaces brutes : elles suivent la taille de la commune.
- Zonage 2026 appliqué à toutes les saisons ; obligation et non bâti réel.
- Grain commune : rho non comparable aux autres grains.
- Association n'est pas causalité.

## Questions à trancher
- Juge-t-on le critère propre sur les surfaces (passe) ou sur les parts (échoue) ?

## Décision à prendre (synthèse)
Trancher entre la lecture en surface (retenu) et la lecture en part (à creuser) du critère propre.

## Recommandation (synthèse)
À creuser (≠ verdict proposé) : la part OLD n'apporte rien, la surface boisée fait mieux ; confiance moyenne.
