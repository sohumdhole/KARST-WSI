"""Build the self-contained scenario explorer (explorer/index.html)."""
import json, pandas as pd
s = json.load(open("explorer/surrogate.json"))
rank = pd.read_csv("results/tables/t19_option_ranking.csv").rename(columns={"Unnamed: 0": "option"})
rank = rank.rename(columns={rank.columns[0]: "option"})
html = open("explorer/template.html").read()
html = html.replace("__SURROGATE__", json.dumps(s)).replace("__RANK__", rank[["option", "robustness", "nitrate", "reliability"]].to_json(orient="records"))
for k, key in [("__R2F__", "flood_rel"), ("__R2R__", "reliability"), ("__R2N__", "nitrate")]:
    html = html.replace(k, f"{s['accuracy'][key]['r2_unseen_catchments']:.2f}")
open("explorer/index.html", "w").write(html)
print("explorer/index.html", len(html) // 1024, "KB")
