#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Court utilisation brainstorm pack — August 2026 (EN)."""
import os
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, Frame, PageTemplate, Paragraph, Spacer,
                                Table, TableStyle, PageBreak)
from reportlab.lib.styles import ParagraphStyle

OUT = os.environ.get('OUT', 'Padel_August_Brainstorm_EN.pdf')

REG, BLD = 'Helvetica', 'Helvetica-Bold'
r_, b_ = ('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
          '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf')
if os.path.exists(r_):
    pdfmetrics.registerFont(TTFont('DJ', r_)); pdfmetrics.registerFont(TTFont('DJB', b_))
    REG, BLD = 'DJ', 'DJB'

NAVY = colors.HexColor('#1f3864'); BLUE = colors.HexColor('#2e75b6')
RED = colors.HexColor('#c0392b'); GREEN = colors.HexColor('#0a7d3f')
GREY = colors.HexColor('#6b7a90'); LINE = colors.HexColor('#d8dee8')
BG = colors.HexColor('#f2f5fa')

S = lambda n, sz, c=colors.black, b=False, ld=None: ParagraphStyle(
    n, fontName=BLD if b else REG, fontSize=sz, textColor=c, leading=ld or sz * 1.22)
H1 = S('h1', 15, NAVY, True); SUB = S('sub', 8.2, GREY, ld=10)
H2 = S('h2', 9, NAVY, True); TXT = S('t', 7.5, colors.black, ld=9.5)
SM = S('sm', 6.5, GREY, ld=8.2)

# hour, Jul-25, Aug-25, Jul-26, Aug-26, free h/day (Aug-26), AED per hour
HOURS = [
    ('07:00', 28, 37, 38, 27, 4.4, 292), ('08:00', 44, 53, 47, 33, 4.0, 347),
    ('09:00', 62, 70, 59, 48, 3.1, 403), ('10:00', 64, 72, 61, 40, 3.6, 360),
    ('11:00', 55, 66, 54, 28, 4.3, 421), ('12:00', 42, 49, 43, 38, 3.7, 343),
    ('13:00', 33, 36, 33, 23, 4.6, 376), ('14:00', 39, 35, 25, 20, 4.8, 300),
    ('15:00', 47, 41, 41, 32, 4.1, 357), ('16:00', 61, 62, 66, 40, 3.6, 441),
    ('17:00', 74, 78, 65, 43, 3.4, 356), ('18:00', 80, 81, 80, 42, 3.5, 453),
    ('19:00', 88, 80, 74, 48, 3.1, 381), ('20:00', 81, 79, 79, 63, 2.2, 403),
    ('21:00', 78, 72, 68, 50, 3.0, 320), ('22:00', 50, 41, 35, 7, 5.6, 278),
    ('23:00', 6, 3, 4, 2, 5.9, 240),
]
DOWH = {
    'Mon': [6.0,5.0,4.0,4.5,4.5,4.5,6.0,6.0,4.0,3.0,3.0,3.0,3.5,2.5,4.0,6.0,6.0],
    'Tue': [5.5,4.0,2.5,4.0,4.5,5.5,6.0,6.0,6.0,4.0,1.5,3.0,3.0,0.0,2.0,5.5,6.0],
    'Wed': [2.0,4.0,3.0,3.0,5.0,3.5,4.0,6.0,3.5,3.0,2.5,3.0,0.0,0.0,0.5,5.0,5.5],
    'Sat': [3.0,2.0,1.0,2.0,2.5,5.0,6.0,4.0,3.0,4.0,5.5,5.0,6.0,6.0,6.0,6.0,6.0],
    'Sun': [5.5,5.0,5.0,4.5,5.0,0.0,1.0,2.0,4.0,4.0,4.5,3.5,3.0,2.5,2.5,5.5,6.0],
}
MIX = [('Court rentals', 37.1, 25.2), ('Lessons', 15.4, 7.9),
       ('Tournaments', 4.8, 0.0), ('Ladies groups', 0.0, 2.4)]

doc = BaseDocTemplate(OUT, pagesize=landscape(A4), leftMargin=11 * mm, rightMargin=11 * mm,
                      topMargin=9 * mm, bottomMargin=8 * mm, title='Padel — August utilisation')
W = doc.width
doc.addPageTemplates([PageTemplate(id='p', frames=[Frame(
    doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id='f',
    leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)])])
E = []
E.append(Paragraph('Court utilisation — August 2026', H1))
E.append(Paragraph('Padel team working session · 6 August 2026 · figures cover the 6 working courts '
                   '(5 indoor + Central). Outdoor courts run at 2% in August and are excluded — '
                   'that is heat, not demand.', SUB))
E.append(Spacer(1, 3.5 * mm))

def kpi(t, v, d, col=NAVY):
    return Table([[Paragraph(t, S('k1', 6.3, GREY, True))],
                  [Paragraph(v, S('k2', 15.5, col, True))],
                  [Paragraph(d, S('k3', 6.3, GREY, ld=7.8))]],
                 colWidths=[W / 5 - 3 * mm], rowHeights=[4.2 * mm, 7.4 * mm, 8 * mm],
                 style=TableStyle([('BOX', (0, 0), (-1, -1), 0.6, LINE),
                                   ('BACKGROUND', (0, 0), (-1, -1), colors.white),
                                   ('LEFTPADDING', (0, 0), (-1, -1), 5),
                                   ('TOPPADDING', (0, 0), (-1, -1), 2),
                                   ('BOTTOMPADDING', (0, 0), (-1, -1), 0)]))

E.append(Table([[kpi('August 2026, days 1–5', '35.9%', 'utilisation, 6 working courts'),
                 kpi('August 2025, full month', '57.9%', 'the same month last year', GREEN),
                 kpi('Year-on-year gap', '−22 pp', 'this is not seasonality', RED),
                 kpi('Idle in 5 days', '317.5 h', '≈ AED 111,000 of unsold court-hours', RED),
                 kpi('Target for August', '+5 pp', '153 court-hours = 5 hours a day', GREEN)]],
               colWidths=[W / 5] * 5,
               style=TableStyle([('LEFTPADDING', (0, 0), (-1, -1), 0),
                                 ('RIGHTPADDING', (0, 0), (-1, -1), 0),
                                 ('VALIGN', (0, 0), (-1, -1), 'TOP')])))
E.append(Spacer(1, 3 * mm))
E.append(Table([[Paragraph(
    '<b>August is not a dead month.</b> Last year August ran at <b>57.9%</b> — higher than July 2025 '
    'at 56.5%. The right question today is not “how do we survive the summer”, it is '
    '<b>“what did we do last August that we are not doing now”.</b>',
    S('lead', 8.4, colors.black, ld=11))]], colWidths=[W],
    style=TableStyle([('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#eaf6ee')),
                      ('BOX', (0, 0), (-1, -1), 0.6, GREEN),
                      ('LEFTPADDING', (0, 0), (-1, -1), 7), ('RIGHTPADDING', (0, 0), (-1, -1), 7),
                      ('TOPPADDING', (0, 0), (-1, -1), 4), ('BOTTOMPADDING', (0, 0), (-1, -1), 4)])))
E.append(Spacer(1, 3.5 * mm))

LW, RW = W * 0.555, W * 0.425
hd = ['Hour', 'Jul 25', 'Aug 25', 'Jul 26', 'Aug 26', 'Δ vs\nAug 25', 'Free\nh/day', 'AED\nper h']
rows = [[Paragraph(f'<b>{h}</b>', S('c', 6.6, colors.white)) for h in hd]]
for h, j5, a5, j6, a6, fr, rate in HOURS:
    rows.append([h, f'{j5}%', f'{a5}%', f'{j6}%', f'{a6}%', f'{a6 - a5:+d}', f'{fr:.1f}', f'{rate}'])
t = Table(rows, colWidths=[LW * x for x in (.135, .105, .105, .105, .105, .13, .15, .165)],
          rowHeights=[7.6 * mm] + [4.45 * mm] * len(HOURS))
st = [('FONT', (0, 1), (-1, -1), REG, 6.9), ('BACKGROUND', (0, 0), (-1, 0), NAVY),
      ('ALIGN', (1, 0), (-1, -1), 'RIGHT'), ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
      ('LINEBELOW', (0, 0), (-1, -1), 0.3, LINE), ('LINEAFTER', (4, 0), (4, -1), 0.5, GREY),
      ('LEFTPADDING', (0, 0), (-1, -1), 3), ('RIGHTPADDING', (0, 0), (-1, -1), 3),
      ('TOPPADDING', (0, 0), (-1, -1), 1), ('BOTTOMPADDING', (0, 0), (-1, -1), 1)]
for i, (h, j5, a5, j6, a6, fr, rate) in enumerate(HOURS, start=1):
    d = a6 - a5
    if d <= -30: st += [('TEXTCOLOR', (5, i), (5, i), RED), ('FONT', (5, i), (5, i), BLD, 6.9)]
    if a6 < 25: st += [('BACKGROUND', (0, i), (-1, i), colors.HexColor('#fdecea'))]
    elif a6 >= 50: st += [('BACKGROUND', (0, i), (-1, i), colors.HexColor('#eaf6ee'))]
t.setStyle(TableStyle(st))
left = [Paragraph('Where we lost it: utilisation by hour', H2),
        Paragraph('Red rows are below 25% utilisation, green above 50%. Δ is highlighted where the '
                  'drop against last August is 30 pp or more.', SM), Spacer(1, 1.5 * mm), t]

hrows = [[''] + [Paragraph(f'<b>{h}</b>', S('hh', 5.3, colors.white)) for h in range(7, 24)]]
for dw, vals in DOWH.items():
    hrows.append([Paragraph(f'<b>{dw}</b>', S('dw', 6.3))] +
                 [('' if v == 0 else (f'{v:.0f}' if v == int(v) else f'{v:.1f}')) for v in vals])
ht = Table(hrows, colWidths=[RW * 0.09] + [RW * 0.91 / 17] * 17,
           rowHeights=[4.4 * mm] + [4.8 * mm] * len(DOWH))
hs = [('FONT', (0, 0), (-1, -1), REG, 5.5), ('BACKGROUND', (0, 0), (-1, 0), NAVY),
      ('ALIGN', (1, 0), (-1, -1), 'CENTER'), ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
      ('LEFTPADDING', (0, 0), (-1, -1), 0), ('RIGHTPADDING', (0, 0), (-1, -1), 0),
      ('TOPPADDING', (0, 0), (-1, -1), 1), ('BOTTOMPADDING', (0, 0), (-1, -1), 1),
      ('GRID', (0, 0), (-1, -1), 0.25, colors.white)]
for ri, (dw, vals) in enumerate(DOWH.items(), start=1):
    for ci, v in enumerate(vals, start=1):
        a = min(1.0, v / 6.0)
        hs.append(('BACKGROUND', (ci, ri), (ci, ri),
                   colors.Color(31 / 255, 56 / 255, 100 / 255, alpha=0.08 + a * 0.85)))
        if a > 0.55: hs.append(('TEXTCOLOR', (ci, ri), (ci, ri), colors.white))
ht.setStyle(TableStyle(hs))

mrows = [[Paragraph(f'<b>{x}</b>', S('m', 6.6, colors.white))
          for x in ['Court-hours per day', 'Aug 25', 'Aug 26', 'Δ']]]
for nm, a5, a6 in MIX:
    mrows.append([nm, f'{a5:.1f}', f'{a6:.1f}', f'{a6 - a5:+.1f}'])
mrows.append([Paragraph('<b>Total</b>', S('mt', 6.9, colors.black, True)),
              Paragraph('<b>57.3</b>', S('mt2', 6.9, colors.black, True)),
              Paragraph('<b>35.5</b>', S('mt3', 6.9, colors.black, True)),
              Paragraph('<b>−21.8</b>', S('mt4', 6.9, RED, True))])
mt = Table(mrows, colWidths=[RW * .43, RW * .19, RW * .19, RW * .19],
           rowHeights=[5 * mm] + [4.4 * mm] * (len(MIX) + 1))
mt.setStyle(TableStyle([('FONT', (0, 0), (-1, -1), REG, 6.9),
                        ('BACKGROUND', (0, 0), (-1, 0), NAVY),
                        ('ALIGN', (1, 0), (-1, -1), 'RIGHT'),
                        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                        ('LINEBELOW', (0, 0), (-1, -1), 0.3, LINE),
                        ('LINEABOVE', (0, -1), (-1, -1), 0.8, NAVY),
                        ('TEXTCOLOR', (3, 1), (3, -2), RED),
                        ('LEFTPADDING', (0, 0), (-1, -1), 4), ('RIGHTPADDING', (0, 0), (-1, -1), 4),
                        ('TOPPADDING', (0, 0), (-1, -1), 1), ('BOTTOMPADDING', (0, 0), (-1, -1), 1)]))

facts = [
    ('Tournaments disappeared.',
     'Last August they produced 4.8 court-hours a day — about 148 over the month. This August: zero. '
     'It is the single format that visibly held last summer together.'),
    ('The collapse is in prime, not in the midday heat.',
     'Against last August: 18:00 −39 pp, 11:00 −38, 17:00 and 22:00 −34, 10:00 −32, 19:00 −31. '
     'The 13:00–15:00 dip only lost 10–15 pp because it was always weak.'),
    ('People book late.',
     '25% of bookings are made less than 24 hours ahead and 40% less than 3 days ahead. '
     'A two-week campaign will not land. A promotion has to target a slot 2–4 days out.'),
    ('More than half of our clients come once.',
     '810 unique clients in June–August, 448 of them (55%) made exactly one booking. Only 121 played '
     'five times or more. We already have their contacts.'),
]
right = [Paragraph('Where the holes are: free court-hours per day', H2),
         Paragraph('Darker means emptier. Maximum is 6 (all courts free for that hour). '
                   'Thu and Fri are not in the 1–5 August sample.', SM),
         Spacer(1, 1.5 * mm), ht, Spacer(1, 3 * mm),
         Paragraph('What we stopped doing', H2), Spacer(1, 1.2 * mm), mt, Spacer(1, 3 * mm)]
for a, b in facts:
    right.append(Paragraph(f'<b>{a}</b> {b}', TXT))
    right.append(Spacer(1, 1.3 * mm))

E.append(Table([[left, '', right]], colWidths=[LW, W * 0.02, RW],
               style=TableStyle([('VALIGN', (0, 0), (-1, -1), 'TOP'),
                                 ('LEFTPADDING', (0, 0), (-1, -1), 0),
                                 ('RIGHTPADDING', (0, 0), (-1, -1), 0)])))
E.append(Spacer(1, 2.5 * mm))
E.append(Table([[Paragraph(
    '<b>Rules for today.</b> An idea counts only if you name four things: <b>which slot, who owns it, '
    'launch date, how many court-hours it adds.</b> Anything that cannot start before 15 August is out '
    'of scope today. No new discounts: we already average 14% on Fazaa and 26% on APC. Filling with '
    'coaching is not the answer either — gross profit per court-hour is AED 257 for a rental, 169 for '
    'a lesson, 99 for a ladies group.', S('r', 7.3, colors.black, ld=9.8))]], colWidths=[W],
    style=TableStyle([('BACKGROUND', (0, 0), (-1, -1), BG), ('BOX', (0, 0), (-1, -1), 0.6, BLUE),
                      ('LEFTPADDING', (0, 0), (-1, -1), 7), ('RIGHTPADDING', (0, 0), (-1, -1), 7),
                      ('TOPPADDING', (0, 0), (-1, -1), 5), ('BOTTOMPADDING', (0, 0), (-1, -1), 5)])))

# ---------------- page 2 ----------------
E.append(PageBreak())
E.append(Paragraph('Running the session · facilitator copy, do not project', H1))
E.append(Paragraph('45 minutes · the team was asked for 2–3 ideas each · goal is to leave with three '
                   'decisions, each with an owner and a date', SUB))
E.append(Spacer(1, 4 * mm))

AG = [('0–5', 'Put the five numbers from page 1 on screen. Lead with “last August was 57.9%”. '
               'No discussion yet.'),
      ('5–8', 'Rules: slot, owner, date, court-hours. Everything else goes to the parking lot.'),
      ('8–25', 'Round of ideas, 2 minutes each. <b>No discussion, no criticism.</b> '
               'You capture everything in one table on screen.'),
      ('25–30', 'Your three ideas — only after everyone has spoken.'),
      ('30–40', 'Prioritise out loud: court-hours in August × can it start before 15 August.'),
      ('40–48', 'Pick three. Owner, date, how we measure. Everything else to the parking lot.')]
rows = [[Paragraph('<b>Min</b>', S('x', 7.3, colors.white)),
         Paragraph('<b>What happens</b>', S('x', 7.3, colors.white))]]
rows += [[m, Paragraph(t, TXT)] for m, t in AG]
ag = Table(rows, colWidths=[W * 0.07, W * 0.41])
ag.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, 0), NAVY), ('FONT', (0, 0), (-1, -1), REG, 7.3),
                        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                        ('LINEBELOW', (0, 0), (-1, -1), 0.3, LINE),
                        ('LEFTPADDING', (0, 0), (-1, -1), 5), ('TOPPADDING', (0, 0), (-1, -1), 3),
                        ('BOTTOMPADDING', (0, 0), (-1, -1), 3)]))
left2 = [Paragraph('Timing', H2), Spacer(1, 1.5 * mm), ag, Spacer(1, 4 * mm),
         Paragraph('The one facilitation rule that matters', H2), Spacer(1, 1 * mm),
         Paragraph('<b>Do not put your ideas on the table first.</b> If you do, the team will echo you '
                   'instead of thinking. Hold them until minute 25.', TXT), Spacer(1, 2 * mm),
         Paragraph('Ban the word “marketing” unless it comes with a specific slot and a date. '
                   'It is the only way to avoid leaving with a wish list.', TXT), Spacer(1, 2 * mm),
         Paragraph('If the room drifts into “it is summer, nothing works” — go back to 57.9%. '
                   'Same month, same heat, same city, last year.', TXT)]

IDEAS = [
    ('1. Bring tournaments back — the clearest gap',
     'Last August tournaments produced 148 court-hours; this August, none. One Americano is 3 hours '
     '× 6 courts = 18 court-hours in a single go, plus new faces in the database. Saturday evening is '
     'completely empty right now (all 6 courts free from 17:00 onwards). Two events in August = 36 '
     'court-hours and a repaired funnel. This is the highest-confidence idea because it already worked.'),
    ('2. Late-night slot 21:30–23:00 at a flat price',
     '22:00 sits at 7% and 23:00 at 2% — that is 5.6 and 5.9 free court-hours every single day, around '
     '350 a month. It is also the cheapest hour we sell: AED 278 vs 453 at 18:00. Offer a flat AED 199 '
     'per hour or 299 for 90 minutes after 21:30. No cannibalisation: those hours are empty anyway. '
     'Even 20% take-up is roughly AED 14,000 a month. The only real question is staffing past midnight.'),
    ('3. Win back the 448 one-time clients',
     'We have a wa_id for all of them. A personal message with a <b>specific slot 2–4 days out</b> — not '
     '“come back”, but “Tuesday 19:00, court 3, held for you until tomorrow”. 40% of bookings happen '
     'inside 3 days, so that is exactly the horizon that converts. A 5% response is 22 bookings and '
     'about 30 court-hours. Cost is zero, only reception time. Can start tomorrow.'),
    ('And one decision, not an idea',
     '<b>Formally close the outdoor courts until the end of September.</b> 2% utilisation is not a '
     'marketing problem, it is 45 degrees. Closing them cuts lighting and maintenance and stops '
     'distorting the metric.'),
]
right2 = [Paragraph('The three ideas I bring', H2), Spacer(1, 1 * mm)]
for a, b in IDEAS:
    right2.append(Paragraph(f'<b>{a}</b>', S('i1', 7.7, BLUE, True)))
    right2.append(Paragraph(b, TXT))
    right2.append(Spacer(1, 2.1 * mm))

E.append(Table([[left2, '', right2]], colWidths=[W * 0.48, W * 0.03, W * 0.49],
               style=TableStyle([('VALIGN', (0, 0), (-1, -1), 'TOP'),
                                 ('LEFTPADDING', (0, 0), (-1, -1), 0),
                                 ('RIGHTPADDING', (0, 0), (-1, -1), 0)])))
E.append(Spacer(1, 2 * mm))
E.append(Table([[Paragraph(
    '<b>How to close.</b> Three ideas, three owners, three dates. And one sentence out loud: '
    '“next week, same meeting, we look at the court-hours each of the three delivered.” '
    'Without that, this was a conversation, not a decision.', S('r2', 7.3, colors.black, ld=9.8))]],
    colWidths=[W], style=TableStyle([('BACKGROUND', (0, 0), (-1, -1), BG),
                                     ('BOX', (0, 0), (-1, -1), 0.6, BLUE),
                                     ('LEFTPADDING', (0, 0), (-1, -1), 7),
                                     ('RIGHTPADDING', (0, 0), (-1, -1), 7),
                                     ('TOPPADDING', (0, 0), (-1, -1), 5),
                                     ('BOTTOMPADDING', (0, 0), (-1, -1), 5)])))
doc.build(E)
print('written', OUT)
