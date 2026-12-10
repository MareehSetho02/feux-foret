# Graphiques de la présentation finale : sous-KPI routes

KPI retenu (proposé, à valider par l'équipe) : **km de routes revêtues et de chemins carrossables à moins de 50 m de la forêt, par commune**.
Période : saisons de juin à septembre 2024-2025 (245 feux), sauf le graphique 5 qui couvre 2006-2025.

Ce dossier est une copie figée pour les diapositives. La source de vérité reste la fiche d'analyse, qui donne la commande pour régénérer chaque image.

| Fichier | Message pour la diapo | Source |
| --- | --- | --- |
| `1-risque-monte-avec-acces.png` | Le risque passe de presque zéro à 0,61 feu par commune et par saison dans les communes les plus accessibles. | fiche justification |
| `2-concentration-des-feux.png` | 20 % des communes, celles au KPI le plus fort, concentrent 78 % des feux. | fiche justification |
| `3-risque-par-taux-de-boisement.png` | Le lien existe à taux de boisement égal ; il est le plus fort dans les communes très boisées (rho 0,46). | fiche justification |
| `4-comparaison-des-kpi-candidats.png` | Meilleur des sept candidats testés (rho 0,39) ; trafic et densité par km² de forêt écartés. | fiche justification |
| `5-stabilite-par-saison.png` | Le top 20 % concentre 71 à 91 % des feux chaque saison depuis 2006. | fiche justification |
| `6-carte-bivariee.png` | KPI fort et beaucoup de feux coïncident sur la côte et le massif landais. | fiche justification |
| `7-carte-communes.png` | Routes en forêt, densité et feux par saison, par commune (2006-2025). | cartes routes |
| `8-carte-carreaux-dfci.png` | Densité de routes en forêt par carreau DFCI de 2 km. | cartes routes |

Sources :
- fiche justification : [`analyses_kpi/routes/analyses/2026-12-10_theo-saminadin_justification-acces-2024-2025/`](../../../../analyses_kpi/routes/analyses/2026-12-10_theo-saminadin_justification-acces-2024-2025/fiche.md)
- cartes routes : `python -m analyses_kpi.routes.scripts.carte_routes` (images dans `analyses_kpi/routes/cartes/2026-12-10/`)
