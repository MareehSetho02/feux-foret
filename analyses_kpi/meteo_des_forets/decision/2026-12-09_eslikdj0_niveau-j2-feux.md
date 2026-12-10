# Interprétation · meteo_des_forets · 2026-12-09_eslikdj0_niveau-j2-feux

## Hypothèse et question
Le niveau annoncé deux jours avant (J2) permet-il, comme celui de la veille, de repérer les jours à plus de départs de feu ?

## Données et période
Même cadre que l'analyse J1 : 2024 et 2025, {{lignes}} commune-jours, {{feux}} feux ; {{depjour_lignes}} département-jours au grain départemental.

## Ce que montrent les chiffres et les graphiques
- Entre les niveaux 1 et 2, J2 sépare aussi bien que J1 : {{taux:1}} au niveau 1 contre {{taux:2}} au niveau 2 (même ordre de grandeur que J1, section précédente). Voir {{fig:taux-par-classe.png}}.
- Le niveau 3 casse l'escalier : {{taux:3}}, moins qu'au niveau 2. D'où la monotonie de {{monotonie}} et le rapport de {{rapport_classe_extreme}} entre niveaux extrêmes.
- Ce niveau 3 repose sur {{depjour_effectif_min_classe}} département-jours et {{csv:taux-par-niveau.csv:3:feux}} feux ; il n'a jamais été annoncé en J2 dans les Landes, et le Lot-et-Garonne n'y a aucun feu ({{fig:taux-par-niveau-departement.png}}).
- L'IFM des mêmes jours reste régulier (rapport {{ifm_rapport_classe_extreme}}, monotonie {{ifm_monotonie}} ; {{fig:comparaison-ifm-memes-jours.png}}).

## Leviers de décision
- **Retenu.** Pour : même saut que J1 entre les niveaux 1 et 2. Contre : monotonie {{monotonie}} et rapport {{rapport_classe_extreme}} sous les seuils de « retenu ». Conséquence : J2 entrerait dans l'arbre comme facteur au même titre que J1.
- **À creuser.** Pour : l'échec des critères vient seulement du niveau 3, trop rare ({{depjour_effectif_min_classe}} département-jours, sous le minimum de 10). Contre : la partie utile (niveau 1 contre niveaux ≥ 2) est déjà nette. Conséquence : J2 sert de pré-alerte à deux jours (J2 ≥ 2), sans seuil au niveau 3.
- **Rejeté.** Pour : rapport {{rapport_classe_extreme}} et irrégularité. Contre : p-value {{p_value}}, sens identique dans les 3 départements ; ce serait jeter une information d'anticipation utile. Conséquence : pas de pré-alerte à deux jours tirée de la Météo des forêts.

## Recommandation
1. **Option recommandée : à creuser** (identique au verdict proposé).
2. **Rôle** : pré-alerte, en amont de la décision prise sur J1.
3. **Seuil** : J2 ≥ 2 pour la pré-alerte ; le niveau 3 en J2 n'est pas utilisable ({{fig:taux-par-classe.png}}).
4. **Pour lever la réserve principale** (niveau 3 trop rare) : plus de saisons (2026 quand la BDIFF sera publiée, archives antérieures à demander) et une analyse de l'écart entre J2 et J1 le même jour (le niveau révisé à la hausse ou à la baisse).
5. **Confiance : faible à moyenne** : le seuil J2 ≥ 2 suit J1, mais tout le reste repose sur très peu de jours.

## Réserves
- Mêmes réserves que J1 : 2 saisons, niveau départemental.
- Le niveau 3 en J2 repose sur {{depjour_effectif_min_classe}} département-jours : sous le minimum de 10 au grain départemental (le critère commun, compté en commune-jours, le laisse passer).

## Questions à trancher
- Utilise-t-on J2 ≥ 2 comme pré-alerte (moyens pré-positionnés, vigilance) ?
- Faut-il étudier les révisions entre J2 et J1 avant de l'utiliser ?

## Décision à prendre (synthèse)
Garder J2 ≥ 2 comme pré-alerte à deux jours, sans seuil au niveau 3.

## Recommandation (synthèse)
À creuser ; pré-alerte J2 ≥ 2, niveau 3 non utilisé ; confiance faible à moyenne.
