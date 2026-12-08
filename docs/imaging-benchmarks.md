# Imaging benchmarks

MedSolve publishes problem specifications, archive checksums and a local scoring program. Obtain the image data from the named creator. Share aggregate metrics, methods and version identifiers only. The tasks measure performance on finite, released annotations. Published test labels limit the strength of a blinding claim.

## Reproduce a comparison

Save the individual problem record from `api/v1/problems/MS-I….json` and the checker from `api/imaging_metrics.py`. Run locally with Python 3.10+ and NumPy. Segmentation requires NiBabel; CAMELYON17 requires Pillow. No scorer step contacts a service.

```shell
python imaging_metrics.py medmnist MS-I1008.json adrenalmnist3d.npz
python imaging_metrics.py medmnist MS-I1008.json adrenalmnist3d.npz --predictions labels.npy
python imaging_metrics.py split MS-I1023.json Task05_Prostate
python imaging_metrics.py msd MS-I1023.json Task05_Prostate --archive Task05_Prostate.tar --predictions masks
python imaging_metrics.py camelyon MS-I1040.json camelyon17_v1.0 --archive camelyon17_v1.0.tar.gz --predictions labels.npy
```

For classification, save a one-dimensional NumPy integer array with one prediction for every original test row. The checker applies exact-duplicate exclusion after loading all predictions in official order. For MSD, supply one NIfTI per held-out case under its reference filename, on the original voxel grid. Omitting predictions replays only the baseline. Dataset file checks establish release identity. They do not establish how a participant trained a model. Lock code, weights and declared training inputs before testing and have a separate reviewer audit them.

## Scope of evaluation

- **MedMNIST** uses the published 28-pixel split. DermaMNIST-C uses the 28-pixel corrected partition after the original split was found to share lesion identities. Remove validation items with an exact training match before selecting models. Exclude test items whose pixel content matches the training or validation arrays. Similar crops, adjacent slices and cells from one donor can still be dependent. Limit results to descriptive image-level scores unless the necessary source group identifiers are available for a stronger analysis. For retinal grades the endpoint is absolute grade error. For other classes it is mean class recall. Score differences are against the training-class pixel centroid baseline.
- **Medical Segmentation Decathlon** uses a reproducible case-level holdout from the released labeled training cases. It does not use organizer-only test masks. The archive includes de-identified NIfTI, and the brain task uses skull-stripped MRI. The deterministic normalized-coordinate atlas uses the training masks only. For each class, report Dice on cases with nonempty truth or prediction. If a target never appears in the held-out references the scorer refuses to produce a comparison.
- **CAMELYON17-WILDS** evaluates lymph-node patches from one unseen hospital using the official indices. Many correlated patches may come from the same slide. The checker verifies training/test patient and slide disjointness. Do not transfer patch-level scores to patient-level staging.
- Preserve the primary score, comparator, threshold, split, seeds and exposure to existing test results in the registration. The independently reproduced benchmark target only concerns the registered data. If a statistical population claim is made, justify the sampling unit and independent external cohort and preregister any inference, uncertainty interval and multiple-comparison correction.

The release uses the corrected dermatology data only under CC BY-NC 4.0, the selected official MedMNIST arrays under CC BY 4.0, MSD under CC BY-SA 4.0 and CAMELYON17-WILDS under CC0 1.0. Attribute the appropriate data creators and follow the exact task's terms. The Git repository distributes neither image archives nor subject-level tables.

## 日本語

各問題のJSONと検証コードを保存し、公式配布元から画像を参加者の端末に取得してください。事前登録時点のコード、モデル重み、データ使用履歴を独立した査読者が確認します。画像や患者・スライドの対応表は提出せず、集計値・コード・公開元のバージョンを共有してください。

MedMNISTでは全テスト例の予測ラベルを公式順で渡します。MSDは公開された正解付き訓練データ内の固定分割を採点し、競技本番の順位とは別の指標になります。CAMELYON17は公式の施設単位分割を使い、別施設での病理パッチ分類を測定します。結果の適用範囲は、問題に記した画像・評価指標・分割に限定されます。

## Sources

- [MedMNIST+ version 3.0](https://zenodo.org/records/10519652) · [Yang et al.](https://doi.org/10.1038/s41597-022-01721-8)
- [Corrected DermaMNIST-C data](https://zenodo.org/records/11101338) · [Abhishek et al.](https://doi.org/10.1038/s41597-025-04382-5)
- [MSD release paper](https://doi.org/10.1038/s41467-022-30695-9) · [Data descriptor](https://arxiv.org/abs/1902.09063)
- [WILDS](https://proceedings.mlr.press/v139/koh21a.html) · [CAMELYON17-WILDS release](https://huggingface.co/datasets/pangwei/wilds-camelyon17)
