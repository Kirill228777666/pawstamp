# Reproduction guide

Run commands from the repository root with Python 3.12. This folder contains the full [notebook](Pawstamp.ipynb) and separate importable modules. The shipped graph works without Python, a Kaggle login or a network model service.

## Quick checks

```sh
python -m pip install -r research/requirements.txt
python research/reproduce.py smoke
python research/pilot.py
```

The first command in the smoke script checks the graph against `evidence/decision.json` and the static build. Two example portraits then run on CPU. The pilot command prints cost and sample-size arithmetic for hypothetical campaigns.

## End-to-end notebook on Kaggle

Open the [Kaggle version](https://www.kaggle.com/code/kiriller77/pawstamp-private-pet-cutouts-for-digital-giving), attach the [PS-OI-01 dataset](https://www.kaggle.com/datasets/kiriller77/pawstamp-pet-cutouts-ps-oi-01) and [AI Fur Good competition](https://www.kaggle.com/competitions/petfinder-ai-fur-good/data) in a participant account. Enable Internet and use Run All on CPU. A plain notebook copy is included in this repository. Leave the optional training flag off to replay the release.

The run obtains public Open Images manifests, masks and photographs via Google and the CVDF mirror. Metadata for the training portion is used to keep contributors separate. The default fetch omits training JPEGs and mask archives. Source files stay in a temporary cache. Count and ordered SHA-256 checks prevent silently scoring a partial population. If a mirror returns a transient error, retry the same cohort. Do not select easier examples. Plot and report files contain aggregates.

The competition check applies the frozen graph to the 9,912 train files of the Pawpularity starter dataset. Only context flags from the training table are read. No record ID, individual prediction or original photo is included in the exported reports. No connection to the live PetFinder.my service is permitted or needed.

## External evaluation without the competition files

Download the [model bundle](https://www.kaggle.com/datasets/kiriller77/pawstamp-pet-cutouts-ps-oi-01) to `research/inputs/` so the 16 files declared in [the pinned manifest](pawstamp-hashes.json) are directly in that directory.

```sh
python research/reproduce.py evaluation
```

This command replays external image evaluation and diagnostics without touching the competition files. It writes into `work/oi-evaluation` and `work/results-evaluation`. Allow several GB of temporary storage and time for thousands of source images plus GrabCut optimization. The notebook and CLI use the same frozen choices. Differences at mask boundaries can occur across OpenCV versions. On a local notebook kernel use the research directory as the working directory. The environment variables `PAW_INPUT`, `PAW_DATA` and `PAW_OUT` can select alternative directories. For local display only, `PAW_TRANSFER` may point to a completed Kaggle aggregate transfer report when the protected photo input is unavailable. The Kaggle run always uses mounted input.

## Fit again or maintain

```sh
python -m pip install -r research/training.txt
python research/reproduce.py train --out work/retrain-01
```

Use a compatible PyTorch GPU build. The reference fit used Windows, Python 3.12.10, PyTorch 2.10.0+cu128, torchvision 0.25.0+cu128, timm 1.0.24, batch 24, zero loader workers, seed 1709, one CUDA device and 14 epochs per size. A new run can differ across devices. The full fit additionally needs the source training images, segmentation archives and two public initialization checkpoints. An empty output directory is required to preserve existing evidence. The script rebuilds 12,416 examples, checks source hashes, trains both sizes, exports graphs and freezes a development decision. The released test results predate any new experiment. Use fresh independent data to validate a new version.

For fine-tuning, construct `Cutout("large")` in [petnet.py](petnet.py) and load the supplied `large.safetensors` using `safetensors.torch.load_file`. The strict checkpoint loading and graph parity check are in the notebook appendix. For new source data, store a BGR image with an aligned binary mask in alpha in each lossless cache PNG. The loader separates RGB and targets explicitly. Use an author-grouped train/development/evaluation partition and a new identifier for the experiment. Fit the router on development again, with thresholds chosen before evaluating. Replace both `src/ml/cutout.onnx` and `src/ml/policy.json` as a pair, rerun browser parity, rebuild `docs` and repeat the accessibility and financial checks.

## Recheck the numeric path in the browser

Build the server edition and start it on the default port. Install Playwright and its browsers as described in [operations](../OPERATIONS.md). Set `PAW_DATA` to the absolute path of the prepared external data cache, `PAW_SITE` to the repository root and `PAW_OUT` to a fresh directory. Run `python research/study_browser.py chromium` and optionally substitute `firefox` or `edge`. Only a summary is written. The script compares the exact same 320-pixel RGB tensors in Python and the production JS module served at 127.0.0.1. The source licenses and treatment of the input files are detailed in [credits](../CREDITS.md).

For the file-input comparison, run `npm run static` followed by `python research/benchmark.py --cache work/oi-evaluation` with the prepared development JPEGs. Use `--n 0` to test only the two example PNGs without external photos. For systems without Edge pass `--browsers chromium firefox`. The built graph, browser-native decoder and the shared JavaScript resizer run through a loopback-only server. Browser scaling is the comparison. The script outputs anonymous counts, timing summaries and example scores. The [paired analysis](../MODEL.md) is descriptive.

The synthetic large-file check `python tests/large_photo.py` covers landscape, portrait, a near-threshold image and a 10:1 image. The test generates its own RGB fields and independently integrates selected destination pixels. It needs no external files or merchant account.
