# SMARTBIO PRO — Rapport final (2026-12-07, révisé le 2026-12-09)

> **Statut : prototype expérimental de recherche.** Le pipeline est validé
> **logiciellement**, sur données **synthétiques**. Aucune donnée réelle
> disponible ne satisfait le contrat quantitatif strict. SMARTBIO PRO n'a
> **aucune** performance analytique, clinique ou réelle démontrée et n'est
> pas un dispositif de diagnostic.
>
> La validation scientifique sur données réelles reste **bloquée** pour deux
> raisons distinctes : aucune donnée admissible (section 4), et les
> décisions D1 à D8 et propositions N1 à N4 du plan d'analyse
> (`docs/PREREGISTERED_ANALYSIS_PLAN_V1.md`) qui restent ouvertes. Ce plan
> est au statut `BROUILLON — NON GELÉ`.

Base Git : `main` à `1f95709` (merge de la PR #95, 2026-12-08), qui intègre
le Research Dashboard (section 6.1).

PR fusionnées dans `main` depuis la version précédente de ce rapport :

| PR | Merge | Contenu |
|---|---|---|
| #88 | `8d47550` | rappel de confirmation d'e-mail Supabase durci |
| #89 | `9682ba2` | démonstration synthétique, audit Mendeley, labels `data_origin` (les commits du tableau suivant) |
| #90 | `822c578` | plan d'analyse pré-enregistré v1, au statut `BROUILLON — NON GELÉ` |
| #91 | `f6a4bde` | commande CLI `content-split` |
| #92 | `ae143ac` | le freeze record synthétique décrit seulement le gate ROI optique réellement appliqué |
| #93 | `f1bf179` | la comparaison appariée à la baseline enregistre sa graine et sa méthode d'intervalle |
| #94 | `6e624ba` | journal du plan d'analyse corrigé : il enregistre l'intégration du plan dans `main` par la PR #90 (`822c578`) |
| #95 | `1f95709` | Research Dashboard local en lecture seule et mise à jour de la documentation (commit source `4879cb9`) |

Commits de la PR #89, aujourd'hui dans `main` :

| Élément | Commit |
|---|---|
| `main` intégré dans la branche de démonstration | `8d47550` (PR #88), qui contient l'application `1f15659` |
| Audit Mendeley | `4904957` |
| Démonstration synthétique | `af8dcd1` |
| Merge de `main` dans la branche | `b589885` |
| Labels `data_origin` dérivés des lignes | `b460396` |
| Freeze refusé sur code non commité | `60c9e6e` |
| Documentation de l'audit du 2026-12-08 | `5976847` |
| Règle « source illisible » rendue explicite (comportement inchangé) | `39bd29b` |
| Espace perdu restauré dans `frozen_protocol.py` (sans effet) | `04c4871` |
| Décision `reference_type` : option A | `62f591b` (code de la démonstration rejouée, section 3) |
| Version précédente de ce rapport | `4db5328` |

La première version de ce rapport (2026-12-07) avait pour base `main`
`e4bc8e4`. Ses artefacts de démonstration enregistraient le commit `4904957`,
qui ne contient pas le code de la démonstration (section 3.1).

## 1. Fonctionnalités implémentées

| Domaine | Contenu | Où |
|---|---|---|
| Ingestion | adaptateurs NeoJaundice, SEWA, Fingertip ; table canonique ; identifiants conservés comme texte | `dataset_adapters.py`, `canonical.py`, `ingestion.py` |
| Contrats stricts | provenance de la target, unité, ROI par biomarqueur, 7 champs d'acquisition, identité patient/acquisition/image ; refus sans inventer | `validator.py`, `target_provenance.py`, `acquisition.py`, `roi.py`, `readiness.py` |
| Qualité d'image | gate optique et gate image ; 25 seuils avec provenance documentée (W6) | `quality/`, `optical_pipeline.py`, `configs/quality_gate/` |
| Features | features optiques via le gate de qualité, sur ROI explicites | `features.py` |
| Partitions | split patient-disjoint ; garde anti-fuite sur le contenu des images ; doublons intra-patient (W2) ; manifeste d'exclusion | `splits.py`, `exclusions.py` |
| Protocole gelé | audit du freeze record ; liaison SHA-256 des fichiers ; contrôle du contenu des images (W4) | `frozen_protocol.py`, `scientific_experiment.py` |
| Évaluation | métriques, intervalles bootstrap par patient, calibration conforme par patient (W5) | `patient_aggregation.py`, `uncertainty.py`, `benchmark.py` |
| Baseline | baseline covariables seules ou intercept seul, comparaison appariée par patient (W3) | `covariate_baseline.py` |
| Audits de datasets | NeoJaundice ; Mendeley Neonatal Jaundice | `neojaundice_audit.py`, `mendeley_neonatal_audit.py` |
| Démonstration | jeu synthétique identifié, freeze record, chaîne CLI complète, contrôle de reproductibilité | `synthetic_demo.py`, `scripts/synthetic_e2e_demo.py` |
| Provenance des sorties | `data_origin` (SYNTHETIC, MIXED ou UNKNOWN) dérivé des lignes lues, dans l'audit, le freeze-audit et le rapport d'expérience (2026-12-08) | `data_origin.py` |
| Freeze lié au code | freeze refusé si des fichiers sont modifiés ou non suivis ; le freeze-audit rejette un record qui se déclare non propre (2026-12-08) | `synthetic_demo.py`, `frozen_protocol.py` |
| Partition par contenu | commande `content-split` : partition patient- et contenu-disjointe (PR #91) | `splits.py`, `cli.py` |
| Application (depuis `main`) | app Expo / React Native (web PWA, Android, iOS), API Node, schéma Supabase avec RLS ; voir section 6 | `apps/mobile`, `apps/api`, `supabase/` |
| Research Dashboard (PR #95) | visionneuse locale en lecture seule des artefacts déjà produits, avec le `data_origin` de chacun ; voir section 6.1 | `dashboard/`, `smartbio/dashboard_data.py` |

Il y a 19 commandes CLI (comptées dans `cli.py`). Sur `main` `1f95709`, il y a
61 fichiers Python dans `src/` et 66 fichiers de tests Python (60 et 64 sur
`6e624ba`, avant le dashboard).

### 1.1 Intégré, partiel ou seulement implémenté

Un module testé n'est pas pour autant utilisé par le pipeline. Le tableau
distingue ce que la chaîne gelée (`scientific-experiment`) exécute réellement.

| Statut | Modules | Preuve |
|---|---|---|
| **Intégré** à la chaîne gelée et exercé de bout en bout (sur données synthétiques seulement) | ingestion et table canonique, contrats stricts, gate de qualité et features, partitions et doublons, freeze et freeze-audit, modèles (`regression.py`), métriques et intervalles par patient, calibration conforme, baseline sans optique, `data_origin` | démonstration synthétique (section 3) |
| **Partiel** | adaptateurs SEWA et Fingertip (testés sur fixtures, jamais sur leurs fichiers réels, absents en local) ; ROI (contrat strict, pilote manuel de 36 images, pas d'accord inter-annotateurs) ; API et application (aucun résultat du pipeline affiché) | sections 4 et 6 |
| **Implémenté et testé, non intégré** : aucun code de production ne l'appelle | `calibration.py` (calibration affine, `calibration_id = "none"` dans l'expérience), `calibration_transfer.py`, `external_validation.py`, `device_robustness.py`, `nested_selection.py`, `uncertainty_calibration.py`, `subgroup_robustness.py`, `temporal_stability.py`, `acquisition_perturbation.py`, `repeatability.py`, `measurement_agreement.py`, `agreement_inference.py`, `method_comparison.py`, `residual_diagnostics.py`, `scientific_validation.py`, `robustness.py`, `evaluation.py` | aucun import de ces modules dans `src/` hors tests |
| **Non commencé** | calibration adaptative (E2) | plan d'analyse, E2 |

Conséquence : parmi E1 à E6, seule la comparaison à la baseline sans optique
est exécutable de bout en bout aujourd'hui (plan d'analyse, §4 et §5).

## 2. Tests logiciels réussis

- Deux environnements distincts, à ne pas confondre :
  - **Local** (Windows, Python 3.12.16, `python -m pytest`, extra `dashboard`
    installé) : **780 tests réussis, 0 échec, 0 ignoré, 0 erreur**. Suite
    complète exécutée sur le commit `4879cb9`, dont l'arbre est identique à
    celui de `main` `1f95709` ; elle n'a pas été relancée lors de la révision
    du 2026-12-09. Les 23 tests ajoutés par la PR #95 couvrent le dashboard :
    13 pour ses fonctions d'aide, 10 qui exécutent les pages Streamlit.
  - **CI** (« SmartBio CI », qui installe seulement `.[dev]`, sans l'extra
    `dashboard`) : **770 réussis, 1 ignoré** dans chacun des 6 jobs. Le
    module des tests des pages Streamlit est ignoré en bloc ; les tests des
    fonctions d'aide s'exécutent.
  - Historique : 701 tests sur `af8dcd1`, 749 sur `04c4871`, 757 sur le code
    de `main` `f1bf179` / `6e624ba` (2026-12-08, avant le dashboard).
- CI GitHub : « SmartBio CI » réussie sur `main` `1f95709`, 6/6 jobs (Python
  3.10 à 3.14 sous Ubuntu, 3.14 sous Windows). « SMARTBIO Mobile CI »
  réussie sur `8d47550` ; `apps/`, `package.json` et `package-lock.json`
  n'ont pas changé depuis.
- Les correctifs W3 ont été vérifiés par 17 mutations, toutes détectées. Les
  correctifs du 2026-12-08 l'ont été par 3 mutations :
  - vérification limitée aux fichiers suivis : 4 tests échouent ;
  - étiquette SYNTHETIC accordée à des lignes en partie non renseignées :
    5 tests échouent ;
  - règle de la source illisible retirée : 6 tests échouent.
- Les tests de l'application (`apps/mobile`, `apps/api`) n'ont pas été
  relancés localement ; leur preuve est la « SMARTBIO Mobile CI » de `main`.

Un test réussi prouve un comportement du logiciel. Il ne prouve rien sur la
validité biomédicale.

## 3. Démonstration synthétique

Voir `docs/SYNTHETIC_E2E_DEMO.md`.

```bash
python scripts/synthetic_e2e_demo.py --output outputs/demo/run1
python scripts/synthetic_e2e_demo.py --output outputs/demo/repro --check-reproducible
```

La démonstration exécute les vraies commandes CLI dans l'ordre :
1. génération synthétique ;
2. `audit` ;
3. `features --quality-gated` ;
4. `split` ;
5. freeze record ;
6. `freeze-audit` ;
7. `scientific-experiment`.

**Exécution sur `main` `c024431` (2026-12-09).** La démonstration a été
rejouée sur `main` `c024431`, arbre propre, sous Windows avec Python 3.12.16
et l'extra `dashboard` installé (`outputs/demo/repro_c024431`, non
versionné). Les résultats portent sur des données **SYNTHETIC** uniquement
et n'ont aucune portée clinique.

| Contrôle | Résultat |
|---|---|
| Reproductibilité (`run_a` / `run_b`) | 174 artefacts sur 174 identiques octet pour octet ; les 5 logs aussi (information seulement) |
| Contre-vérification | SHA-256 recalculés sur disque, conformes aux deux manifestes |
| Audit du freeze record | valide |
| `freeze_verified` (rapport et baseline) | `true` (chemin gelé) |
| Contrôle du contenu des images | PASS |
| `data_origin` dans `FINAL_DATA_AUDIT.json`, `freeze_audit.json`, `report.json` | `SYNTHETIC`, dérivé des lignes lues par chaque commande |
| Commit enregistré dans le freeze record | `c024431a2cc7…`, `software_tree_clean: true` |
| Patients de test | 13 |
| Comparaison avec l'exécution sur `62f591b` | 172 artefacts sur 174 identiques octet pour octet |

Les deux fichiers qui diffèrent de l'exécution sur `62f591b` ne changent
que par des champs documentés :

- `freeze_record.json` : le commit enregistré et l'empreinte d'exécution, et
  la description du gate, qui ne cite plus que le gate optique ROI
  réellement appliqué (PR #92) ;
- `report.json` : deux champs ajoutés à la comparaison appariée,
  `random_seed` (42) et `confidence_interval_method` (`percentile`)
  (PR #93).

Aucune autre valeur ne change : les images, les tables, les partitions, les
audits et toutes les valeurs calculées du rapport sont identiques à celles
de l'exécution sur `62f591b`. Les PR #92 et #93 ne changent donc aucun
calcul, ce qui est maintenant vérifié par une exécution. Les PR #95 et #96
ne touchent pas la chaîne de la démonstration. Les valeurs présentées
ci-dessous restent valables pour `c024431`.

Le même jour, sur `main` `c024431` et dans le même environnement local, la
suite Python complète donne 780 tests collectés, 780 réussis, 0 échec,
0 ignoré, 0 erreur (dont les 17 tests de `tests/test_synthetic_demo.py`).
En CI, « SmartBio CI » réussit sur `c024431` avec 6/6 jobs, 770 réussis et
1 ignoré par job, sans l'extra `dashboard`.

Résultats vérifiés lors de l'exécution précédente (2026-12-08 sur
`62f591b`, arbre propre, `outputs/demo/repro_62f591b`, non versionné) :

| Contrôle | Résultat |
|---|---|
| Gates de qualité et quantitatif (seuils inchangés) | PASS pour les 160 images synthétiques |
| Partitions patient-disjointes | 56 / 11 / 13 patients (train / calibration / test) |
| Audit du freeze record | valide |
| `freeze_verified` (rapport et baseline) | `true` (chemin gelé) |
| Contrôle du contenu des images | PASS |
| `data_origin` dans `FINAL_DATA_AUDIT.json`, `freeze_audit.json`, `report.json` | `SYNTHETIC`, dérivé des lignes lues par chaque commande |
| Commit enregistré dans le freeze record | `62f591ba6c95…`, `software_tree_clean: true` |
| Reproductibilité | 174 artefacts sur 174 identiques octet pour octet entre deux exécutions ; les 5 logs aussi (information seulement) |
| Contre-vérification | SHA-256 recalculés sur disque, conformes aux deux manifestes |

Par rapport aux artefacts du 2026-12-07, seuls 4 fichiers diffèrent :
`FINAL_DATA_AUDIT.json`, `freeze_audit.json` et `report.json`, qui gagnent les
champs `data_origin`, et `freeze_record.json` (commit, propreté de l'arbre,
empreinte d'exécution). Hors de ces champs, ces fichiers sont identiques. Les
170 autres artefacts (images, tables, partitions) sont identiques octet pour
octet. Les métriques ci-dessous sont donc inchangées.

Une exécution intermédiaire sur `60c9e6e` a précédé `39bd29b` et `04c4871`.
Elle a été comparée à celle de `62f591b` : 173 artefacts sur 174 sont
identiques octet pour octet. Le seul fichier différent, `freeze_record.json`,
ne change que par le commit enregistré et l'empreinte d'exécution. Les deux
commits intermédiaires ne changent donc aucune sortie.

**Valeurs produites par le logiciel sur données générées.** Ce ne sont **pas**
des performances, et elles ne démontrent **aucune** performance analytique ou
clinique. Elles ne concernent que des données synthétiques.

| Sortie (13 patients synthétiques de test) | Modèle optique | Baseline intercept seul |
|---|---|---|
| MAE (mg/dL synthétiques) | 2,20 | 4,05 |
| Couverture de l'intervalle à 90 % nominal | 9/13 = 0,69 | — |

Ces chiffres montrent seulement que la chaîne calcule et compare des
grandeurs au niveau patient. Les images ont été générées pour que la couleur
dépende de la target : l'écart avec la baseline est une propriété du
générateur, pas une découverte.

### 3.1 Lecture prudente de la couverture 9/13

- **Le calcul est exact.** Un recalcul indépendant (scikit-learn,
  `StandardScaler` + `Ridge(alpha=1)`, moyenne des prédictions par patient)
  redonne les valeurs du rapport. Avec 11 patients de calibration et
  α = 0,10, le rang conforme est ⌈12 × 0,9⌉ = 11 : le quantile est le **plus
  grand** des 11 résidus de calibration, q = 2,199 mg/dL synthétiques. Quatre
  patients de test ont un résidu supérieur (2,91 ; 3,62 ; 5,53 ; 6,21).
- **La garantie est marginale.** La garantie conforme (≥ 90 %) porte sur la
  moyenne de nombreux tirages de calibration et de test. Elle ne porte pas sur
  un tirage particulier. Avec 11 patients de calibration, la couverture d'un
  tirage varie beaucoup.
- **Le résultat est peu fréquent mais compatible.** Si les patients sont
  échangeables, la probabilité d'observer au plus 9 patients couverts sur 13
  vaut environ 6,7 % (loi bêta-binomiale). Ce n'est pas une anomalie
  démontrée, ni une preuve de bon fonctionnement.
- **La dispersion diffère entre calibration et test.** Le RMSE vaut 1,52 en
  calibration et 2,85 en test, avec un biais de +1,15 en test. La cause n'est
  pas établie. Une piste non vérifiée est le décalage de teinte aléatoire
  propre à chaque patient dans le générateur.
- **Aucune conclusion n'est tirée**, ni sur la méthode conforme, ni sur une
  performance future. Un échantillon plus grand ou des tirages répétés seraient
  nécessaires pour aller plus loin ; ils n'ont pas été faits.

### 3.2 Provenance des artefacts et périmètre de la comparaison

- `FINAL_DATA_AUDIT.json` et `freeze_audit.json` ne portaient aucun marqueur
  synthétique avant `b460396`. Copiés hors de leur dossier, ils ne se
  distinguaient pas d'un PASS sur données réelles. Ils portent désormais
  `data_origin`, dérivé des lignes : une provenance mixte donne `MIXED`, une
  provenance absente donne `UNKNOWN`, jamais `SYNTHETIC`.
- Les artefacts du 2026-12-07 enregistraient le commit `4904957`. Le code de
  la démonstration, alors non suivi par Git, n'était pas détecté. Depuis
  `60c9e6e`, la démonstration refuse de démarrer si l'arbre contient un fichier
  modifié ou non suivi, et le freeze-audit rejette un record qui se déclare
  non propre.
- Les 174 artefacts comparés excluent deux sortes de fichiers :
  - `demo_manifest.json`, qui est l'index des empreintes comparées ;
  - les 5 logs, qui sont des transcriptions console. Leur sortie standard
    répète des JSON déjà comparés, et leur sortie d'erreur dépend des
    bibliothèques installées.

  Les logs sont comparés à part, à titre d'information. L'ancienne
  justification (« les logs contiennent des chemins absolus ») était inexacte.

## 4. Audits des datasets réels (qualité et éligibilité, pas de validation)

| | NeoJaundice (local) | Mendeley Neonatal Jaundice (DOI 10.17632/yfsz6c36vc.1, CC BY 4.0) |
|---|---|---|
| Fichiers | 2 235 images, 567 × 567, 745 patients × 3 images, 0 illisible | 478 JPEG (239 front, 239 sternum), 640 × 480, 478/478 SHA-256 conformes, 0 illisible |
| Doublons exacts | 24 groupes, dont **6 entre patients différents** | 0 |
| Target | `blood(mg/dL)` publié ; **méthode de référence, identifiant de mesure et délai inconnus** ; 3 valeurs à 0 ; `Treatment` = target > 12,9 (fuite) | **aucune valeur TSB ni TcB publiée** ; méthode décrite en prose seulement |
| Identité patient | `patient_id` présent | **absente** ; appariement front/sternum non documenté ; 300 nourrissons annoncés, au plus 239 images par site |
| ROI | `roi_type` inconnu ; pilote manuel sur 36 images (géométrie seulement) | site d'après le nom de dossier ; pas de coordonnées |
| Acquisition (7 champs) | tous absents | tous absents ; « microscope numérique », sans EXIF |
| Gate quantitatif strict | **FAIL** | **FAIL** |
| Verdict | `development_only` | `DEVELOPMENT_ONLY` |

Rapports : `docs/audits/2026-11-03-neojaundice-file-audit.md`,
`docs/audits/2026-11-04-neojaundice-validation.md`,
`docs/audits/2026-12-07-mendeley-neonatal-jaundice-audit.md`.

## 5. Limites scientifiques

- **Aucune donnée réelle n'a de référence quantitative vérifiable.** Il n'y a
  donc eu aucun entraînement réel, aucune performance réelle et aucune
  validation externe.
- NeoJaundice n'est **pas** validé quantitativement.
- Les 25 seuils de qualité sont des choix d'ingénierie (21) ou de provenance
  inconnue (4), sans validation expérimentale. Ils n'ont pas été modifiés.
- La provenance des covariables est enregistrée mais non vérifiable par le
  logiciel. Aucune covariable NeoJaundice n'est activée.
- La reproductibilité octet pour octet n'est démontrée que sur une même
  machine et un même environnement (Windows 11, Python 3.12.16, numpy 2.5.5,
  pandas 3.1.2, scikit-learn 1.9.1).
- Les lignes synthétiques portent `reference_type = validated_reference`,
  l'une des deux seules valeurs admises par le contrat. Ce n'est pas une
  référence de mesure. **Option A retenue le 2026-12-08** : statu quo
  documenté, contrat et gate inchangés. Conséquence acceptée : le gate ne
  distingue pas une ligne synthétique d'une ligne de laboratoire, et seul
  `data_origin` le fait. Cette décision est à revoir si des lignes
  synthétiques peuvent être mêlées à des lignes réelles
  (`docs/audits/2026-12-08-reference-type-synthetic-decision.md` §6).
- Les données synthétiques sont construites pour être apprenables ; elles ne
  disent rien de la physiologie ni de la transférabilité.

## 6. Non réalisé, et pourquoi

| Élément | Raison |
|---|---|
| Premier entraînement sur données réelles | aucune source ne passe le gate strict (section 4) ; décision de ne pas l'assouplir |
| Évaluation au niveau patient sur données réelles | dépend de l'élément précédent |
| Validation externe | il faudrait deux sources réelles éligibles de même target et même référence |
| Décision sur les 6 doublons inter-patients de NeoJaundice (W1) | décision humaine en attente |
| Valeurs TSB/TcB de Mendeley et provenance de NeoJaundice | à demander aux auteurs ; rien n'a été inféré |
| Accord inter-annotateurs sur les ROI | non réalisé |
| Affichage des résultats scientifiques dans l'application | voir ci-dessous |
| Campagne d'acquisition propre (protocole à 50 sujets) | éthique et matériel hors du délai du projet |
| Changement de `reference_type` pour les données synthétiques | non fait, par décision : option A, statu quo documenté, retenue le 2026-12-08 (`docs/audits/2026-12-08-reference-type-synthetic-decision.md` §6) |
| Décisions D1 à D8, propositions N1 à N4, gel du plan d'analyse | décisions de l'équipe et des encadrants en attente ; plan `BROUILLON — NON GELÉ` ; aucune analyse confirmatoire possible avant |
| Branchement des modules « implémentés, non intégrés » (section 1.1), dont la calibration affine (E1) | non fait ; sans données admissibles, il ne produirait aucun résultat réel |
| Calibration adaptative (E2) | méthode non définie (décision D6) |
| Données Hb (SEWA, Fingertip) | absentes en local ; accès SEWA soumis à un accord ; licence des fichiers Fingertip non établie |

**Statut de l'application.**
L'application est intégrée à `main` par `1f15659` (PR #83) ; le rappel de
confirmation d'e-mail Supabase a été durci par la PR #88. Elle comprend :

- `apps/mobile` : application Expo / React Native (web PWA, Android, iOS
  via EAS), authentification Supabase (e-mail et Google OAuth). Les
  photos restent sur l'appareil.
- `apps/api` : API Node / Express. `/research/overview` liste seulement les
  **noms** de fichiers JSON/CSV du dossier `SMARTBIO_ARTIFACTS_DIR`, sans leur
  contenu, avec `analysisAvailable: false`. `/research/pipeline-status`
  renvoie une description statique : `clinicalValidation: not_validated`,
  inférence mobile `unavailable`.
- `supabase/migrations/001_initial_schema.sql` : tables `user_profiles` et
  `research_sessions`, avec RLS, sans images.

L'application **n'affiche aucun résultat** du pipeline Python, ni réel, ni
synthétique. Si elle en affiche un jour, elle devra montrer le champ
`data_origin` de chaque artefact (feuille de route, phase 10). Le déploiement
réel (projet Supabase, OAuth, builds EAS) n'a pas été vérifié ici.

### 6.1 Research Dashboard

Le dashboard Streamlit de la PR #81 avait été fermé sans merge, remplacé par
l'application de la PR #83. Comme celle-ci n'affiche aucun résultat du
pipeline, le dashboard a été récupéré sur la branche
`feat/presentable-version-dashboard`, puis fusionné dans `main` par la PR #95
(`1f95709`, 2026-12-08), comme visionneuse locale complémentaire. Il ne
remplace pas l'application.

- **Ce qu'il fait** : il lit en local, sans rien écrire dans le dépôt, les CSV
  de `data/canonical/` et les CSV et JSON de `outputs/` et `reports/`. Il
  propose 6 espaces de travail : vue d'ensemble, explorateur de tables, images
  avec le rectangle ROI déclaré, qualité et provenance, rapports
  d'expérience, inventaire des artefacts.
- **Provenance** : chaque table et chaque rapport est affiché avec son
  `data_origin`, lu dans le fichier ou dérivé des lignes par la règle de
  `smartbio.data_origin`. Un rapport sans label (produit avant l'ajout du
  label) est affiché « origin NOT RECORDED », jamais comme une donnée réelle.
  Le dashboard ne déduit jamais une origine d'un nom de dossier.
- **Éligibilité** : la page qualité affiche le résultat du gate strict du
  projet (`assess_quantitative_eligibility`, inchangé). Sur la table
  NeoJaundice locale, il donne **FAIL** sur 2 235 lignes, avec
  `data_origin: UNKNOWN`, ce qui concorde avec la section 4.
- **Ce qu'il ne fait pas** : aucun entraînement, aucune métrique calculée,
  aucun envoi de données, aucune requête réseau de la page. Les chiffres
  affichés sont des comptes de fichiers locaux ou des valeurs lues dans des
  rapports existants. Ce ne sont pas des résultats cliniques ou analytiques.
- **Vérification** : les 6 pages s'exécutent sans erreur dans le harnais de
  test Streamlit, sur un dossier temporaire et sur les artefacts locaux réels.
  Le serveur démarre (`/_stcore/health` répond `ok`, page principale en
  HTTP 200). Avec `--server.address localhost`, il n'écoute que sur
  `127.0.0.1`.
- **Correctifs par rapport à la PR #81** : affichage de `data_origin` ; un
  statut négatif comme `not_eligible` n'est plus affiché en vert ; le gate
  strict du projet remplace des contrôles ad hoc ; l'appel à `reset_index`,
  qui plantait avec pandas 3, est corrigé ; suppression du chargement de
  polices Google ; tests réels à la place de tests qui ne touchaient pas le
  dashboard.
- **Limites** : la CI n'installe pas l'extra `dashboard`, donc les tests des
  pages Streamlit n'y tournent pas (1 module ignoré, 770 tests réussis) ;
  ils ont été exécutés localement (Streamlit 1.68, Plotly 7.2). Le
  rectangle ROI est affiché tel que déclaré, sans validation. Lancement :
  `dashboard/README.md`.
