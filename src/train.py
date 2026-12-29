"""Reproducible exploratory house-price regression; no address data exported."""
from pathlib import Path
import argparse, json, hashlib, math, sqlite3
import numpy as np
import pandas as pd
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.metrics import mean_absolute_error, root_mean_squared_error, r2_score
from sklearn.model_selection import KFold, cross_validate, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

ROOT = Path(__file__).resolve().parents[1]
FIELDS = ["Avg. Area Income", "Avg. Area House Age", "Avg. Area Number of Rooms", "Avg. Area Number of Bedrooms", "Area Population"]
KEYS = ["income","age","rooms","bedrooms","population"]
LABELS = ["Area income","House age","Rooms","Bedrooms","Area population"]
TARGET = "Price"

def clean_data(path):
    raw = pd.read_csv(path)
    required = FIELDS + [TARGET]
    missing = set(required) - set(raw.columns)
    if missing: raise ValueError(f"Missing required fields: {sorted(missing)}")
    numeric = raw[required].apply(pd.to_numeric, errors="coerce").replace([np.inf,-np.inf], np.nan)
    incomplete = numeric.isna().any(axis=1)
    nonpositive = (numeric <= 0).any(axis=1)
    inconsistent = numeric[FIELDS[3]] > numeric[FIELDS[2]]
    valid = numeric.loc[~(incomplete|nonpositive|inconsistent)].copy()
    dup = int(valid.duplicated().sum())
    clean = valid.drop_duplicates().reset_index(drop=True)
    audit = dict(raw_rows=len(raw),valid_rows=len(clean),rejected_rows=len(raw)-len(clean),
                 missing_or_non_numeric=int(incomplete.sum()),nonpositive=int(nonpositive.sum()),
                 bedrooms_exceed_rooms=int(inconsistent.sum()),duplicate_numeric_rows=dup,
                 address_present="Address" in raw.columns)
    if len(clean)<60: raise ValueError("Need at least 60 valid rows for the defined splits.")
    return clean, audit

def metrics(y,p):
    return {"mae":float(mean_absolute_error(y,p)),"rmse":float(root_mean_squared_error(y,p)),"r2":float(r2_score(y,p))}

def conformal_radius(residuals, coverage=.90):
    arr=np.sort(np.asarray(residuals,dtype=float))
    k=math.ceil((len(arr)+1)*coverage)
    if k>len(arr): raise ValueError("Calibration sample too small for target coverage")
    return float(arr[k-1])

def train(path):
    df,audit=clean_data(path)
    X=df[FIELDS]; y=df[TARGET]
    X_dev,X_test,y_dev,y_test=train_test_split(X,y,test_size=.20,random_state=42)
    X_train,X_cal,y_train,y_cal=train_test_split(X_dev,y_dev,test_size=.25,random_state=42)
    models={
      "Mean baseline":DummyRegressor(strategy="mean"),
      "Linear regression":make_pipeline(StandardScaler(),LinearRegression()),
      "Ridge regression":make_pipeline(StandardScaler(),Ridge(alpha=1.0)),
      "Random forest":RandomForestRegressor(n_estimators=250,min_samples_leaf=3,random_state=42,n_jobs=1),
      "Gradient boosting":GradientBoostingRegressor(n_estimators=100,max_depth=2,random_state=42)}
    cv=KFold(n_splits=5,shuffle=True,random_state=42)
    comparison=[]
    for name,model in models.items():
        scores=cross_validate(model,X_train,y_train,cv=cv,
              scoring={"mae":"neg_mean_absolute_error","rmse":"neg_root_mean_squared_error","r2":"r2"},error_score="raise")
        comparison.append({"name":name,"cv_mae":float(-scores["test_mae"].mean()),
                           "cv_rmse":float(-scores["test_rmse"].mean()),"cv_r2":float(scores["test_r2"].mean())})
    chosen=min((x for x in comparison if x["name"] in ("Linear regression","Ridge regression")),key=lambda x:x["cv_mae"])["name"]
    # Only transparent linear-family models are eligible for the portable estimator.
    model=models[chosen]; model.fit(X_train,y_train)
    cal_pred=model.predict(X_cal)
    radius=conformal_radius(np.abs(y_cal-cal_pred))
    pred=model.predict(X_test)
    test=metrics(y_test,pred); test["interval_coverage"]=float(np.mean(np.abs(y_test.to_numpy()-pred)<=radius))
    scaler=model.named_steps["standardscaler"]; reg=list(model.named_steps.values())[-1]
    coeff=reg.coef_/scaler.scale_
    intercept=float(reg.intercept_-np.dot(coeff,scaler.mean_))
    np.testing.assert_allclose(pred,intercept+X_test.to_numpy()@coeff,rtol=1e-10)
    # Feature domains and reference values based on training rows only.
    features=[]
    for field,key,label,c in zip(FIELDS,KEYS,LABELS,coeff):
        q=X_train[field].quantile([0,.25,.5,.75,1])
        features.append(dict(key=key,field=field,label=label,coef=float(c),minimum=float(q.loc[0]),maximum=float(q.loc[1]),median=float(q.loc[.5]),q25=float(q.loc[.25]),q75=float(q.loc[.75]),effect_iqr=float(c*(q.loc[.75]-q.loc[.25]))))
    renamed=df.rename(columns=dict(zip(FIELDS,KEYS))|{TARGET:"price"})
    with sqlite3.connect(":memory:") as conn:
        renamed.to_sql("housing",conn,index=False)
        segments=pd.read_sql_query((ROOT/"sql"/"income_segments.sql").read_text(),conn).to_dict("records")
        pd.DataFrame(segments).to_csv(ROOT/"reports"/"income_segments.csv",index=False)
    counts,edges=np.histogram(y,bins=8)
    price_bins=[{"low":float(edges[i]),"high":float(edges[i+1]),"count":int(n)} for i,n in enumerate(counts)]
    # Publish only aggregate distributions and coefficients, not customer-like addresses or individual records.
    corr=df[FIELDS+[TARGET]].corr()[TARGET].drop(TARGET)
    result=dict(schema=1,source={"file":"HousingDataset.csv","sha256":hashlib.sha256(path.read_bytes()).hexdigest(),"dataset_origin":"USA Housing training dataset; public project mirror, original redistribution terms unverified"},
       audit=audit,overview={"mean_price":float(y.mean()),"median_price":float(y.median()),"min_price":float(y.min()),"max_price":float(y.max())},
       split={"train":len(X_train),"calibration":len(X_cal),"test":len(X_test),"seed":42},
       model={"name":chosen,"intercept":intercept,"features":features,"interval_radius":radius,"target_coverage":.9},
       test=test,comparison=comparison,income_segments=segments,price_bins=price_bins,
       correlations=[{"label":l,"value":float(corr[f])} for f,l in zip(FIELDS,LABELS)])
    (ROOT/"reports"/"metrics.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    (ROOT/"assets"/"model-data.js").write_text("window.HOUSING_DATA = "+json.dumps(result,allow_nan=False)+";\n",encoding="utf-8")
    pd.DataFrame(comparison).to_csv(ROOT/"reports"/"model_comparison.csv",index=False)
    make_plot(result)
    write_report(result)
    return result

def make_plot(d):
    plt.rcParams.update({"font.family":"DejaVu Sans","axes.spines.top":False,"axes.spines.right":False,"axes.labelcolor":"#334155","xtick.color":"#475569","ytick.color":"#475569"})
    fig,ax=plt.subplots(1,2,figsize=(12,4.8),facecolor="#f8fafc")
    fig.suptitle("Housing price analytics | model evidence",fontsize=19,fontweight="bold",x=.06,ha="left")
    for a in ax: a.set_facecolor("#f8fafc")
    s=sorted(d["comparison"],key=lambda x:x["cv_mae"],reverse=True)
    ax[0].barh([x["name"] for x in s],[x["cv_mae"] for x in s],color=["#0e7490" if x["name"]==d["model"]["name"] else "#94a3b8" for x in s])
    ax[0].xaxis.set_major_formatter(FuncFormatter(lambda x,_:f"${x/1000:,.0f}k"))
    ax[0].set_title("5-fold CV MAE · lower is better",loc="left",fontweight="bold")
    seg=d["income_segments"]
    ax[1].bar([f"Q{r['income_quartile']}" for r in seg],[r["avg_price"] for r in seg],color="#0e7490")
    ax[1].yaxis.set_major_formatter(FuncFormatter(lambda x,_:f"${x/1e6:.1f}m"))
    ax[1].set_title("Mean price by area income quartile",loc="left",fontweight="bold")
    ax[1].set_xlabel("Q1 = lowest area income; Q4 = highest")
    fig.text(.06,.025,"Source: repository CSV • descriptive/educational analysis, not market valuation.",fontsize=10,color="#64748b")
    fig.tight_layout(rect=[0,.07,1,.9])
    fig.savefig(ROOT/"reports"/"analysis_summary.png",dpi=140,bbox_inches="tight")
    plt.close(fig)

def write_report(d):
    m=d["model"]; t=d["test"]; s=d["split"]; a=d["audit"]
    def money(v):return f"${v:,.0f}"
    rows="\n".join(f"| {r['name']} | {money(r['cv_mae'])} | {money(r['cv_rmse'])} | {r['cv_r2']:.3f} |" for r in sorted(d["comparison"],key=lambda r:r["cv_mae"]))
    q=d["income_segments"]; effects=sorted(m["features"],key=lambda x:abs(x["effect_iqr"]),reverse=True)
    text=f"""# Housing price analysis — reproducible results

**Scope:** {a['raw_rows']} rows in the current repository file; {a['valid_rows']} valid numeric rows. {a['rejected_rows']} rows rejected. The earlier README mentioned approximately 5,000 records, but the checked-in file contains {a['raw_rows']}. Addresses are excluded.

- Median observed price: {money(d['overview']['median_price'])}.
- Mean observed price: {money(d['overview']['mean_price'])}.
- Mean price in lowest income quartile: {money(q[0]['avg_price'])}; highest quartile: {money(q[-1]['avg_price'])}. This is a descriptive association, not a causal effect.
- Largest model-based interquartile sensitivity: {effects[0]['label']} ({money(effects[0]['effect_iqr'])} estimated change holding other features fixed).

## Model selection

Fixed seed 42 yields {s['train']} model-training, {s['calibration']} calibration and {s['test']} test rows. Candidates use the same five training-only CV folds. The portable browser model is selected on CV MAE among the two transparent linear-family candidates. Tree models and the mean baseline are benchmarks; the held-out test is not used for selection.

| Candidate | CV MAE | CV RMSE | Mean CV R² |
|---|---:|---:|---:|
{rows}

Selected model: **{m['name']}**.

## Held-out results

| Metric | Result |
|---|---:|
| MAE | {money(t['mae'])} |
| RMSE | {money(t['rmse'])} |
| R² | {t['r2']:.3f} |
| Observed interval coverage | {t['interval_coverage']:.1%} |

A symmetric split-conformal interval is calculated using the finite-sample 90% absolute-calibration-residual quantile. Its half-width is {money(m['interval_radius'])}. The nominal marginal coverage assumes the calibration and future examples are exchangeable; coverage is not a guarantee for a specific home or changed market. The test sample is only {s['test']} rows.

## Limits and responsible use

- The inputs are **area-level averages**, not exact property details. The CSV is a teaching dataset; verify original provenance and redistribution rights before distributing it.
- No dates, coordinates, actual market listings, property area, financing, condition, appraisal or local market trends are supplied.
- The estimate is an educational scenario, not a real appraisal, price recommendation, or evidence for an investment decision. Inputs beyond the observed training ranges are flagged.
- Regression coefficients describe conditional associations; they do not establish causal effects. The browser shows the same exported coefficients as Python.
- A small test sample makes performance sensitive to the split. No external-market validation has been performed.
"""
    (ROOT/"reports"/"INSIGHTS.md").write_text(text,encoding="utf-8")

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--data",type=Path,default=ROOT/"HousingDataset.csv");args=p.parse_args()
    result=train(args.data)
    print(json.dumps({"audit":result["audit"],"model":result["model"]["name"],"test":result["test"],"split":result["split"]},indent=2))
