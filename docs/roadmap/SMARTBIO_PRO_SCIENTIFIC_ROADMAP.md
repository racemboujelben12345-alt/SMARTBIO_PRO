# SMARTBIO_PRO — Plan directeur scientifique et registre de suivi

> **Projet :** Quality-Aware Adaptive Optical Biomarker Research  
> **Périmètre :** estimation optique de l'hémoglobine (Hb) et de la bilirubine à partir d'images de smartphone.  
> **Statut :** prototype de recherche uniquement — non validé pour le diagnostic clinique.  
> **Règle de pilotage :** le plan suit le dépôt existant. Il ne prescrit pas de réécriture globale ni de déplacement massif de fichiers.

## Question centrale de recherche

Une calibration optique adaptative, associée à un contrôle de qualité et à une estimation de l'incertitude, améliore-t-elle la robustesse des estimations d'Hb et de bilirubine lorsque les appareils et les conditions d'acquisition changent ?

Cette question sera évaluée séparément pour chaque biomarqueur. Un résultat sur Hb ne prouve pas un bénéfice pour la bilirubine.

## Règles scientifiques non négociables

- Aucune performance annoncée sans exécution vérifiable et protocole documenté.
- Aucune modification de résultats pour faire réussir les tests.
- Aucune donnée synthétique présentée comme réelle.
- Aucun mélange silencieux des sources, des unités, de Hb et de bilirubine.
- Aucune fuite patient entre partitions ; le jeu final de test reste gelé.
- Les métadonnées inconnues restent inconnues : pas de valeurs inventées par défaut.
- Les références de laboratoire, les valeurs autodéclarées et les mesures d'appareils ne sont pas interchangeables.
- Les fichiers cliniques bruts ne sont pas publiés dans GitHub sans autorisation explicite.
- Une CI réussie prouve certains contrôles logiciels, pas la validité biomédicale ou clinique.
- Les modifications sont faites sur des branches dédiées et proposées en PR ; aucune fusion automatique.

## Tableau de suivi — source de vérité

Les statuts décrivent les preuves actuellement connues, pas une estimation optimiste du pourcentage d'avancement. Mettre à jour ce tableau seulement après vérification des commits, des fichiers, des tests et des rapports.

| Phase | État initial au 2026-10-13 | État au 2026-12-09 (preuves) | Prochaines actions | Critère de sortie |
|---|---|---|---|---|
| 0. Audit du dépôt | En grande partie réalisé ; registre à maintenir | **Ouvert.** Audit global du 2026-12-08 sur `main` `6e624ba` : 93 PR, dont 89 fusionnées (jusqu'à #94), 4 fermées sans merge (#1, #20, #24, #81), aucune ouverte ; puis PR #95 fusionnée le 2026-12-08 (`1f95709`, Research Dashboard) : au 2026-12-09, 94 PR (numéros #1 à #95, le #55 étant une issue), dont 90 fusionnées et 4 fermées sans merge, aucune ouverte ; travail d'amr-bit-b intégré (PR #58, et PR #83 par squash, contenu vérifié) ; 17 modules testés mais appelés par aucun code de production (`docs/FINAL_REPORT.md` §1.1) | Cartographier architecture, branches, PR, dépendances, tests, CI, modules expérimentaux et résultats historiques | Chaque risque prioritaire a une preuve, une action et un test |
| 1. Audit des données et provenance | En cours ; audits de sources documentés, audit des fichiers locaux incomplet | **Ouvert.** NeoJaundice et Mendeley audités, verdict development_only / DEVELOPMENT_ONLY (`4904957`) ; aucune source réelle ne passe le gate strict ; provenance NeoJaundice et TSB/TcB Mendeley à demander aux auteurs | Vérifier licences, formats, intégrité, doublons, IDs patient, cibles, unités, références, flash/no-flash et métadonnées | Chaque observation quantitative satisfait un contrat et possède une provenance vérifiable |
| 2. Architecture et contrats stricts | Corrections de provenance engagées sur branche/PR | **Ouvert.** Contrats stricts en place (`target_provenance.py`, ROI, acquisition) ; `data_origin` dérivé des lignes dans les sorties d'audit (`b460396`) ; `reference_type` des données synthétiques : option A (statu quo documenté) retenue le 2026-12-08, contrat inchangé, à revoir si synthétique et réel peuvent se mêler (`docs/audits/2026-12-08-reference-type-synthetic-decision.md` §6) | Vérifier schéma canonique, validateurs, interfaces, erreurs explicites, configurations et journaux structurés | Les entrées invalides/ambiguës sont rejetées ou signalées sans coercition silencieuse |
| 3. Pipeline reproductible d'imagerie | À auditer module par module | **Non réévalué** le 2026-12-08 ; features quality-gated exercées sur données synthétiques seulement | Tester décodage, dimensions, canaux, sRGB encodé/linéarisé, transformations et traçabilité source→features | Toute feature remonte à l'image source et aux transformations enregistrées |
| 4. Fondements biophysiques | Documentation et implémentation à vérifier | **Non réévalué** le 2026-12-08 | Documenter absorption/diffusion, réponse capteur, balance des blancs, densité optique relative, saturation et identifiabilité | Hypothèses et variables sont justifiées ou explicitement exploratoires |
| 5. Qualité des acquisitions | Infrastructure existante à examiner | **Ouvert.** 25 seuils documentés (W6) mais non validés expérimentalement ; aucune mesure de faux rejets sur données réelles | Tester flou, exposition, saturation, bruit, reflets, seuils et états accept/retake/reject | Faux rejets et mauvaises acquisitions acceptées sont mesurés sur des données distinctes |
| 6. Calibration et adaptation | Capacités existantes à inventorier | **Ouvert.** Calibration affine implémentée et testée (`calibration.py`) mais appelée par aucun code de production : l'expérience gelée tourne avec `calibration_id = "none"` ; correction flash implémentée en double (`optical.py`, `calibration.py`), non branchée ; calibration adaptative non commencée (D6) ; E1, E2 et E4 non exécutables (plan d'analyse §4) | Préspécifier baseline affine, stratégies fixes/adaptatives et correction flash uniquement sous hypothèses compatibles | Comparaison sur des données non utilisées pour choisir les méthodes |
| 7. Modélisation statistique et IA | À auditer ; pas de revendication de performance | **Ouvert.** Baseline covariables / intercept seul (W3) ; aucun modèle entraîné sur données réelles ; comparaison seulement sur données synthétiques (MAE 2,20 contre 4,05, sans valeur de performance) ; graine et méthode d'intervalle de la comparaison appariée enregistrées (PR #93) ; hyperparamètres fixés dans le freeze record, `nested_selection.py` non branché | Définir baseline, comparer modèles, figer seeds/hyperparamètres et calibrer l'incertitude ; Hb et bilirubine séparés | Gain reproductible face au baseline sans fuite de données, sinon résultat négatif/inconclusif documenté |
| 8. Validation expérimentale | Dépend des données admissibles et du protocole | **Bloqué** par la phase 1 : aucune donnée réelle admissible. Chaîne gelée patient-disjointe démontrée sur données synthétiques (`60c9e6e`) | Splits patient-disjoints, test gelé, appareils tenus à l'écart si possible, analyses de sous-groupes et IC | Chaque métrique renvoie à un protocole, un split et un artefact de résultat identifiable |
| 9. Incertitude et abstention | Diagnostics d'incertitude présents à auditer | **Ouvert.** Calibration conforme par patient (W5) ; couverture 9/13 = 0,69 sur 13 patients synthétiques, calcul vérifié indépendamment, interprétation prudente (`docs/FINAL_REPORT.md` §3.1) ; aucune mesure sur données réelles | Vérifier couverture, largeur des intervalles, risque parmi cas acceptés, couverture-erreur et politique de refus | Le mécanisme d'abstention est mesuré et ne masque pas les échecs |
| 10. Intégration et dashboard | À auditer | **Ouvert.** App Expo/React Native, API Node et schéma Supabase intégrés à `main` (`1f15659`, PR #83 ; rappel e-mail durci par la PR #88) ; l'app n'affiche aucun résultat du pipeline ; l'API ne liste que des noms de fichiers. Research Dashboard Streamlit (PR #81 fermée) récupéré puis fusionné dans `main` (PR #95, `1f95709`) : visionneuse locale en lecture seule des artefacts existants, avec `data_origin` de chaque table et rapport et le gate strict ; aucune métrique calculée (`docs/FINAL_REPORT.md` §6.1) | Relier l'interface aux sorties réellement calculées ; distinguer réel/synthétique/démonstration ; supprimer tout résultat codé en dur | Le dashboard reflète les résultats traçables sans ajouter de conclusions |
| 11. Assurance qualité et reproductibilité | CI existante ; dernière validation de chaque tête de branche à revérifier | **Ouvert.** Tests Python sur `main` `c024431` : en local (Windows, Python 3.12.16, extra `dashboard` installé), 780 collectés, 780 réussis, 0 échec, 0 ignoré, 0 erreur ; en CI (« SmartBio CI », 6/6 jobs, `.[dev]` sans l'extra `dashboard`) : 770 réussis et 1 ignoré par job ; « Mobile CI » réussie sur `8d47550` (app inchangée depuis) ; les tests des pages Streamlit ne tournent pas en CI (extra non installé) ; freeze refusé si code non commité (`60c9e6e`) ; démonstration synthétique rejouée sur `main` `c024431` : 174/174 artefacts identiques entre deux exécutions, sur une même machine seulement ; 172/174 identiques à l'exécution sur `62f591b`, les 2 fichiers différents s'expliquant par les PR #92 et #93 (`docs/FINAL_REPORT.md` §3) | Tests unitaires/intégration/régression, dépendances, confidentialité, manifeste, empreintes, versions et reprise d'expérience | Contrôles exécutés sur le commit concerné ; limites restantes documentées |
| 12. Rapport scientifique final | Après résultats reproductibles | **Ouvert.** `docs/FINAL_REPORT.md` révisé le 2026-12-09 (état de `main` `1f95709`) ; aucun résultat réel à rapporter ; aucune revendication clinique ; validation réelle bloquée par l'absence de données admissibles et par les décisions D1–D8 / N1–N4 ouvertes (plan `BROUILLON — NON GELÉ`) | Décrire hypothèses, données, méthodes, résultats positifs/négatifs/inconclusifs, biais et limites | Toute conclusion renvoie à des données et analyses identifiables ; aucune revendication clinique non justifiée |

## Phase 0 — Audit du dépôt

### Actions
1. Enregistrer commit de référence, branches actives, PR ouvertes/fermées et workflows.
2. Cartographier modules, dépendances, points d'entrée, tests et artefacts générés.
3. Classer chaque module : implémenté/testé, implémenté/non testé, expérimental, incomplet ou obsolète.
4. Tenir un registre des risques avec sévérité, preuve, correction, test, responsable et statut.

### Livrables
- Rapport d'audit versionné.
- Carte d'architecture réelle.
- Registre des risques et roadmap.

### Porte de sortie
Tous les risques prioritaires ont une preuve issue du dépôt et une action vérifiable.

## Phase 1 — Audit scientifique des données

### Audit par dataset
- Source officielle, version, licence et restrictions d'accès/redistribution.
- Inventaire des fichiers, format, dimensions, fichiers illisibles et chemins cassés.
- Hashes, doublons exacts et recherche de doublons visuels si les outils le permettent.
- Identifiants patients, images/vidéos, référence associée, unité, timing et type de référence.
- Valeurs manquantes/aberrantes et distributions, sans suppression arbitraire.
- Appareil, illumination, flash, exposition, ISO, balance des blancs et autres métadonnées.
- Rapport d'exclusions avec motif explicite et nombre d'observations concernées.

### Classes d'usage
- **Quantitatif admissible :** référence et unité caractérisées, identité et lien image-référence fiables, licence/accès compatibles, métadonnées suffisantes pour le protocole.
- **Développement seulement :** utile pour ingestion/vision, mais cible ou référence non assez fiable pour évaluer l'estimation biologique.
- **Bloqué pour l'analyse concernée :** identité, unité, référence, licence ou séparation des patients non vérifiées.

### Porte de sortie
Pas de dataset déclaré « prêt » sur la seule base de sa page web ou de la présence de fichiers dans le dépôt.

## Phases 2–5 — Contrats, imagerie, biophysique et qualité

- Conserver les sources immuables et tracer chaque transformation.
- Centraliser types, unités, valeurs autorisées et provenance.
- Garder inconnues les métadonnées absentes ou ambiguës.
- Distinguer RGB sRGB encodé de RGB linéarisé.
- Documenter les ROI autorisées par biomarqueur et la provenance de leur localisation ; aucune localisation automatique non validée.
- Séparer ingestion canonique et admissibilité quantitative : une modalité exploratoire peut être conservée, mais refusée par le runner quantitatif.
- Caractériser le quality gate avec cas limites et données distinctes pour l'ajustement des seuils.

## Phases 6–9 — Protocole expérimental central

Les expériences sont préspécifiées et exécutées séparément pour Hb et bilirubine, seulement si le dataset satisfait les prérequis.

| ID | Comparaison | Question |
|---|---|---|
| E1 | Baseline statistique vs calibration affine | La calibration améliore-t-elle l'estimation ? |
| E2 | Calibration fixe vs adaptative | L'adaptation apporte-t-elle un bénéfice supplémentaire ? |
| E3 | Sans vs avec quality gate | La qualité contrôlée réduit-elle les erreurs, et à quel coût de couverture ? |
| E4 | Sans correction vs correction admissible | La correction d'éclairage aide-t-elle lorsque ses hypothèses sont satisfaites ? |
| E5 | Prédiction seule vs incertitude/abstention | L'incertitude identifie-t-elle les cas moins fiables ? |
| E6 | Appareils vus vs appareil tenu à l'écart | La méthode généralise-t-elle à un appareil inédit ? |

Hypothèses, critères et décisions ouvertes : `docs/PREREGISTERED_ANALYSIS_PLAN_V1.md` (brouillon non gelé).

### Métriques candidates
- Régression : MAE, RMSE, biais et intervalles de confiance.
- Accord : Bland–Altman si les hypothèses et le plan d'échantillonnage le permettent.
- Incertitude : couverture empirique, largeur des intervalles, calibration.
- Qualité : taux de rejet, faux rejets et taux d'images inadéquates acceptées.
- Robustesse : écarts d'erreur par appareil/conditions/sous-groupes admissibles.
- Généralisation : test patient-disjoint et, si faisable, appareil-disjoint.

La corrélation seule n'établit pas l'accord. Le test final ne sert ni à sélectionner les hyperparamètres ni à choisir le meilleur modèle.

## Phases 10–12 — Intégration, reproductibilité et publication

- Dashboard connecté uniquement aux résultats calculés et traçables.
- Manifestes d'expérience : commit, configuration, versions, seeds, source/version de dataset, hashes, partitions et date d'exécution.
- CI sur les versions Python déclarées ; rapporter les résultats du commit exact.
- Ne pas inclure les données brutes protégées dans le dépôt.
- Rapport final distinguant résultats positifs, négatifs et inconclusifs.
- Déclarer explicitement les limites de représentativité et l'absence de validation clinique.

## Cycle de travail GitHub pour chaque lot

1. Auditer le code réel et citer le problème précis.
2. Définir le changement minimal et les critères d'acceptation.
3. Créer une branche dédiée ; ne pas travailler directement sur `main`.
4. Modifier le code et ajouter les tests associés.
5. Exécuter les tests et workflows disponibles.
6. Examiner les diffs et la sortie des tests.
7. Ouvrir/mettre à jour une PR avec preuves, limites et statut CI.
8. Fusionner seulement après revue et autorisation explicite.

## Prochaine action immédiate

1. Vérifier le statut CI du commit HEAD actuel de la PR de provenance ; ne pas réutiliser le résultat d'un ancien commit comme preuve du nouveau.
2. Vérifier les validateurs de référence, les valeurs autorisées de `reference_type` et le contrat ROI avant de finaliser les corrections d'adaptateurs.
3. Examiner les datasets localement uniquement si l'accès est autorisé ; commencer par inventaire, intégrité, identifiants, cibles et provenance, sans entraîner de modèle.
4. Mettre à jour ce registre avec liens vers commits, rapports et runs CI réellement vérifiés.
5. Passer à la phase suivante uniquement quand le critère de sortie correspondant est documenté.

## Journal des décisions et preuves

| Date | Décision / preuve | Référence |
|---|---|---|
| 2026-10-13 | Source audit SEWA : compatibilité avec le schéma publié en cours ; l'audit des fichiers locaux reste nécessaire | `docs/audits/2026-10-13-dataset-source-audit.md` |
| 2026-10-13 | Corrections de provenance et tests en revue sur une branche/PR ; vérifier la CI de la tête courante avant de déclarer validé | PR de provenance (voir liens du dépôt) |
| 2026-12-07 | Mendeley Neonatal Jaundice : 478 JPEG sans TSB/TcB ni identifiant patient ; verdict DEVELOPMENT_ONLY | `4904957`, `docs/audits/2026-12-07-mendeley-neonatal-jaundice-audit.md` |
| 2026-12-07 | Démonstration de bout en bout sur données **synthétiques** ; aucune performance revendiquée | `af8dcd1`, `docs/SYNTHETIC_E2E_DEMO.md` |
| 2026-12-08 | `main` (`8d47550` : app Expo/React Native, API Node, Supabase) fusionné dans `demo/synthetic-e2e` ; aucun fichier Python touché par ce merge | `b589885` |
| 2026-12-08 | Les audits d'artefacts synthétiques ne portaient aucun marqueur : `data_origin` est désormais dérivé des lignes (SYNTHETIC / MIXED / UNKNOWN) dans `FINAL_DATA_AUDIT.json`, `freeze_audit.json` et `report.json` | `b460396` |
| 2026-12-08 | Le freeze record de la démo du 2026-12-07 nommait `4904957`, sans le code de la démo (fichiers non suivis ignorés) ; le freeze est désormais refusé sur un arbre non propre et le freeze-audit rejette un record non propre | `60c9e6e` |
| 2026-12-08 | Démonstration rejouée sur `60c9e6e` (arbre propre) : 174/174 artefacts identiques, SHA-256 recalculés ; couverture 9/13 et quantile conforme recalculés indépendamment, inchangés | `docs/FINAL_REPORT.md` §3 |
| 2026-12-08 | Revue ligne à ligne du code modifié depuis `b589885` : un seul résidu d'édition (espace manquant, sans effet), corrigé | `04c4871` |
| 2026-12-08 | Démonstration rejouée sur `62f591b` (arbre propre, code final) : 174/174 artefacts identiques ; 173/174 identiques à l'exécution sur `60c9e6e` (seul `freeze_record.json` change : commit et empreinte) ; métriques inchangées | `docs/FINAL_REPORT.md` §3 |
| 2026-12-08 | `reference_type = validated_reference` sur les lignes synthétiques : options A à D documentées | `docs/audits/2026-12-08-reference-type-synthetic-decision.md` |
| 2026-12-08 | **Décision : option A (statu quo documenté).** `reference_type`, `ALLOWED_REFERENCE_TYPES` et le gate sont inchangés. Conséquence acceptée : le gate ne distingue pas synthétique et réel, et seul `data_origin` le fait. À revoir (option D) si synthétique et réel peuvent se mêler | même rapport, §6 |
| 2026-12-08 | Plan d'analyse pré-enregistré v1 rédigé pour E1 à E6 : statut `BROUILLON — NON GELÉ`, décisions D1 à D8 à prendre, propositions N1 à N4 à valider, aucun protocole existant modifié, aucune analyse lancée | `docs/PREREGISTERED_ANALYSIS_PLAN_V1.md` |
| 2026-12-08 | Fusions dans `main` : démonstration synthétique, audit Mendeley et `data_origin` (#89) ; plan d'analyse v1, toujours `BROUILLON — NON GELÉ` (#90) ; commande `content-split` (#91) ; description du gate dans le freeze record synthétique (#92) ; graine et méthode d'intervalle de la comparaison appariée (#93) ; journal du plan corrigé (#94) | `9682ba2`, `822c578`, `f6a4bde`, `ae143ac`, `f1bf179`, `6e624ba` |
| 2026-12-08 | Audit global : 17 modules testés mais appelés par aucun code de production, dont la calibration affine ; seule la comparaison à la baseline sans optique est exécutable de bout en bout ; 757 tests réussis sur le code de `main` | `docs/FINAL_REPORT.md` §1.1 et §2 |
| 2026-12-08 | Research Dashboard (PR #81, fermée) récupéré comme visionneuse locale en lecture seule, avec `data_origin` affiché, gate strict réutilisé, bug pandas 3 corrigé et vrais tests ; non fusionné | branche `feat/presentable-version-dashboard`, `docs/FINAL_REPORT.md` §6.1 |
| 2026-12-08 | Research Dashboard fusionné dans `main` (PR #95) ; « SmartBio CI » réussie sur `1f95709`, 6/6 jobs (770 réussis, 1 ignoré, sans l'extra `dashboard`) ; en local avec l'extra `dashboard`, sur `4879cb9` (arbre identique à `1f95709`) : 780 réussis, 0 échec, 0 ignoré, 0 erreur | `4879cb9`, `1f95709` |
| 2026-12-09 | Démonstration synthétique rejouée sur `main` `c024431` (données SYNTHETIC uniquement, sans portée clinique) : 174/174 artefacts identiques entre `run_a` et `run_b` ; 172/174 identiques à l'exécution sur `62f591b`, les 2 fichiers différents (`freeze_record.json`, `report.json`) ne changeant que par les champs des PR #92 et #93 ; aucune valeur calculée modifiée. Suite complète en local (Windows, Python 3.12.16, extra `dashboard`) : 780 collectés, 780 réussis, 0 échec, 0 ignoré, 0 erreur ; « SmartBio CI » sur `c024431` : 6/6 jobs, 770 réussis et 1 ignoré par job | `c024431`, `docs/FINAL_REPORT.md` §3 |

**Mise à jour du statut :** conserver les statuts prudents. Ne marquer une phase comme terminée qu'avec une preuve vérifiable liée à un commit, un test, un rapport ou une décision documentée.
