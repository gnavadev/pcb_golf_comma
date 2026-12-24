import json, collections, os

H = os.path.dirname(os.path.abspath(__file__))
for b in ('main', 'overlay_top', 'overlay_under'):
    d = json.load(open(f'{H}/{b}/erc.json'))
    v = [(s['path'], x) for s in d['sheets'] for x in s['violations']]
    print('ERC', b, dict(collections.Counter(f'{x["type"]} ({x["severity"]})' for _, x in v)) or 'clean')
    for p, x in v[:12]:
        print('   ', x['type'], p, x['description'][:90], [i['description'][:70] for i in x['items']][:2])
