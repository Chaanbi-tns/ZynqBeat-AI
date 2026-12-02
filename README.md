# Classification de battements ECG : CNN 1D + intervalles R-R sur Zybo Z7-10 (Vitis HLS + PYNQ)

**Entrée de l'IP : 184 octets par battement** = 180 échantillons (int8) + 4 rapports R-R (pre/rec, post/rec, loc/rec, pre/loc), déjà convertis dans le domaine des activations par `quantize.py` (`pynq/test_vectors.npz` les contient ; `FEAT_FRAC` dans `hls/weights.h`). Pour un battement réel : feature_int = clip(round(ratio × 2^FEAT_FRAC), 0, 127).

> Prototype d'étude. Ce n'est pas un dispositif médical.

## Contenu
| Dossier / fichier | Rôle |
|---|---|
| `python/` | données, entraînement (NumPy pur), quantification, vérification |
| `hls/` | IP `ecg_cnn` (C++), testbench, script Tcl |
| `vivado/` | script du block design, fichiers de carte Digilent |
| `pynq/` | pilote, comparaison ARM / FPGA, notebook |
| `*.bat` | les étapes sous Windows, dans l'ordre |

**Important :** `hls/weights.h`, `hls/tb_data.h` et `pynq/test_vectors.npz` livrés viennent de **données synthétiques**.
Ils servent à tester la chaîne. L'étape 2 les remplace par ceux de MIT-BIH.

## Environnement
| Où | Il faut |
|---|---|
| PC Windows | Python 3.10 ou plus (avec le lanceur `py`), Vivado et Vitis HLS 2025 avec le support Zynq-7000 |
| Carte | image PYNQ qui démarre, `g++`, accès Jupyter ou SSH |

Placez le projet dans un chemin court sans espaces ni accents, par exemple `C:\ecg_fpga` (limite de longueur des chemins Windows).

## Étapes

### 0. Si le PC de travail est hors ligne
Sur un PC connecté (même Windows, même version de Python), lancez `0_telecharger_pour_hors_ligne.bat`.
Il télécharge les paquets (`wheels/`) et la base MIT-BIH (`data/mitdb/`). Copiez le dossier sur l'autre PC.
On peut aussi télécharger la base à la main sur <https://physionet.org/content/mitdb/1.0.0/> et la décompresser dans `data/mitdb/`.

### 1. Installer Python
`1_installer_python.bat`

### 2. Entraîner et quantifier
`2_entrainer.bat`. Notez les deux matrices de confusion (flottant et int8).
Test rapide sans la base :
```
python python/check_gradients.py
python python/prepare_data.py --synthetic
python python/train.py --epochs 6
python python/quantize.py
```
Pour les classes rares, essayez `python python/train.py --weight-power 0.7 --epochs 25`, puis relancez la quantification.
Choisissez les réglages sur une partie de DS1 mise de côté, pas sur le test DS2.

### 3. Synthèse HLS
Ouvrez une invite de commandes, exécutez le `settings64.bat` de Vitis (dans son dossier d'installation), puis `3_synthese_hls.bat`.
- La *C simulation* doit afficher `0 scores differents : OK`.
- Rapport : cherchez `csynth.rpt` sous `build/hls_ecg/sol1/syn/report/`. Relevez **II**, latence, DSP, LUT, BRAM.
- Sans script : créez un composant HLS dans l'interface, ajoutez les mêmes fichiers, top `ecg_cnn`, pièce `xc7z010clg400-1`, 10 ns,
  flot *Vivado IP*, adresses `m_axi` sur 32 bits. Il faudra alors adapter `ipdir` dans `vivado/build_bd.tcl`.

### 4. Bitstream
Même principe avec le `settings64.bat` de Vivado, puis `4_bitstream_vivado.bat`.
Le script s'arrête sur une erreur d'implémentation. Vérifiez aussi **WNS >= 0** (`build/timing.rpt`).

### 5. Sur la carte
Copiez le **contenu** de `build/carte/` dans un dossier de la carte, par exemple `/home/xilinx/jupyter_notebooks/ecg/`
(partage réseau ou `scp -r build/carte/* xilinx@IP_CARTE:/home/xilinx/jupyter_notebooks/ecg/`, le dossier devant exister).
Ouvrez `ecg_demo.ipynb` dans Jupyter et exécutez les cellules. La première cellule compile le code pour l’ARM.

Critère de réussite : `Battements différents de la référence : 0 (OK)`.

## Dépannage
| Problème | Piste |
|---|---|
| Synthèse qui manque de mémoire | fermer les autres applications ; augmenter le fichier d'échange Windows (Paramètres système avancés > Performances > Mémoire virtuelle) ; ne pas lancer `cosim_design` |
| Trop de LUT ou DSP, ou timing raté | dans `hls/cnn_ecg.h`, mettre `CONV2_II` à 2, puis refaire 3 et 4 |
| Vivado manque de mémoire | remplacer `-jobs 2` par `-jobs 1` |
| Carte Zybo introuvable | vérifier `vivado/board_files/zybo-z7-10/` |
| `ap_start` sans fin | vérifier que `.bit` et `.hwh` viennent de la même compilation |
| Scores différents sur la carte | `weights.h`, `test_vectors.npz` et le bitstream doivent venir de la même exécution de `quantize.py` |

## Tableau à remplir pour le rapport
| Mesure | Source | Valeur |
|---|---|---|
| Exactitude et F1 par classe (flottant, int8) | `quantize.py` | |
| Latence et II de l'IP | rapport HLS | |
| DSP / LUT / FF / BRAM | `build/utilisation.rpt` | |
| WNS | `build/timing.rpt` | |
| Puissance estimée | `build/puissance.rpt` | |
| us/battement FPGA et ARM par taille de lot | `run_on_board.py` | |

La puissance de `puissance.rpt` est une estimation de l'outil pour la puce, pas une mesure de la carte.

## Pistes d'amélioration
- `#pragma HLS DATAFLOW` pour enchaîner les couches en pipeline.
- Ajouter les intervalles R-R en entrée pour mieux reconnaître la classe S.

Fichiers de carte : dépôt `Digilent/vivado-boards` sur GitHub.
