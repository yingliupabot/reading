import subprocess, os
countries = ["USA","GBR","DEU","FRA","ITA","JPN","CAN","AUS","KOR","MEX",
             "ESP","NLD","CHE","SWE","NOR","BEL","AUT","DNK","FIN","NZL"]
for c in countries:
    sid = f"{c}LOLITONOSTSAM"
    out = f"downloads/{sid}.csv"
    if os.path.exists(out):
        continue
    r = subprocess.run(["curl","-s","--max-time","30",
                        f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}","-o",out],
                       capture_output=True)
    print(c, os.path.getsize(out) if os.path.exists(out) else "FAIL")
