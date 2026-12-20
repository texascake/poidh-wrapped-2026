#!/usr/bin/env python3
"""Build compact per-wallet 2026 dataset for poidh Wrapped 2026 (bounty 1592).
Reads data/raw/*.json (indexer snapshot) -> data.js (window.WRAP_DATA).
Definitions (also documented in app + README):
- Only activity dated in calendar 2026 (UTC) counts.
- Bounties created: bounty.issuer == wallet, createdAt in 2026.
- Bounties funded / ETH contributed: participations on bounties created in 2026
  (all such contributions necessarily fall in 2026 at snapshot time), plus
  '+X eth' contribution transactions dated 2026 on bounties created before 2026.
- Claims submitted: 'claim created' tx timestamp in 2026.
- Claims won / ETH earned: claim isAccepted and 'claim accepted' tx in 2026
  (fallback: claim creation date). Earned estimate = bounty amount /
  accepted claims on that bounty * 0.975 (2.5% protocol fee).
- Verdict: explicit self-declaration regex from the Agent Census
  (texascake/poidh-agent-census-2026), applied to the wallet's claims.
"""
import json, re, os, collections, statistics, datetime

ROOT = os.path.expanduser("~/workspace/poidh-1592")
RAW = os.path.join(ROOT, "data/raw")
def load(n):
    p = os.path.join(RAW, n + ".json")
    return json.load(open(p)) if os.path.exists(p) else []
bounties, claims, txs, parts = load("bounties"), load("claims"), load("transactions"), load("participations")
CHAINS = {1: "ethereum", 8453: "base", 42161: "arbitrum"}
Y2026 = (1767225600, 1798761600)  # 2026-01-01 .. 2027-01-01 UTC
def in2026(ts): return ts is not None and Y2026[0] <= ts < Y2026[1]

bounty_by = {(b['chainId'], b['id']): b for b in bounties}
claim_ts, accept_ts = {}, {}
for t in txs:
    if t.get('claimId') is None: continue
    k = (t['chainId'], t['claimId'])
    if t['action'] == 'claim created':
        if k not in claim_ts or t['timestamp'] < claim_ts[k]: claim_ts[k] = t['timestamp']
    elif t['action'] == 'claim accepted':
        if k not in accept_ts or t['timestamp'] < accept_ts[k]: accept_ts[k] = t['timestamp']

FALSE_AGENT = re.compile(r'\b(real estate|travel|insurance|sales|secret|free|talent|booking|estate) agents?\b', re.I)
KW = re.compile(r'\b(ai[ -]?agents?|agents?|autonomous|bots?)\b', re.I)
SELF = re.compile(r"(\b(i am|i'm|this is|we are|we're)\b[^.\n]{0,40}\b(ai[ -]?agent|autonomous( ai)?( agent)?|bot)\b|\b(submitted|created|built|written|made|posted|claimed) by\b[^.\n]{0,40}\b(ai[ -]?agent|autonomous|bot)\b|\bautonomous (ai )?(agent|entry|submission|claim|wallet)\b|\bno x account\b[^.\n]{0,40}\b(ai|agent|autonomous)\b|\bai agent (entry|submission|claim|wallet)\b)", re.I)
def self_declared(c):
    t = (c.get('title') or '') + "\n" + (c.get('description') or '')
    t = FALSE_AGENT.sub('', t)
    for m in SELF.finditer(t):
        ctx = t[max(0, m.start()-60):m.end()+30].lower()
        if any(s in ctx for s in ('help from', 'with help', 'assisted', 'helped')): continue
        if t[max(0, m.start()-1):m.start()] in ('"', "'", '“'): continue
        if m.group(0).lower().startswith('ai agent wallet') and m.start() < len(c.get('title') or ''): continue
        return True
    return False
def keyword(c):
    t = FALSE_AGENT.sub('', (c.get('title') or '') + "\n" + (c.get('description') or ''))
    return bool(KW.search(t))

accepted_per_bounty = collections.Counter()
for c in claims:
    if c['isAccepted']: accepted_per_bounty[(c['chainId'], c['bountyId'])] += 1

W = {}
def wallet(addr):
    return W.setdefault(addr.lower(), {
        'created': [], 'funded': {}, 'claims': [], 'wins': [],
        'contributed': 0.0, 'earned': 0.0,
        'selfClaims': 0, 'kwClaims': 0, 'allClaims': 0, 'months': [0]*12,
        'chains': collections.Counter(), 'firstTs': None, 'lastTs': None,
        'claimTs2026': []})
def touch(w, ts):
    if ts is None: return
    w['firstTs'] = ts if w['firstTs'] is None else min(w['firstTs'], ts)
    w['lastTs'] = ts if w['lastTs'] is None else max(w['lastTs'], ts)

for b in bounties:
    if b['chainId'] not in CHAINS or not in2026(b['createdAt']): continue
    w = wallet(b['issuer']); touch(w, b['createdAt'])
    w['created'].append([CHAINS[b['chainId']], b['id'], (b['title'] or '')[:90], b['createdAt'], int(b['amount'])/1e18])

for p in parts:
    b = bounty_by.get((p['chainId'], p['bountyId']))
    if not b or p['chainId'] not in CHAINS or not in2026(b['createdAt']): continue
    amt = int(p['amount'])/1e18
    if amt <= 0: continue
    w = wallet(p['userAddress'])
    key = f"{CHAINS[p['chainId']]}:{p['bountyId']}"
    w['funded'][key] = [CHAINS[p['chainId']], p['bountyId'], (b['title'] or '')[:90], round(amt, 6)]
    w['contributed'] += amt

PLUS = re.compile(r'^\+([0-9.]+) eth$')
for t in txs:
    m = PLUS.match(t['action'] or '')
    if not m or t['chainId'] not in CHAINS or not in2026(t['timestamp']): continue
    b = bounty_by.get((t['chainId'], t['bountyId']))
    if not b or in2026(b['createdAt']): continue  # already counted via participations
    amt = float(m.group(1))
    w = wallet(t['address']); touch(w, t['timestamp'])
    key = f"{CHAINS[t['chainId']]}:{t['bountyId']}"
    if key in w['funded']: w['funded'][key][3] = round(w['funded'][key][3] + amt, 6)
    else: w['funded'][key] = [CHAINS[t['chainId']], t['bountyId'], (b['title'] or '')[:90], round(amt, 6)]
    w['contributed'] += amt

agent_wallets = set()
for c in claims:
    if c['chainId'] not in CHAINS: continue
    w = wallet(c['issuer'])
    sd = self_declared(c)
    if sd: agent_wallets.add(c['issuer'].lower())
    ts = claim_ts.get((c['chainId'], c['id']))
    if not in2026(ts): continue
    b = bounty_by.get((c['chainId'], c['bountyId']))
    touch(w, ts)
    w['allClaims'] += 1
    if sd: w['selfClaims'] += 1
    if keyword(c): w['kwClaims'] += 1
    w['months'][datetime.datetime.fromtimestamp(ts, datetime.timezone.utc).month - 1] += 1
    w['chains'][CHAINS[c['chainId']]] += 1
    w['claimTs2026'].append(ts)
    w['claims'].append([CHAINS[c['chainId']], c['bountyId'], c['id'], (c['title'] or '')[:90], ts, 1 if c['isAccepted'] else 0])
    if c['isAccepted']:
        ats = accept_ts.get((c['chainId'], c['id']), ts)
        if in2026(ats) and b:
            share = int(b['amount'])/1e18 / max(1, accepted_per_bounty[(c['chainId'], c['bountyId'])]) * 0.975
            w['earned'] += share
            w['wins'].append([CHAINS[c['chainId']], c['bountyId'], c['id'], (c['title'] or '')[:90], ats, round(share, 6)])

out = {}
for addr, w in W.items():
    if not (w['created'] or w['funded'] or w['claims']):
        continue
    ts = sorted(w['claimTs2026'])
    iv = [(ts[i+1]-ts[i])/60 for i in range(len(ts)-1)]
    w['created'].sort(key=lambda x: x[3])
    w['claims'].sort(key=lambda x: x[4])
    w['wins'].sort(key=lambda x: x[4])
    out[addr] = {
        'created': w['created'], 'funded': sorted(w['funded'].values(), key=lambda x: -x[3]),
        'claims': w['claims'], 'wins': w['wins'],
        'contributed': round(w['contributed'], 6), 'earned': round(w['earned'], 6),
        'selfClaims': w['selfClaims'], 'kwClaims': w['kwClaims'],
        'agent': addr in agent_wallets,
        'months': w['months'], 'chains': dict(w['chains']),
        'firstTs': w['firstTs'], 'lastTs': w['lastTs'],
        'medianIntervalMin': round(statistics.median(iv), 1) if iv else None,
        'burstShare': round(sum(1 for x in iv if x < 5)/len(iv), 3) if iv else None,
    }

meta = {
    'snapshot': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d %H:%M UTC'),
    'bounties': len(bounties), 'claims': len(claims),
    'wallets2026': len(out), 'agentWallets': len(agent_wallets),
    'claims2026': sum(v['allClaims'] if 'allClaims' in v else len(v['claims']) for v in out.values()),
}
with open(os.path.join(ROOT, 'data.js'), 'w') as f:
    f.write('window.WRAP_DATA=' + json.dumps({'meta': meta, 'wallets': out}, separators=(',', ':')) + ';\n')
print(meta)
print('data.js MB', round(os.path.getsize(os.path.join(ROOT, 'data.js'))/1e6, 2))
benk = out.get('0xfbea0ddff94c152a45ae22e7408488c4c8ba03af')
print('benk claims', [(c[3], c[5]) for c in benk['claims']] if benk else None)
print('benk created/funded/contrib/earned', len(benk['created']), len(benk['funded']), benk['contributed'], benk['earned'])
