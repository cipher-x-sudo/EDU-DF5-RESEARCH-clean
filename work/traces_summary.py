import csv, collections, sys
case = sys.argv[1] if len(sys.argv) > 1 else "scenario_wipe"
r = list(csv.DictReader(open(f'cases/{case}/analysis/traces.csv')))
c = collections.Counter()
for x in r:
    p = x['evidence_file'].replace('\\', '/').split('/')
    src = p[3] if p[0] == 'alldata' and len(p) > 3 else p[-1]   # app package for --full data, else file name
    c[(x['test_file'], src)] += int(x['count'])
print(f"{'wiped file':32} {'evidence source':36} occurrences")
for (f, e), v in sorted(c.items()): print(f"{f:32} {e:36} {v}")
