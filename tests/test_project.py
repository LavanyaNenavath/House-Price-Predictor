import json
import math
import tempfile
import unittest
from pathlib import Path
import pandas as pd
from src.train import FIELDS, TARGET, clean_data, conformal_radius

ROOT=Path(__file__).resolve().parents[1]

class ProjectTests(unittest.TestCase):
    def test_conformal_quantile(self):
        self.assertEqual(conformal_radius(range(1, 21), .9), 19)
        with self.assertRaises(ValueError):
            conformal_radius([1, 2], .9)

    def test_quality_rules(self):
        rows=[]
        for i in range(60):
            rows.append([50000+i, 5, 6, 3, 20000, 500000+i])
        rows.extend([rows[0], [None,5,6,3,20000,500000], [50000,5,6,7,20000,500000], [50000,5,6,3,-1,500000]])
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"test.csv"
            pd.DataFrame(rows,columns=FIELDS+[TARGET]).to_csv(p,index=False)
            clean,audit=clean_data(p)
        self.assertEqual(len(clean),60)
        self.assertEqual(audit["rejected_rows"],4)
        self.assertEqual(audit["duplicate_numeric_rows"],1)
        self.assertEqual(audit["bedrooms_exceed_rooms"],1)

    def test_exports(self):
        result=json.loads((ROOT/"reports/metrics.json").read_text())
        js=(ROOT/"assets/model-data.js").read_text().strip()
        self.assertEqual(result,json.loads(js.removeprefix("window.HOUSING_DATA = ").removesuffix(";")))
        self.assertEqual(sum(result["split"][k] for k in ("train","calibration","test")),result["audit"]["valid_rows"])
        self.assertEqual(sum(q["records"] for q in result["income_segments"]), result["audit"]["valid_rows"])
        self.assertEqual(sum(q["count"] for q in result["price_bins"]), result["audit"]["valid_rows"])
        m=result["model"]
        prediction=m["intercept"]+sum(f["coef"]*f["median"] for f in m["features"])
        self.assertTrue(math.isfinite(prediction) and prediction>0)
        self.assertNotIn("Address",js)
        self.assertTrue(0<=result["test"]["interval_coverage"]<=1)

if __name__=="__main__": unittest.main()
