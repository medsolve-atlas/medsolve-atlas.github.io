"""Synthetic unit fixtures for the shared audit protocol, never catalog evidence."""
import csv
import gzip
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT=Path(__file__).resolve().parents[1]
SCRIPT=ROOT / "dist/docs/check-biobank.py"
spec=importlib.util.spec_from_file_location("biobank", SCRIPT)
bb=importlib.util.module_from_spec(spec)
spec.loader.exec_module(bb)


def row(chrom,pos,beta,p,ref="A",alt="C"):
    return {"CHR":str(chrom),"POS":str(pos),"BETA":str(beta),"p.value":str(p),
            "Allele1":ref,"Allele2":alt,"AF_Allele2":"0.45","imputationInfo":"0.98"}


class Replication(unittest.TestCase):
    def test_coding_cutoffs_and_holm(self):
        japan=[row(1,10,1,.02),row(1,9,1,.02),row(1,11,1,0,"A","T"),
               row(2,1,-1,.001),row(3,5,1,.05),row(4,2,1,.02),row(23,1,1,.02),
               dict(row(5,1,1,.01),imputationInfo="0.5"),dict(row(6,1,1,.01),AF_Allele2="0.999"),
               row(7,2,0,.001),row(8,1,1,float("nan"))]
        europe=[row(1,9,1,.002),row(2,1,1,.0001),row(3,5,1,.003),row(4,2,1,.0001,"C","A")]
        result=bb.audit(bb.select(japan),europe)
        self.assertEqual((result["selected"], result["matched"], result["replicated"]), (4,3,1))
        self.assertAlmostEqual(result["chromosomes"][0]["adjusted_p"],.042)
        self.assertAlmostEqual(result["chromosomes"][2]["adjusted_p"],.06)
        self.assertFalse(result["chromosomes"][1]["replicated"])
        self.assertEqual(result, bb.audit(bb.select(reversed(japan)),reversed(europe)))

    def test_ambiguous_duplicate(self):
        sample=row(1,10,1,.001)
        with self.assertRaises(ValueError):
            bb.audit(bb.select([sample]),[sample,sample])

    def test_real_entry_point(self):
        with tempfile.TemporaryDirectory() as folder:
            paths=[]
            for population in ("BBJ","EUR"):
                path=Path(folder) / f"hum0197.v3.{population}.Fixture.v1.zip"
                paths.append(str(path))
                sample=row(1,23,.1,.0005)
                text=io.StringIO()
                writer=csv.DictWriter(text,fieldnames=list(sample),delimiter="\t")
                writer.writeheader()
                writer.writerow(sample)
                with zipfile.ZipFile(path,"w") as archive:
                    archive.writestr("GWASsummary_fixture.auto.txt.gz",gzip.compress(text.getvalue().encode()))
            output=subprocess.check_output([sys.executable,str(SCRIPT),"Fixture",*paths])
            record=json.loads(output)
            self.assertEqual(record["replicated"],1)
            self.assertEqual(len(record["discovery_sha256"]),64)
            self.assertEqual(len(record["chromosomes"]),22)
            self.assertNotEqual(subprocess.run([sys.executable,str(SCRIPT),"Fixture",*paths[::-1]],capture_output=True).returncode,0)


if __name__ == "__main__":
    unittest.main()
