const fs = require('fs');
const { Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, AlignmentType,
        LevelFormat, HeadingLevel, BorderStyle, WidthType, ShadingType, VerticalAlign,
        Header, Footer, PageNumber, TabStopType, TabStopPosition } = require('docx');

const NAVY='16233A', TEAL='0E7C7B', GREY='5A6472', AMB='8A4B08', SOFT='F2F5F8', LINE='C9D1DB';
const CW = 9026; // A4 content width with 1" margins

const b = { style: BorderStyle.SINGLE, size: 1, color: LINE };
const bd = { top:b, bottom:b, left:b, right:b };
const M  = { top:90, bottom:90, left:130, right:130 };

const T = (t,o={}) => new TextRun({ text:t, ...o });
const P = (t,o={}) => new Paragraph({ children: Array.isArray(t)?t:[T(t)], ...o });
const H1 = t => new Paragraph({ heading: HeadingLevel.HEADING_1, children:[T(t)] });
const H2 = t => new Paragraph({ heading: HeadingLevel.HEADING_2, children:[T(t)] });
const BU = t => new Paragraph({ numbering:{reference:'bul',level:0},
  children: Array.isArray(t)?t:[T(t)], spacing:{after:70}, keepLines:true });
const SP = (h=100) => new Paragraph({ children:[T('')], spacing:{after:h} });

function cell(children, {w, fill, span, va}={}) {
  return new TableCell({ borders:bd, width:{size:w,type:WidthType.DXA}, margins:M,
    columnSpan:span, verticalAlign: va||VerticalAlign.TOP,
    shading: fill?{fill, type:ShadingType.CLEAR}:undefined,
    children: Array.isArray(children)?children:[children] });
}
function table(cols, rows) {
  return new Table({ width:{size:CW,type:WidthType.DXA}, columnWidths:cols,
    rows: rows.map(r => new TableRow({
      tableHeader: !!r.head,
      cantSplit: true,   // a row must never break across a page
      children: r.cells.map((c,i)=>cell(c, {w:cols[i], fill: r.head?NAVY:(r.fill||undefined)})) })) });
}
// two-column signature block: top border on each cell forms the signing rule
function signature() {
  const top = { style: BorderStyle.SINGLE, size: 6, color: '8C97A6' };
  const none = { style: BorderStyle.NONE, size: 0, color: 'FFFFFF' };
  const mk = (name, cap) => new TableCell({
    borders:{ top, bottom:none, left:none, right:none },
    width:{size:4513,type:WidthType.DXA}, margins:{top:120,bottom:0,left:0,right:200},
    children:[ P([T(name,{bold:true})],{spacing:{after:20}}),
               P([T(cap,{size:18,color:GREY})],{spacing:{after:0}}) ] });
  return new Table({ width:{size:CW,type:WidthType.DXA}, columnWidths:[4513,4513],
    rows:[ new TableRow({ cantSplit:true, children:[
      mk('Aleksei Sukhov','Head of Finance, ISD Projects'),
      mk('Faris','Signature and date') ] }) ] });
}
const hc = t => P([T(t,{bold:true,color:'FFFFFF',size:19})]);
const tc = (t,o={}) => P(Array.isArray(t)?t:[T(t,{size:19,...o})], {spacing:{after:0}});

// ─────────────────────────────────────────────────────────── content
const kids = 'AED 80 per hour';

const doc = new Document({
  styles: {
    default:{ document:{ run:{ font:'Arial', size:21 },
      paragraph:{ spacing:{after:130, line:276} } } },
    paragraphStyles:[
      { id:'Heading1', name:'Heading 1', basedOn:'Normal', next:'Normal', quickFormat:true,
        run:{ size:27, bold:true, font:'Arial', color:NAVY },
        paragraph:{ spacing:{before:340, after:150}, outlineLevel:0,
                    keepNext:true, keepLines:true } },
      { id:'Heading2', name:'Heading 2', basedOn:'Normal', next:'Normal', quickFormat:true,
        run:{ size:22, bold:true, font:'Arial', color:TEAL },
        paragraph:{ spacing:{before:220, after:90}, outlineLevel:1,
                    keepNext:true, keepLines:true } },
    ]
  },
  numbering:{ config:[
    { reference:'bul', levels:[{ level:0, format:LevelFormat.BULLET, text:'•',
      alignment:AlignmentType.LEFT, style:{paragraph:{indent:{left:400,hanging:220}}} }] },
    { reference:'num', levels:[{ level:0, format:LevelFormat.DECIMAL, text:'%1.',
      alignment:AlignmentType.LEFT, style:{paragraph:{indent:{left:400,hanging:220}}} }] },
  ]},
  sections:[{
    properties:{ page:{ size:{width:11906,height:16838},
      margin:{top:1440,right:1440,bottom:1300,left:1440} } },
    headers:{ default: new Header({ children:[ new Paragraph({
      children:[ T('ISD Padel — Dubai Sports City',{size:16,color:GREY}),
                 T('\tPrivate and confidential',{size:16,color:GREY}) ],
      tabStops:[{type:TabStopType.RIGHT, position:TabStopPosition.MAX}],
      border:{bottom:{style:BorderStyle.SINGLE,size:6,color:TEAL,space:6}} })] }) },
    footers:{ default: new Footer({ children:[ new Paragraph({
      alignment:AlignmentType.CENTER,
      children:[ T('Page ',{size:16,color:GREY}),
                 new TextRun({ children:[PageNumber.CURRENT], size:16, color:GREY }) ] })] }) },
    children:[

// ── title
new Paragraph({ spacing:{after:40}, children:[
  T('Role offer: Marketing & Partnerships Manager',{bold:true,size:32,color:NAVY}) ] }),
new Paragraph({ spacing:{after:260}, children:[
  T('For: Faris   ·   Prepared by: Aleksei Sukhov, Head of Finance   ·   ',{size:18,color:GREY}),
  T('12 August 2026',{size:18,color:GREY}) ] }),

P([T('Faris,',{bold:true})]),
P('For the past three months you have worked full time at our front desk without being paid. You covered the admin, you stepped into games when clients were a player short, you coached children when we needed it, and you ran alongside every event we put on. You did all of that before anyone owed you anything, which is the reason this conversation is happening.'),
P('This is an offer to stop being an intern and start running something. The role is broader than what you have been doing, and it comes with real money attached to real outcomes rather than to hours at a desk.'),

// ── the role
H1('1. The role'),
P([T('Title: ',{bold:true}), T('Marketing & Partnerships Manager, ISD Padel.'),
   T('  Reporting to Aleksei Sukhov.',{color:GREY})]),
P('You own how the outside world sees this club and how new people find their way into it. Four areas sit with you, and you are accountable for each one by name — not for helping with it.'),

H2('A. Marketing and brand'),
P('Everything from how the club looks and feels to the campaigns that bring people through the door.'),
BU('The visual identity: signage, printed material, court and reception presentation, the standard we hold ourselves to.'),
BU('Content: what goes out, how often, and whether it is good. Imee works with you on production; the direction and the calendar are yours.'),
BU('Performance campaigns: paid advertising, landing pages, tracking of what a lead actually costs us.'),
BU('The number that matters here is new unique clients per month, and the health of the off-peak window between 12:00 and 15:00.'),

H2('B. Community and events'),
P('You design the calendar, you protect the atmosphere, and you make sure an event leaves something behind after the last ball.'),
BU('Design the event and tournament calendar; reception handles registration and logistics on the day so that you are not swallowed by delivery.'),
BU('Run the WhatsApp community properly: clear structure, consistent naming, the right people in the right groups.'),
BU([T('Every activity produces three things: photographs from the semi-finals onward, the contact details of everyone who took part, and a one-page result. ',{}),
    T('An event with no photographs and no contacts did not really happen.',{italics:true})]),

H2('C. Sponsorship and partnerships'),
P('Bringing outside money into the club — for the club itself, and for our Head Coach, Jordi.'),
BU('Build and work a pipeline: who we approach, what we offer them, what it is worth, and where each conversation stands.'),
BU('This is the hardest part of the job and the part with the longest wait between effort and result. It is also the part with the highest upside for you, which is why it is paid the way it is.'),

H2('D. Coaching, retained'),
P('You keep coaching, because you are good at it and because it keeps you close to the members. It is paid separately and it is capped, for reasons set out in section 4.'),

// ── pay
H1('2. What you are paid'),
table([2050,4276,2700],[
  {head:true, cells:[hc('Component'),hc('How it works'),hc('Detail and limits')]},
  {cells:[
    tc([T('Fixed salary',{bold:true,size:19})]),
    tc('AED 5,000 per month, plus an employment visa and medical insurance sponsored by the company.'),
    tc('Reviewed at six months — see section 7.')]},
  {fill:SOFT, cells:[
    tc([T('Quarterly performance bonus',{bold:true,size:19})]),
    tc('Up to AED 3,000 per quarter, paid on the three-part scorecard in section 3. Paid in full, in part, or not at all — it is not a thirteenth salary.'),
    tc('Targets are set at day 60, once we have measured a clean baseline.')]},
  {cells:[
    tc([T('Sponsorship commission',{bold:true,size:19})]),
    tc('5% of cash actually collected in the first year of a contract you originated. 2% on renewals of that contract. Calculated on money received, not on the signed value.'),
    tc('Deals you sourced only. Sponsorships arriving through the CEO or the group are not commissionable. Arrangements for Jordi personally are covered by a separate written rule agreed before any approach is made.')]},
  {fill:SOFT, cells:[
    tc([T('Event commission',{bold:true,size:19})]),
    tc('35% of the clean margin of each event you run — see the calculation below.'),
    tc('Each event stands on its own. A negative result never reduces your pay, but an event expected to run at a negative margin needs my approval before it is announced.')]},
  {cells:[
    tc([T('Coaching',{bold:true,size:19})]),
    tc('25% of collected revenue on private lessons you deliver, or '+kids+' for Kids Academy sessions.'),
    tc('Capped — see section 4.')]},
  {fill:'EAF3F3', cells:[
    tc([T('When everything is paid',{bold:true,size:19,color:TEAL})]),
    tc([T('All of it — coaching, events, sponsorship, bonus — is paid monthly with your salary, for the period that closed. Nothing is settled in cash on the night of an event.',{size:19})]),
    tc('One payslip, one number, nothing to chase.')]},
]),
SP(160),

H2('How clean margin is calculated'),
P('Clean margin is what an event leaves behind after everything it consumed, including the courts. Courts are charged at internal rates rather than at what a member would pay, so that running an event is never punished by full retail pricing:'),
P([T('Clean margin  =  entry fees and event sponsorship received  −  prizes  −  food and beverage  −  other direct costs  −  court cost at the internal rates below',
     {bold:true, size:19})], {spacing:{after:150}}),
table([3226,2900,2900],[
  {head:true, cells:[hc('Internal court rate'),hc('90 minutes'),hc('60 minutes')]},
  {cells:[ tc([T('Prime hours',{bold:true,size:19})]), tc('AED 400'), tc('AED 280')]},
  {fill:SOFT, cells:[ tc([T('Off-peak, Sun–Thu 12:00–15:00',{bold:true,size:19})]), tc('AED 300'), tc('AED 200')]},
]),
SP(160),
P([T('Note that there is no separate off-peak bonus rate, because the court pricing already does that job. ',{bold:true}),
   T('An off-peak court costs you AED 50 per player-hour against roughly AED 70 in prime time. On a two-hour event with sixteen players at a 200 dirham entry, that difference is worth about AED 308 to you off-peak against AED 84 in prime — the same event, nearly four times the commission. The clock is in the maths rather than in a clause.')]),
P([T('It also tells you what to charge. ',{bold:true}),
   T('On that same format, an event breaks even at roughly 145 dirhams a head off-peak and 185 in prime. Below that the event is costing the club money however full it looks, and you would earn nothing from it. Price the entry above the line first, then fill it.')]),

// ── scorecard
H1('3. How you will be measured'),
P('The quarterly bonus is decided against three things and nothing else. All three are visible in our dashboard, so you can see where you stand at any point in the quarter without asking anyone.'),
table([2500,4026,2500],[
  {head:true, cells:[hc('What we measure'),hc('Why it is on the list'),hc('Target')]},
  {cells:[
    tc([T('Marketing delivery',{bold:true,size:19})]),
    tc('Two or three named deliverables agreed at the start of each quarter — for example a completed brand kit, a content calendar actually held for twelve weeks, one paid campaign live with a measured cost per lead.'),
    tc('Agreed in writing at the start of the quarter')]},
  {fill:SOFT, cells:[
    tc([T('New unique clients per month',{bold:true,size:19})]),
    tc('The single cleanest test of whether marketing is working. It has been falling: 381 in January against 246 in July.'),
    tc('Set at day 60, after we clean duplicate client records')]},
  {cells:[
    tc([T('Off-peak occupancy, 12:00–15:00',{bold:true,size:19})]),
    tc('The emptiest part of our day and the club’s clearest commercial gap. Filling it is a demand problem, which makes it yours — the desk shares a separate pool for converting it.'),
    tc('From 19.2% to 25.5% on a rolling 28 days')]},
]),
SP(140),
P([T('On the two numbers above: ',{italics:true}),
   T('we will measure the baseline properly over your first 60 days before fixing a target. Roughly half of our client records look like new people when some of them are the same person entered twice, and it would be unfair to hold you to a number built on that. Cleaning it is part of the first 60 days.',{italics:true})]),

// ── coaching
H1('4. Coaching — and why it is capped'),
P('You keep coaching and you get paid properly for it. But it is capped, and I want to be straight with you about the reason rather than hide it in a clause.'),
P('Coaching pays you the same week you do it. Sponsorship might pay nothing for three months and then pay well. Brand work pays nothing directly, ever. If nothing were capped, any sensible person would drift towards the work that pays fastest — and the job I am actually hiring you for would quietly become the thing you do when there is time left over. That is a design fault, not a character flaw, so we fix it in the design.'),
table([3000,6026],[
  {head:true, cells:[hc('Limit'),hc('How it works')]},
  {cells:[ tc([T('Inside working hours',{bold:true,size:19})]),
    tc('Up to 8 hours per month, scheduled in the rota in advance, and only between 10:00 and 15:00 so it never collides with the hours when the club needs you elsewhere.')]},
  {fill:SOFT, cells:[ tc([T('Outside working hours',{bold:true,size:19})]),
    tc('Up to 12 hours per month, freely chosen by you.')]},
  {cells:[ tc([T('Total ceiling',{bold:true,size:19})]),
    tc('20 hours per month. Reviewed at the 90-day checkpoint — if the marketing scorecard is being met, I am open to raising it.')]},
  {fill:'FDF6EC', cells:[ tc([T('The one hard rule',{bold:true,size:19,color:AMB})]),
    tc([T('If an agreed marketing deliverable slips, coaching and event hours pause until it is back on track. ',{size:19,bold:true}),
        T('This is the only enforcement mechanism in this document, and it exists so that we never have to have an awkward conversation about priorities.',{size:19})])]},
]),
SP(140),
P('I have deliberately not made this unlimited outside working hours. Forty-eight contracted hours plus unlimited coaching is a sixty-hour week, and the first thing that breaks is the work nobody is chasing you for. If you want more coaching hours after ninety days, ask me and bring the scorecard.'),

// ── what stays
H1('5. What stays exactly as it is'),
BU('You continue to play free in our tournaments.'),
BU('You continue to step into games as the fourth player when a booking is short — and thank you for it, because that is a booking we would otherwise lose.'),
BU([T('One boundary, for your protection more than ours: ',{}),
    T('if you control the draw or the scoring of a tournament, you do not play in that tournament — or someone else runs the bracket. ',{bold:true}),
    T('Nobody should ever be in a position to wonder.')]),

// ── beyond salary
H1('6. What comes with the role beyond the salary'),
BU([T('An employment visa and medical insurance ',{bold:true}), T('sponsored by the company.')]),
BU([T('A real title ',{bold:true}), T('you can put in front of a sponsor — this matters when you are the one making the approach.')]),
BU([T('A budget you control: ',{bold:true}), T('AED 2,000 per month of marketing spend at your own discretion, no approval needed. Above that, come to me. This is the line between running marketing and helping with marketing.')]),
BU([T('One paid certification ',{bold:true}), T('within your first six months — Meta or Google — chosen by you.')]),

// ── reviews
H1('7. Two review dates, and what each one is for'),
P('I have deliberately separated these, so that neither of us is waiting on the wrong conversation.'),
table([2600,6426],[
  {head:true, cells:[hc('When'),hc('What we look at')]},
  {cells:[ tc([T('Day 90',{bold:true,size:19}), T('\nScope checkpoint',{size:18,color:GREY})]),
    tc('How the four areas are actually splitting your week, whether the coaching cap should move, whether anything needs to come off your plate, and how the first quarter’s scorecard landed. This is about the shape of the job, not about salary.')]},
  {fill:SOFT, cells:[ tc([T('Six months',{bold:true,size:19}), T('\nPay review',{size:18,color:GREY})]),
    tc('A real review of the fixed salary against two quarters of scorecard results, the sponsorship pipeline you have built, and what the role has become. Written, with a decision — not a conversation we postpone.')]},
]),
SP(150),
P('The reason pay waits until six months is not caution about you. It is that sponsorship and brand work take longer than one quarter to show anything, and I would rather judge the fixed number on real evidence than on a first impression in either direction.'),

// ── acceptance
H1('8. Terms and next step'),
BU('Start date: to be agreed, subject to visa formalities.'),
BU('Probation: three months, ending at the day-90 scope checkpoint.'),
BU('Working hours: 48 hours per week in line with UAE labour law, six days, scheduled in advance.'),
BU('Commission and bonus rules may only be changed in writing, and never retroactively for work already delivered.'),
SP(160),
new Paragraph({ keepNext:true, keepLines:true, children:[
  T('Take a day with this. Then come back with questions, including the uncomfortable ones about money — I would much rather negotiate now than discover in three months that you accepted something you were not happy with.') ] }),
SP(420),
signature(),
    ]
  }]
});

Packer.toBuffer(doc).then(buf => {
  fs.writeFileSync('/tmp/org2/Faris_Role_Offer.docx', buf);
  console.log('written', buf.length, 'bytes');
});
