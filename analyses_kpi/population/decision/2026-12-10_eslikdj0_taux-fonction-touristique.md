# Interprétation · population · 2026-12-10_eslikdj0_taux-fonction-touristique

## Hypothèse et question
Les communes qui accueillent beaucoup de touristes par rapport à leurs habitants ont-elles plus de départs de feu ? Mesure demandée par le README (capacité touristique rapportée à la population).

## Données et période
Une ligne par commune ({{lignes}} communes, {{feux}} feux de juin à septembre, saisons 2006 à 2025, exposition = nombre de saisons). KPI : `taux_fonction_touristique` de `gold_commune_tourisme` (lits touristiques / population ; hôtel × 2, camping × 3, résidence secondaire × 5). Contrôle : 3 strates de taux de boisement.

## Ce que montrent les chiffres et les graphiques
- Courbe en creux puis en hausse : {{taux:1}} dans les communes sans tourisme, {{taux:3}} au milieu, {{taux:5}} dans le quintile le plus touristique (plus de {{csv:taux-par-classe.csv:5:kpi_min}} lit par habitant) ; rapport {{rapport_classe_extreme}}, monotonie {{monotonie}} ({{fig:taux-par-classe.png}}).
- Le lien vient des Landes : rho {{rho_dep_40}} et rapport {{rapport_dep_40}} ; en Gironde rho {{rho_dep_33}} (p-value {{csv:resume-par-departement.csv:33:p_value}}), en Lot-et-Garonne rho {{rho_dep_47}} (p-value {{csv:resume-par-departement.csv:47:p_value}}).
- À boisement comparable ({{fig:taux-par-classe-strate-boisement.png}}), le sens est négatif dans les deux strates peu boisées (rho {{rho_boisement T1}}, {{rho_boisement T2}}) et positif dans la plus boisée (rho {{rho_boisement T3}}, rapport {{csv:resume-par-strate-boisement.csv:boisement T3:rapport_classe_extreme}}).
- Le nuage ({{fig:nuage-communes.png}}) : la plupart des communes à plus de 2 feux par saison ont moins de 1,5 lit par habitant, mais quelques-unes sont très touristiques ; les communes à plus de 5 lits par habitant ont des taux de feux très variés.

## Leviers de décision
- **À creuser.** Pour : lien positif dans les communes très boisées et dans les Landes, cohérent avec l'état des lieux du 8/12 cité par le README (× 1,26 pour les feux involontaires de particuliers). Contre : monotonie {{monotonie}}, lien absent en Gironde et en Lot-et-Garonne. Conséquence : facteur en attente d'un test ciblé.
- **Retenu.** Pour : p-value {{p_value}}, rapport {{rapport_classe_extreme}}. Contre : la monotonie est sous le seuil de 0,75. Conséquence : facteur porté par un seul département.
- **Rejeté.** Pour : pas d'escalier, sens qui change selon le boisement. Contre : effet net dans les Landes. Conséquence : le tourisme sort de l'indice.

## Recommandation
1. **Option recommandée : à creuser** (identique au verdict proposé).
2. **Rôle** : candidat à un facteur « pression touristique » limité aux communes très boisées, à confirmer avant toute pondération.
3. **Seuil** : aucun pour l'instant.
4. **Pour lever la réserve principale** (lien porté par les Landes, sens qui change selon le boisement) : refaire le test sur les feux involontaires de particuliers (`nb_involontaires_particulier`, cible citée par le README) et sur la strate la plus boisée seule ; regarder si les communes du littoral landais portent le lien.
5. **Confiance : faible** : chiffres contradictoires d'un département et d'une strate à l'autre.

## Réserves
- Capacité d'hébergement récente appliquée à 2006-2025 ; aucune fréquentation réelle.
- Conventions de conversion en lits (README § 4).
- Grain commune : rho non comparable aux autres grains.
- Association n'est pas causalité.

## Questions à trancher
- Faut-il refaire le test sur les feux involontaires de particuliers avant de décider ?
- Un facteur touristique limité aux communes très boisées est-il utile au SDIS 33 ?

## Décision à prendre (synthèse)
Garder le tourisme en attente d'un test ciblé (feux involontaires, communes boisées) ou l'écarter.

## Recommandation (synthèse)
À creuser ; lien porté par les Landes et les communes très boisées ; confiance faible.
