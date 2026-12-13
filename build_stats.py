import json,zipfile,urllib.request,io,collections,os,csv
# Register provides stable identity and explicit Wikipedia page IDs.
registry={}
for source in ('https://cricsheet.org/register/people.csv','https://raw.githubusercontent.com/cricsheet/register/master/people.csv','https://raw.githubusercontent.com/cricsheet/register/main/people.csv'):
 try:
  raw=urllib.request.urlopen(source,timeout=60).read().decode('utf-8-sig')
  rows=csv.DictReader(io.StringIO(raw))
  if 'identifier' not in (rows.fieldnames or []): raise ValueError('Invalid register CSV')
  registry={r['identifier']:r for r in rows}
  if registry: break
 except Exception as e: print('Register source unavailable:',source,e,flush=True)
print('Register identities:',len(registry),flush=True)
out={}
for fmt,slug in [('IPL','ipl')]:
 url=f'https://cricsheet.org/downloads/{slug}_json.zip'
 local=slug+'_json.zip'
 z=zipfile.ZipFile(local if os.path.exists(local) else io.BytesIO(urllib.request.urlopen(url,timeout=120).read()))
 P={}
 identities={}
 def p(n):
  return P.setdefault(n,dict(Matches=0,Innings=0,Runs=0,Highest=0,NotOuts=0,Balls=0,Centuries=0,Fifties=0,Doubles=0,Ducks=0,Fours=0,Sixes=0,BowlInnings=0,BowlBalls=0,Conceded=0,Wickets=0,Best= [0,0],BestMatch=[0,0],FourHauls=0,FiveHauls=0,TenHauls=0,Catches=0,Stumpings=0,RunOuts=0,teams=collections.Counter()))
 for f in z.namelist():
  if not f.endswith('.json'):continue
  m=json.loads(z.read(f)); info=m['info'];
  if info.get('gender')!='male':continue
  identities.update(info.get('registry',{}).get('people',{}))
  for team,ns in info.get('players',{}).items():
   for n in ns:p(n)['Matches']+=1;p(n)['teams'][team]+=1
  match=collections.defaultdict(lambda:[0,0])
  for inn in m.get('innings',[]):
   if inn.get('super_over'):continue
   bat=collections.defaultdict(lambda:[0,0,False]); bowl=collections.defaultdict(lambda:[0,0])
   for over in inn.get('overs',[]):
    for d in over['deliveries']:
     n=d['batter']; b=d['bowler']; x=d.get('extras',{}); r=d['runs']['batter']; a=p(n); q=p(b); t=bat[n];bat[d['non_striker']]; v=bowl[b];t[0]+=r;t[1]+=int('wides' not in x);a['Fours']+=int(r==4 and not d['runs'].get('non_boundary'));a['Sixes']+=int(r==6 and not d['runs'].get('non_boundary'));q['BowlBalls']+=int('wides' not in x and 'noballs' not in x);v[1]+=r+x.get('wides',0)+x.get('noballs',0)
     for w in d.get('wickets',[]):
      kind=w['kind'];bat[w['player_out']][2]=kind!='retired hurt'
      if kind in ('bowled','caught','caught and bowled','lbw','stumped','hit wicket'):v[0]+=1
      for field in w.get('fielders',[]):
       if 'name' in field and kind in ('caught','stumped','run out'):p(field['name'])[{ 'caught':'Catches','stumped':'Stumpings','run out':'RunOuts'}[kind]]+=1
      if kind=='caught and bowled':q['Catches']+=1
   for n,(r,b,o) in bat.items():
    a=p(n);a['Innings']+=1;a['Runs']+=r;a['Balls']+=b;a['Highest']=max(a['Highest'],r);a['NotOuts']+=not o;a['Centuries']+=r>=100;a['Doubles']+=r>=200;a['Fifties']+=50<=r<100;a['Ducks']+=r==0 and o
   for n,(w,r) in bowl.items():
    a=p(n);a['BowlInnings']+=1;a['Wickets']+=w;a['Conceded']+=r;a['FourHauls']+=w==4;a['FiveHauls']+=w>=5
    if a['BowlInnings']==1 or (w,-r)>(a['Best'][0],-a['Best'][1]):a['Best']=[w,r]
    match[n][0]+=w;match[n][1]+=r
  for n,(w,r) in match.items():
   a=p(n);a['TenHauls']+=w>=10
   if (w,-r)>(a['BestMatch'][0],-a['BestMatch'][1]):a['BestMatch']=[w,r]
 def div(a,b):return round(a/b,2) if b else None
 out[fmt]={}
 for n,a in P.items():
  if not a['Matches']:continue
  g=a.get; person=registry.get(identities.get(n),{}); full=person.get('name') or n; page=person.get('key_wikipedia') or person.get('wikipedia') or ''; out[fmt][n]={'fullName':full,'wiki':page,'team':a['teams'].most_common(1)[0][0],'bat':[g('Matches'),g('Innings'),g('Runs'),g('Highest'),div(g('Runs'),g('Innings')-g('NotOuts')),div(100*g('Runs'),g('Balls')),g('Centuries'),g('Fifties'),g('Fours'),g('Sixes'),g('NotOuts'),g('Balls'),g('Doubles'),g('Ducks')],'bowl':[g('BowlInnings'),g('BowlBalls'),g('Wickets'),'/'.join(map(str,g('Best'))) if g('BowlInnings') else None,div(g('Conceded'),g('Wickets')),div(6*g('Conceded'),g('BowlBalls')),div(g('BowlBalls'),g('Wickets')),g('FiveHauls'),g('Catches'),g('Stumpings'),g('RunOuts'),g('Conceded'),'/'.join(map(str,g('BestMatch'))) if g('BowlInnings') else None,g('FourHauls'),g('TenHauls')]}
 # Rank all-rounders first, then remaining batting and bowling specialists.
 pool=out[fmt]
 def runs(n): return pool[n]['bat'][2]
 def wickets(n): return pool[n]['bowl'][2]
 def matches(n): return pool[n]['bat'][0]
 # Require meaningful contributions in both disciplines.
 eligible=[n for n in pool if runs(n)>=100 and wickets(n)>=10]
 rankings=[('All-rounder',60,sorted(eligible,key=lambda n:(runs(n)+20*wickets(n),wickets(n),runs(n),n),reverse=True)),('Batsman',70,sorted(pool,key=lambda n:(runs(n),matches(n),n),reverse=True)),('Bowler',70,sorted(pool,key=lambda n:(wickets(n),matches(n),n),reverse=True))]
 selected=set()
 for role,quota,ranking in rankings:
  added=0
  for n in ranking:
   if n in selected:continue
   selected.add(n);added+=1
   pool[n]['auctionRole']=role
   if added>=quota:break
  if added!=quota:raise RuntimeError(f'{role}: only {added} of {quota} eligible players')
  print(role,added,flush=True)
 assert len(selected)==200
 out[fmt]={n:pool[n] for n in sorted(selected)}
 print(fmt,len(out[fmt]),'selected from',len(pool),'with Wikipedia identity:',sum(bool(x['wiki']) for x in out[fmt].values()),flush=True)
 with open('players.json.tmp','w') as f:json.dump(out,f)
os.replace('players.json.tmp','players.json')
