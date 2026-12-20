import csv
import statistics
import sys

for name in sys.argv[1:]:
    with open(name,encoding="utf-8") as handle:
        rows=list(csv.DictReader(handle))
    if not rows:
        print(f"{name}: aucun échantillon")
        continue
    latencies=sorted(int(row["elapsed"]) for row in rows)
    successful=sum(row["success"]=="true" for row in rows)
    started=min(int(row["timeStamp"]) for row in rows)
    ended=max(int(row["timeStamp"])+int(row["elapsed"]) for row in rows)
    interval=max(1,ended-started)/1000
    percentile=latencies[(95*len(rows)+99)//100-1]
    print(f"{name}: {successful}/{len(rows)} OK, p50={statistics.median(latencies):.1f}ms, "
          f"p95={percentile}ms, débit={len(rows)/interval:.1f}/s")
