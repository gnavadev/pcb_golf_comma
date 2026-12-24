import json, collections, os, sys

H = os.path.dirname(os.path.abspath(__file__))
N = int(sys.argv[1]) if len(sys.argv) > 1 else 6
at = lambda v: ' / '.join(
    i['description'][:62] + ' @%.2f,%.2f' % (i['pos']['x'] - 60, i['pos']['y'] - 60) for i in v['items']
)
for b in ('main', 'overlay_top', 'overlay_under'):
    d = json.load(open(f'{H}/{b}/drc.json'))
    c = collections.Counter((v['severity'], v['type']) for v in d['violations'])
    print(
        f'== {b}: unconnected',
        len(d['unconnected_items']),
        '| parity',
        len(d.get('schematic_parity', [])),
        '|',
        ', '.join(f'{n} {k[1]} ({k[0]})' for k, n in c.most_common()),
    )
    for t in sorted({k[1] for k in c if k[0] == 'error'} | {'track_dangling'}):
        for v in [v for v in d['violations'] if v['type'] == t][:N]:
            print('  ', t, '|', v['description'][:100], '|', at(v))
    for v in d['unconnected_items'][: N * 2]:
        print('   open |', at(v))
    for v in d.get('schematic_parity', [])[:N]:
        print('   parity |', v['type'], v['description'][:120], '|', at(v))
