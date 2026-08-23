#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Одностраничник к брейншторму по загрузке кортов (август 2026)."""
import os
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, Frame, PageTemplate, Paragraph, Spacer,
                                Table, TableStyle, KeepTogether)
from reportlab.lib.styles import ParagraphStyle

OUT = os.environ.get('OUT', 'Padel_August_Brainstorm.pdf')

# кириллические шрифты
CAND = [('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
         '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf')]
REG, BLD = 'Helvetica', 'Helvetica-Bold'
for r, b in CAND:
    if os.path.exists(r):
        pdfmetrics.registerFont(TTFont('DJ', r)); pdfmetrics.registerFont(TTFont('DJB', b))
        REG, BLD = 'DJ', 'DJB'; break

NAVY = colors.HexColor('#1f3864'); BLUE = colors.HexColor('#2e75b6')
RED = colors.HexColor('#c0392b'); GREEN = colors.HexColor('#0a7d3f')
GREY = colors.HexColor('#6b7a90'); LINE = colors.HexColor('#d8dee8')
BG = colors.HexColor('#f2f5fa')

S = lambda n, sz, c=colors.black, b=False, ld=None, sp=0: ParagraphStyle(
    n, fontName=BLD if b else REG, fontSize=sz, textColor=c,
    leading=ld or sz * 1.22, spaceAfter=sp)
H1 = S('h1', 15, NAVY, True); SUB = S('sub', 8.2, GREY)
H2 = S('h2', 9, NAVY, True, sp=2); TXT = S('t', 7.6, colors.black, ld=9.6)
SM = S('sm', 6.6, GREY, ld=8.2)

# ---------------- данные ----------------
HOURS = [
    ('07:00', 38, 27, 4.4, 292), ('08:00', 47, 33, 4.0, 347), ('09:00', 59, 48, 3.1, 403),
    ('10:00', 61, 40, 3.6, 360), ('11:00', 54, 28, 4.3, 421), ('12:00', 43, 38, 3.7, 343),
    ('13:00', 33, 23, 4.6, 376), ('14:00', 25, 20, 4.8, 300), ('15:00', 41, 32, 4.1, 357),
    ('16:00', 66, 40, 3.6, 441), ('17:00', 65, 43, 3.4, 356), ('18:00', 80, 42, 3.5, 453),
    ('19:00', 74, 48, 3.1, 381), ('20:00', 79, 63, 2.2, 403), ('21:00', 68, 50, 3.0, 320),
    ('22:00', 35, 7, 5.6, 278), ('23:00', 4, 2, 5.9, 240),
]
DOWH = {
    'Пн': [6.0,5.0,4.0,4.5,4.5,4.5,6.0,6.0,4.0,3.0,3.0,3.0,3.5,2.5,4.0,6.0,6.0],
    'Вт': [5.5,4.0,2.5,4.0,4.5,5.5,6.0,6.0,6.0,4.0,1.5,3.0,3.0,0.0,2.0,5.5,6.0],
    'Ср': [2.0,4.0,3.0,3.0,5.0,3.5,4.0,6.0,3.5,3.0,2.5,3.0,0.0,0.0,0.5,5.0,5.5],
    'Сб': [3.0,2.0,1.0,2.0,2.5,5.0,6.0,4.0,3.0,4.0,5.5,5.0,6.0,6.0,6.0,6.0,6.0],
    'Вс': [5.5,5.0,5.0,4.5,5.0,0.0,1.0,2.0,4.0,4.0,4.5,3.5,3.0,2.5,2.5,5.5,6.0],
}

doc = BaseDocTemplate(OUT, pagesize=landscape(A4),
                      leftMargin=11 * mm, rightMargin=11 * mm,
                      topMargin=9 * mm, bottomMargin=8 * mm,
                      title='Padel — загрузка августа')
W = doc.width
doc.addPageTemplates([PageTemplate(id='p', frames=[Frame(doc.leftMargin, doc.bottomMargin,
                                                         doc.width, doc.height, id='f',
                                                         leftPadding=0, rightPadding=0,
                                                         topPadding=0, bottomPadding=0)])])
E = []
E.append(Paragraph('Загрузка кортов — август 2026', H1))
E.append(Paragraph('Материал к встрече команды падел · 6 августа 2026 · данные по 6 рабочим кортам '
                   '(5 indoor + Central); аутдор в августе загружен на 2% и в расчёт не входит', SUB))
E.append(Spacer(1, 4 * mm))

# ---------- KPI ----------
def kpi(t, v, d, col=NAVY):
    return Table([[Paragraph(t, S('k1', 6.4, GREY, True))],
                  [Paragraph(v, S('k2', 16, col, True))],
                  [Paragraph(d, S('k3', 6.4, GREY, ld=8))]],
                 colWidths=[W / 4 - 3 * mm], rowHeights=[4.4 * mm, 7.6 * mm, 8 * mm],
                 style=TableStyle([('BOX', (0, 0), (-1, -1), 0.6, LINE),
                                   ('BACKGROUND', (0, 0), (-1, -1), colors.white),
                                   ('LEFTPADDING', (0, 0), (-1, -1), 5),
                                   ('TOPPADDING', (0, 0), (-1, -1), 2),
                                   ('BOTTOMPADDING', (0, 0), (-1, -1), 0)]))

E.append(Table([[kpi('Загрузка 1–5 августа', '35,9%', 'на 6 рабочих кортах'),
                 kpi('Тот же месяц год назад', '57,9%', '−22 п.п. год к году', RED),
                 kpi('Простой за 5 дней', '317,5 ч', '≈ 111 000 AED непроданных корт-часов', RED),
                 kpi('Цель на август', '+5 п.п.', '153 корт-часа = 5 часов в день', GREEN)]],
               colWidths=[W / 4] * 4,
               style=TableStyle([('LEFTPADDING', (0, 0), (-1, -1), 0),
                                 ('RIGHTPADDING', (0, 0), (-1, -1), 0),
                                 ('VALIGN', (0, 0), (-1, -1), 'TOP')])))
E.append(Spacer(1, 4 * mm))

# ---------- две колонки ----------
LW, RW = W * 0.53, W * 0.45

# левая: часы
hd = ['Час', 'Июль', 'Август', 'Δ п.п.', 'Свободно\nч/день', 'AED\nза час']
rows = [[Paragraph(f'<b>{h}</b>', S('c', 7)) for h in hd]]
for h, j, a, fr, rate in HOURS:
    rows.append([h, f'{j}%', f'{a}%', f'{a - j:+d}', f'{fr:.1f}'.replace('.', ','), f'{rate}'])
t = Table(rows, colWidths=[LW * x for x in (.14, .15, .16, .15, .21, .19)],
          rowHeights=[8 * mm] + [4.5 * mm] * len(HOURS))
st = [('FONT', (0, 0), (-1, 0), BLD, 7), ('FONT', (0, 1), (-1, -1), REG, 7),
      ('BACKGROUND', (0, 0), (-1, 0), NAVY), ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
      ('ALIGN', (1, 0), (-1, -1), 'RIGHT'), ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
      ('LINEBELOW', (0, 0), (-1, -1), 0.3, LINE),
      ('LEFTPADDING', (0, 0), (-1, -1), 4), ('RIGHTPADDING', (0, 0), (-1, -1), 4),
      ('TOPPADDING', (0, 0), (-1, -1), 1), ('BOTTOMPADDING', (0, 0), (-1, -1), 1)]
for i, (h, j, a, fr, rate) in enumerate(HOURS, start=1):
    d = a - j
    if d <= -22: st += [('TEXTCOLOR', (3, i), (3, i), RED), ('FONT', (3, i), (3, i), BLD, 7)]
    if a < 25: st += [('BACKGROUND', (0, i), (-1, i), colors.HexColor('#fdecea'))]
    elif a >= 50: st += [('BACKGROUND', (0, i), (-1, i), colors.HexColor('#eaf6ee'))]
t.setStyle(TableStyle(st))
left = [Paragraph('Что просело: загрузка по часам, июль → август', H2),
        Paragraph('Красное — загрузка ниже 25%. Зелёное — выше 50%. Δ выделено там, где падение '
                  'больше 22 п.п.', SM), Spacer(1, 1.5 * mm), t]

# правая: тепловая карта + факты
hcols = [f'{h}' for h in range(7, 24)]
hrows = [[''] + [Paragraph(f'<b>{c}</b>', S('hh', 5.4, colors.white)) for c in hcols]]
for dw, vals in DOWH.items():
    hrows.append([Paragraph(f'<b>{dw}</b>', S('dw', 6.6))] +
                 [('' if v == 0 else f'{v:.0f}' if v == int(v) else f'{v:.1f}'.replace('.', ','))
                  for v in vals])
cw = [RW * 0.075] + [RW * 0.925 / 17] * 17
ht = Table(hrows, colWidths=cw, rowHeights=[4.6 * mm] + [5 * mm] * len(DOWH))
hs = [('FONT', (0, 0), (-1, -1), REG, 5.6), ('BACKGROUND', (0, 0), (-1, 0), NAVY),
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

facts = [
    ('Провал не в дневную жару, а в прайм.',
     'Дневной провал 13–15 упал всего на 5–9 п.п. — он был всегда. '
     'Обвалились 18:00 (−38 п.п.), 22:00 (−29), 11:00 и 16:00 (−26), 19:00 (−25).'),
    ('Бронируют поздно.',
     'Медиана 156 часов, но 25% броней делается менее чем за сутки и 40% — менее чем за 3 дня. '
     'Кампания с горизонтом две недели не сработает: акция должна попадать на слот через 2–4 дня.'),
    ('Больше половины клиентов приходят один раз.',
     '810 уникальных клиентов за июнь–август, из них 448 (55%) сделали ровно одну бронь. '
     'Только 121 человек играл 5 раз и больше. Контакты уже есть — привлекать заново не нужно.'),
    ('В августе 2025 турниры дали 147 корт-часов.',
     'Это единственный формат, который в прошлом августе реально держал загрузку на 57,9%.'),
]
right = [Paragraph('Где пусто: свободных корт-часов в среднем за день', H2),
         Paragraph('Тёмное — больше пустых кортов. Максимум 6 (корт пуст весь час). '
                   'Чт и Пт в выборке 1–5 августа не попали.', SM),
         Spacer(1, 1.5 * mm), ht, Spacer(1, 3.5 * mm),
         Paragraph('Четыре факта, которые меняют выводы', H2)]
for a, b in facts:
    right.append(Paragraph(f'<b>{a}</b> {b}', TXT))
    right.append(Spacer(1, 1.4 * mm))

E.append(Table([[left, '', right]], colWidths=[LW, W * 0.02, RW],
               style=TableStyle([('VALIGN', (0, 0), (-1, -1), 'TOP'),
                                 ('LEFTPADDING', (0, 0), (-1, -1), 0),
                                 ('RIGHTPADDING', (0, 0), (-1, -1), 0)])))
E.append(Spacer(1, 3 * mm))

# ---------- нижняя полоса ----------
rules = ('<b>Правила встречи.</b> Идея принимается, только если названы четыре вещи: '
         '<b>какой слот, кто делает, дата запуска, сколько корт-часов даст.</b> '
         'Всё, что нельзя запустить до 15 августа, сегодня не обсуждаем — триал закончится раньше. '
         'Новые скидки не обсуждаем: средняя скидка уже 14% по Fazaa и 26% по APC. '
         'Заполнение коучингом тоже не решение: валовая прибыль на корт-час — аренда 257 AED, '
         'урок 169, женская группа 99.')
bar = Table([[Paragraph(rules, S('r', 7.4, colors.black, ld=10))]], colWidths=[W],
            style=TableStyle([('BACKGROUND', (0, 0), (-1, -1), BG),
                              ('BOX', (0, 0), (-1, -1), 0.6, BLUE),
                              ('LEFTPADDING', (0, 0), (-1, -1), 7),
                              ('RIGHTPADDING', (0, 0), (-1, -1), 7),
                              ('TOPPADDING', (0, 0), (-1, -1), 5),
                              ('BOTTOMPADDING', (0, 0), (-1, -1), 5)]))
E.append(bar)

# ================= СТРАНИЦА 2: для себя =================
from reportlab.platypus import PageBreak
E.append(PageBreak())
E.append(Paragraph('Как провести встречу · для себя, не показывать', H1))
E.append(Paragraph('45 минут · команда принесла по 2–3 идеи · цель — выйти с тремя решениями, '
                   'у каждого владелец и дата', SUB))
E.append(Spacer(1, 4 * mm))

AG = [('0–5', 'Три цифры со страницы 1 на экран. Без обсуждения.'),
      ('5–8', 'Правила: слот, владелец, дата, корт-часы. Остальное — в парковку.'),
      ('8–25', 'Круг по идеям. По 2 минуты каждому. <b>Без обсуждения и без критики.</b> '
               'Пишешь всё в одну таблицу на экране.'),
      ('25–30', 'Твои три идеи «на добор» — только после того, как высказались все.'),
      ('30–40', 'Приоритизация вслух: корт-часы в августе × можно ли запустить до 15 августа.'),
      ('40–48', 'Выбрать три. Владелец, дата, как измерим. Остальное вслух в парковку.')]
rows = [[Paragraph('<b>Мин</b>', S('x', 7.4, colors.white)),
         Paragraph('<b>Что делаем</b>', S('x', 7.4, colors.white))]]
rows += [[m, Paragraph(t, TXT)] for m, t in AG]
ag = Table(rows, colWidths=[W * 0.07, W * 0.41])
ag.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, 0), NAVY),
                        ('FONT', (0, 0), (-1, -1), REG, 7.4),
                        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                        ('LINEBELOW', (0, 0), (-1, -1), 0.3, LINE),
                        ('LEFTPADDING', (0, 0), (-1, -1), 5),
                        ('TOPPADDING', (0, 0), (-1, -1), 3),
                        ('BOTTOMPADDING', (0, 0), (-1, -1), 3)]))
left2 = [Paragraph('Тайминг', H2), Spacer(1, 1.5 * mm), ag, Spacer(1, 4 * mm),
         Paragraph('Главное правило фасилитации', H2),
         Paragraph('<b>Не выкладывай свои идеи первым.</b> Выложишь — команда подстроится, '
                   'и ты получишь эхо вместо мыслей. Держи их до 25-й минуты.', TXT),
         Spacer(1, 2 * mm),
         Paragraph('Запрети слово «маркетинг» без конкретного слота и даты. '
                   'Это единственный способ не получить список пожеланий.', TXT)]

IDEAS = [
    ('1. Ночной слот 21:30–23:00, фикс-цена',
     '22:00 загружено на 7%, 23:00 — на 2%. Это 5,6 и 5,9 свободных корт-часа <i>каждый день</i>, '
     'около 350 за месяц. Сейчас это самый дешёвый час дня: 278 AED/ч против 453 в 18:00. '
     'Предложить фикс 199 AED за час или 299 за полтора после 21:30. В августе поздний вечер — '
     'единственное комфортное время для тех, кто не встаёт в семь. Каннибализации нет: '
     'эти часы всё равно пустые. Даже 20% заполнения ≈ 14 000 AED в месяц. '
     'Единственный реальный вопрос — персонал до полуночи.'),
    ('2. Возврат 448 одноразовых клиентов',
     'У всех есть wa_id. Личное сообщение с <b>конкретным слотом через 2–4 дня</b> — не '
     '«приходите», а «вторник 19:00, корт 3, держим до завтра». 40% броней делается менее чем '
     'за 3 дня, значит именно такой горизонт и работает. Конверсия 5% — это 22 брони и ~30 '
     'корт-часов. Стоимость нулевая, только время ресепшн. Запускается завтра.'),
    ('3. Американо в выходное утро',
     'В августе 2025 турниры дали 147 корт-часов. Суббота 07:00–11:00 сейчас пустует на 1–3 '
     'корта, воскресенье утром — на 4,5–5,5. Формат: 3 часа, 6 кортов, 24 игрока, фикс-взнос. '
     'Один заход — 18 корт-часов, два за август — 36 плюс приток новых людей в базу. '
     'Это не только загрузка, это ремонт воронки.'),
    ('И одно решение, а не идея',
     '<b>Официально закрыть аутдор до конца сентября.</b> 2% загрузки — это не отсутствие '
     'маркетинга, это 45 градусов. Уберёт расходы на освещение и обслуживание и перестанет '
     'портить метрику.'),
]
right2 = [Paragraph('Три идеи, которые приношу я', H2), Spacer(1, 1 * mm)]
for a, b in IDEAS:
    right2.append(Paragraph(f'<b>{a}</b>', S('i1', 7.8, BLUE, True)))
    right2.append(Paragraph(b, TXT))
    right2.append(Spacer(1, 2.2 * mm))

E.append(Table([[left2, '', right2]], colWidths=[W * 0.48, W * 0.03, W * 0.49],
               style=TableStyle([('VALIGN', (0, 0), (-1, -1), 'TOP'),
                                 ('LEFTPADDING', (0, 0), (-1, -1), 0),
                                 ('RIGHTPADDING', (0, 0), (-1, -1), 0)])))
E.append(Spacer(1, 2 * mm))
E.append(Table([[Paragraph('<b>Чем закончить.</b> Три идеи, три владельца, три даты. '
                           'И одна фраза вслух: «через неделю на этой же встрече смотрим '
                           'корт-часы по каждой из трёх». Без этого встреча превратится в разговор.',
                           S('r2', 7.4, colors.black, ld=10))]], colWidths=[W],
               style=TableStyle([('BACKGROUND', (0, 0), (-1, -1), BG),
                                 ('BOX', (0, 0), (-1, -1), 0.6, BLUE),
                                 ('LEFTPADDING', (0, 0), (-1, -1), 7),
                                 ('RIGHTPADDING', (0, 0), (-1, -1), 7),
                                 ('TOPPADDING', (0, 0), (-1, -1), 5),
                                 ('BOTTOMPADDING', (0, 0), (-1, -1), 5)])))
doc.build(E)
print('written', OUT)
