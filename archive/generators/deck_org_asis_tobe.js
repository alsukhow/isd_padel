const P = require('pptxgenjs');
const p = new P(); p.layout = 'LAYOUT_WIDE';
const NAVY='16233A', DEEP='1F3864', TEAL='0E7C7B', AMB='E08A2E', GRN='0A7D3F', RED='B3261E',
      GREY='6B7280', LINE='D8DDE5', SOFT='F4F6F9', W='FFFFFF';
const HF='Georgia', BF='Calibri';
const n = v => v===null||v===undefined ? '—' : v.toLocaleString('en-US');
const dl = v => v===0 ? '—' : (v>0? '+':'−') + Math.abs(v).toLocaleString('en-US');
const dc = v => v===0 ? GREY : (v>0 ? AMB : GRN);

// ============================================================ DATA
const MGMT_NOW = [
  ['Diego','General Manager',45000],
  ['Unit management (allocation)','Head of Finance + Padel unit',15000],
  ['Marketing agency','Freelance retainer',6500],
  ['Faris','Marketing intern — unpaid',0],
  ['Imee','SMM & Content Creator',4300],
  ['Binmi','Graphic Designer — in-house',8000],
];
const MGMT_TB = [
  ['Diego','Dismissed — already actioned',null,'GM layer removed, not backfilled'],
  ['Unit management (allocation)','Unchanged',15000,'—'],
  ['Marketing agency','Terminated',null,'Scope absorbed by Faris'],
  ['Faris','Marketing & Partnerships Manager',5000,'+ sponsorship comm. + capped coaching'],
  ['Imee','SMM & Content Creator',4300,'Reports to Faris'],
  ['Binmi','Graphic Designer — in-house',8000,'Held pending a load review — decide by October'],
];
const FD_NOW = [
  ['Rafael Chaves','FD Supervisor',6050,'+ coach comm. + 1% retail'],
  ['Christine','FD Executive',5500,''],
  ['Merie Joy Vergara','FD Executive',5445,''],
  ['Vanessa Sanisit','FD Executive',4950,''],
  ['Leo','FD Executive',4000,''],
  ['Tima','FD Intern',2200,''],
];
const FD_TB = [
  ['Rafael Chaves','Leaving — 1 month notice',null,'29.0% of all bookings + academy admin'],
  ['Christine','Leaving',null,'6.2% of all bookings'],
  ['Merie Joy Vergara','FD Supervisor / Ops Lead + Retail',6500,'+ retail gross-profit bonus'],
  ['Vanessa Sanisit','FD Senior + Kids Academy owner',5700,'+ academy recovery bonus'],
  ['Leo','Departed — medical check failed, deported',null,'7.0% of all bookings'],
  ['Tima','FD Executive + RU Community + Facility',3200,'+ tournament comm. · path to 4,500'],
];
const FD_HIRE = [
  ['Hire 1 — in trials','FD Executive',4500,'+ court-hour bonus pool'],
  ['Hire 2 — search to open now','FD Executive',4500,'Mandatory: 3 leavers, only 1 replacement in play'],
];
const COACH = [
  ['Jordi Casanova','Head Coach',15000,'Head Coach + Academy programme',15000,'Takes Rafa’s 57 h/mo'],
  ['Dani Casanova','Padel Coach',8000,'Unchanged',8000,''],
  ['Dani Moreno','Padel Coach',6000,'Unchanged',6000,''],
  ['Jeremias Alves','Padel Coach',6000,'Unchanged',6000,''],
  ['Vicente Lopez','Padel Coach',6000,'Unchanged',6000,''],
  ['Rafa Chaves (coaching)','Commission only — fixed sits in FD',0,'Leaves — hours absorbed',null,'178 AED/h, lowest of six'],
  ['TT Coach × 2','Table tennis, 13,000 each',26000,'Unchanged',26000,''],
];
const FAC = [
  ['Maintenance Manager','Contract',12500,'Unchanged',12500,'Tima reports issues into him'],
  ['Housekeeping × 6','4,000 / 3,500 / 3,000 / 2,700 / 2,500 / 2,500',18200,'Unchanged',18200,'Daily checklist by Tima'],
];
const sum=(a,i)=>a.reduce((s,r)=>s+(r[i]||0),0);
const MN=sum(MGMT_NOW,2), MT=sum(MGMT_TB,2), FN=sum(FD_NOW,2), FT=sum(FD_TB,2)+sum(FD_HIRE,2);
const CN=sum(COACH,2), CT=sum(COACH,4), AN=sum(FAC,2), AT=sum(FAC,4);
const TOT_N=MN+FN+CN+AN, TOT_T=MT+FT+CT+AT;
const HEADS_N=26, HEADS_T=23;
// Decision-oriented split of the -50,245: what is already effected, what is in notice,
// and what still needs the CEO's signature.
const EFFECTED = 45000 + 4000;                       // Diego dismissed, Leo deported
const IN_NOTICE = 6050 + 5500 + 6500;                // Rafa, Christine, agency retainer
const ASK = 5000 + 1055 + 750 + 1000 + 4500 + 4500;  // Faris, 3 uplifts, 2 hires
if (EFFECTED + IN_NOTICE - ASK !== TOT_N - TOT_T)
  throw new Error('split does not tie: '+(EFFECTED+IN_NOTICE-ASK)+' vs '+(TOT_N-TOT_T));

// ============================================================ helpers
function title(s,t,sub,tag){
  s.addShape(p.ShapeType.rect,{x:0,y:0,w:13.33,h:0.06,fill:{color:TEAL}});
  s.addText(t,{x:0.45,y:0.26,w:9.6,h:0.46,fontFace:HF,fontSize:27,bold:true,color:NAVY,valign:'top'});
  if(sub) s.addText(sub,{x:0.45,y:0.8,w:9.6,h:0.3,fontFace:BF,fontSize:12.5,color:GREY});
  if(tag) s.addText(tag,{x:10.3,y:0.3,w:2.6,h:0.42,fontFace:BF,fontSize:10.5,bold:true,color:W,
     fill:{color:NAVY},align:'center',valign:'middle',rectRadius:0.06,shape:p.ShapeType.roundRect});
}
function foot(s,txt){ s.addText(txt,{x:0.45,y:7.02,w:12.45,h:0.32,fontFace:BF,fontSize:8.5,color:GREY,italic:true}); }
const HC={fill:{color:NAVY},color:W,bold:true,fontSize:10,fontFace:BF,align:'center',valign:'middle'};
// al: array of 'l' | 'c' | 'r' matching the content alignment of each column
function hdr(a,al){ return a.map((t,i)=>({text:t,options:{...HC,
  align:(al?al[i]:(i===0||i===1||i===3?'l':'c'))==='l'?'left':((al?al[i]:'c')==='r'?'right':'center')}})); }
const CELL={fontSize:9.5,fontFace:BF,color:'1A1A1A',valign:'middle',margin:[2,5,2,5]};

// ============================================================ SLIDE 1
{
  const s=p.addSlide(); s.background={color:W};
  title(s,'Padel unit — organisation as-is → to-be','The GM layer is gone and is not being backfilled. Below it, four departures and two hires put a named owner on every revenue stream.','AUGUST 2026');

  const cards=[
    ['Fixed payroll','−'+n(TOT_N-TOT_T),n(TOT_N)+' → '+n(TOT_T)+' AED/mo',(-(TOT_N-TOT_T)/TOT_N*100).toFixed(1)+'%',GRN],
    ['Headcount',HEADS_N+' → '+HEADS_T,'4 leavers, 2 hires, 1 unpaid role converted','−3',DEEP],
    ['Needs your approval','+'+n(ASK),'Faris, two desk hires and three scope uplifts','PER MONTH',AMB],
    ['What it unlocks','+'+n(37532),'Kids Academy back to its prior-year run rate, per month','2.2× THE ASK',TEAL],
  ];
  cards.forEach((c,i)=>{
    const x=0.45+i*3.16;
    s.addShape(p.ShapeType.roundRect,{x,y:1.35,w:2.96,h:1.62,fill:{color:SOFT},line:{color:LINE,width:1},rectRadius:0.07});
    s.addShape(p.ShapeType.rect,{x,y:1.35,w:0.075,h:1.62,fill:{color:c[4]}});
    s.addText(c[0],{x:x+0.22,y:1.46,w:2.6,h:0.24,fontFace:BF,fontSize:9,bold:true,color:GREY,charSpacing:0.6});
    // shrink the headline if the string is long, so it always stays on one line
    const fs = c[1].length>9 ? 19 : 23;
    s.addText(c[1],{x:x+0.22,y:1.7,w:2.6,h:0.5,fontFace:HF,fontSize:fs,bold:true,color:c[4]});
    s.addText(c[3],{x:x+0.22,y:2.2,w:2.6,h:0.22,fontFace:BF,fontSize:10,bold:true,color:c[4]});
    s.addText(c[2],{x:x+0.22,y:2.42,w:2.6,h:0.48,fontFace:BF,fontSize:8.8,color:'333333'});
  });

  // decision split: banked / in notice / needs signature
  s.addShape(p.ShapeType.roundRect,{x:0.45,y:3.08,w:12.45,h:0.6,fill:{color:'F0F4F8'},line:{color:LINE,width:1},rectRadius:0.05});
  const seg=[['Already effected','−'+n(EFFECTED),'GM dismissed, Leo departed',GRN],
             ['In notice or decided','−'+n(IN_NOTICE),'Rafa, Christine, agency retainer',DEEP],
             ['Needs your signature','+'+n(ASK),'Faris, 2 hires, 3 uplifts',AMB],
             ['Net effect','−'+n(TOT_N-TOT_T),'per month, fixed payroll',NAVY]];
  seg.forEach((v,i)=>{
    const x=0.72+i*3.09;
    if(i) s.addText(i===3?'=':'+',{x:x-0.28,y:3.24,w:0.24,h:0.28,fontFace:BF,fontSize:13,bold:true,
      color:i===3?NAVY:GREY,align:'center',valign:'middle'});
    s.addText(v[0],{x,y:3.15,w:2.72,h:0.18,fontFace:BF,fontSize:8.3,bold:true,color:GREY,charSpacing:0.4});
    s.addText(v[1],{x,y:3.32,w:2.72,h:0.24,fontFace:HF,fontSize:14,bold:true,color:v[3]});
    s.addText(v[2],{x:x+1.0,y:3.35,w:1.7,h:0.2,fontFace:BF,fontSize:8.2,color:'444444',valign:'middle'});
  });

  s.addText('What actually changes',{x:0.45,y:3.76,w:6,h:0.3,fontFace:HF,fontSize:15,bold:true,color:NAVY});
  const rows=[
    ['The GM layer is removed by design, not backfilled','Proposed as part of this reorganisation and already actioned. Diego’s 45,000 comes out against a Head of Finance allocation — the largest single change to the cost base, and it raises the stakes on the day-90 criteria rather than lowering them.'],
    ['Three of six reception staff go, two replace them','Rafa (Supervisor, 1 month notice), Christine, and Leo — deported after failing his medical. The supervisor layer moves to Joy by promotion. Two hires are the minimum that covers the rota; one is in trials.'],
    ['The platform migration is timed to this, deliberately','Staff type in 77.7% of bookings today — about 37 a day — and only 22.3% are self-service. The new system with its own booking app goes live this month, which is what lets a smaller desk carry the same volume.'],
    ['Every remaining desk role gains one business area','Retail (Joy, who also takes Ops Lead), Kids Academy (Vanessa), Russian community and facility (Tima). Ownership matched to each person’s actual shift pattern, not to seniority.'],
    ['Faris converts from unpaid intern to Marketing & Partnerships','Replaces the 6,500 agency retainer and takes off-peak loading — filling 12:00–15:00 is a demand problem, not a desk problem. Reception delivers the events he designs.'],
    ['Coaching capacity is unaffected by Rafa leaving','He produced 178 AED per coach-hour, lowest of six. Jordi coaches 2.5 hours a day and absorbs the load at no extra fixed cost, moving his own cost/revenue from 95% to 75%.'],
  ];
  const tb=rows.map(r=>[
    {text:r[0],options:{...CELL,bold:true,color:NAVY,fontSize:9.8}},
    {text:r[1],options:{...CELL,fontSize:9.2}}]);
  s.addTable(tb,{x:0.45,y:4.11,w:12.45,colW:[3.75,8.7],border:{type:'solid',color:LINE,pt:0.5},
    rowH:0.45,fill:{color:W},valign:'middle'});
  foot(s,'Fixed payroll = monthly fixed salaries and retainers, AED, incl. the 15,000 unit-management allocation held constant in both columns. Diego at 45,000 is his average total monthly cost. The designer line is deliberately held at 8,000 pending a load review, giving up a further 5,000/mo. Variable pay shown on slides 2–3.');
}

// ============================================================ SLIDE 2
{
  const s=p.addSlide(); s.background={color:W};
  title(s,'Marketing and front desk — name by name','This is where the entire change sits. Coaches and facility are unchanged (slide 3).','1 OF 2');
  const body=[];
  const grp=(t,c)=>body.push([{text:t,options:{fill:{color:c},color:W,bold:true,fontSize:9.5,fontFace:BF,colspan:7,margin:[3,5,3,5]}}]);
  const line=(name,rn,rv,tn,tv,note)=>{
    const d=(tv===null?0:tv)-(rv===null?0:rv);
    const gone = tv===null;
    body.push([
      {text:name,options:{...CELL,bold:true,color:gone?RED:NAVY}},
      {text:rn,options:{...CELL,color:GREY}},
      {text:rv===0?'unpaid':n(rv),options:{...CELL,align:'right'}},
      {text:tn,options:{...CELL,bold:!gone,color:gone?RED:'1A1A1A'}},
      {text:tv===null?'—':n(tv),options:{...CELL,align:'right',bold:true}},
      {text:dl(d),options:{...CELL,align:'right',bold:true,color:dc(d)}},
      {text:note,options:{...CELL,fontSize:8.5,color:GREY,italic:true}},
    ]);
  };
  const sub=(label,a,b)=>{const d=b-a;body.push([
    {text:label,options:{...CELL,bold:true,fill:{color:SOFT}}},
    {text:'',options:{...CELL,fill:{color:SOFT}}},
    {text:n(a),options:{...CELL,align:'right',bold:true,fill:{color:SOFT}}},
    {text:'',options:{...CELL,fill:{color:SOFT}}},
    {text:n(b),options:{...CELL,align:'right',bold:true,fill:{color:SOFT}}},
    {text:dl(d),options:{...CELL,align:'right',bold:true,color:dc(d),fill:{color:SOFT}}},
    {text:'',options:{...CELL,fill:{color:SOFT}}}]);};

  body.push(hdr(['Person','Role now','AED/mo','Role to-be','AED/mo','Δ','Variable / note'],
                ['l','l','r','l','r','r','l']));
  grp('MANAGEMENT & MARKETING',DEEP);
  MGMT_NOW.forEach((r,i)=>line(r[0],r[1],r[2],MGMT_TB[i][1],MGMT_TB[i][2],MGMT_TB[i][3]));
  sub('Subtotal',MN,MT);
  grp('FRONT DESK',DEEP);
  FD_NOW.forEach((r,i)=>line(r[0],r[1],r[2],FD_TB[i][1],FD_TB[i][2],FD_TB[i][3]));
  FD_HIRE.forEach(h=>body.push([
    {text:h[0],options:{...CELL,bold:true,color:TEAL}},
    {text:'—',options:{...CELL,color:GREY}},
    {text:'—',options:{...CELL,align:'right'}},
    {text:h[1],options:{...CELL,bold:true}},
    {text:n(h[2]),options:{...CELL,align:'right',bold:true}},
    {text:dl(h[2]),options:{...CELL,align:'right',bold:true,color:AMB}},
    {text:h[3],options:{...CELL,fontSize:8.5,color:GREY,italic:true}},
  ]));
  sub('Subtotal',FN,FT);

  s.addTable(body,{x:0.45,y:1.2,w:12.45,colW:[1.85,2.3,0.78,3.05,0.78,0.72,2.97],
    border:{type:'solid',color:LINE,pt:0.5},rowH:0.205,valign:'middle'});

  const y=5.66;
  s.addShape(p.ShapeType.roundRect,{x:0.45,y,w:6.05,h:1.18,fill:{color:SOFT},line:{color:LINE,width:1},rectRadius:0.06});
  s.addText('Shift coverage — why two hires, not one',{x:0.65,y:y+0.09,w:5.7,h:0.24,fontFace:BF,fontSize:10.5,bold:true,color:NAVY});
  s.addText([
    {text:'27 shifts',options:{bold:true,color:NAVY}},{text:' needed per week (4/day Mon–Sat, 3 Sun). Three people remain — Joy, Vanessa, Tima — giving 18 raw, and Joy and Vanessa each lose ~1 shift to their new business area: '},
    {text:'16 effective against 27',options:{bold:true,color:RED}},{text:'. One hire still leaves a gap of 5. Two hires give '},{text:'28',options:{bold:true,color:GRN}},
    {text:' — covered, but with no leave buffer at all. The second search opens now, not after the first hire clears trials.'},
  ],{x:0.65,y:y+0.34,w:5.7,h:0.76,fontFace:BF,fontSize:8.7,color:'1A1A1A',lineSpacing:11.5});

  s.addShape(p.ShapeType.roundRect,{x:6.85,y,w:6.05,h:1.18,fill:{color:SOFT},line:{color:LINE,width:1},rectRadius:0.06});
  s.addText('New variable pay at target — ~5,000 AED/mo total',{x:7.05,y:y+0.09,w:5.7,h:0.24,fontFace:BF,fontSize:10.5,bold:true,color:NAVY});
  s.addText('Joy — 5% of retail gross profit, ≈ 1,070   ·   Vanessa — academy recovery against prior year, up to 1,500   ·   Tima — tournament and RU community commission, ≈ 800   ·   desk pool — court-hours above the off-peak target, ≈ 1,000   ·   Faris — 10% of new sponsorship, nil until signed. All capped, all paid on outcome rather than activity.',
    {x:7.05,y:y+0.34,w:5.7,h:0.76,fontFace:BF,fontSize:8.7,color:'1A1A1A',lineSpacing:11.5});

  foot(s,'Uplifts reflect added scope, not inflation. Joy 5,445 → 6,500 replaces the 6,050 supervisor line. Combined marketing + front desk fixed: '+n(MN+FN)+' → '+n(MT+FT)+' AED/mo, −'+n((MN+FN)-(MT+FT))+'. The designer line is held at 8,000 by decision, giving up 5,000/mo of the available saving until the load review concludes in October.');
}

// ============================================================ SLIDE 3
{
  const s=p.addSlide(); s.background={color:W};
  title(s,'Coaches and facility','Fixed cost unchanged — no contract is reopened during the retention criterion. The gain comes from redeploying capacity that already exists.','2 OF 2');
  const body=[];
  body.push(hdr(['Person','Role now','AED/mo','Role to-be','AED/mo','Δ','Note'],
                ['l','l','r','l','r','r','l']));
  const grp=(t)=>body.push([{text:t,options:{fill:{color:DEEP},color:W,bold:true,fontSize:9.5,fontFace:BF,colspan:7,margin:[3,5,3,5]}}]);
  const line=(r)=>{const d=(r[4]===null?0:r[4])-(r[2]||0);const gone=r[4]===null;
    body.push([
      {text:r[0],options:{...CELL,bold:true,color:gone?RED:NAVY}},
      {text:r[1],options:{...CELL,color:GREY}},
      {text:r[2]===0?'—':n(r[2]),options:{...CELL,align:'right'}},
      {text:r[3],options:{...CELL,color:gone?RED:'1A1A1A'}},
      {text:r[4]===null?'—':n(r[4]),options:{...CELL,align:'right',bold:true}},
      {text:dl(d),options:{...CELL,align:'right',bold:true,color:dc(d)}},
      {text:r[5],options:{...CELL,fontSize:8.5,color:GREY,italic:true}}]);};
  grp('COACHING — fixed salaries (commission unchanged at 25–30%)');
  COACH.forEach(line);
  grp('FACILITY');
  FAC.forEach(line);
  const d=(CN+AN)-(CT+AT);
  body.push([
    {text:'Total coaching + facility',options:{...CELL,bold:true,fill:{color:SOFT}}},
    {text:'',options:{...CELL,fill:{color:SOFT}}},
    {text:n(CN+AN),options:{...CELL,align:'right',bold:true,fill:{color:SOFT}}},
    {text:'',options:{...CELL,fill:{color:SOFT}}},
    {text:n(CT+AT),options:{...CELL,align:'right',bold:true,fill:{color:SOFT}}},
    {text:dl(-d),options:{...CELL,align:'right',bold:true,color:GREY,fill:{color:SOFT}}},
    {text:'',options:{...CELL,fill:{color:SOFT}}}]);
  s.addTable(body,{x:0.45,y:1.2,w:12.45,colW:[1.85,2.55,0.78,2.8,0.78,0.72,2.97],
    border:{type:'solid',color:LINE,pt:0.5},rowH:0.225,valign:'middle'});

  const y=4.35, CH=2.45;
  s.addShape(p.ShapeType.roundRect,{x:0.45,y,w:7.55,h:CH,fill:{color:'FAFBFC'},line:{color:LINE,width:1},rectRadius:0.07});
  s.addText('Rafa’s coaching hours cost nothing to replace',
    {x:0.68,y:y+0.1,w:7.1,h:0.26,fontFace:HF,fontSize:13,bold:true,color:NAVY});
  const t2=[
    [{text:'Average month, Feb–Jul 2026',options:{...HC,align:'left',fontSize:8.8}},
     {text:'Coach-hours',options:{...HC,fontSize:8.8}},{text:'Revenue ex-VAT',options:{...HC,fontSize:8.8}},
     {text:'AED / hour',options:{...HC,fontSize:8.8}},{text:'Total cost',options:{...HC,fontSize:8.8}},{text:'Cost / revenue',options:{...HC,fontSize:8.8}}],
    ['Rafa Chaves — coaching','57','10,188','178','2,550','25%'],
    ['Jordi Casanova — today','64','22,994','358','21,870','95%'],
    ['Jordi + Rafa’s hours','121','33,182','274','24,914','75%'],
  ].map((r,i)=> i===0 ? r : r.map((c,j)=>({text:String(c),options:{...CELL,fontSize:8.8,align:j===0?'left':'center',
      bold:i===3,color:i===3?GRN:'1A1A1A',fill:{color:i===3?'EDF7F0':W}}})));
  s.addTable(t2,{x:0.75,y:y+0.45,w:6.96,colW:[2.31,0.93,1.23,0.83,0.83,0.83],
    border:{type:'solid',color:LINE,pt:0.5},rowH:0.25,valign:'middle'});
  s.addText([
    {text:'Jordi coaches 2.5 hours a day',options:{bold:true,color:NAVY}},
    {text:' and his 15,000 fixed is 95% consumed by his own revenue. Rafa’s 57 hours bring him to 75% with no contract change, and owning the academy programme gives that fixed salary something measurable to buy.'},
  ],{x:0.68,y:y+1.76,w:7.1,h:0.5,fontFace:BF,fontSize:9,color:'1A1A1A',lineSpacing:12});

  s.addShape(p.ShapeType.roundRect,{x:8.35,y,w:4.55,h:CH,fill:{color:'FDF6EC'},line:{color:AMB,width:1.2},rectRadius:0.07});
  s.addText('What must happen within 4 weeks',{x:8.58,y:y+0.1,w:4.1,h:0.26,fontFace:HF,fontSize:13,bold:true,color:'8A4B08'});
  s.addText([
    {text:'Kids Academy is the unit’s largest revenue leak — down 46% year on year, 225,194 of the 276,604 H1 decline. ',options:{}},
    {text:'Every academy booking of the last ten months was created by Rafa; Joy and Vanessa have created none. ',options:{bold:true}},
    {text:'So the handover is not a conversation before he leaves. Vanessa shadows every academy shift, takes the family list, the schedule and the renewal logic, and runs one intake cycle under his supervision. Same for Ladies Groups, which are also almost entirely his. Miss this window and the structure is sound but the largest revenue line has nobody who understands it.',options:{}},
  ],{x:8.58,y:y+0.45,w:4.1,h:1.85,fontFace:BF,fontSize:9,color:'2A1B06',lineSpacing:12.2});

  foot(s,'Coach economics from '+'the booking database, average month Feb–Jul 2026, ex-VAT, coach-hours de-duplicated across parallel courts. Rafa’s coaching carries no fixed salary — his 6,050 sits in the front-desk line. Model coach cost runs ~18% above the P&L; reconciliation with Finance is open.');
}

// ============================================================ SLIDE 4
{
  const s=p.addSlide(); s.background={color:W};
  title(s,'Who owns what — and what is still open','Each day-90 criterion needs one name against it. Four of six now have one; membership is parked by decision.','ACCOUNTABILITY');
  const rows=[
    ['Merie Joy Vergara','Ops Lead + Retail shop','Retail gross profit ≥ 21,345 AED/mo; rota published Thursday for the following week','Retail gross-profit bonus'],
    ['Vanessa Sanisit','Kids Academy','Academy revenue back to prior-year run rate: 44,795 → 82,327 AED/mo','Academy recovery bonus'],
    ['Tima','Russian community + facility coordination','Issues closed within SLA; booking type filled on 100% of entries — today 52%','Tournament + community commission'],
    ['Faris','Marketing, partnerships, community','Signed sponsorship value; new unique clients per month','10% of new sponsorship'],
    ['Faris + desk pool','Off-peak loading — criterion 2','Occupancy 12:00–15:00 from 19.2% to 25.5% on a rolling 28 days','Court-hour pool, shared'],
    ['Jordi Casanova','Coaching team + academy programme','Coach cost/revenue below 75%; academy retention','Existing 30% commission'],
  ];
  const body=[hdr(['Owner','Area','Measured on','Variable pay'],['l','l','l','l'])];
  rows.forEach(r=>body.push([
    {text:r[0],options:{...CELL,bold:true,color:NAVY}},
    {text:r[1],options:{...CELL,bold:true}},
    {text:r[2],options:{...CELL}},
    {text:r[3],options:{...CELL,fontSize:9,color:TEAL,italic:true}}]));
  s.addTable(body,{x:0.45,y:1.24,w:12.45,colW:[2.05,2.9,5.1,2.4],
    border:{type:'solid',color:LINE,pt:0.5},rowH:0.42,valign:'middle'});

  s.addText('Open before this is signed off',{x:0.45,y:4.32,w:6,h:0.3,fontFace:HF,fontSize:15,bold:true,color:NAVY});
  const open=[
    ['Second desk hire','Approval needed now, not in September. Three leavers against one candidate in trials leaves the rota five shifts short, and the gap lands the week Rafa’s notice expires.',RED],
    ['Francisco','7.7% of all bookings were created by him and he appears nowhere in the structure. With Leo gone this matters twice over — identify the role and place it, or remove the access.',RED],
    ['Designer — 8,000 held','Kept in place by decision, pending a two-month load review. To make that review decidable, log every design request and its hours from this week; decision date 10 October.',AMB],
    ['Retail sublease','Would remove 63,478 AED/mo of revenue — 9.9% of the unit — against 21,345 of gross profit, and would breach criterion 3 arithmetically. Do not decide before stock value and stock age are counted, and not without an explicit restatement of the criterion.',AMB],
    ['How the 45,000 splits','Diego’s cost sits across two P&L lines: Salaries and GM Net Profit Commission, which ran 21,000/mo in May and June and 52,664 in March. Roughly a third of the 45,000 was a profit share, not fixed pay — decompose it before the figure goes to the Group CFO.',AMB],
    ['Coach cost reconciliation','Booking model shows 84,210 AED/mo against 70,894 in the P&L. Do not change any coach contract until Finance confirms actual fixed pay per coach.',AMB],
  ];
  const ob=open.map(r=>[
    {text:'●',options:{...CELL,color:r[2],align:'center',fontSize:11}},
    {text:r[0],options:{...CELL,bold:true,color:NAVY}},
    {text:r[1],options:{...CELL,fontSize:9.3}}]);
  s.addTable(ob,{x:0.45,y:4.7,w:12.45,colW:[0.3,2.05,10.1],border:{type:'solid',color:LINE,pt:0.5},
    rowH:0.35,valign:'middle'});
  foot(s,'Academy run rate: H1 2026 actual 268,770 over six months against 493,964 in H1 2025. Retail figures from the unit P&L, H1 2026 average month. Booking-type completeness measured on entries created by each person, PAIC data Oct 2025 – Aug 2026.');
}

p.writeFile({fileName:'/tmp/org2/ISD_Org_AsIs_ToBe.pptx'}).then(()=>console.log('OK  fixed '+TOT_N+' -> '+TOT_T+'  delta '+(TOT_T-TOT_N)+'  heads '+HEADS_N+' -> '+HEADS_T));
