(() => {
"use strict";
const d=window.HOUSING_DATA;
const $=id=>document.getElementById(id);
if(!d){$("load-error").hidden=false;return}
const money=n=>new Intl.NumberFormat("en-US",{style:"currency",currency:"USD",maximumFractionDigits:0}).format(n);
const compact=n=>Math.abs(n)>=1e6?"$"+(n/1e6).toFixed(2)+"m":"$"+Math.round(n/1e3)+"k";
const fmt=(f,n)=>f.key==="income"?money(n):f.key==="population"?Math.round(n).toLocaleString("en-US"):Number(n).toFixed(2);
const perc=x=>(100*x).toFixed(1)+"%";
const fs=d.model.features,inputs=new Map();
function el(tag,cls,text){const e=document.createElement(tag);if(cls)e.className=cls;if(text!==undefined)e.textContent=text;return e}
function row(parent,name,value,width,style=""){
 const r=el("div","chart-row"),label=el("span","",name),track=el("div","bar-track"),bar=el("div","bar "+style),v=el("span","chart-value",value);
 bar.style.width=Math.max(0,Math.min(100,width))+"%";track.append(bar);r.append(label,track,v);parent.append(r);
}
$("count").textContent=d.audit.valid_rows.toLocaleString("en-US");
$("audit").textContent=d.audit.rejected_rows+" rows excluded";
$("median").textContent=compact(d.overview.median_price);
$("mae").textContent=compact(d.test.mae);
$("r2").textContent=d.test.r2.toFixed(3);
$("test-size").textContent=d.split.test+" unseen test rows";
$("coverage").textContent="Observed coverage: "+perc(d.test.interval_coverage)+" on "+d.split.test+" test rows; not guaranteed for each estimate.";
$("split").textContent=d.split.train+" train · "+d.split.calibration+" calibration · "+d.split.test+" test; compare with 5-fold training CV.";
const typical=fs.map(f=>Math.min(f.maximum,Math.max(f.minimum,Number(f.median.toFixed(f.key==="income"||f.key==="population"?0:2)))));
const predict=vals=>d.model.intercept+vals.reduce((sum,x,i)=>sum+fs[i].coef*x,0);
const base=predict(typical);
$("reference").textContent="Rounded training medians: "+money(base);
for(const f of fs){
 const container=el("div","field"),header=el("div","field-title"),lab=el("label","",f.label),lim=el("span","",fmt(f,f.minimum)+" – "+fmt(f,f.maximum)),controls=el("div","control");
 lab.htmlFor="field-"+f.key;header.append(lab,lim);
 const s=el("input"),n=el("input");s.type="range";n.type="number";
 s.id="slider-"+f.key;n.id="field-"+f.key;s.setAttribute("aria-label",f.label+" slider");
 const step=f.key==="income"||f.key==="population"?1:0.01;
 for(const input of [s,n]){input.min=f.minimum;input.max=f.maximum;input.step=step;input.value=typical[fs.indexOf(f)]}
 // Range inputs use the exact dataset limits; numeric input allows entry and clear validation.
 n.step="any";
 s.addEventListener("input",()=>{n.value=Math.min(f.maximum,Math.max(f.minimum,Number(Number(s.value).toFixed(f.key==="income"||f.key==="population"?0:2))));update()});
 n.addEventListener("input",()=>{s.value=n.value;update()});
 controls.append(s,n);container.append(header,controls);$("fields").append(container);inputs.set(f.key,{s,n});
}
function update(){
 let invalid=[];const vals=fs.map(f=>{const n=inputs.get(f.key).n,v=n.valueAsNumber;const bad=!Number.isFinite(v)||v<f.minimum||v>f.maximum;n.setAttribute("aria-invalid",String(bad));if(bad)invalid.push(f.label);return v});
 if(vals[3]>vals[2])invalid.push("Bedrooms cannot exceed rooms");
 if(invalid.length){$("input-error").textContent="Check training ranges and input consistency: "+invalid.join("; ")+".";
 $("prediction").textContent="—";$("interval").textContent="—";$("contributions").replaceChildren();return}
 $("input-error").textContent="";
 const p=predict(vals);
 if(p<0){$("prediction").textContent="—";$("interval").textContent="—";$("contributions").replaceChildren();$("input-error").textContent="This feature combination yields a nonphysical estimate; try values closer to typical.";return}
 $("prediction").textContent=money(p);
 $("interval").textContent=money(p-d.model.interval_radius)+" – "+money(p+d.model.interval_radius);
 const list=$("contributions");list.replaceChildren();
 const diffs=fs.map((f,i)=>({label:f.label,impact:f.coef*(vals[i]-typical[i])})).sort((a,b)=>Math.abs(b.impact)-Math.abs(a.impact));
 for(const x of diffs){const v=el("strong",x.impact>0?"positive":x.impact<0?"negative":"", (x.impact>0?"+":"")+money(x.impact));const div=el("div","contribution");div.append(el("span","",x.label),v);list.append(div)}
}
$("form").addEventListener("submit",event=>event.preventDefault());
$("reset").addEventListener("click",()=>{fs.forEach(f=>{const {s,n}=inputs.get(f.key);n.value=typical[fs.indexOf(f)];s.value=n.value});update()});
const comp=[...d.comparison].sort((a,b)=>a.cv_mae-b.cv_mae);
const compScale=Math.max(...comp.map(x=>x.cv_mae));
for(const c of comp)row($("comparison"),c.name,compact(c.cv_mae),100*c.cv_mae/compScale,c.name===d.model.name?"selected":"");
$("selection-note").textContent="Selected: "+d.model.name+". Lowest CV MAE among transparent linear candidates; trees are comparison benchmarks.";
const qscale=Math.max(...d.income_segments.map(x=>x.avg_price));
for(const x of d.income_segments)row($("quartiles"),"Q"+x.income_quartile+" · "+x.records+" records",compact(x.avg_price),100*x.avg_price/qscale,"quartile");
const q=d.income_segments;
$("quartile-note").textContent="Q4 vs Q1: "+money(q[q.length-1].avg_price-q[0].avg_price)+" difference in mean observed price.";
const hist=el("div","hist");const peak=Math.max(...d.price_bins.map(x=>x.count));
for(const b of d.price_bins){const col=el("div","hist-bin"),bar=el("div","hist-bar");bar.style.height=(b.count/peak*80)+"%";bar.title=money(b.low)+" – "+money(b.high)+": "+b.count+" records";col.append(el("span","",String(b.count)),bar);col.setAttribute("aria-label",bar.title);hist.append(col)}
const ticks=el("div","hist-labels");ticks.append(el("span","",compact(d.price_bins[0].low)),el("span","","Recorded price (USD)"),el("span","",compact(d.price_bins.at(-1).high)));$("histogram").append(hist,ticks);
for(const c of [...d.correlations].sort((a,b)=>Math.abs(b.value)-Math.abs(a.value))){const r=el("div","chart-row"),t=el("div","corr-track"),bar=el("div","corr-bar"+(c.value<0?" neg":""));bar.style.left=(c.value<0?50+50*c.value:50)+"%";bar.style.width=50*Math.abs(c.value)+"%";t.append(bar);r.append(el("span","",c.label),t,el("span","chart-value",c.value.toFixed(2)));$("correlations").append(r)}
update();
})();
