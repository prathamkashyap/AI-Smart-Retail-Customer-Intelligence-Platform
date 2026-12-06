# Third-Party Notices and Provenance Inventory

> **Repository License Status:** This repository has **no established root license**. Do not treat the codebase as open-source or freely redistributable until original component provenance and rights are confirmed. Certain bundled assets and data files listed under **Flagged / Excluded Components** below lack clear redistribution grants and must be excluded from public redistribution.

---

## 1. Verified Third-Party Licenses & Preserved Notices

### 1.1 OpenCV Haar Cascade (`data/haarcascade_frontalface_default.xml`)

- **Origin:** OpenCV / Intel Corporation (created by Rainer Lienhart; stump-based 24×24 frontal face detector)
- **License:** Intel License Agreement for Open Source Computer Vision Library
- **Required attribution & conditions:** Preserve the copyright notice, conditions, and disclaimer below; do not use the name of Intel Corporation to endorse or promote derived products without specific prior written permission.

```text
IMPORTANT: READ BEFORE DOWNLOADING, COPYING, INSTALLING OR USING.

By downloading, copying, installing or using the software you agree to this license.
If you do not agree to this license, do not download, install,
copy or use the software.

                        Intel License Agreement
                For Open Source Computer Vision Library

Copyright (C) 2000, Intel Corporation, all rights reserved.
Third party copyrights are property of their respective owners.

Redistribution and use in source and binary forms, with or without modification,
are permitted provided that the following conditions are met:

  * Redistribution's of source code must retain the above copyright notice,
    this list of conditions and the following disclaimer.

  * Redistribution's in binary form must reproduce the above copyright notice,
    this list of conditions and the following disclaimer in the documentation
    and/or other materials provided with the distribution.

  * The name of Intel Corporation may not be used to endorse or promote products
    derived from this software without specific prior written permission.

This software is provided by the copyright holders and contributors "as is" and
any express or implied warranties, including, but not limited to, the implied
warranties of merchantability and fitness for a particular purpose are disclaimed.
In no event shall the Intel Corporation or contributors be liable for any direct,
indirect, incidental, special, exemplary, or consequential damages
(including, but not limited to, procurement of substitute goods or services;
loss of use, data, or profits; or business interruption) however caused
and on any theory of liability, whether in contract, strict liability,
or tort (including negligence or otherwise) arising in any way out of
the use of this software, even if advised of the possibility of such damage.
```

---

### 1.2 Princeton WordNet 3.0 (`data/nltk_data/corpora/wordnet.zip`)

- **Origin:** Cognitive Science Laboratory, Princeton University
- **Version:** WordNet Release 3.0
- **License:** WordNet 3.0 License (`wordnet/LICENSE` inside `data/nltk_data/corpora/wordnet.zip`)
- **Required attribution & conditions:** Retain the copyright notice, disclaimer, and restriction prohibiting use of Princeton University's name in advertising or publicity.

```text
WordNet Release 3.0

This software and database is being provided to you, the LICENSEE, by
Princeton University under the following license. By obtaining, using
and/or copying this software and database, you agree that you have
read, understood, and will comply with these terms and conditions.:

Permission to use, copy, modify and distribute this software and
database and its documentation for any purpose and without fee or
royalty is hereby granted, provided that you agree to comply with
the following copyright notice and statements, including the disclaimer,
and that the same appear on ALL copies of the software, database and
documentation, including modifications that you make for internal
use or for distribution.

WordNet 3.0 Copyright 2006 by Princeton University. All rights reserved.

THIS SOFTWARE AND DATABASE IS PROVIDED "AS IS" AND PRINCETON
UNIVERSITY MAKES NO REPRESENTATIONS OR WARRANTIES, EXPRESS OR
IMPLIED. BY WAY OF EXAMPLE, BUT NOT LIMITATION, PRINCETON
UNIVERSITY MAKES NO REPRESENTATIONS OR WARRANTIES OF MERCHANT-
ABILITY OR FITNESS FOR ANY PARTICULAR PURPOSE OR THAT THE USE
OF THE LICENSED SOFTWARE, DATABASE OR DOCUMENTATION WILL NOT
INFRINGE ANY THIRD PARTY PATENTS, COPYRIGHTS, TRADEMARKS OR
OTHER RIGHTS.

The name of Princeton University or Princeton may not be used in
advertising or publicity pertaining to distribution of the software
and/or database. Title to copyright in this software, database and
any associated documentation shall at all times remain with
Princeton University and LICENSEE agrees to preserve same.
```

---

### 1.3 Google Fonts — `Outfit` (`frontend/index.html`)

- **Origin:** Designed by Rodrigo Fuenzalida; loaded at runtime via Google Fonts (`https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700;800;900&display=swap`), not bundled in the repository.
- **License:** SIL Open Font License (OFL), Version 1.1
- **Notes:** Commercial and personal web use allowed. If self-hosted in a future milestone, bundle the full SIL OFL 1.1 license text alongside the font files and respect reserved font name rules.

---

### 1.4 Direct Runtime & Development Dependencies

Dependencies are installed from PyPI (`requirements.txt`) and npm (`frontend/package.json` / `frontend/package-lock.json`) and are not vendored in source control. Verified metadata from the local M1 environment:

#### Python (`requirements.txt`, verified in Python 3.12 environment)

| Package | Verified Version | Declared License |
|---|---|---|
| `fastapi` | `0.165.0` | `MIT` |
| `uvicorn` | `0.55.0` | `BSD-3-Clause` |
| `pydantic` | `2.14.4` | `MIT` |
| `pydantic-settings` | `2.16.3` | `MIT` |
| `sqlalchemy` | `2.1.9` | `MIT` |
| `alembic` | `1.20.1` | `MIT` |
| `psycopg` | `3.3.9` | `LGPL-3.0-only` |
| `opencv-python-headless` | `4.14.0.94` | `Apache 2.0` |
| `pillow` | `13.0.0` | `MIT-CMU` |
| `numpy` | `2.5.5` | `BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0` |
| `pandas` | `3.1.2` | `BSD-3-Clause` |
| `scikit-learn` | `1.9.1` | `BSD-3-Clause` |
| `nltk` | `3.10.4` | `Apache License, Version 2.0` |
| `spacy` | `3.8.18` | `MIT` |
| `joblib` | `1.6.0` | `BSD-3-Clause` |
| `python-multipart` | `0.0.34` | `Apache-2.0` |
| `requests` | `2.34.2` | `Apache-2.0` |
| `pytest` | `9.2.0` | `MIT` |
| `httpx` | `0.29.0` | `BSD-3-Clause` |

#### Frontend (`frontend/package.json`, verified in `frontend/node_modules`)

| Package | Verified Version | Declared License |
|---|---|---|
| `@tailwindcss/vite` | `4.3.3` | `MIT` |
| `axios` | `1.21.1` | `MIT` |
| `chart.js` | `4.5.1` | `MIT` |
| `lucide-react` | `1.26.0` | `ISC` |
| `react` | `19.2.8` | `MIT` |
| `react-chartjs-2` | `5.3.1` | `MIT` |
| `react-dom` | `19.2.8` | `MIT` |
| `tailwindcss` | `4.3.3` | `MIT` |
| `@types/react` | `19.2.17` | `MIT` |
| `@types/react-dom` | `19.2.3` | `MIT` |
| `@vitejs/plugin-react` | `6.0.4` | `MIT` |
| `oxlint` | `1.75.0` | `MIT` |
| `vite` | `8.4.0` | `MIT` |

> Note: `psycopg` is licensed under `LGPL-3.0-only`. Transitive PyPI and npm packages carry their own upstream licenses and should be audited in M6/M7 before distributing binary/container bundles.

### 1.4 Amazon Berkeley Objects (ABO) Dataset — CC BY 4.0

- **Origin:** Amazon.com catalog data; dataset by Maxime Duval, Anna Rohrbach, David Mahendran, Michael Gleave, Manuel Del Verme, Jose M. Alvarez, Vincent Casser, Amélie Royer, Eric Eising, Morteza Ziyadi, Martin Bauza, Peter H. Chen, Ehsan Aksoy, Mikhail Sirotenko, and others (Amazon Berkeley Objects, NeurIPS 2023 D&B track).
- **License:** Creative Commons Attribution 4.0 International (CC BY 4.0) — https://creativecommons.org/licenses/by/4.0/
- **Use in this project:** Product catalog titles, categories, and catalog imagery powering `/api/v1/classify-product` and `/api/v1/visual-search` results. Attribution is displayed alongside results in the product UI. The dataset archives (`abo-listings.tar`, `abo-images-small.tar`) and all derived artifacts are stored outside Git.
- **Training weights:** `torchvision` MobileNetV2/V3-Small `IMAGENET1K_V1` checkpoints (torchvision BSD-3-Clause; ImageNet weight terms are non-commercial research — verify before commercial deployment).

### 1.5 Amazon Reviews 2023 Dataset — research use, no formal license

- **Origin:** Julian McAuley and the UC San Diego McAuley Lab — `McAuley-Lab/Amazon-Reviews-2023` (https://huggingface.co/datasets/McAuley-Lab/Amazon-Reviews-2023, project site https://amazon-reviews-2023.github.io/, paper arXiv:2403.03952).
- **License status:** No SPDX/OSL license is assigned. The maintainers state the dataset is "available primarily for research purposes" and that academic/non-commercial use is acceptable (pinned HF discussion). Review text is Amazon customer content; raw reviews and item metadata are **not redistributed** — only derived model artifacts may leave the local environment.
- **Use in this project:** `Amazon_Fashion` and `Home_and_Kitchen` review shards were sparsely range-sampled (seeded, `parent_asin`-grouped 60k/7.5k/7.5k split) to train the 3-class review-sentiment model behind `/api/v1/analyze-sentiment`. All raw data and the split manifest stay outside Git under `~/Library/Application Support/SmartRetail/m3-amazon-reviews-20261206/`.
- **Challenger model:** `distilbert-base-uncased` (Apache-2.0, Hugging Face) fine-tuned on the same split if selected on validation; served via ONNX Runtime int8 only if it beats the TF-IDF baseline by the approved margin within the 512 MB budget.
- **Commercial use:** unverified — do not deploy commercially without resolving terms.

### 1.6 UCI Online Retail II Dataset — CC BY 4.0

- **Origin:** Daqing Chen, "Online Retail II", UCI Machine Learning Repository, DOI 10.24432/C5CG6D — https://archive.ics.uci.edu/dataset/502/online+retail+ii
- **License:** Creative Commons Attribution 4.0 International (CC BY 4.0) — https://creativecommons.org/licenses/by/4.0/
- **Use in this project:** UK online/wholesale retailer transaction lines (1,067,371 rows, Dec 2009 – Dec 2011) powering the operator-only `/api/v1/retail-analytics/*` endpoints (M4). It is a standalone dataset — never joined to ABO or Amazon Reviews 2023. Revenue reported is nominal GBP line totals, not profit. The raw `online_retail_II.xlsx` stays outside Git under `~/Library/Application Support/SmartRetail/m4-online-retail-ii/` (zip SHA-256 `572e3627…7bfb`, xlsx SHA-256 `bcbe73b3…2e980`).

---

## 2. Flagged / Uncertain Components (Excluded From Public Redistribution)

The following components lack verified redistribution grants or complete provenance and must **not** be treated as open-source or freely redistributable:

1. **Repository Source Code (`app/`, `frontend/src/`, `alembic/`, `scripts/`, `tests/`):** No root license established; provenance of the `8a21ce4` baseline snapshot is unverified.
2. **Bundled NLTK Stopwords (`data/nltk_data/corpora/stopwords/`, `stopwords.zip`):** Upstream `nltk/nltk_data` flags `stopwords` as lacking an explicit license ("provided as-is" from diverse sources including PostgreSQL snowball stopwords and community contributions). Preserve `stopwords/README`; exclude from unrestricted redistribution claims.
3. **Bundled NLTK Punkt & Punkt Tab (`data/nltk_data/tokenizers/punkt/`, `punkt_tab/`, `punkt_tab.zip`):** Upstream `nltk/nltk_data` (`DATASET-LICENSES.md`) explicitly flags pretrained Punkt models as having unclarified/missing license terms (derived from Kiss & Strunk 2006 using corpora including LDC Penn Treebank WSJ and Multilingual Corpus 1 / ECI). Preserve `README` provenance notices; exclude from unrestricted redistribution claims.
4. **Legacy synthetic artifacts (`app/models/product_classifier.pkl`):** Generated by the retired `scripts/train_all_models.py` (removed in M3); subject to the unresolved provenance of the baseline repository.
5. **Frontend Starter Assets (`frontend/public/favicon.svg`, `frontend/public/icons.svg`, `frontend/src/assets/{hero.png,react.svg,vite.svg}`):** Only `favicon.svg` is referenced in `frontend/index.html`; upstream template asset origins/licenses are not separately documented in the repository.
6. **Excluded Runtime / Biometric Artifacts (`smart_retail.db`, `app/models/face_db.pkl`):** Not tracked on M0/M1/Stage 1 branches, excluded from Git/Docker/redistribution, and retained privately under owner-only access controls due to suspected personal/biometric data exposure in historical commit `8a21ce4`.
