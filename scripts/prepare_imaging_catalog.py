"""Rebuild the released imaging problems offline from curated public source metadata."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = json.loads((Path(__file__).with_name("imaging_sources.json")).read_text())
CHECKED = "2026-12-09"
MED = "https://zenodo.org/records/10519652"
MED_INFO = "https://github.com/MedMNIST/MedMNIST/blob/3bb56be69bca38e5f105b21e4d6482b91354d3a4/medmnist/info.py"
MSD_INFO = "https://github.com/Project-MONAI/MONAI/blob/718e4befda6262aed0f1e2d41985b0a7edd8b011/monai/apps/datasets.py"
MED_DOI = "10.1038/s41597-022-01721-8"
MSD_DOI = "10.1038/s41467-022-30695-9"
DERMA_DOI = "10.1038/s41597-025-04382-5"
SCORER = "api/imaging_metrics.py"


def bi(ja, en):
    return {"ja": ja, "en": en}


def source(title, url):
    return {"title": title, "url": url}


def paper(title, doi):
    return dict(source(title, "https://doi.org/" + doi), doi=doi)


# A row contains a distinct imaging endpoint. Alternative resolutions, organ views, disease
# sublabels, baseline families and repeated archive versions do not produce extra questions.
CLASSIFICATION = [
    ("octmnist", "低解像度の網膜OCTで浮腫・新生血管・ドルーゼンを識別できるか", "Distinguishing edema, neovascularization and drusen on low-resolution retinal OCT",
     "黄斑疾患", "Macular disease", "脈絡膜新生血管・糖尿病黄斑浮腫・ドルーゼン・正常の4分類", "four OCT labels covering neovascularization, diabetic macular edema, drusen and normal",
     "MedMNISTは原資料の検証セットをテストに転用した。1回の撮像から複数の断層像を得られるため、画像数は患者数ではない。", "The upstream validation set became the MedMNIST test set. Multiple B-scans can come from one acquisition. The number of images does not establish the number of patients."),
    ("retinamnist", "糖尿病網膜症の重症度を何段階の誤差で推定できるか", "Estimating ordinal diabetic retinopathy grade from fundus thumbnails",
     "糖尿病網膜症", "Diabetic retinopathy", "0–4の順序付き重症度", "ordered grades zero through four",
     "DeepDRiDの検証用画像がテストセット。左右眼や同一眼の別画像が独立であるとは仮定しない。", "The DeepDRiD validation images serve as test data. Fellow eyes and repeated photographs need not be independent."),
    ("breastmnist", "乳房超音波の縮小画像から悪性ラベルをどこまで区別できるか", "Separating malignant-labeled breast ultrasound images from the pooled comparison group",
     "乳がん", "Breast cancer", "悪性（コード0）と正常・良性（コード1）", "malignant (code 0) versus normal or benign (code 1)",
     "原データの正常・良性が一群に統合される。悪性は数値0であり、公開テスト画像は同じ資料由来。", "The release merges normal and benign into one class. Malignancy has label zero. The test is drawn from the same collection."),
    ("bloodmnist", "血液塗抹像で出現頻度の低い細胞形態も識別できるか", "Recognizing peripheral blood cell morphologies across imbalanced classes",
     "血液形態学", "Hematology", "正常末梢血の8細胞形態", "eight peripheral blood cell morphologies",
     "健康な提供者の細胞画像を分類する。細胞分類の成績から血液疾患の検出精度は推定できない。", "The data contain morphology labels from healthy donors. Cell classification does not measure detection of a hematological disease."),
    ("tissuemnist", "腎皮質の細胞像は8つの細胞区分をどこまで保つか", "Recognizing eight kidney cortex cell categories in projected microscopy crops",
     "腎組織学", "Renal histology", "8種類の腎皮質細胞区分", "eight renal cortex cell categories",
     "元のBBBC051は3標本から細胞を切り出した。多数の細胞を判別しても、未見の提供者への精度を示す設計ではない。", "BBBC051 supplies cells from three source specimens. A large number of cell crops does not demonstrate transfer to a new donor."),
    ("organmnist3d", "腹部CTの3次元切り出しから11器官を同定できるか", "Identifying eleven anatomical structures in volumetric CT crops",
     "画像解剖学", "Imaging anatomy", "左右を区別する11器官", "eleven organ categories including laterality",
     "LiTSの撮像を115件の学習、16件の検証、70件のテストに分けた3次元切り出し。2次元の3断面版と同じ撮像を共有するため、併用しない。", "The 3D crops derive from 115 training, 16 validation and 70 test LiTS CT scans. The three 2D views share scans with this release and are excluded as training sources."),
    ("nodulemnist3d", "肺結節CTで読影者の高・低悪性度評価を識別できるか", "Distinguishing high versus low radiologist suspicion on lung nodule CT crops",
     "肺結節", "Pulmonary nodules", "読影評価1–2対4–5（3は除外）", "low suspicion scores 1–2 versus high scores 4–5, excluding 3",
     "LIDC-IDRIの読影評価を二値化した対象。病理診断による良悪性を評価したものではない。", "The labels binarize LIDC-IDRI malignancy suspicion scores. Pathology-confirmed cancer is a different outcome."),
    ("adrenalmnist3d", "副腎の3次元形状のみから過形成ラベルを識別できるか", "Recognizing the adrenal hyperplasia label using shape masks alone",
     "副腎過形成", "Adrenal hyperplasia", "公開された正常・過形成ラベル", "the published normal and hyperplasia labels",
     "左右副腎の形状を患者単位で分割した同一施設の資料。元CTは配布されず、利用するのはマスクのみ。", "The single-center release partitions paired adrenal glands by patient and provides shapes rather than source CT scans."),
    ("fracturemnist3d", "肋骨CTで隆起・非転位・転位骨折を識別できるか", "Distinguishing buckle, nondisplaced and displaced rib fractures in CT crops",
     "肋骨骨折", "Rib fractures", "RibFracの3つの骨折形態", "three RibFrac fracture categories",
     "位置が既知の骨折を切り出した資料で、分節骨折は対象外。分類精度から骨折を発見する精度は推定できない。", "RibFrac crops center on already localized fractures and omit segmental fractures. This endpoint measures classification of known sites."),
    ("vesselmnist3d", "局所血管の3次元形状から脳動脈瘤を識別できるか", "Recognizing aneurysm segments in localized vascular shape masks",
     "脳動脈瘤", "Intracranial aneurysm", "血管片と動脈瘤片", "vessel segments versus aneurysm segments",
     "IntrAの血管メッシュを局所ボクセルに変換したもので、同じ血管樹から複数片が得られる。全頭部画像を扱わない。", "The arrays are voxelized local segments of IntrA vessel meshes. Multiple segments can come from one vascular tree."),
    ("synapsemnist3d", "ラットの電子顕微鏡像で興奮性・抑制性シナプスを区別できるか", "Distinguishing excitatory and inhibitory synapses in rat electron microscopy",
     "基礎神経科学", "Basic neuroscience", "興奮性・抑制性シナプス", "excitatory and inhibitory synapses",
     "1匹のラットの電子顕微鏡体積内の錐体細胞で注釈されたシナプス。分割の単位は別個体や別生物種ではない。", "The annotated synapses come from a pyramidal neuron within one rat microscopy volume. The split tests neither new animals nor new species."),
    ("dermacorrected", "同じ病変の画像を分離した条件で皮膚病変を分類できるか", "Classifying dermoscopic lesions on the corrected lesion-disjoint split",
     "色素性皮膚病変", "Pigmented skin lesions", "7種類の皮膚病変ラベル", "seven dermoscopic lesion classes",
     "公開元が元のDermaMNISTで同じ病変の分割越境を検出し、DermaMNIST-Cで対処した。同一患者や別施設への一般化は確立しない。", "A dataset audit documented shared lesions across the original splits and released DermaMNIST-C. Lesion grouping alone does not establish transfer across patients or centers."),
]
SEGMENTATION = [
    ("Task01_BrainTumour","脳腫瘍MRIで浮腫・造影部・非造影部を区分できるか","Delineating edema, enhancing and nonenhancing brain tumor subregions","神経膠腫","Glioma","頭蓋除去済みの4系列MRIにおける3つの腫瘍関連ラベル","three tumor-associated labels in skull-stripped four-sequence MRI",3),
    ("Task02_Heart","心臓MRIにおける左房の輪郭を推定できるか","Delineating the left atrium on cardiac MRI","心臓画像","Cardiac anatomy","心臓MRIの左房","the left atrium in cardiac MRI",1),
    ("Task03_Liver","造影CTで肝実質と肝腫瘍を別々に描出できるか","Separating liver parenchyma and hepatic tumors on contrast CT","肝腫瘍","Liver tumors","腹部CTの肝臓・腫瘍ラベル","liver and tumor labels in abdominal CT",2),
    ("Task05_Prostate","多系列MRIで前立腺の領域境界を推定できるか","Distinguishing prostate zones on multiparametric MRI","前立腺画像","Prostate imaging","T2・ADCのMRIにおける2つの前立腺領域","two prostate zones using T2-weighted MRI and ADC",2),
    ("Task06_Lung","胸部CTの注釈範囲で肺原発腫瘍を描出できるか","Delineating annotated primary lung tumor tissue on thoracic CT","非小細胞肺がん","Non-small-cell lung cancer","術前胸部CTの肺腫瘍注釈","annotated lung tumor tissue on preoperative chest CT",1),
    ("Task07_Pancreas","CTで膵臓と膵腫瘤の境界を区別できるか","Distinguishing pancreatic parenchyma from masses on CT","膵腫瘤","Pancreatic masses","CT上の膵臓と腫瘤（嚢胞を含みうる）","pancreas and mass labels, which may include cysts",2),
    ("Task08_HepaticVessel","肝臓CTで血管と腫瘍を区分できるか","Distinguishing intrahepatic vessels and tumors on liver CT","肝血管・肝腫瘍","Hepatic vessels and tumors","門脈相CTの肝血管・腫瘍","hepatic vessel and tumor labels in portal-venous CT",2),
    ("Task09_Spleen","腹部CTで脾臓の輪郭を再現できるか","Recovering splenic contours on abdominal CT","脾臓画像","Splenic anatomy","腹部CTの脾臓","spleen contours in abdominal CT",1),
    ("Task10_Colon","腹部CTで結腸がん原発巣の輪郭を推定できるか","Delineating primary colon tumors on abdominal CT","結腸がん","Colon cancer","CT上の結腸がん原発巣","primary colon tumor labels on CT",1),
]


def base(i, title, disease, field):
    return dict(id=f"MS-I{i}", type="B", origin="benchmark", status="OPEN", difficulty="advanced",
                title=title, disease=disease, field=field, checked=CHECKED, history=[], verificationCode=SCORER)


def classification(i, row):
    key, ja, en, dj, de, yj, ye, kj, ke = row
    meta = MANIFEST["MedMNIST"][key]
    title = meta["name"]
    order = key == "retinamnist"
    p = base(i,bi(ja,en),bi(dj,de),bi("医用画像分類","Biomedical image classification"))
    counts = "/".join(map(str, meta["counts"]))
    p.update(background=bi(f"{title}は低解像度で{yj}を調べるための公開資料。",f"{title} is an existing low-resolution benchmark for {ye}."),
             definition=bi(f"{title}の28画素（3次元は1辺28）の配布版のみを使用。参加者の分類器と学習画像のクラス平均に最も近いラベルを返す基準法を、公式テストの同一例で比較する。",
                           f"Using only the 28-pixel release of {title} (28 per axis for volumes), compare a submitted classifier with a training-set nearest-class-centroid rule on the same official test examples."),
             assumptions=bi(f"学習/検証/テストは {counts} 例。外部事前学習とテストを使った調整は禁止。各分割間の同一画素ハッシュを調べ、重複は件数を報告し評価対象から除く。",f"Train/validation/test contain {counts} examples. Exclude external pretraining and test-driven tuning. Audit exact pixel duplicates across splits, report counts and omit contaminated test examples."),
             known=bi(kj,ke),gap=bi("この比較条件で候補法が基準法を上回るかを測定する。学術的な新規性や臨床性能を主張する条件にはならない。","The open entry asks for a reproducible comparison on this split. The outcome concerns benchmark performance only."),
             criteria=bi("事前登録後、同じ評価例で平均絶対誤差を基準より0.10段階以上下げ、独立の実行者が同じ予測・集計を再現する。" if order else "事前登録後、同じ評価例でクラス別再現率の平均が基準を0.02以上上回り、独立の実行者が同じ予測・集計を再現する。",
                         "After preregistration, reduce mean absolute grade error by at least 0.10 and obtain an independent rerun of predictions and scores." if order else "After preregistration, improve mean per-class recall by at least 0.02 on the same evaluable items. An independent reviewer must reproduce predictions and scores."),
             metrics=bi("0–4のグレードの平均絶対誤差、混同行列、重複除外数。" if order else "全クラスの再現率の算術平均、混同行列、重複除外数。各クラスに評価例が必要。","Mean absolute grade error on 0–4, confusion matrix and excluded duplicate count." if order else "Unweighted mean recall over all classes, confusion matrix and excluded duplicate count. Every class needs test support."),
             formula=r"E=\frac{1}{n}\sum_{i=1}^{n}|y_i-\hat{y}_i|" if order else r"B=\frac{1}{K}\sum_{k=1}^{K}\frac{C_{kk}}{\sum_j C_{kj}}",
             verification=bi("配布物のハッシュと手法・乱数種を固定する。公式順序の予測のみをローカルで照合し、共有は集計のみ。標本・個体識別子がない場合は例単位の記述結果に限る。外部集団への主張には別資料が必要。",
                             "Pin the archive digest, method and seeds. Replay predictions in official row order locally and share aggregate scores. Without specimen or subject groups report descriptive item-level performance. A population-level claim requires separate data."),
             importance=bi(f"{yj}の判別が単純な画素基準でどこまで説明できるか定量化する。",f"Measures how much discrimination of {ye} is gained beyond a simple pixel baseline."),
             datasets=[{"name":f"{title} (28) · {meta['licence']} · MD5 {meta['md5']}","url":meta["url"]}],
             sources=[paper("Yang et al. · MedMNIST v2", MED_DOI),source("MedMNIST+ v3.0 · official data release",MED),source("MedMNIST distribution metadata and per-dataset terms",MED_INFO)],
             evaluation={"datasetKey":key,"size":28,"classes":meta["classes"],"licence":meta["licence"],"archiveMD5":meta["md5"],"splitCounts":meta["counts"],"metric":"mean_absolute_error" if order else "balanced_accuracy"})
    if key=="dermacorrected":
        p["sources"] += [paper("Abhishek et al. · Investigating the Quality of DermaMNIST and Fitzpatrick17k Dermatological Image Datasets",DERMA_DOI),source("Corrected partition, license and checksum","https://zenodo.org/records/11101338")]
        p['assumptions']['ja'] += " DermaMNIST-Cの病変単位の分割を使う。非商用、帰属表示が条件。"
        p['assumptions']['en'] += " Use the corrected lesion-level partition, with attribution and noncommercial use."
    else:
        p['assumptions']['ja'] += " 帰属表示を行う。"
        p['assumptions']['en'] += " Attribute the data creators."
    return p


def segmentation(i,row):
    key,ja,en,dj,de,yj,ye,k=row
    meta=MANIFEST["MSD"][key]
    p=base(i,bi(ja,en),bi(dj,de),bi("医用画像セグメンテーション","Medical image segmentation"))
    p.update(background=bi(f"Medical Segmentation Decathlonは{yj}の匿名化済み画像と訓練用輪郭を公開した。",f"The Medical Segmentation Decathlon supplies de-identified scans and labeled training cases for {ye}."),
             definition=bi(f"{key}のラベル付き全症例から固定分割を作り、{yj}を推定する。画像を使う候補法と、学習マスクを32³の相対座標で多数決した位置のみのアトラスを比較する。",
                           f"Predict {ye} on a frozen partition of all labeled cases in {key}. Compare the submitted method to a position-only majority atlas built from training masks on a normalized 32-cubed grid."),
             assumptions=bi("公開された匿名化済みNIfTIだけを各自の端末で使用し、CC BY-SA 4.0の帰属・継承条件に従う。外部モデル・追加画像を使わない。重複、同一人物の再撮像を点検し、独立性が不明なら症例単位の記述に限る。",
                            "Use only the released de-identified NIfTI locally under CC BY-SA 4.0 attribution/share-alike terms. Exclude external weights and extra images. Audit repeated scans and duplicate cases. When patient independence is unknown, report case-level descriptive performance only."),
             known=bi("元の競技は訓練画像と正解を公開したが、公式テストの正解は競技側が保持する。既報の順位との直接比較には使わない。","The challenge released labeled training cases but withheld official test masks. Scores on this local holdout are not the original leaderboard scores."),
             gap=bi("ラベル付き公開部を患者情報なしで再解析し、この条件で輪郭が画像情報からどれだけ改善するかを問う。","Quantify the gain from image content over anatomy represented by relative coordinates on the registered holdout."),
             criteria=bi("未使用テストにおける全前景クラス平均Diceを位置アトラスより0.02以上改善し、各クラスの値と件数を開示。事前登録と独立再実行を要する。別施設検証はこの判定の対象外。","Preregister and improve foreground macro Dice by at least 0.02 over the positional atlas. Report every class score and support, with an independent rerun. The decision applies only to this internal holdout."),
             metrics=bi("クラスごとに真値・予測の一方以上が存在する症例のDiceを平均し、両方空の組は除外する。全前景クラスを等重みとし、評価不能なクラスがあれば未判定。","For each class average case Dice over cases with nonempty prediction or reference. Omit double-empty pairs. Weight foreground classes equally and declare the comparison unevaluable if any class lacks support."),
             formula=r"D_k=\operatorname{mean}_{i:\,|P_{ik}|+|G_{ik}|>0}\frac{2|P_{ik}\cap G_{ik}|}{|P_{ik}|+|G_{ik}|}",
             verification=bi("公式dataset.jsonの全訓練IDをSHA-256(task:ID)で整列し、先頭1/5をテスト、次の1/5を検証、残りを学習とする（端数切捨て）。実行コードは予測の欠落、ラベル範囲、座標変換も照合する。",
                             "Order all labeled case IDs in dataset.json by SHA-256(task:ID). Assign floor(n/5) to test, the next floor(n/5) to validation and the rest to training. The scorer checks complete predictions, allowed labels and voxel-to-world alignment."),
             importance=bi(f"{yj}の重なりを位置の事前分布だけで得られる成績と比較できる。",f"Separates the gain in delineating {ye} from what a position prior can recover."),
             datasets=[{"name":f"MSD {key} · CC BY-SA 4.0 · MD5 {meta['md5']}","url":meta["url"]}],
             sources=[paper("Antonelli et al. · The Medical Segmentation Decathlon",MSD_DOI),paper("Simpson et al. · A large annotated medical image dataset for the development and evaluation of segmentation algorithms","10.48550/arXiv.1902.09063"),source("MONAI · archive URLs and checksums",MSD_INFO)],
             evaluation={"datasetKey":key,"foregroundClasses":k,"licence":"CC BY-SA 4.0","archiveMD5":meta["md5"],"metric":"macro_foreground_dice"})
    return p


def camelyon():
    p=base(1040,bi("別の病院のリンパ節標本でも乳がん転移巣のパッチを識別できるか","Recognizing metastatic tissue in lymph-node patches from a held-out hospital"),bi("乳がんリンパ節転移","Breast cancer nodal metastasis"),bi("デジタル病理","Digital pathology"))
    p.update(background=bi("CAMELYON17-WILDSはオランダ5施設のリンパ節病理画像から作ったパッチの分類課題である。","CAMELYON17-WILDS provides lymph-node histology patches from five Dutch hospitals."),
             definition=bi("96×96のパッチの中央32×32に腫瘍組織があるか判定する。公式trainで学習し、施設1を検証、施設2を未使用テストに固定する（配布コードの0始まり番号）。中央領域を4×4区画に分けた各RGB平均による最近傍クラス重心と比較する。",
                           "Predict whether the central 32×32 region of each 96×96 patch contains tumor. Use official training rows, zero-indexed hospital 1 for validation and hospital 2 for final testing. Compare to nearest class centroids using mean RGB in a 4×4 grid of central-region blocks."),
             assumptions=bi("v1.0のラベル付きパッチとofficial分割のみを使う。外部学習、混合分割、テスト施設での適応は禁止。個人やスライドの対応表、画像を提出しない。","Use only labeled v1.0 patches with the official split. Exclude external pretraining, mixed-to-test and adaptation to the test hospital. Share neither linked subject/slide tables nor images."),
             known=bi("公開者は少数スライドから多数の関連パッチを切り出し、異なる病院への分布変化を評価する設計を提供した。","The WILDS authors define a hospital-level domain shift with many correlated patches from a small number of slides."),
             gap=bi("単純な色特徴よりも、未見施設で良い組織判別が得られるかを検証する。","Test whether a locked method improves beyond the color-feature baseline at the held-out site."),
             criteria=bi("事前登録した単一の手法が未使用施設の平均クラス再現率を基準より0.02以上改善し、第三者が再現。判定は施設2のパッチ分類まで。","Preregister one method, improve balanced accuracy by at least 0.02 on hospital 2, and obtain an independent reproduction. The comparison concerns patch labels at this hospital."),
             metrics=bi("2クラスの再現率の平均、混同行列、評価パッチ数・スライド数。同じスライドのパッチを独立標本とした推測は禁止。","Balanced accuracy over both classes, confusion matrix, evaluated patches and slides. Avoid inference treating same-slide patches as independent."),
             formula=r"B=\frac{1}{2}\left(\frac{TP}{TP+FN}+\frac{TN}{TN+FP}\right)",
             verification=bi("公式metadata.csv順のテスト予測をローカルで採点する。アーカイブSHA-256を照合し、スライド・患者が学習とテストをまたがないことを確認する。","Score predictions in the order of test rows in the official metadata.csv. Verify the archive SHA-256 and audit training/test slide and patient disjointness."),
             importance=bi("施設間で染色条件が変わる病理において、公開資料だけで外部施設の評価ができる。","A site-held-out assessment quantifies transfer under staining and acquisition differences."),
             datasets=[{"name":"CAMELYON17-WILDS v1.0 · labeled patches · CC0 1.0","url":"https://huggingface.co/datasets/pangwei/wilds-camelyon17/tree/2ed40cf44d4e63de0e89f756e5ef95108127c1df"}],
             sources=[source("Koh et al. · WILDS: A Benchmark of in-the-Wild Distribution Shifts","https://proceedings.mlr.press/v139/koh21a.html"),
                      source("WILDS · official split, labels and license","https://github.com/p-lambda/wilds/blob/b2c6f9e9b96518f3fcaa0bf0219c6241c9cbf6de/wilds/datasets/camelyon17_dataset.py"),
                      source("CAMELYON17 · original challenge data description","https://camelyon17.grand-challenge.org/Data/")],
             evaluation={"datasetKey":"camelyon17-wilds-v1.0","licence":"CC0 1.0","archiveSHA256":"9895fa1f425cf4bc3454ca48dc18bd0a861c893d22df2b80cbd0d0e6d9cfe0b0","metric":"balanced_accuracy"})
    return p


def main():
    rows=[classification(i,row) for i,row in enumerate(CLASSIFICATION,1001)]
    rows.extend(segmentation(i,row) for i,row in enumerate(SEGMENTATION,1020))
    rows.append(camelyon())
    (ROOT/"catalog"/"imaging_public_benchmarks.json").write_text(json.dumps(rows,ensure_ascii=False,indent=2)+"\n")
    print(f"Prepared {len(rows)} independently addressable imaging benchmarks.")


if __name__ == "__main__":
    main()
