#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Padel Weekly Report generator (English, one page, printable).
Reads padel.sqlite + report_input.txt -> Weekly_Report_<YYYY-Www>.html

Run:  python weekly_report.py            # latest week in data
      python weekly_report.py 2026-W32   # specific ISO week
"""
import os, sys, sqlite3, html, warnings
import pandas as pd, numpy as np
warnings.filterwarnings('ignore')

BASE   = os.environ.get('PADEL_DIR') or os.path.dirname(os.path.abspath(__file__))
OUTDIR = os.environ.get('PADEL_OUT') or BASE
DB     = os.path.join(OUTDIR, 'padel.sqlite')
INP    = os.path.join(BASE, 'report_input.txt')

VAT = 0.05
TRIAL_START = pd.Timestamp('2026-08-01')
TRIAL_END   = pd.Timestamp('2026-10-30')
OPEN_H = 16.5                      # 07:00–23:30, как в Baseline Lock
SRC_BOUNDARY = pd.Timestamp('2025-11-01')   # до неё данные из Playtomic, после — из PAIC
PAD9 = ['Court 1','Court 2','Court 3','Court 4','Court 5','Central Court',
        'Outdoor Court 6','Outdoor Court 7','Outdoor Court 8']
WORK6 = ['Court 1','Court 2','Court 3','Court 4','Court 5','Central Court']
# зафиксировано в Baseline Lock (окно 06.07–02.08.2026, 9 кортов)
BL = {'occ_total':0.323,'occ_off':0.205,'occ_prime':0.407,'rev_yoy_h1':-0.0673,'rev_yoy_q2':-0.1163,
      'guardrail':-0.063,'off_target':0.255,'roster':6}
YOY_REF = {'2026-08':521608,'2026-09':712534,'2026-10':830414}   # факт 2025, ex-VAT, Total Padel Income

TEMPLATE_INPUT = """# Weekly report — manual sections. Edit this file, then run weekly_report.py
# Lines starting with # are ignored. Empty sections are allowed.

[DECISIONS]
# format:  What we decide | Cost | Deadline | What happens without a decision
Ratify the Baseline Lock (sections B–F) | none | 12 Aug | The whole trial is measured against an unapproved methodology; any day-90 number can be disputed
Approve one Front Desk Executive hire before Faris moves to Marketing | AED 5,200/month | 15 Aug | Faris covers 6 shifts/week unpaid; without a replacement the rota breaks in the 12:00–21:00 block
Approve moving closing time to 00:30 | AED 2,500/month | 15 Aug | The 23:00 slot stays physically unbookable; we cannot test late-night demand before September

[DELIVERED]
Tracking system live: 152k bookings since Oct 2022, daily/weekly/coach views, updated in 15 minutes each Monday
Baseline Lock drafted and ready for ratification, including a full reconciliation of the two P&L files (AED 225,060 gap closed)
Reception rota mapped against actual demand: found 3.5 hours/week with the club open and nobody at the desk

[RISKS]
A/C not fully repaired until end of September — August utilisation is not representative; documented in the Baseline Lock as an exogenous factor
Coach commission line in the P&L is AED 70,894/month vs AED 52,000 implied by contracted rates — AED 227k/year unexplained; reconciliation requested from Finance
Christine left and Faris moves to Marketing — reception drops from 28 to 21 shifts/week until a hire is made

[NEXT]
Ratification letters from CEO and Group CFO on file
Reception vacancy posted and first interviews done
Two night americanos scheduled for Mon/Tue to test post-21:00 demand

[STATUS]
# format: criterion key | status (green/amber/red) | comment
retention | green | 6 of 6 padel coaches active, no departures
membership | amber | Feasibility started; software requirements depend on the booking platform decision
lean | green | No escalations requiring a manager hire
pnl_pack | amber | First monthly pack due after August close
"""

def read_input():
    if not os.path.exists(INP):
        open(INP,'w',encoding='utf-8').write(TEMPLATE_INPUT)
        print(f'  создан шаблон {os.path.basename(INP)} — заполните его и запустите снова')
    sec, cur = {}, None
    for ln in open(INP,encoding='utf-8'):
        s=ln.strip()
        if not s or s.startswith('#'): continue
        if s.startswith('[') and s.endswith(']'): cur=s[1:-1].upper(); sec[cur]=[]; continue
        if cur: sec[cur].append(s)
    return sec

def iso(d): 
    y,w,_ = pd.Timestamp(d).isocalendar(); return f'{y}-W{w:02d}'

def main():
    con=sqlite3.connect(DB)
    # is_actual=1 обязательно: выгрузки PAIC содержат будущие и повторяющиеся
    # брони. Без этого фильтра «последняя неделя в данных» уезжает в декабрь
    # и отчёт считается по неделе, которая ещё не наступила.
    have={r[1] for r in con.execute('PRAGMA table_info(bookings)')}
    act=' AND is_actual=1' if 'is_actual' in have else ''
    b=pd.read_sql("SELECT date,dt,court,type,coach,duration_h,revenue,is_padel,is_reserved,"
                  "is_blocked FROM bookings WHERE is_padel=1 AND is_reserved=1"+act,con)
    con.close()
    b['S']=pd.to_datetime(b['dt']); b['h']=b['S'].dt.hour+b['S'].dt.minute/60
    b['w']=b['date'].map(iso)
    b=b[b['type']!='Blocked / Free']

    weeks=sorted(b['w'].unique())
    wk = sys.argv[1] if len(sys.argv)>1 else weeks[-1]
    if wk not in weeks: sys.exit(f'Нет данных за {wk}. Доступно до {weeks[-1]}')

    def agg(df,days,courts,lo=7.0,hi=23.5):
        d=df[df['court'].isin(courts)].copy()
        s=np.maximum(d['h'],lo); e=np.minimum(d['h']+d['duration_h'],hi)
        ov=(e-s).clip(lower=0)
        ch=ov.sum(); rev=(d['revenue']*np.where(d['duration_h']>0,ov/d['duration_h'],0)).sum()
        cap=days*(hi-lo)*len(courts)
        return dict(n=int((ov>0).sum()),ch=ch,rev=rev/(1+VAT),cap=cap,occ=ch/cap if cap else 0)

    def week(w,courts=PAD9,lo=7.0,hi=23.5):
        q=b[b['w']==w]; nd=q['date'].nunique()
        return agg(q,nd,courts,lo,hi), nd

    cur,nd = week(wk)
    def norm(a,days):
        """среднесуточные значения, чтобы неполная неделя не искажала сравнение"""
        return {k:(v/days if k in ('n','ch','rev','cap') else v) for k,v in a.items()}
    off,_  = week(wk,PAD9,12,15)
    pri,_  = week(wk,PAD9,18,23)
    w6,_   = week(wk,WORK6)
    i=weeks.index(wk)
    pv,pnd = week(weeks[i-1]) if i>0 else (None,0)
    ly_w = f'{int(wk[:4])-1}-W{wk[-2:]}'
    lv,lnd = week(ly_w) if ly_w in weeks else (None,0)
    # сравнение всегда на среднесуточной базе
    curD = norm(cur,nd)
    prev = norm(pv,pnd) if pv else None
    ly   = norm(lv,lnd) if lv else None

    # Критерий 2 — скользящие 28 дней: baseline замерялся на 4 полных неделях,
    # одна неделя слишком шумная для светофора
    last=pd.Timestamp(b[b['w']==wk]['date'].max())
    r28=b[(pd.to_datetime(b['date'])>last-pd.Timedelta(days=28))&(pd.to_datetime(b['date'])<=last)]
    n28=r28['date'].nunique()
    off28=agg(r28,n28,PAD9,12,15)
    # Критерий 3 — ведущий индикатор из броней: этот же месяц год назад, тот же источник.
    # Официальная сверка — по P&L помесячно, здесь только опережающий сигнал.
    ym=last.strftime('%Y-%m'); ymL=f'{last.year-1}-{last.month:02d}'
    mtd=b[(b['date'].str[:7]==ym)]; mdays=mtd['date'].nunique()
    mrev=agg(mtd,mdays,PAD9)['rev']
    lym=b[(b['date'].str[:7]==ymL)]
    lyrev=None
    if len(lym):
        lyd=sorted(lym['date'].unique())[:mdays]           # столько же дней месяца
        lyrev=agg(lym[lym['date'].isin(lyd)],len(lyd),PAD9)['rev']
    yoy_mtd=(mrev/lyrev-1) if lyrev else None
    cross = pd.Timestamp(ymL+'-01') < SRC_BOUNDARY      # прошлый год лежит в другой системе

    # топ пустых часов
    q=b[b['w']==wk]; rows=[]
    for h in range(7,24):
        a=agg(q,nd,WORK6,h,h+1); free=a['cap']-a['ch']
        rate=a['rev']/a['ch'] if a['ch']>0 else 0
        rows.append((f'{h:02d}:00',free,a['occ'],rate,free*rate))
    top=sorted(rows,key=lambda r:-r[4])[:3]

    S=read_input()
    day=(pd.Timestamp(b[b['w']==wk]['date'].max())-TRIAL_START).days+1
    d0,d1=b[b['w']==wk]['date'].min(),b[b['w']==wk]['date'].max()
    partial = nd<7

    st={}
    for ln in S.get('STATUS',[]):
        p=[x.strip() for x in ln.split('|')]
        if len(p)>=2: st[p[0]]={'s':p[1].lower(),'c':p[2] if len(p)>2 else ''}
    LT={'green':('#0a7d3f','#e8f4ec','ON TRACK'),'amber':('#8a6100','#fdf3e3','WATCH'),
        'red':('#a62b1c','#fdecea','OFF TRACK'),'':('#5a6a80','#f2f5f9','—')}
    def light(s): return LT.get(s,LT[''])

    F=lambda v,d=0: '—' if v is None or (isinstance(v,float) and np.isnan(v)) else f'{v:,.{d}f}'.replace(',',' ')
    P=lambda v: '—' if v is None else f'{v*100:,.1f}%'.replace(',',' ')
    SG=lambda v: '—' if v is None else ('+' if v>0 else '')+f'{v*100:,.1f}%'.replace(',',' ')
    PP=lambda v: '—' if v is None else ('+' if v>0 else '')+f'{v*100:,.1f} pp'.replace(',',' ')
    CL=lambda v,inv=False: '' if v is None else ('pos' if (v>0)!=inv else 'neg')

    dl=lambda a,c: (a/c-1) if (c and c>0) else None
    scorecard=[
      ('1. Padel coach retention', f"{BL['roster']} coaches", '100%',
       f"{r28['coach'].nunique()} active in last 28 days", st.get('retention',{}).get('s','amber'), st.get('retention',{}).get('c','')),
      ('2. Utilisation 12:00–15:00', P(BL['occ_off']), P(BL['off_target']), P(off28['occ'])+' (28d)',
       'green' if off28['occ']>=BL['off_target'] else ('amber' if off28['occ']>=BL['occ_off']*0.9 else 'red'),
       f"rolling 28 days, same basis as the baseline. This week alone {P(off['occ'])}"),
      ('3. Revenue guardrail (YoY)', f"H1 {SG(BL['rev_yoy_h1'])}", f"not worse than {SG(BL['guardrail'])}",
       f"P&amp;L ref {F(YOY_REF.get(ym))} AED", 'amber',
       f"Measured on monthly Total Padel Income after close. Bookings show {SG(yoy_mtd)} MTD, but the prior year sits in the previous booking system and is not like-for-like"
       if cross else f"Measured after month close. Bookings MTD {SG(yoy_mtd)}"),
      ('4. Membership feasibility','not started','feasibility + go/no-go','in progress',
       st.get('membership',{}).get('s','amber'), st.get('membership',{}).get('c','')),
      ('5. Lean model','manager left 31.07','zero escalations','on track',
       st.get('lean',{}).get('s','green'), st.get('lean',{}).get('c','')),
      ('6. Monthly unit P&L pack','not produced','monthly','due after Aug close',
       st.get('pnl_pack',{}).get('s','amber'), st.get('pnl_pack',{}).get('c','')),
    ]

    def block(title,items,cls=''):
        if not items: return ''
        li=''.join(f'<li>{html.escape(x)}</li>' for x in items)
        return f'<div class="sec {cls}"><h2>{title}</h2><ul>{li}</ul></div>'

    dec=''
    if S.get('DECISIONS'):
        rr=''
        for ln in S['DECISIONS']:
            p=[html.escape(x.strip()) for x in ln.split('|')]
            while len(p)<4: p.append('')
            rr+=f'<tr><td class="l"><b>{p[0]}</b></td><td>{p[1]}</td><td class="dl">{p[2]}</td><td class="l sm">{p[3]}</td></tr>'
        dec=('<div class="sec ask"><h2>1 · Decisions required from you</h2>'
             '<table><thead><tr><th class="l">Decision</th><th>Cost</th><th>By</th>'
             '<th class="l">If no decision is taken</th></tr></thead><tbody>'+rr+'</tbody></table></div>')

    def scrow(c):
        fg,bg,tx=light(c[4])
        return (f'<tr><td class="l">{c[0]}</td><td>{c[1]}</td><td>{c[2]}</td><td><b>{c[3]}</b></td>'
                f'<td style="background:{bg};color:{fg};font-weight:700;font-size:9.5px">{tx}</td>'
                f'<td class="l sm">{c[5]}</td></tr>')
    sc=''.join(scrow(c) for c in scorecard)

    kpi=[('Revenue (ex-VAT)',F(cur['rev'])+' AED',dl(curD['rev'],prev['rev'] if prev else None),dl(curD['rev'],ly['rev'] if ly else None),False),
         ('Court-hours',F(cur['ch'],1),dl(curD['ch'],prev['ch'] if prev else None),dl(curD['ch'],ly['ch'] if ly else None),False),
         ('Utilisation, 9 courts',P(cur['occ']),(cur['occ']-prev['occ']) if prev else None,(cur['occ']-ly['occ']) if ly else None,True),
         ('Utilisation, 6 working courts',P(w6['occ']),None,None,True),
         ('Bookings',F(cur['n']),dl(curD['n'],prev['n'] if prev else None),dl(curD['n'],ly['n'] if ly else None),False),
         ('AED per court-hour',F(cur['rev']/cur['ch'] if cur['ch'] else 0),None,None,False)]
    kr=''.join(f'<tr><td class="l">{k[0]}</td><td><b>{k[1]}</b></td>'
               f'<td class="{CL(k[2])}">{(PP(k[2]) if k[4] else SG(k[2]))}</td>'
               f'<td class="{CL(k[3])}">{(PP(k[3]) if k[4] else SG(k[3]))}{"*" if cross else ""}</td></tr>' for k in kpi)

    tr=''.join(f'<tr><td class="l">{t[0]}</td><td>{F(t[1],1)}</td><td>{P(t[2])}</td>'
               f'<td>{F(t[3])}</td><td><b>{F(t[4])}</b></td></tr>' for t in top)

    HTML=f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<title>ISD Padel — Weekly Report {wk}</title><style>
@page{{size:A4;margin:12mm}}
*{{box-sizing:border-box}}
body{{margin:0;font:12px/1.4 Arial,Helvetica,sans-serif;color:#16233a;background:#eef1f5}}
.page{{max-width:900px;margin:0 auto;background:#fff;padding:22px 26px 30px}}
h1{{margin:0;font-size:19px;color:#1f3864}}
.sub{{font-size:11.5px;color:#6b7a90;margin:3px 0 14px;padding-bottom:9px;border-bottom:2px solid #1f3864}}
h2{{font-size:12.5px;color:#1f3864;margin:16px 0 6px;text-transform:uppercase;letter-spacing:.4px}}
table{{border-collapse:collapse;width:100%;font-size:11.5px}}
th,td{{padding:4px 6px;border-bottom:1px solid #e6ebf2;text-align:center}}
th{{background:#1f3864;color:#fff;font-size:10px;text-transform:uppercase;letter-spacing:.3px}}
td.l,th.l{{text-align:left}} td.sm{{font-size:10.5px;color:#5a6a80}}
td.dl{{font-weight:700;white-space:nowrap}}
.pos{{color:#0a7d3f}} .neg{{color:#c0392b}}
.dot{{display:inline-block;width:10px;height:10px;border-radius:50%}}
.sec.ask{{background:#fff6ec;border-left:3px solid #e08a2e;padding:9px 12px;margin:12px 0}}
.sec.ask h2{{margin-top:2px}}
ul{{margin:4px 0 0 16px;padding:0}} li{{margin:2px 0}}
.two{{display:grid;grid-template-columns:1fr 1fr;gap:18px}}
.note{{font-size:10px;color:#8a9bb0;margin-top:14px;padding-top:8px;border-top:1px solid #e6ebf2}}
.warn{{background:#fdecea;border-left:3px solid #c0392b;padding:7px 10px;font-size:11px;margin:8px 0}}
@media print{{body{{background:#fff}}.page{{padding:0}}}}
</style></head><body><div class="page">
<h1>ISD Padel — Weekly Report</h1>
<div class="sub">Week {wk} · {d0} to {d1} · Day {day} of 90 of the management trial ·
prepared by Aleksei Sukhov, Head of Finance</div>
{'<div class="warn"><b>Partial week:</b> only '+str(nd)+' of 7 days are in the data. Figures will change once the week is complete.</div>' if partial else ''}
{dec}
<h2>2 · Day-90 scorecard</h2>
<table><thead><tr><th class="l">Criterion</th><th>Baseline</th><th>Target</th><th>Current</th><th>Status</th><th class="l">Comment</th></tr></thead><tbody>{sc}</tbody></table>
<div class="two">
<div><h2>3 · The week in numbers</h2>
<table><thead><tr><th class="l">Metric</th><th>This week</th><th>WoW</th><th>YoY</th></tr></thead><tbody>{kr}</tbody></table>
<div style="font-size:10px;color:#8a9bb0;margin-top:4px">WoW and YoY are compared on a per-day basis, so a partial week is not penalised.</div>
{'<div style="font-size:10px;color:#c0392b;margin-top:5px">* The prior year is recorded in the previous booking system, which counted unsettled bookings as revenue and overstates the base by roughly 19%. Treat YoY as directional only until the P&amp;L confirms it.</div>' if cross else ''}</div>
<div><h2>4 · Where the upside is</h2>
<table><thead><tr><th class="l">Hour</th><th>Free ch</th><th>Util.</th><th>AED/ch</th><th>Upside</th></tr></thead><tbody>{tr}</tbody></table>
<div class="sm" style="margin-top:5px;font-size:10px;color:#8a9bb0">Six working courts. Upside = free court-hours × the revenue per court-hour actually achieved in that hour.</div></div>
</div>
{block('5 · Delivered this week',S.get('DELIVERED',[]))}
{block('6 · Risks and mitigation',S.get('RISKS',[]))}
{block('7 · Next week',S.get('NEXT',[]))}
<div class="note"><b>Method.</b> Criterion 2 is shown on a rolling 28 days, the same basis on which the baseline was measured; a single week is too volatile to act on.
Criterion 3 here is a leading indicator computed from bookings against the same period last year from the same source — the ratified measure is monthly Total Padel Income in the P&amp;L, reported after month close.
Booking-derived revenue runs below the P&amp;L because packages, memberships and retail do not sit against individual bookings; the two are never mixed in this report.<br>
Source: PAIC booking exports consolidated in the club tracking database ({d1} vintage). All revenue figures are ex-VAT and net of discounts,
based on payments actually received. Utilisation is measured in court-hours over 07:00–23:30 across 9 padel courts, per the Baseline Lock definitions.
Outdoor courts run at 2–4% utilisation in summer, so the six working courts are shown separately.
Full detail in the club dashboard.</div>
</div></body></html>"""
    out=os.path.join(OUTDIR,f'Weekly_Report_{wk}.html')
    open(out,'w',encoding='utf-8').write(HTML)
    print(f'Отчёт: {out}')
    print(f'  неделя {wk} ({d0}..{d1}), дней {nd}{"  ЧАСТИЧНАЯ" if partial else ""}')
    print(f'  выручка ex-VAT {cur["rev"]:,.0f} | корт-часы {cur["ch"]:.1f} | загрузка 9 кортов {cur["occ"]*100:.1f}% | 6 рабочих {w6["occ"]*100:.1f}%')
    print(f'  off-peak 12-15 {off["occ"]*100:.1f}% (baseline 20,5%, цель 25,5%) | prime {pri["occ"]*100:.1f}%')
    print(f'  off-peak скользящие 28 дней: {off28["occ"]*100:.1f}% (за {n28} дн.)')
    if yoy_mtd is not None:
        print(f'  выручка {ym} MTD {mrev:,.0f} против {ymL} {lyrev:,.0f} за те же {mdays} дн. = {yoy_mtd*100:+.1f}%')
    else: print('  ! нет сопоставимого прошлого года для MTD')
    return out

if __name__=='__main__':
    main()
