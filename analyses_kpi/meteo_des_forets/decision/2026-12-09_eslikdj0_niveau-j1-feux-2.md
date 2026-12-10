# Interprétation · meteo_des_forets · 2026-12-09_eslikdj0_niveau-j1-feux-2

## Hypothèse et question
Quand Météo-France annonce la veille (J1) un niveau de danger élevé pour le département, y a-t-il plus de départs de feu dans ses communes le lendemain ?

## Données et période
Commune × jour des saisons où la Météo des forêts est publiée et où les feux BDIFF existent : 2024 et 2025 seulement, {{lignes}} commune-jours et {{feux}} feux. Le niveau est départemental : le même test est refait sur {{depjour_lignes}} département-jours.

## Ce que montrent les chiffres et les graphiques
- Plus le niveau J1 est haut, plus il y a de feux : {{taux:1}} au niveau 1, {{taux:2}} au niveau 2, {{taux:3}} au niveau 3 ({{fig:taux-par-classe.png}}). Le taux monte à chaque niveau (monotonie {{monotonie}}), mais presque tout l'écart se fait entre le niveau 1 et le niveau 2 ; le niveau 3 ajoute peu.
- Les jours de niveau 1 restent nombreux : ils portent {{csv:taux-par-niveau.csv:1:part_feux|%}} des feux, autant que les jours de niveau 2 ({{csv:taux-par-niveau.csv:2:part_feux|%}}). Le niveau 3 n'en porte que {{csv:taux-par-niveau.csv:3:part_feux|%}} ; le niveau 4 n'a jamais été annoncé.
- Dans chaque département, le taux monte à chaque niveau ({{fig:taux-par-niveau-departement.png}}) : monotonie {{monotonie_dep_33}} en Gironde, {{monotonie_dep_40}} dans les Landes, {{monotonie_dep_47}} en Lot-et-Garonne ; le Lot-et-Garonne n'a que {{csv:resume-par-departement.csv:47:feux}} feux sur la période.
- Au grain département × jour, le lien tient (rho {{depjour_rho_spearman}}, p-value {{depjour_p_value}}), mais le niveau 3 ne compte que {{depjour_effectif_min_classe}} département-jours.
- Sur les mêmes commune-jours, l'IFM en quintiles donne un escalier régulier (rapport {{ifm_rapport_classe_extreme}} sur 5 classes, contre {{rapport_classe_extreme}} sur 3 niveaux pour la Météo des forêts ; {{fig:comparaison-ifm-memes-jours.png}}).

## Leviers de décision
- **Retenu.** Pour : tous les critères communs passent, dans les 3 départements et au grain département × jour ; c'est la référence officielle déjà utilisée pour décider. Contre : 2 saisons seulement ; l'effet tient surtout au passage du niveau 1 au niveau 2. Conséquence : la Météo des forêts reste dans l'arbre comme facteur de décision ; la règle J1 ≥ 2 est confortée ; aucun seuil fiable au niveau 3.
- **À creuser.** Pour : 2 saisons, dont une très calme (README du sous-KPI) ; niveau 3 sur {{depjour_effectif_min_classe}} département-jours. Contre : aucun critère n'échoue. Conséquence : la Météo des forêts reste la référence de comparaison (avant / après) sans être un facteur de l'indice.
- **Rejeté.** Pour : l'IFM des mêmes jours sépare au moins aussi bien. Contre : les chiffres ne le justifient pas ; on perdrait la référence officielle. Conséquence : l'indice ne garderait que l'IFM comme branche météo.

## Recommandation
1. **Option recommandée : retenu** (identique au verdict proposé), en limitant la conclusion à la séparation niveau 1 / niveaux ≥ 2.
2. **Rôle** : facteur de décision et référence officielle de l'arbre ; c'est aussi la référence de l'évaluation avant / après (fausses alertes de la règle J1 ≥ 2).
3. **Seuil** : J1 ≥ 2 pour la décision ; ne pas utiliser le niveau 3 comme seuil distinct ({{depjour_effectif_min_classe}} département-jours, {{fig:taux-par-classe.png}}).
4. **Pour lever la réserve principale** (2 saisons) : demander au SDIS 33 ou à Météo-France les niveaux publiés avant 2024, s'ils existent, ou attendre la saison 2026 (BDIFF pas encore publiée) pour une troisième saison.
5. **Confiance : moyenne** : le lien est net et stable entre départements, mais il repose sur 2 saisons seulement.

## Réserves
- 2 saisons seulement (2024, 2025) où la Météo des forêts et la BDIFF coexistent.
- Niveau départemental : les commune-jours d'un même département et d'un même jour ne sont pas indépendants ; la p-value au grain commune × jour surestime la preuve.
- Niveau 4 jamais atteint ; niveau 3 rare.
- Le statut écrit dans le README du sous-KPI (« Retenu : J1 ≥ 2… ») date de la relecture du 09/12/2026 ; aucun verdict n'est confirmé à ce jour (consigne du 10/12/2026), la fiche reste « pas encore relu ».

## Questions à trancher
- Confirme-t-on « retenu » sur 2 saisons, ou attend-on la saison 2026 ?
- Le niveau 3 doit-il déclencher une réponse différente du niveau 2, alors que les données ne le distinguent pas ?
- Garde-t-on la Météo des forêts comme facteur de l'indice, ou seulement comme référence de comparaison face à l'IFM ?

## Décision à prendre (synthèse)
Confirmer la Météo des forêts J1 comme facteur de décision (règle J1 ≥ 2) malgré 2 saisons d'historique.

## Recommandation (synthèse)
Retenu ; facteur de décision et référence, seuil J1 ≥ 2, niveau 3 non distingué ; confiance moyenne.
