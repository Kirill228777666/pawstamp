# Credits and scope

Pawstamp contributors, 2026. Project for [PetFinder.my AI Fur Good](https://www.kaggle.com/competitions/petfinder-ai-fur-good), organized by PetFinder.my and Kaggle. There is no endorsement, real sponsorship or partnership. Names and sample cases are illustrative. Pawstamp is a digital greeting and has no postal validity.

## What ships

- The original web application, ledger, tests, research code, and original code in the notebook are released under the [MIT license](LICENSE).
- The original documentation, original notebook commentary and aggregate charts are released under [CC BY 4.0](licenses/CC-BY-4.0.txt). Credit the Pawstamp project and link to this repository. Where the project holds transferable rights in the supplied generated artwork and sample portraits, they are also offered under CC BY 4.0. No exclusive claim is made to generated art.
- PS-OI-01 model weights, graph and calibrated coefficient files are released under [Apache License 2.0](licenses/APACHE-2.0.txt). This includes modifications in 2026 to the encoders below, a newly trained decoder and a presence head. Keep this notice and identify later changes.
- The example photographs and interface illustrations, including pets, frames, paper, emblems and the homepage, were created for this project with OpenAI image generation. OpenAI Codex assisted design, programming, analysis, tests and writing. There is no generative API call in the deployed workflow.
- DM Sans and Fraunces are served locally under SIL Open Font License 1.1. React, ONNX Runtime Web, Lucide, QR Code Generator, fflate and their applicable packages retain their own licenses. [Third-party notices](src/notices.txt) are also downloadable inside **How it works → How the cutout works**. The notice file includes the [ONNX Runtime license](https://github.com/microsoft/onnxruntime/blob/v1.22.0/LICENSE) and [third-party notices](https://github.com/microsoft/onnxruntime/blob/v1.22.0/ThirdPartyNotices.txt).

## Data and models

| Source | Use | Rights and attribution |
| --- | --- | --- |
| [Google Open Images](https://storage.googleapis.com/openimages/web/download_v7.html) and the [CVDF image mirror](https://github.com/cvdfoundation/open-images-dataset) | Dog and cat object masks, negative Mammal labels, metadata, exploratory examples | Google annotations under CC BY 4.0. Source photo metadata filtered for CC BY 2.0. Verify per-photo rights for any new use. The project redistributes no photo, caption or author table. The code creates local credit files with original titles, creators, landing URLs and licenses. |
| [MobileNetV3 Small](https://huggingface.co/timm/mobilenetv3_small_100.lamb_in1k) and [Large](https://huggingface.co/timm/mobilenetv3_large_100.ra_in1k) | timm ImageNet initialization, subsequently modified and fine-tuned | Ross Wightman and timm contributors. Both model cards state Apache 2.0. The exact upstream revisions and file hashes are in [petnet.py](research/petnet.py). Architecture from [Howard et al.](https://arxiv.org/abs/1905.02244) |
| [PetFinder.my, AI Fur Good starter files](https://www.kaggle.com/competitions/petfinder-ai-fur-good/data) | Analysis of the default choice across existing photo context tags | Competition-only diagnostic in the participant's Kaggle notebook. No competition file is included, used to train the graph, offered for download or required to operate Pawstamp. Follow the [competition terms](https://www.kaggle.com/competitions/petfinder-ai-fur-good/rules) when accessing the files. |

Open Images data preparation rotates per source metadata, scales with padding, unions dog and cat instance masks and constructs a training-only mean-shape baseline. Credit files stay in the local evaluation cache. Open Images warns that reported photo-license status is not independently guaranteed. This project does not pass on a license for any third-party source image or for any trademark.
