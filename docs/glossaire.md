# Glossaire du projet feux de forêt - SDIS 33


Mis à jour le 13/12/2026 (indice de risque, seuil, tableau de bord ; D-DOC-02). Version d'origine : Mariam, 08/12/2026.

Ce document explique les mots métier, les indicateurs, les sigles et les notions techniques nécessaires pour reprendre le projet. Les termes sont regroupés par thème, puis classés autant que possible par ordre alphabétique. La recherche dans le fichier permet de retrouver un sigle ou un nom de table.



## Sommaire

1. [Repères et règles de lecture](#1-repères-et-règles-de-lecture)
2. [Métier des feux de forêt et décisions](#2-métier-des-feux-de-forêt-et-décisions)
3. [Météo, végétation et facteurs de risque](#3-météo-végétation-et-facteurs-de-risque)
4. [Mesures, indicateurs et KPI](#4-mesures-indicateurs-et-kpi)
5. [Les 51 indicateurs candidats](#5-les-51-indicateurs-candidats)
6. [Organismes, sources et codes du catalogue](#6-organismes-sources-et-codes-du-catalogue)
7. [Géographie, temps et unités](#7-géographie-temps-et-unités)
8. [Modélisation, qualité et gouvernance](#8-modélisation-qualité-et-gouvernance)
9. [Tables et champs du modèle](#9-tables-et-champs-du-modèle)
10. [Outils, formats et fonctionnement technique](#10-outils-formats-et-fonctionnement-technique)
11. [Documents d'origine et entretien](#11-documents-dorigine-et-entretien)

## 1. Repères et règles de lecture

**Problématique :** quel seuil d'un indice de risque, calculé par zone à partir de facteurs naturels et humains, permettrait au SDIS 33 de déclencher son dispositif renforcé à l'été 2027 afin d'assurer un déploiement efficient des moyens, tout en limitant les fausses alertes ?

Le projet repose sur un **seuil fixe commun**, comparé à un **indice variable selon la commune et le jour**. L'indice est une probabilité de départ de feu × 100, calculée par une régression logistique sur cinq sous-KPI ; le seuil retenu est **0,302** (D-SEUIL-12). Voir l'[arbre des KPI](cadrage/arbre_kpi.md).

| Point à distinguer | Sens retenu pour lire le projet | Origine et statut |
| --- | --- | --- |
| Territoire du projet | Gironde (33), en Nouvelle-Aquitaine ; Landes (40) et Lot-et-Garonne (47) comme comparaisons du massif landais. | README et livrables récents [R, M]. Les anciennes références au Rhône ne définissent pas le périmètre actuel. |
| SDIS 33 / SDMIS 69 / SDIS 29 ou 31 | SDIS 33 désigne le service étudié. SDMIS 69 apparaît dans l'analyse initiale ; 29 et 31 apparaissent dans des supports pédagogiques. | Ces mentions historiques ou exemples ne doivent pas être mélangés aux données girondines [A, C]. |
| Seuil fixe / seuil local | Le seuil est commun aux communes (0,302) ; la variation locale porte sur l'indice de risque. | Seuils par département calculés pour comparaison seulement (D-SEUIL-10, D-DOC-03) [J]. |
| Feu de forêt / feu de végétation / intervention | Un feu est un événement ; une intervention est une action des secours. La végétation comprend des milieux autres que la forêt. | Le catalogue décrit la BDIFF comme limitée aux feux de forêt ; ne pas assimiler ses volumes à toutes les interventions de végétation [S, F]. |
| Danger météo / risque / départ observé | Le danger décrit des conditions favorables ; l'indice de risque du projet les combine à d'autres facteurs ; un départ est un événement effectivement enregistré. | Aucun de ces objets ne remplace automatiquement les deux autres [S, V]. |
| Grain de calcul / grain d'affichage | L'indice est calculé et évalué par **commune × jour** de saison. Le carreau DFCI n'est qu'une maille d'affichage du tableau de bord : il prend l'indice maximal des communes qu'il recoupe. | D-INDICE-1, D-APP-16 [J]. Le modèle du 20/11 [M] prévoyait le carreau comme grain de construction : abandonné. |
| Fausse alerte / action inutile | Ici, une fausse alerte désigne une commune-jour en alerte sans départ observé. Au grain commune-jour, elle dépasse 99 % pour toute règle : on compare donc les règles **à part d'alertes égale**. | Convention des indicateurs candidats [I], D-INDICE-11 [J]. Elle ne prouve pas l'inutilité du dispositif, qui peut avoir prévenu un feu. |
| Donnée réelle / proxy / scénario | Une observation, une approximation et une hypothèse budgétaire ont des statuts différents. | Le catalogue les distingue ; une simulation ne remplace pas un registre réel [S]. |
| « Retenu », « conditionnel », « écarté » | Statuts de sélection dans le catalogue et les scripts, et non niveaux de qualité universels. | « Écarté » peut signifier hors modèle faute d'accès ; cela ne supprime pas le besoin métier [S]. |

Les codes **[R], [A], [I], [S], [V], [M], [F], [J], [C], [T] et [K]** renvoient aux documents liés en section 11. Chaque tableau indique ses principales origines. Une règle de calcul détaillée reste dans son document de référence.

## 2. Métier des feux de forêt et décisions

Origines : analyse de la commande [A], données idéales et indicateurs [I], catalogue [S], schémas pédagogiques [C]. Définitions de travail proposées.

| Terme | Définition et usage dans le projet |
| --- | --- |
| Alerte | Signalement d'un feu aux secours. L'heure de première alerte n'est pas nécessairement l'heure de départ du feu. |
| Antécédents de malveillance | Historique des feux attribués à un acte volontaire dans une zone. Seules les saisons antérieures à la saison évaluée doivent alimenter ce facteur. |
| Astreinte | Organisation où une personne peut être appelée à intervenir sans être nécessairement déjà présente au centre. Les modalités réelles sont à demander au SDIS. |
| Budget / enveloppe budgétaire | Montant disponible pour financer une activité. Le budget global du SDIS ne donne pas directement l'enveloppe réservée au dispositif renforcé. |
| Cause d'un feu | Origine attribuée au départ : naturelle, accidentelle, travaux, malveillance, etc., selon la nomenclature de la source. Une cause absente reste inconnue. |
| Centre d'incendie et de secours (CIS) | Site à partir duquel sont organisés des moyens de secours. Dans les sources géographiques, il peut être représenté par une caserne. |
| Chef de centre | Responsable d'un centre d'incendie et de secours. Son pouvoir exact dans le renforcement doit être confirmé par les procédures. |
| Combustible | Matière pouvant brûler : herbes, litière, broussailles, bois ou autre végétation. |
| Couverture de surveillance | Part d'un territoire pouvant être surveillée par les moyens considérés, par exemple des vigies ou des caméras. |
| Débroussaillement | Réduction et entretien de la végétation pour limiter la propagation et l'intensité d'un incendie. Un zonage d'obligation ne prouve pas que le travail a été réalisé. |
| Départ de feu / éclosion | Début d'un incendie. Dans l'export BDIFF décrit par le projet, la date utilisée est celle de première alerte, faute d'heure d'éclosion. |
| Déploiement | Mise en place de personnels ou de matériels dans des zones ou sur des missions. |
| Dispositif renforcé | Ensemble des moyens supplémentaires de prévention, surveillance et préparation mobilisés quand le danger le justifie. |
| Doctrine d'engagement | Règles qui associent une situation à des moyens et à leur état de mobilisation. Leur contenu réel relève du SDIS. |
| Efficacité | Capacité à obtenir le résultat recherché, par exemple couvrir les départs de feu ou réduire les délais. |
| Efficience | Résultats obtenus au regard des moyens et des coûts mobilisés. Un dispositif moins cher n'est pas forcément plus efficient s'il couvre moins bien les besoins. |
| Engin feux de forêt | Véhicule équipé pour intervenir sur les feux de forêt. Sa présence dans un inventaire ne garantit pas sa disponibilité quotidienne. |
| État de mobilisation | Situation d'une ressource : disponible, en pré-alerte, en garde, prépositionnée, engagée, en remise en condition ou indisponible. |
| Feu agricole | Incendie touchant des cultures ou d'autres espaces agricoles. Son inclusion dans un jeu dépend de la définition du producteur. |
| Feu de forêt | Dans la BDIFF décrite au catalogue, feu qui démarre ou se propage en forêt ou en terres boisées. Ce périmètre ne couvre pas tous les feux de végétation. |
| Feu de végétation | Incendie affectant de la végétation, notamment forestière, herbacée ou agricole. Le périmètre exact des statistiques d'interventions doit être vérifié. |
| Feu fixé | Feu dont la progression est arrêtée. Cela ne signifie pas que tous les foyers sont éteints ; la définition opérationnelle utilisée doit être confirmée. |
| Feu naissant | Incendie dans ses premiers stades. Le projet utilise aussi la surface finale inférieure à 1 ha, qui n'est pas une preuve de l'état du feu lors de sa détection. |
| Garde postée | Présence de personnels sur un site pendant une plage de service. Les effectifs et horaires sont des données internes. |
| Groupe / colonne de renfort | Ensemble organisé de moyens envoyé pour renforcer un dispositif. Sa composition n'est pas définie par les données publiques du projet. |
| Guet | Surveillance destinée à repérer rapidement une fumée ou un départ de feu. Il peut être fixe, mobile ou aérien. |
| Guet aérien armé | Surveillance aérienne par un moyen capable d'intervenir sur un feu. « Armé » se rapporte ici à cette capacité d'intervention. |
| Indice de risque du projet | KPI de pilotage : probabilité qu'au moins un feu parte dans la commune ce jour-là, × 100 (`gold_indice_risque`). Calculé par régression logistique sur cinq sous-KPI (voies près de la forêt, végétation, habitations en lisière, population, IFM), appris sur 2006-2023, testé sur 2024-2025. |
| Intervention | Opération de secours en réponse à un événement. Un même feu peut donner lieu à plusieurs mobilisations ou enregistrements. |
| Moyens disponibles | Personnels et équipements effectivement mobilisables à un moment donné. |
| Moyens engagés / mobilisés | Personnels et équipements effectivement affectés à une action ou à une intervention. |
| Patrouille | Équipe qui parcourt une zone pour prévenir les départs, surveiller et donner l'alerte. Certaines patrouilles peuvent aussi intervenir. |
| Point d'eau | Ressource en eau utilisable pour la lutte, sous réserve d'accès et de capacité adaptés. Un point cartographié n'atteste pas sa disponibilité opérationnelle. |
| Pré-alerte | État de préparation avant un engagement éventuel. Les délais et contraintes associés sont à documenter. |
| Prépositionnement | Placement anticipé de moyens dans un secteur afin de réduire leur délai de mobilisation ou d'accès. |
| Prévention | Actions visant à réduire les départs ou leurs conséquences : information, restrictions, entretien ou surveillance, selon le contexte. |
| Propagation | Extension d'un feu après son départ. Prévoir sa progression est une question distincte de prévoir son occurrence. |
| Registre des déclenchements | Historique réel des activations du dispositif, avec dates, zones, motifs et moyens. Il est à distinguer des activations simulées. |
| Remise en condition | Période après engagement consacrée au repos, au réapprovisionnement ou à l'entretien avant une nouvelle disponibilité. |
| Secteur de premier appel | Zone dans laquelle un centre est prévu pour intervenir en premier selon l'organisation opérationnelle. Ce secteur ne se confond pas nécessairement avec une commune. |
| Seuil actuel | Valeur ou niveau appliqué aujourd'hui par le service pour décider d'un renforcement ; à obtenir auprès du SDIS. |
| Seuil fixe de déclenchement | Valeur commune comparée à l'indice de chaque commune et de chaque jour : **0,302** (environ 0,3 % de probabilité de départ). C'est le seuil le plus haut qui couvre au moins 70 % des feux de 2006-2023 (D-SEUIL-05, D-SEUIL-12). |
| Surface brûlée / surface parcourue | Surface affectée par l'incendie selon les règles de la source. L'export BDIFF décrit par le dépôt exprime la surface parcourue en m². |
| Vigie | Poste d'observation destiné à détecter les fumées et les feux. |
| Vulnérabilité / enjeux exposés | La vulnérabilité décrit la sensibilité aux dommages ; les enjeux sont les personnes, biens et milieux susceptibles d'être touchés. |
| Zone déclenchée / commune à renforcer | Commune dont l'indice du jour atteint le seuil : le dispositif renforcé y est proposé. Dans le tableau de bord, la liste « communes à renforcer » ; une activation simulée sur l'historique n'est pas une activation réelle. |

## 3. Météo, végétation et facteurs de risque

Origines : catalogue [S], revue [V], modèle et champs météo [M], indicateurs candidats [I]. Les unités exactes des variables brutes se vérifient dans la notice du producteur avant le calcul.

| Terme ou champ | Définition et précaution d'interprétation |
| --- | --- |
| Aléa / danger météorologique | Conditions favorables à l'éclosion ou au développement d'un feu. Elles ne décrivent pas à elles seules la présence humaine ni les dommages possibles. |
| Biomasse | Quantité de matière vivante ou issue du vivant présente sur une surface. Seule une partie est combustible dans les conditions du moment. |
| BUI / `fbupinx` | Buildup Index : composante du système canadien combinant les effets de l'humidité de couches organiques, à partir du DMC et du DC. |
| Canopée | Partie supérieure de la végétation formée notamment par les couronnes des arbres. Sa hauteur peut être estimée par certains produits LiDAR. |
| Coupe rase / coupe récente | Enlèvement d'arbres sur une parcelle ou coupe réalisée récemment. Cela ne signifie pas disparition de toute matière combustible. |
| DC / `drtcode` | Drought Code : composante du système canadien décrivant l'assèchement de couches organiques profondes. |
| DMC / `dufmcode` | Duff Moisture Code : composante du système canadien décrivant l'humidité de couches organiques intermédiaires. |
| Essence forestière | Espèce d'arbre, par exemple le pin maritime ou un feuillu. |
| État de sécheresse de la végétation | Niveau de dessèchement de la végétation. Il ne se déduit pas directement d'une seule mesure d'humidité du sol. |
| Évaporation (`EVAP`) | Eau passant vers l'atmosphère par évaporation ou évapotranspiration selon la définition du paramètre SIM2. Unité et convention à reprendre de sa notice. |
| Évapotranspiration potentielle (`ETP`) | Demande théorique en eau de l'atmosphère pour une surface de référence, sans limitation d'eau. Ce n'est pas la consommation réelle d'eau de la forêt. |
| Exposition au soleil | Orientation d'une pente, par exemple sud ou ouest, qui influence notamment l'ensoleillement et le dessèchement. |
| Facteur de risque | Variable pouvant contribuer à expliquer le danger ou les départs : météo, combustible, présence humaine, historique, etc. Ce n'est pas automatiquement une cause démontrée. |
| FF | Champ de vent moyen de SIM2, repris sous `ff` dans le modèle. Ce n'est pas une rafale maximale. |
| FFMC / `ffmcode` | Fine Fuel Moisture Code : composante du système canadien décrivant l'humidité des combustibles fins de surface. |
| Foudre | Décharge électrique pouvant provoquer un départ de feu. Un feu classé « naturel » n'est pas un relevé géolocalisé d'impact. |
| FWI | Fire Weather Index : indice synthétique du système canadien de danger d'incendie. Le catalogue EWDS utilise le champ `fwinx`. |
| HU / humidité relative | Rapport exprimé en pourcentage décrivant l'humidité de l'air par rapport à la saturation. SIM2 fournit une valeur moyenne quotidienne. |
| IFM | Indice Forêt Météo : appellation française associée au système canadien d'évaluation du danger météo d'incendie. Ne pas l'assimiler aux quatre niveaux publics de MDF. |
| IFM approché | IFM calculé par le projet à partir des données journalières SIM2 (Van Wagner 1987), moyenne pondérée par la surface de la commune (D-CONSO-81). Sous-KPI « danger météo » de l'indice. Il ne reproduit pas l'IFM opérationnel de Météo-France. |
| Indice continu | Score pouvant prendre de nombreuses valeurs, contrairement à un classement en quelques niveaux. Il permet de tester une grille de seuils. |
| Interface forêt-habitat | Espace de contact entre végétation forestière et constructions. Sous-KPI de l'indice : nombre de bâtiments d'habitation dans le zonage OLD (massifs + 200 m), comptés à leur année d'apparition (D-INDICE-6). |
| ISI / `infsinx` | Initial Spread Index : composante du système canadien reliant notamment vent et humidité du combustible fin au potentiel de propagation initiale. |
| J1 / J+1 | Prévision valable le lendemain de l'émission du bulletin, pas le jour où le bulletin est téléchargé. |
| J2 / J+2 | Prévision valable deux jours après l'émission. Elle ne doit pas être mélangée à J1 sans conserver l'échéance. |
| Lisière habitée | Bordure de forêt située à proximité du bâti ; sa longueur sert à décrire l'interface forêt-habitat. |
| MDF / Météo des forêts | Information de Météo-France publiée au département en quatre niveaux : faible (1), modéré (2), élevé (3), très élevé (4). Publiée seulement depuis 2024, elle n'entre pas dans l'indice : elle sert de **référence de validation** (règle MDF J1 ≥ 2). Elle ne donne pas un niveau propre à chaque commune. |
| Persistance du danger | Maintien de niveaux de danger élevés sur plusieurs jours. La fenêtre et l'échéance des prévisions doivent être précisées. |
| Précipitations liquides (`PRELIQ`) | Quantité de pluie fournie par SIM2 ; reprise sous `preliq_mm` dans le modèle. La période quotidienne de cumul suit la convention du producteur. |
| Précipitations neigeuses (`PRENEI`) | Champ SIM2 relatif aux précipitations sous forme de neige, à distinguer de la pluie. |
| Pression humaine | Présence et activités pouvant multiplier les occasions de départ : visiteurs, travaux, trafic, proximité du bâti. Une estimation de fréquentation reste un proxy. |
| Réanalyse | Reconstitution de conditions météo passées par un modèle intégrant des observations. Elle n'est ni une mesure directe unique ni une prévision disponible à l'époque. |
| Risque d'incendie | Notion combinant, selon le contexte, possibilité d'un incendie et conséquences potentielles. Dans ce projet, le score local et son interprétation doivent être explicités avant de parler de probabilité. |
| Sensibilité du terrain | Caractéristiques locales favorisant le feu ou sa propagation : végétation, pente, exposition, état du combustible. |
| Sous-bois | Végétation et matière organique situées sous les arbres, participant au combustible. |
| SSWI_10J | Indicateur SIM2 standardisé de sécheresse des sols sur dix jours. La standardisation et le sens des valeurs sont à lire dans la notice SIM2. |
| SWI | Soil Wetness Index : indice d'humidité des sols. Une valeur d'humidité du sol ne représente pas directement l'humidité du combustible forestier. |
| T | Température moyenne quotidienne dans SIM2. Les conversions d'unité doivent suivre la notice du fichier. |
| TINF_H / TSUP_H | Minimum et maximum des températures horaires de la journée dans SIM2. `TSUP_H` est utilisé dans l'IFM approché du projet. |
| Type de formation végétale (TFV) | Catégorie de végétation de BD Forêt. Les champs `code_tfv`, `tfv`, `tfv_g11` donnent un code, un libellé et un regroupement selon le schéma du producteur. |

## 4. Mesures, indicateurs et KPI

Origines : indicateurs candidats [I], catalogue [S], revue [V], journal [J]. Les conventions ci-dessous évitent des confusions de calcul.

| Terme | Définition |
| --- | --- |
| Amont / aval | Position d'une mesure par rapport à l'action : conditions ou moyens avant décision, réalisations ou résultats après action. Le classement dépend de l'usage. |
| Calibration / calage | Réglage des paramètres d'un indice ou du seuil à partir d'observations. Dans le projet : calibration sur 2006-2023, évaluation sur 2024-2025, jamais vues pendant le réglage (D-SEUIL-01, D-INDICE-10). |
| Cible | Niveau de résultat souhaité pour un KPI, par exemple une couverture minimale. Une cible reste à valider et n'est pas un résultat observé. |
| Classe d'indice | Intervalle de valeurs du score regroupées pour comparer les fréquences de départ. Les bornes doivent être communes aux zones comparées. |
| Corrélation | Variation conjointe de deux grandeurs. Elle ne prouve pas que l'une cause l'autre. |
| Coût complet / surcoût | Le coût complet inclut les charges attribuées à l'activité ; le surcoût mesure la dépense supplémentaire due au renforcement. Les mélanger fausse les scénarios. |
| Dénominateur | Quantité par laquelle on divise dans un taux. Son choix détermine ce que le taux mesure. |
| Densité | Quantité rapportée à une surface, par exemple départs par km² de forêt. Comparer les seuls nombres ne corrige pas les différences de surface. |
| Déclenchement théorique / simulé | Activation obtenue en appliquant une règle à un historique. Elle ne prouve pas qu'un renforcement réel a eu lieu. |
| Faux négatif (FN) | Couple zone-jour avec au moins un feu observé mais sans alerte selon la règle évaluée. Le nombre de feux dans ces journées est une mesure distincte. |
| Faux positif (FP) | Couple zone-jour avec alerte selon la règle évaluée, mais aucun feu observé. L'absence de feu ne démontre pas à elle seule une erreur opérationnelle. |
| Fuite d'information | Utilisation, dans un calcul censé prévoir un événement, d'informations connues seulement après cet événement. |
| Grille de seuils | Ensemble de valeurs candidates appliquées successivement au même indice pour comparer couverture, alertes et coûts. |
| Hypothèse de scénario | Valeur supposée et explicitée, par exemple un coût journalier bas, central ou haut. Ce n'est pas une mesure du SDIS. |
| Indicateur | Mesure qui décrit un phénomène ou une activité. Tous les indicateurs ne sont pas des KPI prioritaires. |
| KPI | Key Performance Indicator, ou indicateur clé de performance : mesure retenue pour suivre un objectif et orienter une décision, avec formule, périmètre et responsable explicites. |
| Levier / contexte | Un levier peut être modifié par l'acteur considéré ; un facteur de contexte doit être pris en compte sans être directement maîtrisé par lui. |
| Médiane | Valeur séparant une série ordonnée en deux moitiés ; utilisée notamment pour les délais afin de limiter l'effet des cas extrêmes. |
| Métrique | Mesure quantitative : nombre, durée, montant, taux ou score. Le terme n'implique pas que la mesure soit un KPI validé. |
| Moyenne glissante | Moyenne recalculée sur une fenêtre mobile, par exemple les cinq saisons précédentes. Pour une prévision, la fenêtre exclut les données futures. |
| Numérateur | Quantité comptée au-dessus de la division, par exemple le nombre de départs couverts. |
| Pondération | Poids de chaque composante d'un score. Dans l'indice, les poids sont les coefficients de la régression logistique, lus en odds ratios (D-INDICE-9). |
| Proxy | Variable observable utilisée à la place d'une donnée recherchée mais indisponible. Son approximation et son biais doivent être indiqués. |
| Rappel / couverture des jours avec feu | Au grain zone-jour : vrais positifs ÷ (vrais positifs + faux négatifs). Ne pas le confondre avec la couverture des départs pondérée par le nombre de feux. |
| ROI | Retour sur investissement : bénéfice net rapporté au coût, selon un périmètre défini. Dans le projet, les bénéfices évités ne sont pas encore mesurés. |
| Série temporelle | Suite de mesures ordonnées dans le temps : niveau de danger quotidien, feux mensuels ou moyens par saison. |
| SMART | Objectif spécifique, mesurable, atteignable, pertinent et défini dans le temps. Méthode de clarification mentionnée dans le journal. |
| Taux de faux négatifs | Au grain zone-jour : FN ÷ (vrais positifs + FN). Il mesure les journées avec feu manquées par la règle. |
| Taux de faux positifs, au sens statistique | FP ÷ (FP + vrais négatifs). Son dénominateur est l'ensemble des couples zone-jour sans feu. |
| Taux de fausses alertes, au sens du PDF | Déclenchements sans départ ÷ total des déclenchements. Il diffère du taux statistique de faux positifs. Ne pas utiliser les deux noms pour la même formule sans précision. |
| Test de sensibilité | Comparaison des résultats lorsque certaines hypothèses ou valeurs de paramètres changent. |
| Vrai négatif / vrai positif | Zone-jour sans alerte et sans feu / zone-jour avec alerte et avec feu. Ces catégories supposent une même unité d'observation et une règle explicite. |
| Commune-jour | Unité d'observation de l'indice et de l'évaluation : une commune un jour de saison (1er juin – 30 septembre). 2 879 200 communes-jours de 2006 à 2025. |
| Feux couverts / rappel | Part des départs de feu tombés dans une commune-jour en alerte. Critère principal du seuil : au moins 70 % (D-SEUIL-04, D-SEUIL-05). |
| Feux pour 1 000 alertes | Nombre de départs de feu pour 1 000 communes-jours en alerte : mesure lisible de la précision d'une règle, utilisée à la place des fausses alertes dans le tableau de bord (D-APP-28). |
| Fuite du futur | Fuite d'information propre aux séries temporelles : utiliser pour une saison une donnée connue seulement après elle (forêt « sur pied » qui retire les surfaces brûlées, par exemple). Résidus acceptés : routes, population et zonage OLD 2026 (D-INDICE-14). |
| Mobilisation / charge | Part des communes-jours mises en alerte par une règle. Au seuil 0,302 : 11,5 % en 2024-2025, contre 17,9 % pour MDF J1 ≥ 2. |
| Odds ratio | Facteur par lequel la cote de départ de feu est multipliée quand une variable augmente d'une unité (ici : doublement, ou + 10 points de végétation), à autres facteurs égaux. Exemple : 1,98 pour les voies près de la forêt. |
| Part d'alertes égale | Protocole de comparaison : on règle chaque méthode pour qu'elle mette en alerte autant de communes-jours que la référence (MDF J1 ≥ 2), puis on compare les feux couverts. |
| Propension locale | Branche de l'arbre des KPI qui regroupe les facteurs humains et territoriaux, stables d'un jour à l'autre : voies, végétation, interface forêt-habitation, population. |
| Référence de validation | Règle existante que l'indice doit battre sur 2024-2025 : MDF J1 ≥ 2 et IFM seul. Elle n'entre pas dans le calcul. |
| Régression logistique | Modèle qui estime la probabilité d'un événement binaire (au moins un départ de feu ou aucun) à partir de variables explicatives ; choisi pour ses coefficients lisibles (D-INDICE-9). |
| Sous-KPI | Indicateur d'entrée de l'indice, validé dans `analyses_kpi/<sous-KPI>/` selon un protocole commun : routes, combustibles, interface forêt-habitation, population, IFM. |
| Validation glissante | Pour chaque saison S de 2010 à 2025, apprentissage sur 2006 à S-1 et test sur S : vérifie la stabilité de l'indice dans le temps (D-INDICE-10). |
| « × N la moyenne » | Lecture de l'indice dans le tableau de bord : indice du jour rapporté à l'indice moyen des communes-jours 2006-2023 (0,133) ; « × 31 » signifie 31 fois plus de risque qu'une commune-jour moyenne (D-APP-32). |

## 5. Les 51 indicateurs candidats

Origine : [PDF des indicateurs candidats](sources/indicateurs-candidats-sdis33.pdf) [I]. Les numéros ci-dessous sont ceux du PDF. **Ils ne sont pas les codes P1.1 à P5.6 du catalogue**, qui repèrent des familles de besoins. Les formules sont résumées pour la compréhension ; les cibles, paramètres « X » et choix finaux restent à valider. Un dénominateur nul donne une mesure non calculable, pas automatiquement zéro.

| N° | Indicateur | Définition ou calcul résumé |
| --- | --- | --- |
| 1 | Densité de départs | Nombre moyen annuel de départs par km² de forêt sur une fenêtre de cinq ans. |
| 2 | Densité de départs à la même période | Départs du même mois rapportés à la surface forestière, en moyenne sur cinq ans. |
| 3 | Taux de départ par classe d'indice | Nombre de départs divisé par le nombre de couples zone-jour de la classe. Il peut dépasser un départ par couple et n'est pas directement une probabilité. |
| 4 | Taux de cause connue | Départs dont la cause est renseignée ÷ ensemble des départs, en %. |
| 5 | Part des départs d'origine humaine | Départs attribués à une cause humaine ÷ départs de cause connue, en %. |
| 6 | Taux de couverture des départs | Départs survenus dans une zone activée à leur date ÷ total des départs, en %. Ce taux compte des feux, pas seulement des journées. |
| 7 | Taux de fausses alertes | Activations sans départ dans la zone ÷ ensemble des activations, en %. Unité d'activation à fixer pour la simulation. |
| 8 | Couverture de surveillance | Surface boisée surveillée par au moins une vigie ou caméra ÷ surface boisée totale, en %. |
| 9 | Délai théorique de première intervention | Temps estimé pour qu'une ressource atteigne une zone, en minutes. |
| 10 | Délai de montée en puissance | Temps nécessaire pour passer de l'état actuel d'une ressource à son engagement sur feu, en minutes. |
| 11 | Taux de ressources mobilisables | Ressources pouvant atteindre l'état requis dans le délai voulu ÷ ressources du catalogue, en %. |
| 12 | Coût d'un déclenchement | Somme des durées multipliées par les coûts horaires des ressources dans leur état, en euros par zone et jour. |
| 13 | Coût des fausses alertes | Coût des activations sans départ ÷ coût total du dispositif, en %. Le nom désigne ici une part du coût, pas un montant. |
| 14 | Taux de respect de la doctrine | Activations conformes aux moyens prévus ÷ ensemble des activations, en %. |
| 15 | Contacts dissuasifs par heure de patrouille | Nombre de contacts avec le public rapporté aux heures de patrouille. Ce comptage ne prouve pas combien de feux ont été évités. |
| 16 | Délai entre détection et alerte | Médiane des minutes entre fumée repérée et transmission de l'alerte. |
| 17 | Taux de détection | Feux détectés par une ressource ÷ feux survenus dans sa zone de couverture, en %. |
| 18 | Fausses détections | Nombre de signalements erronés par caméra et par jour. À distinguer d'une activation préventive sans départ observé. |
| 19 | Coût par feu détecté | Coût d'une ressource ÷ nombre de feux qu'elle a détectés, en euros. |
| 20 | Niveau de danger du jour | Niveau MDF J1, de 1 à 4, applicable au département et au jour de validité. |
| 21 | Persistance du danger | Nombre d'échéances à niveau élevé ou très élevé sur les sept jours précédents ; l'échéance retenue doit rester constante. |
| 22 | Taux de boisement | Part de la surface occupée par la forêt ou la végétation retenue. Le masque exact doit être fixé pour éviter de confondre forêt et toute végétation. |
| 23 | Part de végétation très inflammable | Surface des catégories retenues, par exemple pin maritime ou landes, rapportée à la surface boisée, en %. |
| 24 | Part de coupes récentes et jeunes peuplements | Surface coupée ou replantée depuis moins de X années ÷ surface boisée, en %. X reste à définir. |
| 25 | Pente moyenne et part en forte pente | Moyenne des pentes et part de surface dépassant une limite à définir. Le PDF regroupe ces deux mesures. |
| 26 | Part exposée au sud et à l'ouest | Surface des orientations retenues ÷ surface de la zone, en %. |
| 27 | Densité de foudre historique | Nombre moyen annuel d'impacts par km² sur vingt ans. |
| 28 | Foudre récente | Nombre d'impacts dans la zone pendant les 72 heures précédentes. |
| 29 | Densité de bâti exposé | Nombre de bâtiments à moins de 200 m d'un massif rapporté à la surface de la zone. |
| 30 | Longueur de lisière habitée | Kilomètres de bordure forestière voisine de constructions. |
| 31 | Densité de population résidente | Habitants habituels rapportés à la surface de la zone, en habitants par km². |
| 32 | Indice de surpopulation saisonnière | Population présente ÷ population résidente. La population présente est une estimation lorsque seuls les hébergements sont connus. |
| 33 | Pression de visite | Visiteurs quotidiens ÷ surface du massif, en visiteurs par jour et par km². |
| 34 | Indice de pic de trafic | Trafic journalier en saison ÷ trafic journalier moyen hors saison. |
| 35 | Trafic traversant la forêt | Véhicules-kilomètres parcourus en forêt ÷ surface forestière. |
| 36 | Densité de voies en forêt | Longueur des routes, voies ferrées et lignes électriques en forêt ÷ surface forestière. |
| 37 | Intensité des travaux | Activités ou surfaces de travaux en cours ; la mesure exacte dépend du type d'activité, notamment la part de surface en moisson. |
| 38 | Jour à forte fréquentation | Indicateur binaire ou nombre de facteurs calendaires actifs : week-end, jour férié, vacances ou événement. Ce n'est pas un comptage réel de visiteurs. |
| 39 | Taux de conformité du débroussaillement | Parcelles conformes ÷ parcelles soumises à l'obligation et contrôlées, en %. |
| 40 | Taux de contrôle du débroussaillement | Parcelles contrôlées ÷ parcelles soumises à l'obligation, en %. Il éclaire la représentativité du taux de conformité. |
| 41 | Restriction en vigueur | Valeur 0 ou 1 indiquant une restriction active, par zone, jour et type. |
| 42 | Part des départs malveillants | Départs de cause malveillante ÷ départs de cause connue, sur cinq ans. |
| 43 | Temps d'accès aux zones à fort risque | Temps depuis le centre le plus proche vers les zones à indice élevé, en minutes. |
| 44 | Taux de disponibilité | Personnels ou engins disponibles ÷ effectif total de la catégorie, en %. Les catégories ne doivent pas être additionnées sans unité commune. |
| 45 | Part de la forêt rapidement accessible | Surface boisée à moins de X minutes d'un centre ÷ surface boisée, en %. X reste à définir. |
| 46 | Densité de pistes et de points d'eau | Longueur de pistes et nombre de points d'eau rapportés à la surface forestière. Le PDF regroupe deux mesures d'unités différentes. |
| 47 | Capacité de déclenchement | Enveloppe budgétaire ÷ coût moyen d'une activation. Le résultat dépend de la définition d'une activation et de l'hypothèse de coût moyen. |
| 48 | Taux de consommation de l'enveloppe | Dépenses engagées à une date donnée ÷ budget du dispositif, en %. |
| 49 | Délai d'arrivée du premier engin | Médiane des minutes entre alerte et arrivée du premier engin. |
| 50 | Délai de fixation | Médiane du temps entre l'alerte et l'arrêt de la progression du feu, en heures. |
| 51 | Part des feux contenus sous 1 ha | Feux de surface finale inférieure à 1 ha ÷ feux dont la surface est renseignée, en %, séparément avec et sans activation. La comparaison seule ne démontre pas l'effet causal du dispositif. |

## 6. Organismes, sources et codes du catalogue

Origines : catalogue et statuts de sélection [S], revue critique [V], fiches [F]. Les codes en capitales sont souvent des abréviations internes au dépôt, pas les noms officiels d'une base. Un statut décrit ci-dessous est celui de la documentation consultée, sans contrôle externe nouveau.

| Sigle ou nom | Signification et place dans le projet |
| --- | --- |
| ACCES | Ancien regroupement de sources sur routes, casernes, relief et points de rencontre dans le tableau questions-données. Ce n'est pas un jeu unique. |
| ADMIN / Admin Express | Référentiel IGN des limites administratives ; utilisé pour les contours des communes et départements. |
| AROME | Modèle de prévision météo de Météo-France à maille fine. Les paquets décrits dans le dépôt ne constituent pas une archive longue pour l'étude historique. |
| ARPEGE | Modèle de prévision météo de Météo-France à couverture plus large et maille différente d'AROME ; écarté de la base historique décrite. |
| ARTIF | Code du catalogue pour les données d'artificialisation des sols, c'est-à-dire leur transformation par les usages humains. |
| BALANCES | Code des balances comptables des établissements publics locaux, diffusées par la DGFiP. Elles renseignent des comptes annuels, pas les coûts exacts d'une patrouille. |
| BD ALTI / BDALTI | Base IGN d'altitude du terrain, utilisée pour pente et exposition. |
| BD Forêt V2 / BDFORET | Base IGN des formations forestières. Son millésime doit être conservé : une carte antérieure à un grand feu ne décrit pas automatiquement la forêt restante. |
| BD ORTHO / BDORTHO | Images aériennes IGN corrigées géométriquement pour servir de fond cartographique. Source écartée de l'intégration principale décrite. |
| BD TOPO / BDTOPO | Base topographique IGN : routes, bâtiments, casernes et autres objets. Elle sert aux facteurs locaux et aux temps d'accès. |
| BDIFF | Base de données sur les incendies de forêt en France. Source principale de l'historique des feux, localisés à la commune dans l'export décrit. |
| BLITZ / Blitzortung | Réseau collaboratif de détection de foudre. Le catalogue l'écarte pour des restrictions d'accès et d'usage ; aucune réutilisation n'est présumée autorisée. |
| CARBU | Code des données publiques sur les prix des carburants, envisagées comme paramètres de coût. |
| CDS | Climate Data Store, portail de données climatiques de Copernicus, notamment utilisé pour consulter ERA5. |
| CLC | Corine Land Cover : occupation du sol à une résolution plus grossière que les couches détaillées retenues. Source écartée comme redondante dans le catalogue. |
| CLIM | Ancien code du catalogue, ensuite identifié comme SIM2. Ne pas créer une deuxième source indépendante sous ce nom. |
| COG | Code officiel géographique de l'INSEE : codes et évolutions des territoires, dont les fusions de communes. |
| Copernicus | Programme européen d'observation de la Terre qui diffuse notamment des données sur le climat et les incendies. |
| CRPF | Centre régional de la propriété forestière ; interlocuteur envisagé pour certaines activités forestières. |
| DDTM | Direction départementale des territoires et de la mer ; interlocuteur envisagé pour des données ou politiques territoriales en Gironde. |
| DFCI | Défense des forêts contre l'incendie. Le terme désigne aussi le carroyage et des équipements de prévention et d'accès, ainsi que des acteurs locaux : préciser le sens dans chaque usage. |
| DGFiP | Direction générale des Finances publiques, productrice des balances comptables. |
| DGSCGC | Direction générale de la sécurité civile et de la gestion des crises, à l'origine des statistiques nationales des services de secours utilisées. |
| DOC | Code interne regroupant les documents de doctrine, plans et règlements. Ce n'est pas une base structurée prête à joindre. |
| DREAL | Direction régionale de l'environnement, de l'aménagement et du logement, citée pour les informations de trafic. |
| ECMWF | Centre européen pour les prévisions météorologiques à moyen terme, cité pour ERA5 et les données de danger d'incendie Copernicus. |
| EFFIS | European Forest Fire Information System : système européen d'information sur les feux de forêt, utilisé notamment pour les contours de grands feux. |
| EGM / EuroGlobalMap | Référentiel cartographique européen à petite échelle ; non prioritaire dans le catalogue. |
| EMS | Emergency Management Service de Copernicus : service de gestion des urgences auquel se rattache le système de données EWDS cité. |
| ERA5 | Réanalyse météo de l'ECMWF. Le projet ne la retient pas comme source d'impacts de foudre observés. |
| ESA | Agence spatiale européenne, citée pour les satellites Sentinel. |
| EWDS | Early Warning Data Store : portail Copernicus contenant notamment des historiques d'indices de danger d'incendie. Dans ce projet, source de contrôle du danger calculé avec SIM2. |
| FEST | Code de la liste des festivals ; source écartée dans le catalogue récent faute de précision temporelle suffisante pour l'usage envisagé. |
| FILO / Filosofi | Code des données INSEE de revenus et conditions de vie, utilisées ici pour la population résidente carroyée. Les petits effectifs peuvent être regroupés pour le secret statistique. |
| FIRMS | Fire Information for Resource Management System : service NASA de détections de points chauds par satellite. Un point chaud n'est pas un nouveau feu indépendant à chaque passage. |
| FORPUB | Code de la diffusion des forêts publiques par l'ONF. |
| FREQ | Ancien regroupement interne de sources de fréquentation, événements et trafic ; ce n'est pas une source unique. |
| GASPAR | Base nationale relative aux risques et procédures par commune ; écartée dans le catalogue récent comme redondante pour l'usage retenu. |
| GEOFLA | Ancien référentiel IGN de limites administratives. Admin Express et le COG sont retenus pour les besoins actuels décrits. |
| Géoplateforme | Plateforme IGN de diffusion de données et services géographiques, dont les services WFS cités dans les vérifications. |
| HD | « Hors défi » : source ajoutée en dehors de la liste initiale du défi data.gouv. Cela ne renseigne pas sa qualité. |
| IGN | Institut national de l'information géographique et forestière, producteur des principaux référentiels géographiques du projet. |
| INSEE | Institut national de la statistique et des études économiques, producteur notamment du COG et des données de population. |
| ISDIS | Code interne du jeu national des interventions des services d'incendie et de secours, agrégé par département et année. |
| JRC | Joint Research Centre : service scientifique de la Commission européenne associé à EFFIS. |
| Légifrance | Service public de diffusion du droit français, utilisé ici pour les barèmes réglementaires d'indemnités. |
| LiDAR / LIDAR | Technique de mesure des distances par laser ; « LIDAR » désigne aussi une source IGN dans le catalogue. Elle peut aider à décrire terrain et végétation. |
| MDF | Code de la Météo des forêts dans le catalogue ; voir les définitions météo et les champs J1/J2. |
| Météo-France | Producteur de la Météo des forêts, de SIM2 et des prévisions AROME/ARPEGE. |
| Météorage | Interlocuteur cité pour les impacts de foudre ; l'accès à ces données n'est pas acquis par leur simple mention. |
| MODIS / VIIRS | Instruments satellitaires dont FIRMS diffuse des détections thermiques. Leur résolution et leurs horaires de passage limitent la détection des petits feux. |
| NASA | Agence spatiale américaine à l'origine du service FIRMS. |
| OCCSOL | Ancien regroupement des sources d'occupation du sol, notamment BD Forêt et OCS GE. |
| OCS GE / OCSGE | Occupation du sol à grande échelle : base IGN distinguant couverture et usage du sol. |
| OLD | Obligations légales de débroussaillement. Le jeu public décrit des zones concernées, pas le respect effectif de l'obligation par chaque parcelle. |
| ONF | Office national des forêts : gestionnaire et producteur de données forestières cité dans le projet. |
| ONFNAT | Code des données naturalistes de l'ONF ; non retenues dans le modèle principal décrit. |
| OSM / OpenStreetMap | Base cartographique collaborative : chemins, parkings, campings et autres objets. La complétude varie selon les zones. |
| PDPFCI / PPFCI | Plan départemental / plan de protection des forêts contre les incendies : documents de politique et de prévention cités comme sources de règles. |
| PPRIF | Plan de prévention des risques d'incendie de forêt ; document réglementaire territorial, distinct d'une prévision météo. |
| PRS | Points de rencontre des secours : lieux de référence permettant de guider une intervention, diffusés notamment par l'ONF. |
| PYRO / Pyronear | Code d'un jeu d'images de départs de feux ; utile comme illustration, non retenu comme historique géolocalisé des départs. |
| R500 / ROUTE 500 | Base routière simplifiée IGN ; écartée comme doublon de BD TOPO dans le catalogue. |
| RCCI | Recherche des causes et circonstances d'incendie ; activité et interlocuteurs liés à l'établissement des causes des feux. |
| RESBIO | Code des réserves biologiques de l'ONF ; source écartée de l'intégration principale. |
| RISQ | Ancien regroupement de sources sur zonages de risque et DFCI. Il ne désigne pas l'indice de risque du projet. |
| RP | Code du recensement de la population, utilisé notamment pour les résidences secondaires. |
| RPG | Registre parcellaire graphique : données des parcelles agricoles. Il ne fournit pas à lui seul les dates réelles des travaux ou moissons. |
| S1 / Sentinel-1 | Dans le catalogue des sources, satellite radar envisagé pour les coupes forestières. Dans les supports de cours, S1 peut aussi désigner la première séance. |
| SDIS / SDIS 33 | Service départemental d'incendie et de secours ; SDIS 33 désigne celui de la Gironde, bénéficiaire ciblé par le projet actuel. |
| SDMIS 69 | Service départemental-métropolitain d'incendie et de secours du Rhône et de la métropole de Lyon. Présent dans les documents initiaux, distinct du SDIS 33. |
| SIM / SIM2 | Réanalyse quotidienne Safran-Isba de Météo-France, à maille d'environ 8 km dans la documentation du dépôt. Source de la météo historique (2006-2025) et de l'IFM approché. |
| SIS | Service d'incendie et de secours : terme générique qui peut englober des organisations autres qu'un SDIS départemental. |
| SNSDIS | Code interne des statistiques nationales des SDIS. Données annuelles, insuffisantes pour connaître une disponibilité quotidienne. |
| SPP / SPV | Sapeur-pompier professionnel / sapeur-pompier volontaire. Dans le catalogue, SPV désigne aussi les barèmes d'indemnités par grade. |
| SUFOSAT | Nom cité pour un suivi de coupes forestières par satellite ; source écartée dans le catalogue faute d'accès confirmé aux cartes. |
| TMJA | Trafic moyen journalier annuel. Une moyenne annuelle ne donne pas le trafic du jour où le feu s'est déclaré. |
| TOUR | Code des capacités d'hébergement touristique de l'INSEE : chambres, emplacements et lits, distincts de la fréquentation réelle. |

## 7. Géographie, temps et unités

Origines : modèle et règles d'alignement [M], catalogue [S], fiche des sources [F].

| Terme | Définition et convention du projet |
| --- | --- |
| Carreau DFCI | Zone du carroyage de défense des forêts contre l'incendie ; le projet retient des carreaux de 2 km sur 2 km. Ce n'est pas une commune. |
| Carroyage / maille | Découpage du territoire en cellules régulières. Une maille météo et un carreau DFCI peuvent avoir des tailles différentes. |
| Centroïde | Point représentatif calculé à partir d'une géométrie. Le modèle l'utilise notamment pour rattacher un carreau à une maille météo. |
| Code INSEE | Identifiant administratif d'un territoire. Pour une commune, il doit être interprété avec son millésime et conservé en texte. |
| Commune-jour / zone-jour | Couple formé par un territoire et une date. Il faut conserver aussi les jours sans feu pour évaluer les alertes. |
| Date d'émission | Date à laquelle une prévision est produite. Elle diffère de la date à laquelle le danger prévu s'applique. |
| Date de validité | Jour ou période que décrit une observation ou une prévision. Pour MDF, émission + un jour pour J1 ou + deux jours pour J2. |
| Département / `num_dep` | Territoire administratif et son code. Le modèle conserve les codes en texte, avec zéro initial si nécessaire et compatibilité avec 2A/2B. |
| Emprise géographique | Territoire réellement couvert par un jeu ou une analyse. |
| EPCI | Établissement public de coopération intercommunale : regroupement de communes. Ce n'est pas le grain principal de l'évaluation ici. |
| EPSG / système de coordonnées | Code identifiant une manière de positionner les objets géographiques. Il faut connaître le système avant une jointure spatiale. |
| Europe/Paris | Fuseau horaire retenu pour les dates locales du modèle ; il gère l'heure d'hiver et l'heure d'été. |
| Fraîcheur / actualité | Date des observations les plus récentes et adéquation de cette date au besoin. Elle diffère de la durée d'historique. |
| Géométrie (`geom`) | Forme spatiale d'un objet : point, ligne ou polygone. |
| Grain / granularité | Ce que représente une ligne d'un jeu : un feu, un département par jour ou une ressource par action, par exemple. |
| GPS | Système de positionnement par satellite ; « point GPS » désigne ici une localisation précise du départ, absente de l'export BDIFF décrit dans le dépôt. |
| Hectare (ha) | Unité de surface égale à 10 000 m² ; 1 km² vaut 100 ha. |
| Historique / période couverte | Intervalle des événements ou états décrits par les données ; distinct des dates de publication et de téléchargement. |
| Horodatage | Date et heure associées à un événement, idéalement avec fuseau explicite. |
| Intersection spatiale | Partie commune de deux géométries, par exemple un carreau et une commune. |
| Isochrone | Zone accessible depuis un point en un temps donné, sur la base d'hypothèses de déplacement. |
| Lambert II étendu | Système de coordonnées des champs SIM2 décrits au catalogue. `LAMBX` et `LAMBY` sont en hectomètres et nécessitent conversion et reprojection. |
| Lambert 93 / EPSG:2154 | Système de coordonnées projetées en mètres retenu pour harmoniser les géométries du projet. |
| Latitude / longitude | Coordonnées angulaires permettant de localiser un point ; elles ne sont pas des distances en mètres. |
| Millésime | Année ou date de référence d'une version de données, par exemple une carte forestière ou le COG. |
| MNS / MNT | Modèle numérique de surface, qui représente notamment le sommet de la végétation et des bâtiments / modèle numérique de terrain, qui représente le sol. Leur différence peut servir à estimer une hauteur. |
| Raster / vecteur | Un raster décrit une grille de pixels ; un vecteur décrit des objets par des points, lignes ou polygones. |
| Reprojection | Conversion d'une géométrie d'un système de coordonnées vers un autre. Elle n'améliore pas sa précision d'origine. |
| Résolution spatiale / temporelle | Taille des cellules ou objets distinguables / pas de temps des observations. Affecter une valeur de maille à un carreau plus petit ne crée pas une information plus fine. |
| Saison feux | Période d'étude des feux. Plusieurs analyses du dépôt utilisent juin à septembre ; ne pas confondre cette fenêtre avec toute la disponibilité annuelle de MDF. |
| Tampon géographique | Bande à distance fixée autour d'un objet ; le projet mentionne notamment 200 m autour des massifs. |
| UTC | Temps universel coordonné. Le suffixe `Z` d'un horodatage indique UTC ; convertir avant d'en déduire une date locale. |
| WGS84 | Référentiel de coordonnées utilisé notamment pour les positions en latitude et longitude de FIRMS. |

## 8. Modélisation, qualité et gouvernance

Origines : modèle [M], cours C1 à C9 et note ISO/IEC 25012 [C], catalogue [S]. Les notions de cours ne constituent pas toutes des choix d'implémentation du groupe.

| Terme | Définition |
| --- | --- |
| Accessibilité / disponibilité | Possibilité de consulter une donnée avec les droits et moyens adaptés / possibilité de l'obtenir au moment nécessaire. |
| Agrégation | Regroupement de lignes par un grain commun, par exemple le nombre de feux par commune et jour. |
| Alignement / harmonisation | Mise en correspondance des noms, types, unités, codes et dates de plusieurs sources. |
| Anonymisation | Transformation visant à empêcher raisonnablement l'identification des personnes. Une simple suppression des noms ne suffit pas à la démontrer. |
| Arrivée tardive / correction rétroactive | Donnée reçue après son événement / modification ultérieure d'un fait passé. Un chargement incrémental doit prévoir leur prise en compte. |
| Biais | Déformation systématique d'une mesure, par exemple liée aux causes de feu non renseignées ou à la couverture satellite. |
| Catalogue de données | Inventaire des jeux disponibles, de leur emplacement et de leurs caractéristiques. |
| Clé composite | Identifiant formé de plusieurs champs, par exemple commune et date pour une table commune-jour. |
| Clé de substitution | Identifiant créé par l'entrepôt, notamment pour distinguer les versions d'une dimension historisée. |
| Clé métier / naturelle | Identifiant ayant un sens dans le système ou le domaine d'origine, comme un code de commune ou un numéro de fiche. Sa portée doit être vérifiée. |
| Clé primaire (PK) | Champ ou ensemble de champs identifiant une ligne de manière unique dans une table. |
| Clé étrangère (FK) | Champ reliant une ligne à une clé d'une autre table. |
| Cohérence | Absence de contradictions entre données comparables, par exemple entre dates ou entre totaux. |
| Complétude des valeurs | Part des champs attendus qui sont renseignés dans les lignes présentes. |
| Complétude de population | Présence de toutes les lignes attendues, par exemple toutes les communes et tous les jours d'une saison. |
| Compréhensibilité | Possibilité d'interpréter correctement les données grâce aux définitions, unités et conventions. |
| Conformité | Respect de règles de format, de métier, de gouvernance ou de réutilisation. La nature du contrôle doit être explicitée. |
| Consolidation multi-sources | Assemblage de données hétérogènes selon des clés et règles communes, sans perdre ni multiplier silencieusement les événements. |
| Contrat de données | Engagement décrivant le schéma, les types, les règles et les responsabilités attendus d'un jeu ou modèle. |
| Contrôle de non-perte / réconciliation | Vérification que les lignes et sommes en entrée correspondent aux sorties acceptées et rejetées, avec les écarts expliqués. |
| Crédibilité | Confiance justifiée dans une donnée au regard de sa provenance, de son processus de production et des contrôles. |
| Data owner / propriétaire | Personne ou organisme responsable du sens de la donnée et des arbitrages d'accès ou de définition. |
| Data steward | Responsable du suivi quotidien des définitions, de la qualité et des signalements. |
| DataOps | Organisation de la production de données pour rendre les traitements fiables, traçables et utiles à leurs utilisateurs. |
| Dédoublonnage | Identification et traitement de plusieurs enregistrements représentant le même objet ou événement. |
| Dictionnaire de données | Description des tables et colonnes : sens, type, unité, source, règle de calcul et sensibilité. Le glossaire explique les concepts métier correspondants. |
| Dimension / dimension conforme | Table décrivant les axes d'analyse, comme date ou commune / dimension partagée avec les mêmes conventions par plusieurs faits. |
| Donnée personnelle / sensible | Information relative à une personne identifiable / catégorie bénéficiant d'une protection particulière. Le statut dépend aussi des croisements possibles. |
| DPO | Délégué à la protection des données : interlocuteur compétent pour les questions de données personnelles. |
| Drill-across | Rapprochement de résultats issus de plusieurs tables de faits après agrégation au même grain, afin d'éviter les multiplications de lignes. |
| Entrepôt de données / super BDD | Ensemble organisé de données consolidées pour l'analyse décisionnelle. « Super BDD » est le nom informel employé dans le dépôt, pas un produit logiciel. |
| Exactitude | Correspondance des valeurs à la réalité ou à une référence fiable. Une valeur au format valide peut néanmoins être fausse. |
| Fait / table de faits | Observation ou mesure enregistrée au grain déclaré, reliée aux dimensions nécessaires à son analyse. |
| Golden record | Enregistrement de référence composé après résolution des divergences entre plusieurs sources. |
| Historisation | Conservation des versions ou états successifs pour interpréter les données dans leur contexte passé. |
| Idempotence | Propriété d'un chargement dont le rejeu ne modifie pas le résultat final ni ne double les données. Elle doit être vérifiée. |
| Incrémental / chargement complet | Chargement des changements depuis un repère / relecture de toute la source. Un simple filtre de date peut manquer des corrections anciennes. |
| Instantané périodique / cumulatif | État enregistré régulièrement / ligne suivant les étapes d'un même processus et enrichie au fil de son avancement. |
| ISO/IEC 25012 | Modèle de caractéristiques de qualité des données présenté dans le cours ; il ne fixe pas les seuils de qualité adaptés au projet. |
| Jointure / jointure à date | Rapprochement de tables par une clé / rattachement à la version valide au moment de l'événement. |
| Journal de chargement | Trace de chaque exécution : source, date, volumes lus, acceptés ou rejetés et statut. Le journal de requêtes HTTP existant n'en couvre qu'une partie. |
| Journal des décisions | Historique des choix, motifs, responsables et conditions de révision. Il ne remplace pas les journaux techniques. |
| Lineage / traçabilité | Chemin d'un chiffre depuis les fichiers sources, à travers les transformations, jusqu'aux tables et usages. |
| Matrice en bus | Tableau reliant processus métier et dimensions communes pour concevoir l'entrepôt. |
| Matrice questions-sources | Correspondance indiquant quelles sources couvrent chaque question, complètement, partiellement ou pas du tout. |
| MCAR / MAR / MNAR | Trois situations de données manquantes présentées en cours : absence entièrement aléatoire / liée à des variables observées / liée à la valeur manquante elle-même. La situation réelle n'est pas établie par le seul taux de vide. |
| Métadonnées / fiche d'identité | Informations décrivant les données / document rassemblant provenance, technique, couverture, qualité, droits et usages d'une source. |
| Minimisation | Conservation des seuls champs et niveaux de détail nécessaires aux questions du projet. |
| Normalisation | Selon le contexte, harmonisation de valeurs ou organisation relationnelle limitant les redondances. Préciser le sens : normaliser un code n'est pas construire une étoile. |
| OLAP / BI | Analyse décisionnelle de données, souvent agrégées / Business Intelligence, ensemble des moyens de restitution pour décider. |
| OLTP | Traitements transactionnels assurant l'activité courante d'un système ; leur organisation diffère de celle d'un entrepôt analytique. |
| Profilage | Mesure des volumes, vides, doublons, bornes et distributions avant correction. Chaque constat devrait pouvoir être reproduit. |
| Précision | Niveau de détail ou de résolution d'une donnée. Une localisation très détaillée peut néanmoins être inexacte. |
| Pseudonymisation | Remplacement d'identifiants par des pseudonymes ; la possibilité de relier ou réidentifier doit encore être évaluée. |
| Qualité inhérente / dépendante du système | Qualité liée aux valeurs et à leur sens / capacités du système à protéger, conserver et restituer les données. Certaines caractéristiques relèvent des deux perspectives. |
| Rapport de qualité | Synthèse des contrôles et des limites, avec un verdict d'utilisabilité pour les questions visées. |
| Référentiel / thésaurus | Ensemble de codes et valeurs faisant référence / vocabulaire structuré de termes et relations. Un dictionnaire de colonnes ne remplace pas nécessairement les deux. |
| Récupérabilité / portabilité | Capacité à restaurer les données après perte ou panne / à les transférer vers un autre environnement en conservant leur sens et leur utilisation. |
| Rejet / table de rejets | Enregistrement non intégré ou à revoir, conservé avec le motif plutôt que supprimé silencieusement. |
| Résolution d'entités / appariement | Recherche des enregistrements représentant le même objet dans plusieurs sources, par clés ou règles contrôlées. |
| RGPD | Règlement général sur la protection des données. Dans le projet, sa prise en compte passe notamment par l'examen des champs, de leurs usages et des risques de réidentification. |
| SCD type 0 / 1 / 2 | Modes de gestion d'un attribut : valeur figée / écrasement par la nouvelle valeur / conservation d'une ligne par version avec période de validité. |
| Schéma en étoile / en flocon | Faits reliés à des dimensions directement consultables / dimensions réparties dans plusieurs tables liées. Le choix doit servir les interrogations prévues. |
| Sensibilité / confidentialité | Niveau de précaution nécessaire pour une donnée / contrôle de son accès et de sa diffusion. |
| SoR / source de référence | System of Record : source désignée pour faire foi lorsqu'une même information diffère entre systèmes. |
| Survivance | Règle de sélection de la valeur retenue quand plusieurs sources décrivent un attribut : source prioritaire, valeur récente, etc. |
| Test de qualité | Contrôle d'une règle portant sur les données, avec seuil et décision : bloquer, alerter ou tolérer. |
| Unicité / validité | Absence de doublons sur une clé / respect d'un format, d'un domaine ou d'une règle attendue. |
| Valeur manquante / NULL / zéro | Information inconnue ou absente / marqueur d'absence dans une base / valeur numérique connue. Ne pas remplacer systématiquement une absence par zéro. |
| Vérité à date | Lecture de ce qui était vrai à une date donnée. Elle diffère de ce qui était connu à cette date, avant d'éventuelles corrections ultérieures. |

## 9. Tables et champs du modèle

Origines : [matrice en bus](modelisation/matrice_bus.md), [dictionnaire généré](gouvernance/dictionnaire.md) et [tables hors entrepôt](gouvernance/hors_entrepot.md). Le dictionnaire fait foi pour chaque colonne ; cette section donne le sens des familles de tables. Les objets de l'UML du 20/11 (`Carreau`, `CarreauMois`, `DeclenchementSimule`, `BaremeSPV`…) n'ont pas été construits sous ces noms.

| Nom | Ce qu'il représente et grain |
| --- | --- |
| `silver_*` | Une table propre par source : codes INSEE au COG 2026, Lambert 93, heure de Paris. |
| `int_*` | Tables de consolidation : territoire, forêt par commune, carreaux, rapprochement BDIFF ↔ EFFIS. |
| `dim_*` | Dimensions de l'étoile : `dim_date` (jour), `dim_commune` (une ligne par version, SCD 2), `dim_departement`, `dim_cause`, `dim_carreau`, `dim_maille_meteo`, `dim_facteur`, `dim_source`. |
| `fct_*` | Faits : `fct_feu` (un feu BDIFF), `fct_niveau_mdf` (département × date de validité × échéance), `fct_meteo_maille_jour` (maille SIM2 × jour), `fct_commune_jour` (commune × jour de saison), `fct_commune_saison`, `fct_facteur_commune`, `fct_facteur_commune_saison`, `fct_detection_satellite` (contour EFFIS), `fct_intervention_sdis`. |
| `pont_carreau_commune` | Intersection non vide d'un carreau DFCI et d'une commune, avec surfaces. |
| `gold_*` | Marts dérivés de l'étoile : `gold_commune_jour`, `gold_commune_saison`, `gold_commune_combustible(_saison)`, `gold_commune_route`, `gold_commune_tourisme`, `gold_feu_cause`, `gold_mdf_jour`, `gold_evaluation_regles` (règles de déclenchement évaluées avant l'indice), `gold_indice_causalite` (ancien indicateur de causalité, gardé pour comparaison). |
| `gold_indice_risque` | Indice de risque (KPI de pilotage) par commune × jour, 2006-2025 ; Parquet hors entrepôt (`data/gold/gold_indice_risque.parquet`, D-INDICE-12). |
| `v_*` | Vues dénormalisées pour le filtrage et Power BI : `v_feu`, `v_commune_jour`, `v_niveau_mdf`, et versions « courantes » des communes. |
| `meta_*` | Journaux techniques : chargements, lignage, non-perte, types SCD. |
| `code_insee`, `commune_sk`, `date_sk` | Code INSEE (géographie 2026) ; clé de substitution d'une version de commune (−1 si inconnue) ; clé de date AAAAMMJJ. |
| `valide_du`, `valide_au` | Début (inclus) et fin (exclue) de validité d'une version de commune ; 9999-12-31 pour la version courante. |
| `date_emission`, `date_validite`, `echeance` | Date de production de la prévision MDF, jour qu'elle décrit, J1 ou J2. |
| `en_saison` | Vrai de juin à septembre. |
| `id_feu` | Identifiant construit à partir de l'année et du numéro de fiche BDIFF. |
| `nature`, `cause_groupe`, `certitude_cause` | Cause codée dans la BDIFF, groupe (humaine / naturelle / inconnue), certitude de 1 (inconnue) à 3 (déclarée et valide). |
| `ifm` | IFM approché de la commune ce jour-là (sans unité). |
| `km_routes_foret`, `km_chemins_foret` | Linéaire de routes revêtues et de chemins carrossables dans la zone forêt + 50 m (sous-KPI routes). |
| `surface_foret_ha`, `surface_lande_ha`, `taux_boisement` | Surfaces de forêt et de landes, part boisée de la commune (sous-KPI combustibles). |
| `population_2026` | Population légale de la commune (sous-KPI population). |
| `nb_feux`, `niveau_mdf_j1`, `indice` | Nombre de feux ; niveau MDF J1 du département ; indice de risque (probabilité × 100). |
| Suffixes `_m2`, `_ha`, `_km`, `_mm` | Unités annoncées dans les noms : mètres carrés, hectares, kilomètres, millimètres. |

## 10. Outils, formats et fonctionnement technique

Origines : README [R], cadrage technique [M], scripts [T], supports [C]. DuckDB, Parquet et Streamlit sont utilisés : le pipeline (`python -m scripts.pipeline`) et le tableau de bord (`streamlit run app/Accueil.py`) tournent.

| Terme | Définition et repère pratique |
| --- | --- |
| API / endpoint | Interface de requête à un service / adresse ou chemin correspondant à une opération. Le script appelle plusieurs endpoints de la Météo des forêts. |
| Architecture Médaillon | Organisation des données en Bronze, Silver et Gold selon leur degré de préparation. |
| Authentification / clé API | Vérification du droit d'accès / secret transmis au service. `MF_API_KEY` est le nom de configuration utilisé par le script. |
| Batch / flux | Traitement par lots à intervalles choisis / traitement progressif des événements. Le projet vise une analyse historique, pas un système opérationnel temps réel. |
| Branche Git | Ligne de travail isolée pour préparer un changement avant intégration à la branche principale `main`. |
| Bronze / raw | Données brutes telles que reçues, avec provenance ; `data/raw/` est exclu de Git. |
| Commit / tag | Version enregistrée dans Git / étiquette désignant une version précise, par exemple un rendu. |
| Conventional Commits | Convention de messages structurés, par exemple `docs(cadrage): ajouter le glossaire`. |
| CSV | Fichier de lignes et colonnes séparées par un caractère, souvent virgule ou point-virgule. Le séparateur peut varier entre millésimes. |
| dbt / snapshot / exposure | Outil de transformations SQL / mécanisme de suivi de versions / déclaration d'un usage aval comme un tableau de bord. Présents dans les cours, sans choix dbt acté dans le dépôt. |
| Dépendance / `requirements.txt` | Bibliothèque requise par un programme / fichier listant les dépendances Python déclarées. |
| DuckDB / extension `spatial` | Moteur analytique dans un fichier local / extension ajoutant des traitements géographiques. L'entrepôt est `data/warehouse/feux.duckdb`. |
| ELT / ETL | Extraire, charger puis transformer / extraire, transformer puis charger. Le cours privilégie la conservation du brut avant transformation. |
| Encodage / UTF-8 / Windows-1252 | Convention reliant octets et caractères. Un mauvais encodage peut casser les accents ou le nom d'une commune sans changer son code. |
| Environnement virtuel (`venv`) | Environnement Python isolant les bibliothèques nécessaires au projet. |
| `.env` / `.env.example` | Configuration locale contenant notamment la clé API / exemple sans secret à copier et renseigner. Ne pas publier `.env`. |
| Export | Copie de données produite à partir d'un portail ou système, avec une date et des filtres à conserver. |
| GeoTIFF / raster ASCII (`ASC`) | Formats de grilles géographiques, utilisés notamment pour relief ou occupation du sol. |
| Git / GitHub | Outil d'historique des fichiers / service hébergeant le dépôt et les revues de changements. |
| `.gitignore` / non versionné | Liste des fichiers exclus du suivi Git / fichier local absent de l'historique partagé. Un `git pull` ne reconstitue pas les données brutes ignorées. |
| Gold / marts | Tables finales organisées pour les questions, indicateurs et tableaux de bord. |
| GPKG / GeoPackage | Format de fichier pouvant contenir plusieurs couches géographiques et tables. |
| GRIB2 / NetCDF | Formats scientifiques utilisés pour les grilles météo et leurs dimensions spatiales et temporelles. |
| HTTP / GET / statut 404 | Protocole d'échange avec un service / requête de lecture / réponse indiquant une ressource introuvable. Pour cette API, l'absence de bulletin hors saison est un cas documenté à distinguer d'une mauvaise clé. |
| JSON / XML / YAML | Formats structurés : réponses d'API et journaux, documents balisés, et configuration lisible. Le projet et les cours les emploient dans des contextes différents. |
| Journal `_requetes.json` | Fichier créé par l'extracteur pour tracer chemins, paramètres, statuts HTTP et fichiers retournés. Il ne contient pas à lui seul les contrôles d'un entrepôt. |
| Licence Ouverte / ODbL / CC-BY | Licences encadrant la réutilisation ; leurs obligations diffèrent, notamment attribution et, pour ODbL selon le cas, partage à l'identique. La licence du code ne remplace pas celle des sources. |
| Markdown / Mermaid | Format texte des documents `.md` / syntaxe de diagrammes textuels utilisée pour l'UML. |
| openpyxl / requests | Bibliothèques Python utilisées pour générer le classeur Excel / interroger l'API météo. |
| Parquet | Format de stockage en colonnes, compressé et typé : marts Gold exportés, indice de risque, données du tableau de bord. |
| PBF | Format binaire compact utilisé notamment pour les données OpenStreetMap. |
| Playwright | Outil de pilotage d'un navigateur utilisé pour les captures d'écran du tableau de bord (`scripts/app/captures.py`). |
| pydeck | Bibliothèque de cartes utilisée par le tableau de bord (`st.pydeck_chart`, D-APP-05). |
| Pipeline | Suite reproductible d'étapes d'extraction, préparation, consolidation, contrôle et restitution. |
| Pull / fetch / merge | Mettre à jour une branche depuis son suivi distant / récupérer les références distantes / intégrer des changements entre branches. Récupérer toutes les branches ne les fusionne pas automatiquement. |
| Pull request (PR) | Demande de revue et d'intégration d'un changement. La création du fichier ne prouve pas qu'une revue a eu lieu. |
| Python / SQL | Langage utilisé par les scripts / langage de requête et de transformation des tables de l'entrepôt DuckDB. |
| Quota / rétention / SLA | Limite de requêtes / durée de disponibilité ou conservation / engagement de niveau de service. Trois notions différentes à vérifier pour chaque source. |
| Silver / staging / intermédiaire | Données nettoyées et harmonisées / nettoyage d'une source / rapprochements et règles métier entre sources. Les cours détaillent Silver en plusieurs couches. |
| SHP / Shapefile | Format vectoriel constitué de plusieurs fichiers associés, à conserver ensemble. |
| Streamlit / tableau de bord | Bibliothèque Python de l'interface du projet (`app/`) : pages Accueil, Départements, Méthode, Évaluation, Données / ensemble de cartes et d'indicateurs servant une décision. |
| UML | Unified Modeling Language : langage de modélisation ; les diagrammes de classes décrivent ici tables, attributs et relations. |
| WFS | Web Feature Service : service de diffusion d'objets géographiques interrogeables, utilisé pour lire des attributs IGN. |
| XLSX / DOCX / PDF / PPTX | Formats respectifs des classeurs, documents Word, documents à mise en page fixe et présentations. Les générateurs du dépôt produisent certains de ces livrables. |

## 11. Documents d'origine et entretien

Les références ci-dessous indiquent **où les notions sont employées dans le projet**. Elles ne certifient pas une nouvelle vérification des sites externes cités dans ces documents.

| Code | Document de référence | Ce qu'on y retrouve |
| --- | --- | --- |
| [R] | [README](../README.md) et [provenance des données](../data/README.md) | Périmètre, équipe, outils, installation, conventions et origine des fichiers bruts. |
| [A] | [Analyse de la commande](../livrables/modelisation-pipeline-donnee/analyse-de-la-commande.md) | Vocabulaire initial, questions et besoins. |
| [I] | [Indicateurs candidats](sources/indicateurs-candidats-sdis33.pdf) et [données idéales](sources/donnees-ideales-sdis33.pdf) | Définitions et formules des 51 candidats, ressources recherchées, grains et usages. |
| [S] | [Indicateurs et sources](sources/indicateurs-x-donnees.md) | Codes des sources, sélection, limites, proxys, correspondances et données à demander. |
| [V] | [Revue critique](sources/revue-indicateurs.md) | Corrections, limites des sources, biais et risques de fuite d'information. |
| [M] | [Modèle de données](../livrables/modelisation-pipeline-donnee/2026-11-20_modele-donnees.md), [UML détaillé](modelisation/uml-super-bdd.md), [cadrage](../livrables/datavisualisation-decisionnel/2026-11-20_cadrage.md) | Tables, champs, unités, géographie, transformations et architecture cible. |
| [F] | [Fiche d'identité des données](../livrables/modelisation-pipeline-donnee/fiche-identite-donnees.md) | Provenance, qualité, fraîcheur, gouvernance et limites déjà relevées. |
| [J] | [Journal de décisions](cadrage/journal_de_decisions.md) et [arbre des KPI](cadrage/arbre_kpi.md) | Problématique, KPI, décisions D-CONSO, D-SEUIL, D-INDICE, D-APP, D-DOC. |
| [C] | [Consignes du glossaire](../cours/Le%20glossaire%20du%20projet.pdf), [FOAD 1](../cours/FOAD_1.md), [note ISO/IEC 25012](../cours/ISO_25012.md), supports C1 à C9 du dossier [cours](../cours/) | Méthode, qualité, consolidation, historisation, gouvernance et exigences de documentation. Les deux graphes SDIS 31 de ce dossier sont des supports conceptuels. |
| [T] | [Extracteur météo](../scripts/extract/meteo_forets_api.py), [générateur Excel](../scripts/livrables/generer_tableau_super_bdd.py), [générateur de fiche](../scripts/livrables/remplir_fiche.py) | Noms techniques, paramètres et sorties des programmes existants. |
| [K] | [Validation des sous-KPI](../analyses_kpi/README.md), [indice](../analyses_kpi/indice/README.md), [seuil](../analyses_seuil/README.md), [tableau de bord](cadrage/recapitulatif_streamlit.md) | Sous-KPI, régression logistique, seuil 0,302, application. |

Pour une reprise du projet : lire les repères, puis les termes métier et les KPI avant le modèle et le code. Utiliser le catalogue pour connaître la disponibilité réelle d'une donnée. Une source ancienne ou écartée reste expliquée ici pour comprendre les traces du projet.

Lors d'une évolution, mettre à jour la définition concernée, noter son origine et son statut, puis relier toute nouvelle règle au journal des décisions. Ne pas présenter une entrée comme « validée » sans revue réelle. Pour une définition encore incertaine, conserver « à vérifier » et préciser la question ouverte. Une entrée devenue inutile doit être marquée obsolète avec la raison et la date, plutôt que supprimée sans trace.
