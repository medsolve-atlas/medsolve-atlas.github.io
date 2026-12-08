#!/usr/bin/env python3
"""Local imaging benchmark scorer. Help: python imaging_metrics.py -h.

Requires NumPy. MSD also uses nibabel; CAMELYON17 uses Pillow.
Pass a local MedSolve per-problem JSON record, official data, optional locked
predictions. Prints aggregate scores only. Never modifies the registry status.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np


def ensure(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path, algorithm):
    h = hashlib.new(algorithm)
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(2**20), b""):
            h.update(block)
    return h.hexdigest()


def labels(array, k):
    arr = np.asarray(array)
    ensure(arr.ndim == 1 or arr.ndim == 2 and arr.shape[1] == 1,
           "Expected one ordered integer label per example.")
    arr = arr.reshape(-1)
    ensure(arr.size and arr.dtype.kind in "iu" and arr.min() >= 0 and arr.max() < k,
           "Invalid label code or type.")
    return arr.astype(np.int64)


def classification_scores(y, pred, k):
    y, pred = labels(y, k), labels(pred, k)
    ensure(len(y) == len(pred), "Prediction count does not match the test split.")
    cm = np.bincount(k * y + pred, minlength=k*k).reshape(k, k)
    n = cm.sum(axis=1)
    ensure((n > 0).all(), "At least one declared class has no evaluable test cases.")
    return {"balanced_accuracy": float(np.mean(cm.diagonal() / n)),
            "mean_absolute_error": float(np.mean(np.abs(y - pred))),
            "confusion_matrix": cm.tolist(), "evaluated": len(y)}


def pixel_hashes(x):
    return [hashlib.sha256(np.ascontiguousarray(v)).digest() for v in x]


def summarize_features(x):
    return x.reshape(len(x), -1)


def fit_centers(x, y, k):
    sums = np.zeros((k, int(np.prod(x.shape[1:]))))
    n = np.bincount(y, minlength=k)
    ensure((n > 0).all(), "All classes must occur in training.")
    for start in range(0, len(x), 128):
        xx = summarize_features(x[start:start+128])
        yy = y[start:start+128]
        for c in set(yy.tolist()):
            sums[c] += xx[yy == c].sum(axis=0, dtype=np.float64)
    return sums / n[:, None]


def predict_centers(x, centers):
    # Common squared length of each input cancels across classes.
    offsets = np.einsum("ij,ij->i", centers, centers)
    pred = []
    for start in range(0, len(x), 128):
        feature = summarize_features(x[start:start+128]).astype(np.float64)
        pred.extend(np.argmin(offsets - 2 * feature @ centers.T, axis=1).tolist())
    return np.asarray(pred, dtype=np.int64)


def compare(y, base, candidate, keep, k, metric):
    ensure(len(base) == len(keep) == len(y), "Inconsistent test dimensions.")
    result = {"baseline": classification_scores(y[keep], base[keep], k)}
    if candidate is not None:
        p = labels(np.load(candidate, allow_pickle=False), k)
        ensure(len(p) == len(y), "Provide predictions for every original test row.")
        scores = classification_scores(y[keep], p[keep], k)
        delta = scores[metric] - result["baseline"][metric]
        improvement = -delta if metric == "mean_absolute_error" else delta
        result.update(candidate=scores, improvement=improvement)
    return result


def medmnist(meta, data, predictions):
    ensure(digest(data, "md5") == meta["archiveMD5"], "Official archive checksum mismatch.")
    k = int(meta["classes"])
    with np.load(data, allow_pickle=False) as f:
        xs = [f[s+"_images"] for s in ("train","val","test")]
        ys = [labels(f[s+"_labels"], k) for s in ("train","val","test")]
    ensure([len(v) for v in xs] == meta["splitCounts"] == [len(v) for v in ys],
           "Published split counts disagree with the archive.")
    train, val, test = xs
    train_hash, val_hash, test_hash = map(pixel_hashes, xs)
    seen_train, seen_val = set(train_hash), set(val_hash)
    seen = seen_train | seen_val
    keep = np.asarray([h not in seen for h in test_hash])
    base = predict_centers(test, fit_centers(train, ys[0], k))
    result = compare(ys[2], base, predictions, keep, k, meta["metric"])
    result.update(removed_test_exact_duplicates=int((~keep).sum()),
                  validation_matching_train=sum(h in seen_train for h in val_hash),
                  repeated_test_pixel_arrays=len(test_hash)-len(set(test_hash)),
                  sha256=digest(data, "sha256"))
    return result


def msd_cases(root, task):
    info = json.loads((root / "dataset.json").read_text())
    case_ids = [Path(entry["label"]).name.removesuffix(".nii.gz") for entry in info["training"]]
    ensure(len(case_ids) == int(info["numTraining"]) == len(set(case_ids)) and len(case_ids) >= 5,
           "Incomplete labeled case manifest.")
    for cid in case_ids:
        ensure(cid and (root / "labelsTr" / (cid + ".nii.gz")).is_file(), "Missing reference mask.")
    case_ids.sort(key=lambda c: hashlib.sha256((task+":"+c).encode("utf-8")).hexdigest())
    n = len(case_ids)//5
    return {"test":case_ids[:n], "val":case_ids[n:2*n], "train":case_ids[2*n:]}


def regrid(arr, shape):
    # Sample the containing source voxel at each destination voxel's normalized center.
    idx = [np.minimum((np.arange(b)*2+1)*a//(2*b), a-1) for a,b in zip(arr.shape, shape)]
    return arr[np.ix_(*idx)]


def read_mask(path, k):
    import nibabel as nib
    nifti = nib.load(str(path))
    arr = np.asanyarray(nifti.dataobj)
    ensure(arr.ndim == 3 and arr.size > 0 and arr.dtype.kind in "iuf"
           and np.isfinite(arr).all() and arr.min() >= 0 and arr.max() <= k
           and (arr.dtype.kind != "f" or (arr == np.floor(arr)).all()),
           "Invalid NIfTI segmentation labels.")
    ensure(np.isfinite(nifti.affine).all(), "Invalid NIfTI transform.")
    return np.asarray(arr,dtype=np.uint8), nifti.affine


class Dice:
    def __init__(self, k):
        self.total=np.zeros(k); self.count=np.zeros(k,dtype=int); self.truth=np.zeros(k,dtype=int)

    def add(self, truth, predicted):
        ensure(truth.shape == predicted.shape, "Voxel dimensions disagree.")
        for i in range(len(self.total)):
            g,p = truth == i+1, predicted == i+1
            self.truth[i] += bool(g.any())
            union = int(g.sum() + p.sum())
            if union:
                self.total[i] += 2 * np.count_nonzero(g & p) / union
                self.count[i] += 1

    def summary(self):
        ensure((self.truth>0).all(), "At least one target is absent from all reference test cases.")
        values = self.total / self.count
        return {"macro_foreground_dice": float(values.mean()), "class_dice":values.tolist(),
                "included_case_class_pairs":self.count.tolist(),"positive_reference_cases":self.truth.tolist()}


def msd(meta, data, predictions):
    task, k = meta["datasetKey"], int(meta["foregroundClasses"])
    groups = msd_cases(data, task)
    def ref(cid):
        return read_mask(data/"labelsTr"/(cid+".nii.gz"), k)
    grid = (32, 32, 32)
    votes = np.zeros((k+1,) + grid, dtype=np.int32)
    for cid in groups["train"]:
        thumb = regrid(ref(cid)[0], grid)
        for c in range(k+1):
            votes[c] += thumb == c
    atlas = np.argmax(votes,axis=0).astype(np.uint8)
    baseline, candidate = Dice(k), Dice(k)
    for cid in groups["test"]:
        truth, affine = ref(cid)
        baseline.add(truth, regrid(atlas, truth.shape))
        if predictions is not None:
            pred, p_affine = read_mask(predictions/(cid+".nii.gz"), k)
            ensure(np.allclose(p_affine, affine, rtol=0, atol=1e-4), "Voxel-to-world maps disagree.")
            candidate.add(truth,pred)
    result = {"split_counts":{k:len(v) for k,v in groups.items()}, "baseline":baseline.summary()}
    if predictions is not None:
        result["candidate"] = candidate.summary()
        result["improvement"] = result["candidate"]["macro_foreground_dice"]-result["baseline"]["macro_foreground_dice"]
    return result


def camelyon(meta, data, predictions):
    from PIL import Image
    sums = np.zeros((2,48))
    count = np.zeros(2,dtype=int)
    test_x,test_y,test_slides=[],[],[]
    train_patients, test_patients, train_slides = set(),set(),set()
    with (data/"metadata.csv").open(newline="") as handle:
        for row in csv.DictReader(handle):
            center = int(row["center"])
            test = center == 2
            if center == 1 or not test and int(row["split"]) != 0:
                continue
            pid, node = row["patient"], row["node"]
            parts = (pid, node, row["x_coord"], row["y_coord"])
            ensure(all(v.isdigit() for v in parts),"Invalid official patch key.")
            name = f"patch_patient_{pid}_node_{node}_x_{parts[2]}_y_{parts[3]}.png"
            patch = data/"patches"/f"patient_{pid}_node_{node}"/name
            label = int(row["tumor"])
            ensure(label in (0,1), "Unexpected label.")
            with Image.open(patch) as im:
                ensure(im.size==(96,96), "Unexpected patch dimensions.")
                rgb = np.asarray(im.convert("RGB"))[32:64,32:64]
            feature = rgb.reshape(4,8,4,8,3).mean(axis=(1,3)).reshape(-1)
            if test:
                test_x.append(feature); test_y.append(label); test_slides.append(row["slide"])
                test_patients.add(pid)
            else:
                sums[label] += feature; count[label] += 1
                train_patients.add(pid); train_slides.add(row["slide"])
    ensure((count>0).all() and test_x and not train_patients.intersection(test_patients) and not train_slides.intersection(test_slides),
           "Invalid official hospital holdout or participant overlap.")
    y = np.asarray(test_y)
    base = predict_centers(np.asarray(test_x), sums/count[:,None])
    result = compare(y, base, predictions,np.ones(len(y),dtype=bool),2,meta["metric"])
    result["test_slides"] = len(set(test_slides))
    result["test_patients"] = len(test_patients)
    result["metadata_sha256"] = digest(data/"metadata.csv","sha256")
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode",choices=("medmnist","msd","split","camelyon"))
    parser.add_argument("record",type=Path,help="Official per-problem JSON from the MedSolve release")
    parser.add_argument("data",type=Path,help="Official NPZ, extracted MSD task folder, or WILDS data folder")
    parser.add_argument("--predictions",type=Path,help="Integer .npy in official test order, or MSD NIfTI folder")
    parser.add_argument("--archive",type=Path,help="Also verify the original MSD or CAMELYON17 archive")
    args=parser.parse_args()
    record=json.loads(args.record.read_text())
    meta=record["evaluation"]
    if args.archive:
        valid_digest = (args.mode in ("msd","split") and digest(args.archive,"md5")==meta["archiveMD5"]
                        or args.mode=="camelyon" and digest(args.archive,"sha256")==meta["archiveSHA256"])
        ensure(valid_digest,
               "Unexpected archive or checksum mismatch.")
    if args.mode=="split":
        ensure(meta["metric"]=="macro_foreground_dice", "Not a segmentation record.")
        out=msd_cases(args.data,meta["datasetKey"])
    elif args.mode=="msd":
        ensure(meta["metric"]=="macro_foreground_dice", "Not a segmentation record.")
        out=msd(meta,args.data,args.predictions)
    elif args.mode=="camelyon":
        ensure(meta["datasetKey"]=="camelyon17-wilds-v1.0", "Not a WILDS record.")
        out=camelyon(meta,args.data,args.predictions)
    else:
        ensure("splitCounts" in meta, "Not a MedMNIST record.")
        out=medmnist(meta,args.data,args.predictions)
    print(json.dumps(out,indent=2,allow_nan=False))


if __name__=="__main__":
    main()
