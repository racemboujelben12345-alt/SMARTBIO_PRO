# Plan d'analyse pré-enregistré — v1

> **Statut : `BROUILLON — NON GELÉ`.**
>
> - Ce document n'est **pas** un pré-enregistrement. Il ne pourra être gelé
>   qu'après la prise des décisions D1 à D8 (§11) et la validation des
>   propositions N1 à N4 (§10).
> - À la date de rédaction (2026-12-08), aucune donnée réelle ne passe le gate
>   quantitatif strict et aucune analyse de performance n'a été lancée.
> - SMARTBIO PRO est un prototype de recherche non diagnostique. Ce plan ne
>   définit aucun seuil clinique et n'autorise aucune revendication clinique.
> - Aucune recommandation de ce document n'est une décision adoptée.

## 1. Objet et règle de priorité

Ce plan décrit, pour les expériences E1 à E6 de la feuille de route, la
question posée, la comparaison, le critère principal proposé, l'état
d'exécutabilité et les décisions encore ouvertes. Il ne reformule pas les
protocoles existants : il y renvoie (§8).

Le contenu de ce plan se répartit en quatre catégories distinctes :

| Catégorie | Section | Statut |
|---|---|---|
| Règles et paramètres hérités des protocoles existants | §8 | applicables tels qu'écrits dans leur source |
| Conventions logicielles, non validées scientifiquement | §9 | valeurs par défaut, sans justification scientifique documentée |
| Propositions nouvelles N1 à N4 | §10 | **À VALIDER** ; aucune ne s'applique avant validation |
| Décisions scientifiques D1 à D8 | §11 | **À DÉCIDER** ; aucune valeur par défaut |

Ordre de priorité : les protocoles existants priment toujours. Une
proposition N1 à N4 validée ne peut pas les contredire. Toute contradiction
constatée entre ce plan et un protocole existant est consignée au journal
(§12) et le protocole existant s'applique en attendant la correction.

**Règle applicable dès maintenant** : tant que D1 et D3 ne sont pas prises,
aucune analyse de ce plan n'est confirmatoire. Toutes sont descriptives et
rapportées avec leurs intervalles, sans affirmation de supériorité. Cette
règle étend à toutes les analyses le principe que
`scientific_validation_protocol.md` énonce pour les sous-groupes : ils
restent descriptifs tant qu'aucun plan d'hypothèses et de multiplicité n'est
déclaré.

## 2. Périmètre

- Deux plans indépendants, l'un pour la bilirubine, l'autre pour
  l'hémoglobine (`FROZEN_QUANTITATIVE_BENCHMARK_PROTOCOL_V1.md` §1).
- Éligibilité d'un jeu : gates et conditions d'arrêt existants (§8). Un
  critère supplémentaire sur `data_origin` est proposé en N1, **À VALIDER**.
- Validation externe : hors périmètre ; elle relève de
  `external_validation_protocol.md` et d'un plan pré-enregistré distinct.

## 3. Numérotation et critère principal proposé

Ce plan utilise **exclusivement** les identifiants E1 à E6 de la feuille de
route (`docs/roadmap/SMARTBIO_PRO_SCIENTIFIC_ROADMAP.md`, phases 6–9).
`experimental_validation_protocol_v1.md` emploie les mêmes lettres pour
d'autres expériences ; dans ce plan, E1 à E6 désignent toujours les
expériences de la feuille de route.

Critère principal proposé pour toute comparaison de deux variantes de
pipeline : la différence appariée, par patient de test, de l'erreur absolue
(variante − référence), moyennée sur les patients, avec son intervalle de
confiance bootstrap sur les patients. C'est le critère déjà implémenté pour
la comparaison à la baseline sans optique (`paired_patient_comparison`,
`src/smartbio/covariate_baseline.py`). Son statut relève de D1 et D3.

## 4. Expériences E1 à E6

### E1 — Baseline statistique contre calibration affine

Question (feuille de route) : la calibration améliore-t-elle l'estimation ?

E1 contient deux éléments à ne pas confondre :

1. **Effet de la calibration** : features issues d'une calibration affine
   contre les mêmes features **non calibrées**, avec le même modèle et les
   mêmes partitions. Ce contraste est défini sans ambiguïté ; sa cible de
   référence relève de D6.
2. **Référence « baseline statistique »** : la feuille de route oppose la
   calibration affine à une « baseline statistique » dont le sens n'est pas
   fixé (features non calibrées, baseline sans optique du §5, ou autre). Ce
   sens relève de **D8 — À DÉCIDER**. Tant que D8 est ouverte, aucune
   comparaison à la « baseline statistique » n'est exécutée, et le contraste
   du point 1 n'est pas présenté comme la réponse complète à E1.

- Règles applicables : `calibration_protocol.md` ;
  `experimental_validation_protocol_v1.md` §7.
- Exécutable aujourd'hui : **non**. `src/smartbio/calibration.py` existe mais
  n'est pas branché sur l'expérience gelée (`calibration_id = "none"` dans
  `src/smartbio/scientific_experiment.py`). Toute modification après le gel
  crée une nouvelle version d'expérience (protocole gelé §3) : E1 ne peut pas
  être ajoutée à une expérience déjà gelée.
- Décisions ouvertes : D6 (cible de référence de la calibration), D8.

### E2 — Calibration fixe contre adaptative

Question (feuille de route) : l'adaptation apporte-t-elle un bénéfice
supplémentaire ?

- Comparaison : calibration adaptative contre calibration affine fixe
  (point 1 d'E1).
- Exécutable aujourd'hui : **non**. Aucun code de calibration adaptative
  n'existe et la méthode n'est pas définie. E2 dépend d'E1.
- Décision ouverte : D6 (définition de la méthode adaptative).

### E3 — Sans contre avec gate de qualité

Question (feuille de route) : la qualité contrôlée réduit-elle les erreurs,
et à quel coût de couverture ?

- Comparaison : erreur sans gate contre erreur avec gate, et couverture
  après gate.
- Population sur laquelle l'erreur est comparée : **non fixée**. Le gate
  exclut des patients, donc les deux variantes ne portent pas sur les mêmes
  patients. La proposition N2 (patients communs aux deux variantes) est
  **À VALIDER** ; tant qu'elle ne l'est pas, E3 rapporte seulement les
  comptes et la couverture, sans comparaison d'erreur.
- Règles applicables : `experimental_validation_protocol_v1.md` §7 et §10 ;
  `QUALITY_GATE_THRESHOLD_PROVENANCE.md` ; protocole gelé §7.
- Exécutable aujourd'hui : **partiellement**. Le gate produit ses comptes ;
  aucun runner ne compare les deux variantes.
- Décision ouverte : D5 (statut des seuils dans le gel).

### E4 — Sans correction contre correction d'éclairage admissible

Question (feuille de route) : la correction d'éclairage aide-t-elle lorsque
ses hypothèses sont satisfaites ?

- Comparaison : features corrigées (flash − ambiant) contre non corrigées,
  sur les seules acquisitions disposant d'une paire admissible.
- Règles applicables : `scientific_protocol.md` §4 et §11.
- Exécutable aujourd'hui : **non**. `flash_minus_ambient`
  (`src/smartbio/optical.py`) n'est pas branché ; aucun jeu disponible ne
  contient de paires flash / sans flash.
- Décision ouverte : D6 (estimation du gain α(λ)).

### E5 — Prédiction seule contre incertitude et abstention

Question (feuille de route) : l'incertitude identifie-t-elle les cas moins
fiables ?

- Analyse, descriptive : couverture empirique observée, couverture nominale,
  largeur moyenne et médiane des intervalles, nombre de patients de
  calibration ; avec abstention : taux d'abstention et erreur des patients
  acceptés. Les résultats d'un seul tirage sont rapportés avec leurs
  effectifs, sans conclusion sur la validité de la méthode.
- Règles applicables : `uncertainty_protocol.md`.
- Exécutable aujourd'hui : **oui** pour les intervalles ; **non** pour
  l'abstention tant que D4 n'est pas prise.
- Décision ouverte : D4 (valeur de `max_interval_width`).

### E6 — Appareils vus contre appareil tenu à l'écart

Question (feuille de route) : la méthode généralise-t-elle à un appareil
inédit ?

- Comparaison : appareil exclu avant tout ajustement, selon
  `device_robustness_protocol.md`.
- Règles applicables : `device_robustness_protocol.md` ;
  `experimental_validation_protocol_v1.md` §5 (avec un seul appareil, E6 est
  rapportée « non exécutée »).
- Exécutable aujourd'hui : **non**. `src/smartbio/device_robustness.py` n'est
  pas branché ; aucun jeu disponible ne renseigne plusieurs appareils.
- Décision ouverte : D6 (effectif minimal par appareil ; le protocole
  existant dit « taille d'échantillon adéquate » sans la définir).

## 5. Comparaison à la baseline sans optique

Cette comparaison ne fait pas partie de E1 à E6. Elle figure ici parce
qu'elle est la seule exécutable aujourd'hui, que la recommandation de D1 la
concerne, et qu'elle est l'un des sens possibles de la « baseline
statistique » d'E1 (D8).

- Question : le modèle optique réduit-il l'erreur absolue par patient par
  rapport à une baseline sans information optique ?
- Règles applicables : `COVARIATE_ONLY_BASELINE.md`.
- Exécutable aujourd'hui : **oui**, via la sortie `covariate_baseline` de
  `scientific-experiment` ; le champ `ci_upper` porte la borne haute de
  l'intervalle de confiance.
- Statut : relève de D1.

## 6. Hiérarchie des analyses

- Le caractère confirmatoire ou descriptif de chaque analyse relève de D1 et
  D3 ; en attendant, la règle du §1 s'applique.
- Les sous-groupes restent descriptifs tant qu'aucun plan de multiplicité
  n'est déclaré (`scientific_validation_protocol.md`).
- Le rapport final distingue résultats positifs, négatifs et non concluants
  (feuille de route, phases 10–12).
- Une analyse absente des §4, §5 et §7 est post hoc et étiquetée comme telle.

## 7. Analyses secondaires et de sensibilité

Prévues par les protocoles existants ; descriptives.

- Métriques descriptives et Bland–Altman : protocole gelé §5.
- Mêmes métriques pour la baseline sans optique : `COVARIATE_ONLY_BASELINE.md`.
- Sensibilité aux doublons intra-patient : protocole gelé §5 ;
  `exclusion_manifest.md`.
- Sensibilité aux seuils marqués `freeze_with_sensitivity` :
  `QUALITY_GATE_THRESHOLD_PROVENANCE.md` ; valeurs alternatives : D5.
- Sous-groupes : `subgroup_robustness_v1.md`.

## 8. Règles et paramètres hérités

Ces règles existent déjà ; ce plan ne les modifie pas. En cas de doute, la
formulation de la source fait foi.

| Sujet | Règle (résumé) | Source |
|---|---|---|
| Partitions | train, calibration, test gelé, patient-disjointes ; une seule évaluation du test | `FROZEN_QUANTITATIVE_BENCHMARK_PROTOCOL_V1.md` §2–4 |
| Unité d'analyse | le patient, moyenne des prédictions de ses images | `uncertainty_protocol.md` ; protocole gelé §5 |
| Minimum de patients de calibration | ceil((1 − α) / α) ; la valeur dépend de α (§9) | `uncertainty_protocol.md` |
| Patient ayant plusieurs valeurs de référence | refusé comme unité | `uncertainty_protocol.md` |
| Sélection d'hyperparamètres | validation croisée groupée par patient, dans le train | `nested_model_selection_protocol.md` |
| Variantes d'une même expérience | mêmes partitions | `experimental_validation_protocol_v1.md` §7 |
| Contrôles de fuite | liste des échecs durs | `experimental_validation_protocol_v1.md` §10 |
| Exclusions et doublons intra-patient | manifeste d'exclusion ; dédoublonnage, exclusion en sensibilité | `exclusion_manifest.md` ; protocole gelé §5 |
| Données manquantes | aucune imputation ; échec dur | `experimental_validation_protocol_v1.md` §4 et §10 ; protocole gelé §2 ; `COVARIATE_ONLY_BASELINE.md` |
| Métriques à rapporter | MAE, RMSE, R², Pearson, Bland–Altman | protocole gelé §5 |
| Éligibilité et conditions d'arrêt | gates ; conditions d'arrêt | `SCIENTIFIC_READINESS_GATES.md` ; protocole gelé §4 et §7 ; `experimental_validation_protocol_v1.md` §14 |
| Champs du freeze record, dont `analysis_plan` | liste des champs requis | `configs/frozen_benchmark_lock_v1.yaml` |

## 9. Conventions, non validées scientifiquement

Valeurs par défaut du code ou des documents. Aucune n'a de justification
scientifique documentée pour ce projet ; leur maintien ou leur changement
relève de l'équipe.

| Paramètre | Valeur | Source |
|---|---|---|
| Niveau d'incertitude conforme | α = 0,10 (90 % nominal), d'où 9 patients de calibration au minimum | `cli.py` (`--alpha`) ; `uncertainty_protocol.md` |
| Niveau des intervalles de comparaison | 95 %, bootstrap percentile sur les patients | `covariate_baseline.py`, `cluster_bootstrap.py` |
| Rééchantillonnages bootstrap | 2000 | `cli.py` (`--bootstrap`) ; protocole v1 §9 |
| Permutations | 2000 | `cli.py` (`--permutations`) ; protocole v1 §9 |
| Graine aléatoire | 42 | `cli.py` (`--seed`) |
| Minimum par sous-groupe | 2 sujets appariés (plancher logiciel) | `subgroup_robustness_v1.md` |
| Seuils du gate de qualité | 25 seuils ; aucun validé | `QUALITY_GATE_THRESHOLD_PROVENANCE.md` |
| Campagne pilote | 50 sujets (30 / 10 / 10) ; objectif d'ingénierie, explicitement pas une justification d'effectif | `experimental_validation_protocol_v1.md` §5 |

## 10. Propositions nouvelles — `À VALIDER`

Aucune de ces propositions ne figure dans les protocoles existants. Aucune ne
s'applique tant qu'elle n'est pas validée.

| ID | Proposition | Statut |
|---|---|---|
| **N1** | Un jeu n'entre dans une analyse que si le `data_origin` dérivé dans `freeze_audit.json` ne vaut ni `SYNTHETIC` ni `MIXED`. S'il vaut `UNKNOWN` (cas actuel : aucun adaptateur réel ne déclare la colonne), l'origine des lignes est vérifiée et consignée au journal avant toute analyse. Point de tension : la décision A sur `reference_type` (`docs/audits/2026-12-08-reference-type-synthetic-decision.md` §6) fait de `data_origin` le seul marqueur qui distingue synthétique et réel ; accepter `UNKNOWN` avec une vérification manuelle doit être validé explicitement. | **À VALIDER** |
| **N2** | Dans E3, l'erreur est comparée sur les seuls patients présents dans les deux variantes ; la perte de couverture due au gate est rapportée à côté. | **À VALIDER** |
| **N3** | Les patients et images perdus à chaque règle d'exclusion sont comptés et rapportés. Si les pertes rendent une partition trop petite pour une étape, l'étape est refusée, jamais assouplie. Le seul minimum documenté aujourd'hui est celui de la calibration conforme (§8) ; les autres restent à définir lors de la validation. | **À VALIDER** |
| **N4** | Procédure de gel : une PR revue puis fusionnée dans `main` passe le statut à `FROZEN` et consigne D1 à D8 et N1 à N4 ; le SHA du commit de fusion est cité dans le champ `analysis_plan` de chaque freeze record. La date du premier accès à un jeu éligible et le SHA du plan alors en vigueur sont inscrits au journal avant toute analyse. Toute modification après le gel crée une version v2 (date, motif, différences, analyses touchées) ; un amendement fait après accès aux données rend les analyses touchées exploratoires. Tout écart pendant l'exécution est consigné au journal et repris dans le rapport final. | **À VALIDER** |

## 11. Décisions scientifiques ouvertes — `À DÉCIDER`

Aucune valeur par défaut n'est appliquée. La colonne « Recommandation » n'est
pas une décision.

| ID | Question | Statut | Recommandation (non adoptée) |
|---|---|---|---|
| **D1** | Quelle(s) comparaison(s) sont confirmatoires, dans quel ordre, avec quel contrôle de multiplicité ? | **À DÉCIDER** | Comparaison à la baseline sans optique (§5) seule confirmatoire par biomarqueur ; E1 à E6 secondaires ou en séquence fixe après elle |
| **D2** | Précision visée δ par biomarqueur (mg/dL, g/dL), et donc l'effectif de test requis pour un statut confirmatoire | **À DÉCIDER** | aucune valeur proposée |
| **D3** | Type de comparaison : supériorité simple, non-infériorité ou équivalence ; marge éventuelle | **À DÉCIDER** | aucune marge proposée |
| **D4** | Valeur de `max_interval_width` pour l'abstention (E5) ; la règle de sélection sur train / calibration est héritée de `uncertainty_protocol.md` | **À DÉCIDER** | aucune valeur proposée |
| **D5** | Statut des 25 seuils du gate dans le gel (E3), et valeurs alternatives des analyses de sensibilité | **À DÉCIDER** | aucune valeur proposée |
| **D6** | Cible de référence de la calibration (E1) ; méthode adaptative (E2) ; estimation de α(λ) (E4) ; effectif minimal par appareil (E6) | **À DÉCIDER** | aucune valeur proposée |
| **D7** | Sort des 6 doublons inter-patients NeoJaundice (décision W1, `docs/FINAL_REPORT.md`) | **À DÉCIDER** | aucune |
| **D8** | Sens de « baseline statistique » dans E1 : features non calibrées, baseline sans optique (§5), ou autre définition | **À DÉCIDER** | aucune |

Conséquences tant qu'une décision reste ouverte :

| Décision ouverte | Conséquence |
|---|---|
| D1 ou D3 | règle du §1 : aucune analyse confirmatoire |
| D2 | aucun effectif ne peut être qualifié de suffisant ; résultats étiquetés exploratoires |
| D4 | E5 rapporte les intervalles sans abstention |
| D5 | statut des seuils dans le gel non fixé ; analyse de sensibilité aux seuils non exécutée. Indépendamment de D5, la condition d'arrêt du protocole gelé §7 sur les seuils non enregistrés ou marqués `do_not_freeze` s'applique toujours |
| D6 | la partie concernée de E1, E2, E4 ou E6 n'est pas exécutée |
| D7 | NeoJaundice reste inéligible, en plus de ses autres blocages |
| D8 | aucune comparaison d'E1 à la « baseline statistique » ; le contraste calibrée contre non calibrée n'en dépend pas, mais reste soumis à D6 et au branchement de la calibration |

## 12. Journal

| Date | Événement | Référence |
|---|---|---|
| 2026-12-08 | Brouillon v1 rédigé puis consolidé en un document unique ; statut `BROUILLON — NON GELÉ` ; D1 à D8 à décider ; N1 à N4 à valider ; aucune donnée réelle éligible ; aucune analyse de performance lancée | commit `e4b053c`, branche `docs/preregistered-analysis-plan` |
| 2026-12-08 | Document intégré à `main` via la PR #90 ; contenu inchangé ; statut toujours `BROUILLON — NON GELÉ` ; ce merge n'est pas un gel au sens de N4 (§10) | merge commit `822c578` |
