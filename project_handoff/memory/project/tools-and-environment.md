---
name: tools-and-environment
description: Experiment log, Kaggle training pipeline, dependency isolation, data paths, and key literature
---
## Log and environment
- Experiment log: experiment_log.tex — append-only LaTeX; Research Tree in Section 12 is the authoritative experiment queue
- Training environment (earlier phases): Kaggle T4 GPU

## Kaggle training pipeline
- pandas preload of skew40 via .to_pandas(); PandaTrainDataset with RandomTakensEmbedding, RandomConvexCombination, RandomAffine (0.2 rate); StandardizeTransform at trajectory level; clip inputs to ±5
- GradScaler(init_scale=256), LR=1e-4, warmup_ratio=0.2, batch=256, num_workers=0, custom PyTorch loop; `peft` must be uninstalled; restart kernel after Cell 1 (numpy binary conflict)

## Dependency isolation
- Panda needs transformers==4.40.2; Chronos needs newer. Two-environment approach: separate notebooks save predictions to CSV for neutral analysis

## Data
- Weather CSV at ./ts_data/weather.csv (ISO dates, one duplicate timestamp row); ETTh1/ETTh2 from GitHub; GilpinLab/skew40 on HuggingFace (flat list targets + shape metadata in target._np_shape)

## Key literature
- Panda paper (Lai, Bao, Gilpin, ICLR 2026); ChaosNexus / Zhang-Gilpin 2024; TSDiff (NeurIPS 2023); CGFM (2025); DeepLévy (Yang, Yin, Xue, Salim, arXiv 2605.10364)

## Local laptop workspace
- Corrector / long-horizon work lives in Desktop\UNSW_Panda\panda_longhorizon_gap (Windows laptop); venv `panda_env`; ~/panda is only the upstream Panda repo
- Cloud container (Claude Code): venv /home/claude/ls9/v ; env SUITE_CPU=1 HF_HUB_OFFLINE=1 HF_HOME=/home/claude/hf ; the LS series ran there (see handoff/code)
