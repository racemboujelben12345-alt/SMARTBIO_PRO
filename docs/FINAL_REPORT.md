# SMARTBIO PRO — Rapport final (2026-12-07)

> **Statut : prototype expérimental de recherche.** Le pipeline est validé
> **logiciellement**, sur données **synthétiques**. Aucune donnée réelle
> disponible ne satisfait le contrat quantitatif strict. SMARTBIO PRO n'a
> **aucune** performance analytique, clinique ou réelle démontrée et n'est
> pas un dispositif de diagnostic.

Base : `main` `e4bc8e4`, plus la branche d'audit Mendeley (`49049575`) et la
branche de démonstration (ce document).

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
| Audits de datasets | NeoJaundice ; Mendeley Neonatal Jaundice (nouveau) | `neojaundice_audit.py`, `mendeley_neonatal_audit.py` |
| Démonstration | jeu synthétique identifié, freeze record, chaîne CLI complète, contrôle de reproductibilité (nouveau) | `synthetic_demo.py`, `scripts/synthetic_e2e_demo.py` |

Il y a 18 commandes CLI, 59 fichiers Python dans `src/` et 62 fichiers de tests.

## 2. Tests logiciels réussis

- Suite complète : **701 tests réussis, 0 échec** (`python -m pytest`), sur cette branche.
- La CI GitHub (Python 3.10 à 3.14 sous Ubuntu, 3.14 sous Windows) a réussi sur `main` `e4bc8e4`.
- Les correctifs W3 ont été vérifiés par 17 mutations, toutes détectées.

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

Résultats vérifiés :

| Contrôle | Résultat |
|---|---|
| Gates de qualité et quantitatif (seuils inchangés) | PASS pour les 160 images synthétiques |
| Partitions patient-disjointes | 56 / 11 / 13 patients (train / calibration / test) |
| Audit du freeze record | valide |
| `freeze_verified` (rapport et baseline) | `true` (chemin gelé) |
| Contrôle du contenu des images | PASS |
| Reproductibilité | 174 artefacts sur 174 identiques octet pour octet entre deux exécutions |

**Valeurs produites par le logiciel sur données générées.** Ce ne sont **pas**
des performances.

| Sortie (13 patients synthétiques de test) | Modèle optique | Baseline intercept seul |
|---|---|---|
| MAE (mg/dL synthétiques) | 2,20 | 4,05 |
| Couverture de l'intervalle à 90 % nominal | 0,69 | — |

Ces chiffres montrent seulement que la chaîne calcule et compare des
grandeurs au niveau patient. La couverture inférieure au nominal sur 13
patients est un comportement d'échantillon minuscule ; elle est rapportée
telle quelle. Les images ont été générées pour que la couleur dépende de la
target : l'écart avec la baseline est une propriété du générateur, pas une
découverte.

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
  machine et un même environnement.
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
| Application intégrée à `main` | la PR #83 (React Native + API) est en brouillon et non intégrée ; elle n'affiche pas les résultats |
| Campagne d'acquisition propre (protocole à 50 sujets) | éthique et matériel hors du délai du projet |
