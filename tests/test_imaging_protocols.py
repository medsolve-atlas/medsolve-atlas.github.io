"""Offline QA fixtures. Requires NumPy. Optional tests use Pillow and NiBabel."""
import csv
import importlib.util
import json
import sys
from pathlib import Path
import tempfile
import unittest
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"dist"/"api"))
import imaging_metrics as metrics


class ImagingProtocolTest(unittest.TestCase):
    def test_duplicates_and_archive_integrity(self):
        with tempfile.TemporaryDirectory() as folder:
            folder=Path(folder)
            archive=folder/"release.npz"
            np.savez(archive,train_images=np.array([[1],[9]],dtype=np.uint8),train_labels=[0,1],
                     val_images=np.array([[2],[8]],dtype=np.uint8),val_labels=[0,1],
                     test_images=np.array([[1],[3],[7]],dtype=np.uint8),test_labels=[0,0,1])
            meta=dict(archiveMD5=metrics.digest(archive,"md5"),classes=2,splitCounts=[2,2,3],metric="balanced_accuracy")
            predicted=folder/"pred.npy"
            np.save(predicted,[0,0,1])
            result=metrics.medmnist(meta,archive,predicted)
            self.assertEqual(result["removed_test_exact_duplicates"],1)
            self.assertEqual(result["baseline"]["evaluated"],2)
            self.assertEqual(result["baseline"]["balanced_accuracy"],1.)
            self.assertEqual(result["improvement"],0.)
            meta["archiveMD5"]="wrong"
            with self.assertRaises(ValueError):metrics.medmnist(meta,archive,predicted)

    def test_ordinal_and_missing_class(self):
        result=metrics.classification_scores([0,1,2],[2,1,0],3)
        self.assertAlmostEqual(result["mean_absolute_error"],4/3)
        with self.assertRaises(ValueError):metrics.classification_scores([0,0],[0,1],2)
        with self.assertRaises(ValueError):metrics.classification_scores([0,1],[0,2],2)

    def test_double_empty_masks_and_false_positive(self):
        dice=metrics.Dice(1)
        g=np.array([0,0]);pos=np.array([1,0])
        dice.add(g,g);dice.add(g,pos);dice.add(pos,pos)
        out=dice.summary()
        self.assertEqual(out["macro_foreground_dice"],0.5)
        self.assertEqual(out["included_case_class_pairs"],[2])
        self.assertEqual(out["positive_reference_cases"],[1])

    @unittest.skipUnless(importlib.util.find_spec("nibabel"),"requires nibabel")
    def test_grid_alignment_and_case_split(self):
        import nibabel as nib
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);(root/"labelsTr").mkdir();pred=root/"pred";pred.mkdir()
            entries=[]
            for n in range(10):
                name=f"test_{n:03}.nii.gz"
                arr=np.zeros((3,4,5),dtype=np.uint8);arr[:,1:3,:]=1
                im=nib.Nifti1Image(arr,np.eye(4))
                nib.save(im,root/"labelsTr"/name);nib.save(im,pred/name)
                entries.append({"label":"./labelsTr/"+name})
            (root/"dataset.json").write_text(json.dumps({"training":entries,"numTraining":10}))
            meta=dict(datasetKey="Fixture",foregroundClasses=1)
            splits=metrics.msd_cases(root,"Fixture")
            self.assertEqual([len(splits[k]) for k in ("train","val","test")],[6,2,2])
            self.assertFalse(set(splits["train"]) & set(splits["test"]))
            out=metrics.msd(meta,root,pred)
            self.assertEqual(out["candidate"]["macro_foreground_dice"],1.)
            im=nib.Nifti1Image(arr,np.diag([2,2,2,1]))
            nib.save(im,pred/(splits["test"][0]+".nii.gz"))
            with self.assertRaises(ValueError):metrics.msd(meta,root,pred)

    @unittest.skipUnless(importlib.util.find_spec("PIL"),"requires pillow")
    def test_hospital_holdout(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);rows=[]
            for i,(center,label) in enumerate([(4,0),(4,1),(1,0),(2,0),(2,1)]):
                pid=f"{i:03}";name=f"patch_patient_{pid}_node_0_x_0_y_0.png"
                parent=root/"patches"/f"patient_{pid}_node_0";parent.mkdir(parents=True)
                Image.new("RGB",(96,96),(255*label,)*3).save(parent/name)
                rows.append(dict(center=center,tumor=label,split=0,patient=pid,node="0",slide=str(i),
                                 x_coord="0",y_coord="0"))
            with (root/"metadata.csv").open("w",newline="") as f:
                w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
            out=metrics.camelyon({"metric":"balanced_accuracy"},root,None)
            self.assertEqual(out["test_patients"],2)
            self.assertEqual(out["baseline"]["balanced_accuracy"],1.)


if __name__=="__main__":
    unittest.main()
