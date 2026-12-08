# Décision en attente : `reference_type` des données synthétiques (2026-12-08)

> **Rapport de décision. Aucun code n'a été changé pour ce point.**
> `reference_type`, `target_provenance.py` et les règles du gate sont
> inchangés.

## 1. Constat

- Le contrat de provenance n'accepte que deux valeurs de `reference_type` :
  `laboratory` et `validated_reference` (`src/smartbio/target_provenance.py`,
  `ALLOWED_REFERENCE_TYPES`). Toute autre valeur fait échouer le gate
  quantitatif strict.
- Le générateur de la démonstration (`src/smartbio/synthetic_demo.py`) écrit
  `reference_type = "validated_reference"` sur chaque ligne synthétique. C'est
  ce qui permet à la démonstration de traverser le gate **sans l'assouplir**.
- Le caractère synthétique est déclaré par d'autres champs :
  - `data_origin = SYNTHETIC` ;
  - `source_dataset = SYNTHETIC-DEMO-NOT-REAL-DATA` ;
  - `target_source` et `reference_method`, qui disent qu'aucune mesure
    n'existe ;
  - `device_model = SYNTHETIC-GENERATOR`.
- Depuis `b460396`, `FINAL_DATA_AUDIT.json`, `freeze_audit.json` et
  `report.json` portent `data_origin`, dérivé des lignes (ici `SYNTHETIC`).
- Le gate ne lit pas `data_origin` : il ne relie pas ce champ à
  `reference_type`.

## 2. Conséquences de la situation actuelle

1. **Sémantique trompeuse au niveau de la ligne.** Un outil ou une personne
   qui lit seulement `reference_type` voit une « référence validée » sur une
   valeur générée.
2. **Le gate ne distingue pas synthétique et réel.** Une ligne SYNTHETIC
   passe le gate exactement comme une ligne de laboratoire. Rien n'empêche
   techniquement de mélanger des lignes synthétiques et réelles dans un même
   jeu. Le label `data_origin` deviendrait alors `MIXED`, mais le gate
   passerait quand même.
3. **Risque atténué, pas supprimé.** Depuis `b460396`, les sorties d'audit
   disent `SYNTHETIC`, `MIXED` ou `UNKNOWN`. Il faut toutefois lire ce champ :
   aucune règle n'en dépend.
4. **Aucun effet sur les données réelles actuelles.** NeoJaundice et Mendeley
   échouent au gate pour d'autres raisons (référence, identité, acquisition),
   et aucune ligne réelle ne porte `data_origin`.

## 3. Options

| Option | Changement | Effet | Coût / risque |
|---|---|---|---|
| A. Statu quo documenté | aucun | situation actuelle ; `data_origin` informe sans contraindre | les conséquences 1 et 2 restent |
| B. Avertissement | le gate ajoute un *warning* (pas une erreur) quand `data_origin = SYNTHETIC` | les rapports d'éligibilité signalent la nature synthétique au même endroit que `reference_type` | modifie la sortie du gate, pas son verdict ; ne règle pas le mélange (2) |
| C. Valeur `synthetic` dans le contrat | `ALLOWED_REFERENCE_TYPES` gagne `synthetic` ; le générateur l'utilise | `reference_type` dit la vérité | **assouplit le contrat** : toute source pourrait se déclarer `synthetic` et passer le gate ; il faudrait ajouter une règle compensatoire |
| D. Mode synthétique explicite | le gate **refuse** les lignes `data_origin = SYNTHETIC`, sauf avec une option explicite (p. ex. `--allow-synthetic`) ; dans ce mode, `reference_type = synthetic` est exigé et tout mélange avec des lignes réelles est refusé | séparation stricte entre réel et synthétique ; `reference_type` exact | le plus de code et de tests ; touche le gate, l'audit et la démonstration ; à faire dans une PR dédiée |

## 4. Recommandation (la décision vous appartient)

- **Court terme : A**, déjà en place. Le risque est contenu tant que la
  démonstration est le seul producteur de lignes SYNTHETIC.
- **Si des données synthétiques et réelles risquent un jour de cohabiter**
  (tests d'intégration, augmentation de données, démonstrations publiques) :
  **D**, qui ferme la conséquence 2 sans assouplir le contrat pour les
  sources réelles.
- **C seule est déconseillée** : elle assouplit le contrat strict.

## 5. Ce qui n'a pas été fait

Aucun des changements B, C ou D n'a été implémenté. Aucun seuil ni aucune
règle n'a été modifié. Aucune donnée réelle n'a été lue.
