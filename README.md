# 🩺🟦 [MIT-BIH Arrhythmia Database (MITDB) — ECG Exploration & Visualization] 🟩🟨

[![Dataset](https://img.shields.io/badge/Dataset-MIT--BIH%20(PhysioNet)-1565C0?style=for-the-badge)]()
[![Domain](https://img.shields.io/badge/Signal-1D%20ECG%20Arrhythmia-2E7D32?style=for-the-badge)]()
[![Stage](https://img.shields.io/badge/Stage-Exploration%20%26%20Evaluation-F9A825?style=for-the-badge&logoColor=black)]()
[![Status](https://img.shields.io/badge/Scope-Model%20%26%20Data%20Viz-00A86B?style=for-the-badge)]()

> 🟦 **Summary:** Exploration, visualization, and evaluation figures for the **MIT-BIH Arrhythmia Database (MITDB)** on **PhysioNet**, covering AAMI beat waveforms, R-R interval distributions, dataset split balance, training curves, and per-class classification metrics ahead of **1D-CNN** **INT8** quantization and **Vitis HLS / Vivado** FPGA hardware acceleration. *(Academic/study prototype — not a medical device.)*

---

## 🧭 Table of Contents
- [🟦 1. Role, Objectives & Repository Layout](#-1-role-objectives--repository-layout)
- [🟩 2. MIT-BIH Arrhythmia Database (MITDB) Overview](#-2-mit-bih-arrhythmia-database-mitdb-overview)
- [🟨 3. Data Pipeline & Visualization Workflow](#-3-data-pipeline--visualization-workflow)
- [🟦 4. Tools, Setup & Execution](#-4-tools-setup--execution)
- [🟦🟩🟨 5. Visualizations & Figures (`figures/`)](#-5-visualizations--figures-figures)

---

## 🟦 1. Role, Objectives & Repository Layout

This module documents the dataset exploration, signal/beat inspection, and model evaluation artifacts prepared in VS Code before moving to **INT8** quantization and **Vitis HLS / Vivado** implementation.

### 🎯 Core Objectives
* Inspect **MITDB** ECG beat morphologies across AAMI categories (`N`, `S`, `V`, `F`, `Q`) and analyze R-R interval behavior per class.
* Visualize train/test class balance and highlight dataset skew before tuning model training or hardware export.
* Track training dynamics and per-class evaluation metrics (`Se`, `PPV`, `F1-score`, and confusion matrix) in a structured `figures/` directory.
* Implementation, quantization of int8, then deployment on FPGA of the CNN1D model

### 📁 Workspace & Figures Structure
> *Replace placeholder script/folder names below with the exact filenames in your VS Code workspace.*

| 🟩 Path | 🟦 Role in Project | 🟨 Notes |
|---|---|---|
| `\data\mitdb` | Local MITDB dataset files from PhysioNet | Exclude large raw data from Git via `.gitignore` if needed |
| `Cell 8 to 11 from "ecg_train_cnn1D.ipynb"` | Loads MITDB data, generates exploration/evaluation plots, and trains the 1D-CNN | Confirm exact filename in your repository |
| `figures/` | Stores generated PNG figures for dataset, beat, and evaluation inspection | Contains the 7 PNG files captured from your run |

---

## 🟩 2. MIT-BIH Arrhythmia Database (MITDB) Overview

The **MIT-BIH Arrhythmia Database (MITDB)** on **PhysioNet** is a standard benchmark for ECG arrhythmia analysis and beat classification.

### 📋 Dataset & Class Summary

| 🟨 Aspect | 🟦 Details | 🟩 Relevance to This Project |
|---|---|---|
| **Source** | PhysioNet — MIT-BIH Arrhythmia Database (`mitdb`) | Benchmark ECG dataset for 1D-CNN arrhythmia classification |
| **Beat Categories** | `N`, `S`, `V`, `F`, `Q` (AAMI beat grouping) | Captures normal beats alongside ectopic, fusion, and unknown beats |
| **Class Distribution** | Strongly skewed toward `N` over minority classes (`S`, `F`, `Q`) | Drives the gap between global accuracy and minority-class `Se` / `F1` |

---

## 🟨 3. Data Pipeline & Visualization Workflow

1. **Retrieval & Loading:** Retrieve **MITDB** records/annotations from **PhysioNet** and load signal segments and class labels in Python.
2. **Feature & Beat Inspection:** Inspect segmented beat shapes per AAMI class and examine R-R interval distributions across classes.
3. **Dataset & Training Diagnostics:** Compare class counts across splits, monitor training loss/validation accuracy curves, and evaluate per-class metrics and confusion matrices.

---
## 🟨 4.  Results and Visualizations

### Dataset & Beat Morphology Analysis

![AAMI Beat Classes](figures/AAMI_Classes.png)

* **AAMI Beat Classes (`AAMI_Classes.png`):** Displays representative heartbeat waveforms across the five AAMI classes (`N`, `S`, `V`, `F`, `Q`), highlighting morphological differences in QRS complexes and rhythm variations that guide feature extraction.

![Dataset Distribution](figures/Dataset.png)

* **Dataset Class Distribution (`Dataset.png`):** Compares the number of beats per class (on a logarithmic scale) between the training and test splits (`Entraînement` / `Test`). It clearly illustrates severe class imbalance, dominated by normal beats (`N`) while minority classes (`S`, `F`, and especially `Q`) have far fewer samples.

![R-R Interval Report per Class](figures/R-R%20report%20per%20class.png)

* **R-R Interval Features per Class (`R-R report per class.png`):** Shows boxplots of normalized R-R interval descriptors (`preRR`, `postRR`, `locRR`, `avgRR`) across each beat class, capturing temporal pacing and premature beat patterns complementary to waveform morphology.

---

### Training Dynamics & Classification Performance

![Training Metrics](figures/metrics.png)

* **Training and Validation Curves (`metrics.png`):** Tracks training vs. validation loss and validation accuracy over epochs, indicating fast convergence on the training set while highlighting validation fluctuations and checkpoint selection (`Époque` ~7) to mitigate overfitting.

![Confusion Matrix](figures/confusion%20matrix.png)

* **Confusion Matrix (`confusion matrix.png`):** Compares true vs. predicted beat classes (`N`, `S`, `V`, `F`, `Q`) along with normalized row proportions (`proportion de la classe vraie`). Strong diagonal performance is achieved on `N` (42,072 true positives) and `V` (2,592 true positives), whereas minority classes experience notable misclassification toward `N`.

![Metrics per Class](figures/metrics%20per%20class.png)

* **Per-Class Sensitivity, Precision, and F1 (`metrics per class.png`):** Breaks down Sensitivity (Recall), Precision (PPV), and F1-score across all five classes, confirming high metrics on `N` and `V` and exposing lower recall/precision on underrepresented classes (`S`, `F`, `Q`).

![Floating-Point vs INT8 FPGA F1 per Class](figures/F1%20per%20classs.png)

* **Floating-Point vs. INT8 (FPGA) F1-Score (`F1 per classs.png`):** Compares per-class F1-scores between the floating-point baseline (`Flottant`) and the quantized `INT8 (FPGA)` model. The nearly identical bars demonstrate that 8-bit quantization preserves classification accuracy with minimal degradation prior to hardware deployment.
![Floating-Point vs INT8 FPGA F1 per Class](figures/Accuracy.png)
## 🟦 5. Tools, Setup & Execution

### 🛠️ Stack & Environment
* **Editor & Workflow:** VS Code with `Git` and `GitHub` for version control.
* **Language & Libraries:** `Python` with your project's data, signal/plotting, and deep learning packages (update exact package list from your script/environment).

### ⚙️ Setup & Run Commands
> *Replace `<script_name.py>` and `<requirements.txt>` with the exact files in your repository.*

```bash
# 1. Go to project folder
cd <path/to/your/project>

# 2. Install dependencies (update to match your environment)
pip install -r <requirements.txt>

# 3. Run your script to generate figures and metrics
python <script_name.py>
