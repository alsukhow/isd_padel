#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Two separate EN packs: 1) data for the team, 2) facilitation copy."""
import os, sys
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, Frame, PageTemplate, Paragraph, Spacer,
                                Table, TableStyle)
from reportlab.lib.styles import ParagraphStyle

OUTDIR = os.environ.get('OUTDIR', '.')
REG, BLD = 'Helvetica', 'Helvetica-Bold'
r_, b_ = ('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
          '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf')
if os.path.exists(r_):
    pdfmetrics.registerFont(TTFont('DJ', r_)); pdfmetrics.registerFont(TTFont('DJB', b_))
    REG, BLD = 'DJ', 'DJB'

NAVY = colors.HexColor('#1f3864'); BLUE = colors.HexColor('#2e75b6')
RED = colors.HexColor('#c0392b'); GREEN = colors.HexColor('#0a7d3f')
GREY = colors.HexColor('#6b7a90'); LINE = colors.HexColor('#d8dee8')
BG = colors.HexColor('#f2f5fa'); FOCUS = colors.HexColor('#dbe7f6'); FOCUSH = colors.HexColor('#14284a')

S = lambda n, sz, c=colors.black, b=False, ld=None: ParagraphStyle(
    n, fontName=BLD if b else REG, fontSize=sz, textColor=c, leading=ld or sz * 1.22)
H1 = S('h1', 15, NAVY, True); SUB = S('sub', 8.2, GREY, ld=10)
H2 = S('h2', 9, NAVY, True); TXT = S('t', 7.5, colors.black, ld=9.5)
SM = S('sm', 6.5, GREY, ld=8.2)

# hour, Aug-25 %, Jul-26 %, Aug-26 %, free h/day, AED/h achieved, AED lost/day
HOURS = [
    ('07:00', 37, 38, 27, 4.4, 284, 1252), ('08:00', 53, 47, 33, 4.0, 334, 1335),
    ('09:00', 70, 59, 48, 3.1, 351, 1087), ('10:00', 72, 61, 40, 3.6, 365, 1314),
    ('11:00', 66, 54, 28, 4.3, 381, 1637), ('12:00', 49, 43, 38, 3.7, 347, 1285),
    ('13:00', 36, 33, 23, 4.6, 339, 1562), ('14:00', 35, 25, 20, 4.8, 349, 1676),
    ('15:00', 41, 41, 32, 4.1, 395, 1619), ('16:00', 62, 66, 40, 3.6, 380, 1367),
    ('17:00', 78, 65, 43, 3.4, 379, 1289), ('18:00', 81, 80, 42, 3.5, 441, 1543),
    ('19:00', 80, 74, 48, 3.1, 421, 1306), ('20:00', 79, 79, 63, 2.2, 385, 847),
    ('21:00', 72, 68, 50, 3.0, 384, 1151), ('22:00', 41, 35, 7, 5.6, 396, 2217),
    ('23:00', 3, 4, 2, 5.9, 280, 1651),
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


def newdoc(path, title):
    d = BaseDocTemplate(path, pagesize=landscape(A4), leftMargin=11 * mm, rightMargin=11 * mm,
                        topMargin=9 * mm, bottomMargin=8 * mm, title=title)
    d.addPageTemplates([PageTemplate(id='p', frames=[Frame(
        d.leftMargin, d.bottomMargin, d.width, d.height, id='f',
        leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)])])
    return d


def box(el, fill=BG, edge=BLUE, W=0):
    return Table([[el]], colWidths=[W], style=TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), fill), ('BOX', (0, 0), (-1, -1), 0.6, edge),
        ('LEFTPADDING', (0, 0), (-1, -1), 7), ('RIGHTPADDING', (0, 0), (-1, -1), 7),
        ('TOPPADDING', (0, 0), (-1, -1), 5), ('BOTTOMPADDING', (0, 0), (-1, -1), 5)]))


# ==================================================== PAGE 1 — data pack
def build_data():
    doc = newdoc(os.path.join(OUTDIR, 'Padel_August_1_Data_EN.pdf'), 'Padel — August utilisation')
    W = doc.width; E = []
    E.append(Paragraph('Court utilisation — August 2026', H1))
    E.append(Paragraph('Padel team working session · 6 August 2026 · all figures cover the 6 working '
                       'courts (5 indoor + Central). Outdoor courts run at 2% in August and are '
                       'excluded — that is heat, not demand.', SUB))
    E.append(Spacer(1, 2.6 * mm))

    def kpi(t, v, d, col=NAVY, fill=colors.white, edge=LINE):
        return Table([[Paragraph(t, S('k1', 6.3, GREY, True))],
                      [Paragraph(v, S('k2', 15.5, col, True))],
                      [Paragraph(d, S('k3', 6.3, GREY, ld=7.8))]],
                     colWidths=[W / 5 - 3 * mm], rowHeights=[4.2 * mm, 7.2 * mm, 7.6 * mm],
                     style=TableStyle([('BOX', (0, 0), (-1, -1), 0.8, edge),
                                       ('BACKGROUND', (0, 0), (-1, -1), fill),
                                       ('LEFTPADDING', (0, 0), (-1, -1), 5),
                                       ('TOPPADDING', (0, 0), (-1, -1), 2),
                                       ('BOTTOMPADDING', (0, 0), (-1, -1), 0)]))

    E.append(Table([[kpi('August 2026, days 1–5', '35.9%', 'utilisation, 6 working courts'),
                     kpi('August 2025, full month', '57.9%', 'the same month last year', GREEN),
                     kpi('Year-on-year gap', '−22 pp', 'this is not seasonality', RED),
                     kpi('Lost every day', 'AED 24,138', '63.5 free court-hours a day', RED),
                     kpi('TARGET: match Aug 2025', '57.9%', 'needs 62.1% over the remaining 26 days',
                         GREEN, colors.HexColor('#eaf6ee'), GREEN)]],
                   colWidths=[W / 5] * 5,
                   style=TableStyle([('LEFTPADDING', (0, 0), (-1, -1), 0),
                                     ('RIGHTPADDING', (0, 0), (-1, -1), 0),
                                     ('VALIGN', (0, 0), (-1, -1), 'TOP')])))
    E.append(Spacer(1, 2.4 * mm))
    E.append(box(Paragraph(
        '<b>August is not a dead month</b> — last August ran at <b>57.9%</b>, higher than July 2025 at '
        '56.5%. The question is not “how do we survive the summer”, it is <b>“what did we do last '
        'August that we are not doing now”.</b> <b>The target is to match it:</b> <b>61.5 court-hours '
        'a day</b> for the rest of August against 35.5 today — <b>+26 a day</b>, or 676 extra '
        'court-hours ≈ <b>AED 237,000</b>.', S('lead', 8.1, colors.black, ld=10.4)),
        colors.HexColor('#eaf6ee'), GREEN, W))
    E.append(Spacer(1, 2.8 * mm))

    LW, RW = W * 0.565, W * 0.415
    hd = ['Hour', 'Aug 25\n%', 'Jul 26\n%', 'Aug 26\n%', 'Δ vs Aug 25,\npp', 'Free\nh/day',
          'AED/h\nachieved', 'AED lost\nper day']
    rows = [[Paragraph(f'<b>{h}</b>', S('c', 6.4, colors.white, ld=7.4)) for h in hd]]
    for h, a5, j6, a6, fr, rate, lost in HOURS:
        rows.append([h, f'{a5}%', f'{j6}%', f'{a6}%', f'{a6 - a5:+d} pp', f'{fr:.1f}',
                     f'{rate}', f'{lost:,}'])
    rows.append([Paragraph('<b>Total</b>', S('tt', 6.9, colors.black, True)), '', '', '', '',
                 Paragraph('<b>63.5</b>', S('t2', 6.9, colors.black, True)), '',
                 Paragraph('<b>24,138</b>', S('t3', 6.9, RED, True))])
    t = Table(rows, colWidths=[LW * x for x in (.115, .105, .105, .115, .155, .12, .13, .155)],
              rowHeights=[8.4 * mm] + [4.15 * mm] * len(HOURS) + [4.8 * mm])
    n = len(HOURS)
    st = [('FONT', (0, 1), (-1, -1), REG, 6.9), ('BACKGROUND', (0, 0), (-1, 0), NAVY),
          ('BACKGROUND', (3, 0), (3, 0), FOCUSH),
          ('ALIGN', (1, 0), (-1, -1), 'RIGHT'), ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
          ('LINEBELOW', (0, 0), (-1, -1), 0.3, LINE),
          ('LINEBEFORE', (3, 0), (3, n), 1.1, NAVY), ('LINEAFTER', (3, 0), (3, n), 1.1, NAVY),
          ('LINEABOVE', (0, n + 1), (-1, n + 1), 0.9, NAVY),
          ('LEFTPADDING', (0, 0), (-1, -1), 3), ('RIGHTPADDING', (0, 0), (-1, -1), 3),
          ('TOPPADDING', (0, 0), (-1, -1), 1), ('BOTTOMPADDING', (0, 0), (-1, -1), 1)]
    for i, (h, a5, j6, a6, fr, rate, lost) in enumerate(HOURS, start=1):
        st.append(('BACKGROUND', (3, i), (3, i), FOCUS))          # подсветка колонки Aug 26
        st.append(('FONT', (3, i), (3, i), BLD, 6.9))
        if a6 - a5 <= -30:
            st += [('TEXTCOLOR', (4, i), (4, i), RED), ('FONT', (4, i), (4, i), BLD, 6.9)]
        if lost >= 1600:
            st += [('TEXTCOLOR', (7, i), (7, i), RED), ('FONT', (7, i), (7, i), BLD, 6.9)]
        if a6 < 25:
            st += [('BACKGROUND', (0, i), (2, i), colors.HexColor('#fdecea')),
                   ('BACKGROUND', (4, i), (-1, i), colors.HexColor('#fdecea'))]
        elif a6 >= 50:
            st += [('BACKGROUND', (0, i), (2, i), colors.HexColor('#eaf6ee')),
                   ('BACKGROUND', (4, i), (-1, i), colors.HexColor('#eaf6ee'))]
    t.setStyle(TableStyle(st))
    left = [Paragraph('Where we lost it: utilisation by hour', H2),
            Paragraph('<b>Δ is in percentage points of utilisation</b>: 18:00 went 81% → 42%, so '
                      '−39 pp. <b>AED/h achieved</b> = what a sold court-hour actually earned in that '
                      'hour over Jun–Aug 2026. <b>AED lost per day</b> = free hours × that rate, at '
                      'our own prices, no discount assumed. Red rows below 25% utilisation, green '
                      'above 50%.', SM), Spacer(1, 1.2 * mm), t]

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
    mrows.append([Paragraph('<b>Total</b>', S('m1', 6.9, colors.black, True)),
                  Paragraph('<b>57.3</b>', S('m2', 6.9, colors.black, True)),
                  Paragraph('<b>35.5</b>', S('m3', 6.9, colors.black, True)),
                  Paragraph('<b>−21.8</b>', S('m4', 6.9, RED, True))])
    mt = Table(mrows, colWidths=[RW * .43, RW * .19, RW * .19, RW * .19],
               rowHeights=[5 * mm] + [4.4 * mm] * (len(MIX) + 1))
    mt.setStyle(TableStyle([('FONT', (0, 0), (-1, -1), REG, 6.9),
                            ('BACKGROUND', (0, 0), (-1, 0), NAVY),
                            ('BACKGROUND', (2, 1), (2, -1), FOCUS),
                            ('ALIGN', (1, 0), (-1, -1), 'RIGHT'),
                            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                            ('LINEBELOW', (0, 0), (-1, -1), 0.3, LINE),
                            ('LINEABOVE', (0, -1), (-1, -1), 0.8, NAVY),
                            ('TEXTCOLOR', (3, 1), (3, -2), RED),
                            ('LEFTPADDING', (0, 0), (-1, -1), 4),
                            ('RIGHTPADDING', (0, 0), (-1, -1), 4),
                            ('TOPPADDING', (0, 0), (-1, -1), 1),
                            ('BOTTOMPADDING', (0, 0), (-1, -1), 1)]))

    facts = [
        ('Tournaments disappeared.',
         'Last August they produced 4.8 court-hours a day, about 148 over the month. This August: '
         'zero. It is the one format that visibly held last summer together.'),
        ('The collapse is in prime, not in the midday heat.',
         'Against last August: 18:00 −39 pp, 11:00 −38, 17:00 −35, 22:00 −34, 10:00 and 19:00 −32. '
         'The 13:00–15:00 dip lost only 10–15 pp because it was always weak.'),
        ('22:00 is our single biggest hole — and it is not a pricing problem.',
         '5.6 free court-hours every day, AED 2,217 lost daily. When that hour does sell it earns '
         'AED 396 — in line with prime. It needs to be visible and staffed, not discounted.'),
        ('People book late.',
         '25% of bookings are made inside 24 hours, 40% inside 3 days. A two-week campaign will not '
         'land; a promotion has to target a slot 2–4 days out.'),
        ('More than half of our clients come once.',
         '810 unique clients in June–August, 448 of them (55%) booked exactly once. Only 121 played '
         'five times or more. We already have their contacts.'),
    ]
    right = [Paragraph('Where the holes are: free court-hours per day', H2),
             Paragraph('Darker means emptier. Maximum is 6 — every court free for that hour. '
                       'Thu and Fri are not in the 1–5 August sample.', SM),
             Spacer(1, 1.2 * mm), ht, Spacer(1, 2.4 * mm),
             Paragraph('What we stopped doing', H2), Spacer(1, 1 * mm), mt, Spacer(1, 2.4 * mm)]
    FTXT = S('ft', 7.2, colors.black, ld=8.9)
    for a, b in facts:
        right.append(Paragraph(f'<b>{a}</b> {b}', FTXT)); right.append(Spacer(1, 1.1 * mm))

    E.append(Table([[left, '', right]], colWidths=[LW, W * 0.02, RW],
                   style=TableStyle([('VALIGN', (0, 0), (-1, -1), 'TOP'),
                                     ('LEFTPADDING', (0, 0), (-1, -1), 0),
                                     ('RIGHTPADDING', (0, 0), (-1, -1), 0)])))
    E.append(Spacer(1, 2.2 * mm))
    E.append(box(Paragraph(
        '<b>Rules for today.</b> An idea counts only if you name four things: <b>which slot, who owns '
        'it, launch date, how many court-hours it adds.</b> Anything that cannot start before '
        '15 August is out of scope today. No new discounts: we already average 14% on Fazaa and 26% '
        'on APC. Filling with coaching is not the answer either — gross profit per court-hour is '
        'AED 257 for a rental, 169 for a lesson, 99 for a ladies group.',
        S('r', 7.3, colors.black, ld=9.8)), BG, BLUE, W))
    doc.build(E); print('written', doc.filename)


# ==================================================== PAGE 2 — facilitation
def build_fac():
    doc = newdoc(os.path.join(OUTDIR, 'Padel_August_2_Facilitation_EN.pdf'), 'Padel — running the session')
    W = doc.width; E = []
    E.append(Paragraph('Running the session · facilitator copy', H1))
    E.append(Paragraph('45 minutes · the team was asked for 2–3 ideas each · goal is to leave with '
                       'three decisions, each with an owner and a date · do not project this page', SUB))
    E.append(Spacer(1, 4 * mm))
    E.append(box(Paragraph(
        '<b>The number to lead with: 57.9%.</b> That is what August did last year. Today we are at '
        '35.9%. The target is to match last August, which needs <b>61.5 court-hours a day</b> for the '
        'remaining 26 days against 35.5 today. Every empty day costs <b>AED 24,138</b>.',
        S('lead2', 8.3, colors.black, ld=11)), colors.HexColor('#eaf6ee'), GREEN, W))
    E.append(Spacer(1, 4 * mm))

    AG = [('0–5', 'Put the five numbers on screen. Lead with “last August was 57.9%”. No discussion yet.'),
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
    ag.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, 0), NAVY),
                            ('FONT', (0, 0), (-1, -1), REG, 7.3),
                            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                            ('LINEBELOW', (0, 0), (-1, -1), 0.3, LINE),
                            ('LEFTPADDING', (0, 0), (-1, -1), 5),
                            ('TOPPADDING', (0, 0), (-1, -1), 3),
                            ('BOTTOMPADDING', (0, 0), (-1, -1), 3)]))
    left = [Paragraph('Timing', H2), Spacer(1, 1.5 * mm), ag, Spacer(1, 4 * mm),
            Paragraph('The rules that matter', H2), Spacer(1, 1 * mm),
            Paragraph('<b>Do not put your ideas on the table first.</b> If you do, the team echoes you '
                      'instead of thinking. Hold them until minute 25.', TXT), Spacer(1, 2 * mm),
            Paragraph('<b>Ban the word “marketing”</b> unless it comes with a specific slot and a '
                      'date. It is the only way to avoid leaving with a wish list.', TXT),
            Spacer(1, 2 * mm),
            Paragraph('<b>If the room drifts into “it is summer, nothing works” — go back to 57.9%.</b> '
                      'Same month, same heat, same city, last year.', TXT), Spacer(1, 2 * mm),
            Paragraph('<b>Make the target concrete:</b> +26 court-hours a day. Not “more bookings”. '
                      'Every idea should be scored against that number.', TXT)]

    IDEAS = [
        ('1. Bring tournaments back — the clearest gap',
         'Last August tournaments produced 148 court-hours; this August, none. One Americano is 3 hours '
         '× 6 courts = 18 court-hours in a single go, plus new faces in the database. Saturday evening '
         'is completely empty right now — all 6 courts free from 17:00 onwards. Four events in August '
         'would be 72 court-hours. Highest confidence of anything on this list, because it already '
         'worked in this exact month.'),
        ('2. Sell 21:30–23:00 — biggest hole, and not a pricing problem',
         '22:00 has 5.6 free court-hours every day and costs us AED 2,217 daily. When it sells it earns '
         'AED 396/h, in line with prime — so <b>do not discount it</b>. It needs visibility and staffing: '
         'put it on the booking page as a named late slot, tell the regulars it exists, keep reception '
         'until midnight. Even half-filling it is ~28 court-hours a week.'),
        ('3. Win back the 448 one-time clients',
         'We have a wa_id for all of them. A personal message with a <b>specific slot 2–4 days out</b> — '
         'not “come back”, but “Tuesday 19:00, court 3, held for you until tomorrow”. 40% of bookings '
         'happen inside 3 days, so that is the horizon that converts. A 5% response is 22 bookings, '
         'about 30 court-hours. Cost is zero, only reception time. Can start tomorrow.'),
        ('And one decision, not an idea',
         '<b>Formally close the outdoor courts until the end of September.</b> 2% utilisation is not a '
         'marketing problem, it is 45 degrees. Closing them cuts lighting and maintenance and stops '
         'distorting the metric.'),
    ]
    right = [Paragraph('The three ideas I bring', H2), Spacer(1, 1 * mm)]
    for a, b in IDEAS:
        right.append(Paragraph(f'<b>{a}</b>', S('i1', 7.7, BLUE, True)))
        right.append(Paragraph(b, TXT)); right.append(Spacer(1, 2.1 * mm))

    E.append(Table([[left, '', right]], colWidths=[W * 0.48, W * 0.03, W * 0.49],
                   style=TableStyle([('VALIGN', (0, 0), (-1, -1), 'TOP'),
                                     ('LEFTPADDING', (0, 0), (-1, -1), 0),
                                     ('RIGHTPADDING', (0, 0), (-1, -1), 0)])))
    E.append(Spacer(1, 2 * mm))
    E.append(box(Paragraph(
        '<b>How to close.</b> Three ideas, three owners, three dates. And one sentence out loud: '
        '“next week, same meeting, we look at the court-hours each of the three delivered.” '
        'Without that, this was a conversation, not a decision.', S('r2', 7.3, colors.black, ld=9.8)),
        BG, BLUE, W))
    doc.build(E); print('written', doc.filename)


build_data(); build_fac()
