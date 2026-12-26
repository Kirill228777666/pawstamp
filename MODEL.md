# PS-OI-01 model card

**Intended use** · Making a portrait of a cat or dog in a digital card. The user can always keep the whole scene. The precision estimate concerns a geometric overlap criterion. It cannot certify animal identity, presence, a valid rescue, picture ownership, a claim for funds or aesthetic quality.

## What is shipped

- [Graph](src/ml/cutout.onnx) · 6,446,919 bytes. SHA-256 `cd53258ef80a13ecadabe99248d964589cba9d8e79724c572831969fd9cf3936`.
- [Policy](src/ml/policy.json) · a regularized logistic regression on six features and a default cutoff of 0.90. [Decision record](evidence/decision.json) captures pre-evaluation choices.
- The [weights bundle](https://www.kaggle.com/datasets/kiriller77/pawstamp-pet-cutouts-ps-oi-01) also contains the original fine-tuned Small and Large safetensors, compact ONNX graphs, the training mean shape, aggregate calibration results and a SHA-256 manifest. The model license is [Apache 2.0](licenses/APACHE-2.0.txt).

The browser scales and letterboxes to 320 × 320 RGB on grey 128, runs the same model on the original and a horizontal mirror, restores the mirror and averages. The encoder has five feature scales, four upsampling stages with skip connections, a foreground map and a logit for pet presence. It has 3,186,034 parameters. The training objective combines binary cross entropy, soft Dice on pet images and 0.22 times the presence loss. Large constant tensors use half precision for storage and expand to float32 for calculation.

The router sees the clipped presence logit, a soft overlap estimate, mask agreement between views, square root of the predicted area fraction, the proportion of uncertain pixels relative to foreground plus uncertain pixels, and mean foreground confidence. We use the frame for predicted area below 1.5%, for scores below 0.90, or when inference is unavailable. The 0.50 hard threshold is for evaluation. The displayed artwork smooths alpha and crops to the illustrated design. Users have the final say.

## Independent evaluation

Open Images, retained in the original train/validation/test assignment. We restricted training to half of the training ID space, removed contributors overlapping later splits, and suppressed mirror-aware perceptual duplicates. Source profiles are an imperfect proxy for a contributor. Private photos, donor information and PetFinder.my competition images are absent from training. Possible overlap of upstream ImageNet pretraining images with public web photos is unknown.

| Split | Annotated cats or dogs | Explicit negative Mammal controls | Use |
| --- | ---: | ---: | --- |
| Train | 7,819 | 1,800 | Network fitting and training mean shape |
| Development | 407 | 200 | Model size, epoch, compression, 5-fold contributor-grouped quality fit and cutoff |
| Test | 1,690 | 500 | Frozen evaluation |

Large exceeded Small's development single-view mean IoU by 0.0299, above the 0.010 criterion. Packing changed two-view development IoU by −0.0000064 within the 0.001 limit. The out-of-fold development quality rule maximized selections subject to at least 40 choices, ≥94% usable predictions and ≤2% choices on the negative controls. Checkpoint selection already used development data. Only test measures the whole frozen procedure.

| Method | Mean foreground IoU on 1,690 photos |
| --- | ---: |
| Whole rectangle | 0.396 |
| Fixed ellipse | 0.468 |
| Training mean shape with a development-tuned threshold | 0.474 |
| GrabCut, three iterations with a 5% inset | 0.549 |
| PS-OI-01 single view | 0.854 |
| PS-OI-01 both views | **0.855** |

The test covers 1,411 contributors with pets. The 95% interval for mean IoU is 0.844–0.866. Paired improvement over GrabCut is 0.306 [0.293, 0.319]. The second pass adds 0.0016 on average and supplies a stability feature. Boundary F1 is 0.741 at three pixels on the model grid. Each interval uses 5,000 resamples of contributors. See [full results](evidence/summary.json).

**Default quality** · We required foreground IoU ≥0.70 on a pet photo. Of 922 automatic choices, 888 met this target, 96.3% [95.0%, 97.5%]. The default covers 921/1,690 pet photos, 54.5% [52.0%, 57.0%]. One of 500 non-mammal controls was selected, 95% Wilson interval 0.04–1.12%. The remaining 769 pet photos started in frames. Of them, 561 had a usable cutout by our proxy. The controller deliberately errs on the side of keeping the background. Among all selected images, 20 fell below 0.50 overlap.

## Where it can go wrong

- Cat-only mean IoU was 0.905 and dog-only 0.807. Visible area differs. For subjects occupying less than 10% of the frame, mean IoU was 0.480 and all four automatic choices failed our target. Multiple masks averaged 0.796. Framing is editable, including for confident mistakes.
- A [post hoc exploration](evidence/focus.json) covered 143 single-mask photos below 10% area. Automatic 2× centre zoom reduced mean IoU from 0.479 to 0.382. A simulated human cue increased it to 0.623. The hint used the labelled centroid rounded to a 4 × 4 grid cell, an optimistic intervention. It damaged 33 results. The actual editor reruns on a user-chosen region with explicit preview, acceptance and restoration.
- In an [exploratory lookalike panel](evidence/lookalikes.json), 44/271 photos with other animal or teddy bear labels also triggered a cutout. Annotations can be incomplete. This is a reason to keep the visual model outside all financial verification.
- Good overlap can still lose whiskers, omit an ear, merge pets or remove important context. The app always offers a frame. The forecast for any particular new picture is uncertain. Validation says nothing about willingness to pay.

## Transfer to the competition starter photos

The [public Kaggle notebook](https://www.kaggle.com/code/kiriller77/pawstamp-private-pet-cutouts-for-digital-giving) attaches the official starter files and processes all 9,912 Pawpularity training photos. It reads 12 image context flags and ignores the attention score. The main question is how often a shelter would encounter the frame editor. We cannot measure target IoU or giving behavior from these files.

| Slice | Photos | Automatic cutouts | Share |
| --- | ---: | ---: | ---: |
| All photos | 9,912 | 2,318 | 23.4% |
| Near, eyes and face, with unobstructed context¹ | 4,567 | 1,579 | 34.6% |
| Other photos | 5,345 | 739 | 13.8% |
| Group flag | 1,282 | 101 | 7.9% |
| Collage flag | 492 | 25 | 5.1% |

¹ The proxy also requires no group, blur, occlusion, collage, human or information flag. The last two rows overlap other categories. These are associations. The frames, manual controls and one-pet focus are important first steps for this population. Evaluate satisfaction on consented shelter photos before considering a different policy.

## Deployment parity

For the identical 60 development RGB tensors (24 cats, 24 dogs, 12 controls), all 60 routes agreed with Python in each of Chromium, Firefox and Edge. The hard mask pixels agreed on the sampled set. Mean absolute probability difference averaged 7.2 × 10⁻⁸. This isolates runtime arithmetic. Image decoders, color management and resizing can still differ.

| Headless Windows desktop browser | Median, ms | 95th percentile, ms |
| --- | ---: | ---: |
| [Chromium](evidence/browser_chromium.json) | 123.0 | 133.5 |
| [Firefox](evidence/browser_firefox.json) | 158.5 | 232.5 |
| [Edge](evidence/browser_edge.json) | 122.5 | 140.1 |

Numbers cover the two warm inference passes, copy operations and decision rule. They exclude loading, decoding and UI work. Mobile layout emulation does not measure phone CPU or battery use. A physical-device pilot remains necessary.

### From the original file to the decision

Equal-tensor checks can miss a difference in the pixels a browser supplies. In an end-to-end Firefox test, the very same example PNG received a quality estimate of 87% compared with Chromium’s 92%. At the preset 90% threshold that changed the first screen. Browser-dependent canvas minification was the cause for this specific PNG. The revised pipeline uses area weights for shrinking, pixel-centred bilinear interpolation for enlargement, and a single rounding after integrating both axes. It integrates large files in strips before the 1,800-pixel cap. Model weights, features, threshold and evaluation set are unchanged.

The [file-input study](evidence/resize.json) uses the first 48 cats, 48 dogs and 24 controls in the deterministic development ordering for this check, plus the two separate synthetic example PNGs. Each engine evaluated both resizing paths for each file.

| Agreement across Chromium, Firefox and Edge | Browser scaling | Shared resizer |
| --- | ---: | ---: |
| Same choice on the development JPEGs | 115/120 | 120/120 |
| Exact model-input bytes on the JPEGs | 0/120 | 107/120 |
| Mean range of the quality estimates | 0.0482 | 0.0027 |
| Same choice on the example PNGs | 1/2 | 2/2 |

The PNG estimates now agree at 91.4% for Mochi and 67.0% for the two dogs. On development JPEGs, the largest remaining score difference was 0.318. Native decoding and colour management can still differ by browser. These checks cover consistency on this small sample. They do not establish that every browser will agree, or that preprocessing alone improves IoU. The original Open Images numbers in this report come from the frozen Python evaluation.
