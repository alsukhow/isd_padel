#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Padel Tracking System v1.1 - генератор дашборда (один HTML, без зависимостей, RU/EN)."""
import os, json, sqlite3, warnings
import pandas as pd, numpy as np
warnings.filterwarnings('ignore')

BASE   = os.environ.get('PADEL_DIR') or os.path.dirname(os.path.abspath(__file__))
OUTDIR = os.environ.get('PADEL_OUT') or BASE
DB     = os.path.join(OUTDIR, 'padel.sqlite')
HTML   = os.path.join(OUTDIR, 'Padel_Dashboard.html')
OPEN_H = 16.5
COACH_RATES = {'Jordi Casanova':(15000,.30),'Dani Casanova':(8000,.25),'Dani Moreno':(6000,.25),
               'Jeremias Alves':(6000,.25),'Rafa Chaves':(6000,.25),'Vicente Lopez':(6000,.25)}

def idx(vals):
    u = sorted(set(map(str, vals))); return u, {v: i for i, v in enumerate(u)}

def main():
    con = sqlite3.connect(DB)
    # is_actual=1 — только состоявшиеся дни. Выгрузки PAIC содержат будущие
    # (в т.ч. повторяющиеся) брони: если их не отсечь, загрузка и выручка
    # будущих месяцев поедут вверх на несуществующем факте.
    have = {r[1] for r in con.execute('PRAGMA table_info(bookings)')}
    act = ' AND is_actual=1' if 'is_actual' in have else ''
    b = pd.read_sql(f'SELECT * FROM bookings WHERE is_padel=1 AND is_reserved=1{act}', con)
    fw = (pd.read_sql('SELECT dt,court,type,coach,client,duration_h,revenue,created_at '
                      'FROM bookings WHERE is_padel=1 AND is_future=1', con)
          if 'is_future' in have else pd.DataFrame())
    pnl = pd.read_sql('SELECT * FROM pnl', con)
    con.close()

    b['revenue'] = pd.to_numeric(b['revenue'], errors='coerce').fillna(0.0)
    b['dtv'] = pd.to_datetime(b['dt'])
    b = b[b['dtv'].notna()].sort_values('dtv').reset_index(drop=True)

    DT, dti = idx(b['date'])
    CT, cti = idx(b['court'])
    b['tpn'] = b['type'].fillna('Unclassified').replace({'None': 'Unclassified'})
    TP, tpi = idx(b['tpn'])
    b['con'] = b['coach'].fillna('').replace({'None': '', 'nan': ''})
    CO, coi = idx([c for c in b['con'].unique() if c])
    b['dsn'] = b['discount_scheme'].fillna('').replace({'None': '', 'nan': ''})
    DS, dsi = idx([x for x in b['dsn'].unique() if x])
    SR, sri = idx(b['source'])

    # booking-level: [date, start, len, court, type, coach|-1, revenue(net), flags, disc|-1,
    #                 source, gross|0, client|-1, lead_hours|-1]
    st15 = (b['dtv'].dt.hour * 4 + b['dtv'].dt.minute // 15).astype(int)
    ln15 = (pd.to_numeric(b['duration_h'], errors='coerce').fillna(0) * 4).round().astype(int).clip(1, 96)
    # бит 1 — бронь без денег в системе (реальная, но оплаченная вне PAIC:
    # академия, женские группы), бит 2 — бронь с полученной оплатой
    nopay = (b['is_unpaid_in_system'] if 'is_unpaid_in_system' in b.columns
             else b['is_blocked']).astype(int)
    flags = (nopay * 1 + b['is_revenue_bearing'].astype(int) * 2)
    b['gross'] = pd.to_numeric(b.get('price_list', 0), errors='coerce').fillna(0.0)
    # личность клиента: client_key склеивает варианты написания через WhatsApp id
    cl = (b['client_key'] if 'client_key' in b.columns else b['client'])
    cl = cl.fillna('').astype(str).str.strip().str.lower()
    cli = {v: i for i, v in enumerate(sorted(set(cl[cl.str.len() > 2])))}
    b['cidx'] = cl.map(cli).fillna(-1).astype(int)
    ca = pd.to_datetime(b['created_at'], errors='coerce')
    lead = ((b['dtv'] - ca).dt.total_seconds() / 3600).round()
    b['lead'] = lead.where(lead.between(0, 8760)).fillna(-1).astype(int)
    B = [[int(dti[r.date]), int(s), int(l), int(cti[r.court]), int(tpi[r.tpn]),
          int(coi[r.con]) if r.con else -1, round(float(r.revenue)), int(f),
          int(dsi[r.dsn]) if r.dsn else -1, int(sri[r.source]),
          round(float(r.gross)) if r.gross > 0 else 0, int(r.cidx), int(r.lead)]
         for r, s, l, f in zip(b.itertuples(), st15, ln15, flags)]

    # календарные дни на месяц (для знаменателя загрузки), крайние месяцы обрезаны диапазоном данных
    dts = pd.to_datetime(DT)
    lo, hi = dts.min(), dts.max()
    YM = sorted({d.strftime('%Y-%m') for d in dts})
    DAYS = []
    for y in YM:
        a = pd.Timestamp(y + '-01'); bnd = a + pd.offsets.MonthEnd(0)
        DAYS.append(int(((min(bnd, hi) - max(a, lo)).days) + 1))

    PL, pli = idx(pnl['line']) if len(pnl) else ([], {})
    PNL = [[r.ym, int(pli[r.line]), round(float(r.value))] for r in pnl.itertuples()] if len(pnl) else []
    RATES = [[COACH_RATES.get(c, (0, 0))[0], COACH_RATES.get(c, (0, 0))[1]] for c in CO]

    # ---- форвардный портфель: брони, поставленные вперёд от последнего дня факта
    FW, FWD = [], []
    if len(fw):
        fw = fw.copy()
        fw['dtv'] = pd.to_datetime(fw['dt'], errors='coerce')
        fw = fw[fw['dtv'].notna()]
        fw['tpn'] = fw['type'].fillna('Unclassified').replace({'None': 'Unclassified'})
        fw['con'] = fw['coach'].fillna('').replace({'None': '', 'nan': ''})
        fw['ymv'] = fw['dtv'].dt.strftime('%Y-%m')
        FWD = sorted(fw['ymv'].unique())
        fwi = {v: i for i, v in enumerate(FWD)}
        ft, fti = idx(fw['tpn'])
        # [ym, type, hours, bookings, revenue, hour_slot]
        g = (fw.assign(h=pd.to_numeric(fw['duration_h'], errors='coerce').fillna(0),
                       rv=pd.to_numeric(fw['revenue'], errors='coerce').fillna(0),
                       hs=fw['dtv'].dt.hour)
               .groupby(['ymv', 'tpn', 'hs'], as_index=False)
               .agg(h=('h', 'sum'), n=('h', 'size'), rv=('rv', 'sum')))
        FW = [[int(fwi[r.ymv]), int(fti[r.tpn]), round(float(r.h), 1), int(r.n),
               round(float(r.rv)), int(r.hs)] for r in g.itertuples()]
        payload_fw = dict(FW=FW, FWD=FWD, FWT=ft,
                          FWN=int(len(fw)), FWH=round(float(pd.to_numeric(
                              fw['duration_h'], errors='coerce').fillna(0).sum()), 1),
                          FWMAX=str(fw['dtv'].max().date()))
    else:
        payload_fw = dict(FW=[], FWD=[], FWT=[], FWN=0, FWH=0.0, FWMAX='')

    payload = dict(DT=DT, YM=YM, DAYS=DAYS, CT=CT, TP=TP, CO=CO, DS=DS, SR=SR, PL=PL,
                   RATES=RATES, B=B, PNL=PNL, OPEN_H=OPEN_H, VAT=0.05,
                   ASOF=DT[-1] if DT else '',
                   BUILT=str(pd.Timestamp.now())[:16], **payload_fw)
    js = json.dumps(payload, ensure_ascii=False, separators=(',', ':'))
    html = TEMPLATE.replace('/*__DATA__*/', 'const D=' + js + ';')
    open(HTML, 'w', encoding='utf-8').write(html)
    print(f'Дашборд: {HTML}  ({len(html)/1024/1024:.2f} MB, {len(B):,} броней, {len(DT)} дней)')

TEMPLATE = r"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Padel Unit — Dashboard</title>
<style>
*{box-sizing:border-box}
body{margin:0;font:13px/1.45 -apple-system,Segoe UI,Roboto,Arial,sans-serif;background:#f4f6f9;color:#16233a}
header{background:#1f3864;color:#fff;padding:13px 22px;display:flex;align-items:center;gap:14px;flex-wrap:wrap}
header h1{margin:0;font-size:17px;font-weight:700}
header .sub{font-size:12px;opacity:.75;flex:1}
.langs button{background:rgba(255,255,255,.15);color:#fff;border:1px solid rgba(255,255,255,.3);
  padding:4px 10px;border-radius:5px;font-weight:700;font-size:11px;cursor:pointer}
.langs button.on{background:#fff;color:#1f3864}
.wrap{padding:16px 22px 60px}
.bar{background:#fff;border:1px solid #e2e7ef;border-radius:8px;padding:11px 14px;margin-bottom:13px;
     display:flex;gap:16px;flex-wrap:wrap;align-items:flex-end}
.fld{display:flex;flex-direction:column;gap:4px}
.fld label{font-size:10px;text-transform:uppercase;letter-spacing:.6px;color:#6b7a90;font-weight:700}
select,button,input{font:12px inherit;padding:5px 8px;border:1px solid #cfd7e3;border-radius:5px;background:#fff;color:#16233a}
select[multiple]{min-width:148px;height:72px}
button{cursor:pointer;font-weight:600}
button.act{background:#1f3864;color:#fff;border-color:#1f3864}
.tabs{display:flex;gap:5px;flex-wrap:wrap;margin-bottom:13px}
.tabs button{padding:7px 12px;border-radius:6px 6px 0 0}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:9px;margin-bottom:13px}
.kpi{background:#fff;border:1px solid #e2e7ef;border-radius:8px;padding:10px 12px}
.kpi .t{font-size:10px;text-transform:uppercase;letter-spacing:.6px;color:#6b7a90;font-weight:700}
.kpi .v{font-size:20px;font-weight:700;margin-top:3px}
.kpi .d{font-size:11px;margin-top:2px;color:#6b7a90}
.up{color:#0a7d3f}.dn{color:#c0392b}
.card{background:#fff;border:1px solid #e2e7ef;border-radius:8px;padding:13px 15px;margin-bottom:13px}
.card h3{margin:0 0 9px;font-size:13px;color:#1f3864}
.card .note{font-size:11px;color:#6b7a90;margin-top:8px}
table{border-collapse:collapse;width:100%;font-size:12px}
th,td{padding:5px 8px;border-bottom:1px solid #edf1f6;text-align:right;white-space:nowrap}
th{background:#1f3864;color:#fff;font-size:10.5px;text-transform:uppercase;letter-spacing:.4px;position:sticky;top:0}
th:first-child,td:first-child{text-align:left}
tr.tot td{font-weight:700;background:#f0f4fa;border-top:2px solid #1f3864}
tr:hover td{background:#f7f9fc}
.scroll{overflow:auto;max-height:470px}
.g2{display:grid;grid-template-columns:1fr 1fr;gap:13px}
@media(max-width:1050px){.g2{grid-template-columns:1fr}}
svg{display:block;width:100%;height:auto;overflow:visible}
.lg{display:flex;gap:13px;flex-wrap:wrap;font-size:11px;margin-top:6px}
.lg i{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:5px}
.warn{background:#fff6ec;border-left:3px solid #e08a2e;padding:9px 12px;font-size:12px;border-radius:0 5px 5px 0;margin-bottom:12px}
.tip{background:#eef6ff;border-left:3px solid #2e75b6;padding:9px 12px;font-size:12px;border-radius:0 5px 5px 0;margin-bottom:12px}
.nav{display:flex;gap:4px}
.nav button{padding:5px 9px}
.bad{background:#fdecea!important}.good{background:#eaf6ee!important}
</style></head><body>
<header><h1 id="ttl"></h1><span class="sub" id="hdr"></span>
<span class="langs" id="vsw" style="margin-right:10px"></span>
<span class="langs"><button id="lru" onclick="setLang('ru')">RUS</button><button id="len" onclick="setLang('en')">ENG</button></span>
</header>
<div class="wrap"><div id="bar"></div><div class="tabs" id="tabs"></div><div id="body"></div></div>
<script>
/*__DATA__*/

/* ===================== i18n ===================== */
const TXT={
ru:{ttl:'Padel Unit — операционный дашборд',
 from:'Период с',to:'по',win:'Окно',courts:'Корты',streams:'Потоки',coach:'Тренер',day:'Дата',week:'Неделя',
 reset:'Сбросить',l12:'Последние 12 мес',all:'Все',
 w_all:'Весь день 07:00–23:30',w_off:'Off-peak 12:00–15:00',w_prime:'Prime 18:00–23:00',w_morn:'Утро 07:00–12:00',
 t_ov:'Обзор',t_dy:'День',t_wk:'Неделя',t_oc:'Загрузка',t_rv:'Выручка',t_ue:'Юнит-экономика',
 t_co:'Тренеры',t_ds:'Скидки',t_pl:'P&L',t_dq:'Качество данных',
 rev:'Выручка',occ:'Загрузка',ch:'Корт-часы',bk:'Броней',aedch:'AED / корт-час',tick:'Средний чек',
 norev:'Часы без выручки',ofcap:'из {0} доступных',yoy:'YoY',wow:'WoW',onbk:'AED на бронь',
 total:'Итого',share:'Доля',stream:'Поток',court:'Корт',month:'Месяц',hour:'Час',type:'Тип',
 revm:'Выручка по месяцам, AED — факт против прошлого года',cur:'Текущий период',prev:'Год назад',
 occm:'Загрузка по месяцам',structure:'Структура выручки по потокам',
 occw:'Загрузка по окнам, месяц к месяцу',occc:'Загрузка по кортам за период',
 heat:'Тепловая карта: загрузка по часам и месяцам',prof:'Профиль дня: загрузка по часам',
 period:'Период',revst:'Выручка по потокам, месяц к месяцу',revtick:'Выручка и средний чек по месяцам',
 ue_t:'Юнит-экономика: валовая прибыль на корт-час по типу брони',
 coachch:'Затраты тренера на корт-час',coachh:'Тренерских корт-часов',bestgp:'Лучший GP на корт-час',
 gph:'GP/ч',gpall:'GP всего',lag:'Отставание от лучшего',contrib:'Вклад в валовую прибыль по типам',
 cfix:'Фикс',cvar:'Переменная',ctot:'Итого затрат',cpct:'% от выручки',cph:'Затрат на ч',
 co_t:'Тренеры за период: часы, выручка, комиссии',co_m:'Выручка по тренерам, месяц к месяцу',
 co_rev:'Выручка тренерских броней',co_cost:'Затраты на тренеров',co_cost_h:'Стоимость корт-часа',
 noscheme:'нет схемы',sessions:'Сессий',
 ds_t:'Скидочные программы за период',prog:'Программа',dsw:'Скидка помечена лишь в части броней и свободным текстом. Показатели ниже — нижняя граница.',
 dsn:'Броней со скидкой',dsr:'Выручка со скидкой',dsp:'Программ',ofbk:'от всех броней',ofrev:'от выручки',
 pl_t:'P&L юнита по месяцам, AED',pl_line:'Строка P&L',
 dq_t:'Полнота данных по месяцам',withrev:'С выручкой',blocked:'Блокировки / без выручки',source:'Источник',
 dq_r:'Правила и границы канонического слоя',
 timeline:'Сетка дня: корт × время',bkday:'Брони этого дня',free:'Свободные слоты и потенциал',
 vsdow:'к среднему по этому дню недели',vsly:'к тому же дню год назад',
 dowavg:'Средний {0} за 8 недель',slot:'Слот',pot:'Потенциал AED',
 wk_t:'Недели: динамика неделя к неделе',wk_dow:'Профиль недели: день × час',
 wk_plan:'Планирование: где недобор против лучшей недели из 8',gap:'Недобор, корт-часы',best8:'Лучшая из 8',
 ci_t:'Профиль тренера: активности по месяцам',ci_cmp:'Сравнение со средним по тренерам',
 ci_me:'Тренер',ci_avg:'Средний тренер',ci_ix:'Индекс',ci_heat:'Когда работает: день × час',
 ci_slots:'Где есть спрос, а тренера нет',metric:'Показатель',
 preset:'Пресет',p_work:'Рабочие 6',p_in:'Indoor 5',
 t_fw:'Форвард',fw_n:'Броней вперёд',fw_last:'Последняя дата',fw_mo:'Месяцев вперёд',
 fw_after:'после',fw_bym:'Форвардный портфель по месяцам',
 fw_byt:'По типу брони',fw_byh:'По часу дня',
 t_fl:'Потенциал',fl_h:'Свободные часы: где искать загрузку',
 free_ch:'Свободных корт-часов',pot_aed:'Потенциал AED',dead:'Мёртвых часов (<25%)',
 occ_avg:'Средняя загрузка',med:'Медиана AED/ч',busy:'Занято',cap:'Ёмкость',
 fl_dow:'Свободные корт-часы: день недели × час',fl_d:'По дням недели',
 lead_t:'Глубина бронирования: за сколько часов до игры бронируют',
 lead_24:'< 24 ч',lead_72:'24–72 ч',lead_7:'3–7 дней',lead_l:'> 7 дней',lead_med:'Медиана, ч',
 cli_t:'Клиенты за период',cli_u:'Уникальных',cli_1:'С одной бронью',cli_5:'5 и более броней',
 cli_top:'Топ-10 клиентов, доля выручки',
 cbase:'База комиссии',cbgap:'Недоплата 0,95 vs 1,05',
 vatg:'С VAT (касса)',vatn:'Ex-VAT (P&L)',vatbasis:'База',vat:'VAT 5%',
 rec_t:'Сверка с P&L: выручка из броней против сопоставимых строк P&L (ex-VAT)',
 rec_b:'Из броней ex-VAT',rec_p:'P&L, строки букинга',rec_r:'Отношение',
 gross:'Прайс-лист',net:'Получено',disc:'Скидка AED',discp:'Скидка %',notag:'Без тега',
 dcov:'Прайс известен',dsn2:'Броней со скидкой',
 coachh2:'Коуч-часы',overlap:'Пересечение',cycle:'Цикл комиссий',cph2:'Затрат на коуч-час',
 ly:'Год назад',dow8:'Средний день недели (8 нед)',thisd:'Этот день',thisw:'Эта неделя',
 d_cmp:'Сравнение: день, средний день недели, год назад',w_cmp:'Сравнение с той же неделей год назад',
 cyc_t:'Циклы начисления комиссий (26-е → 25-е)',novy:'нет данных за прошлый год',
 sesm:'Сессии и выручка по месяцам',
 mon:['Пн','Вт','Ср','Чт','Пт','Сб','Вс'],
 mn:['янв','фев','мар','апр','май','июн','июл','авг','сен','окт','ноя','дек'],
 tp:{'Courts Rental':'Аренда кортов','Lessons':'Уроки','Ladies Groups':'Женские группы',
  'Kids Academy':'Детская академия','Tournaments':'Турниры','Events':'События','School':'Школы',
  'Blocked / Free':'Блокировки','Unclassified':'Без типа'},
 rules:[['Периметр','9 падел-кортов. Теннис, настольный теннис и GYM исключены.'],
  ['Граница источников','Playtomic до 01.11.2025, PAIC с 01.11.2025.'],
  ['Отмены и no-show','Отсутствуют в экспортах PAIC как класс данных.'],
  ['Выручка','Фактически полученные деньги: карта + наличные + ваучеры + платёжные ссылки + перевод. Прайс-лист используется только если платежей нет ни в одном источнике.'],
  ['VAT 5%','Все суммы из букинг-систем включают VAT. Переключатель в шапке: «С VAT (касса)» — как получено; «Ex-VAT (P&L)» — делённое на 1,05, сопоставимо с бухгалтерским P&L. По умолчанию ex-VAT.'],
  ['База комиссий','0,95 × прайс-лист, при его отсутствии — 0,95 × полученный платёж. Ex-VAT и ДО скидки. Переключатель VAT на неё не влияет. Множитель 0,95 вместо деления на 1,05 занижает базу на 0,25%.'],
  ['Скидка','Прайс-лист минус выручка. Считается там, где прайс известен (finance view). Текстовый тег Discount пропускает около половины скидок.'],
  ['Playtomic до ноя 2025','Отдельных сумм платежей нет — выручка равна полю Price. Скидки за этот период не восстанавливаются.'],
  ['Блокировки кортов','Playtomic Free Booking с нулевой ценой — отдельный поток, по умолчанию выключен.'],
  ['Ёмкость','16,5 ч/день (07:00–23:30) × дней × число выбранных кортов.'],
  ['Клиенты','Имена клиентов в дашборд не выводятся — они в bookings.csv и padel.sqlite.']]},
en:{ttl:'Padel Unit — operations dashboard',
 from:'Period from',to:'to',win:'Window',courts:'Courts',streams:'Streams',coach:'Coach',day:'Date',week:'Week',
 reset:'Reset',l12:'Last 12 months',all:'All',
 w_all:'Full day 07:00–23:30',w_off:'Off-peak 12:00–15:00',w_prime:'Prime 18:00–23:00',w_morn:'Morning 07:00–12:00',
 t_ov:'Overview',t_dy:'Day',t_wk:'Week',t_oc:'Utilisation',t_rv:'Revenue',t_ue:'Unit economics',
 t_co:'Coaches',t_ds:'Discounts',t_pl:'P&L',t_dq:'Data quality',
 rev:'Revenue',occ:'Utilisation',ch:'Court-hours',bk:'Bookings',aedch:'AED / court-hour',tick:'Avg ticket',
 norev:'Hours without revenue',ofcap:'of {0} available',yoy:'YoY',wow:'WoW',onbk:'AED per booking',
 total:'Total',share:'Share',stream:'Stream',court:'Court',month:'Month',hour:'Hour',type:'Type',
 revm:'Monthly revenue, AED — actual vs prior year',cur:'Current period',prev:'Prior year',
 occm:'Monthly utilisation',structure:'Revenue mix by stream',
 occw:'Utilisation by window, month over month',occc:'Utilisation by court for the period',
 heat:'Heatmap: utilisation by hour and month',prof:'Day profile: utilisation by hour',
 period:'Period',revst:'Revenue by stream, month over month',revtick:'Revenue and average ticket by month',
 ue_t:'Unit economics: gross profit per court-hour by booking type',
 coachch:'Coach cost per court-hour',coachh:'Coached court-hours',bestgp:'Best GP per court-hour',
 gph:'GP/h',gpall:'GP total',lag:'Gap to best',contrib:'Gross profit contribution by type',
 cfix:'Fixed',cvar:'Variable',ctot:'Total cost',cpct:'% of revenue',cph:'Cost per hour',
 co_t:'Coaches for the period: hours, revenue, commission',co_m:'Coach revenue, month over month',
 co_rev:'Revenue of coached bookings',co_cost:'Coach cost',co_cost_h:'Cost per court-hour',
 noscheme:'no scheme',sessions:'Sessions',
 ds_t:'Discount programmes for the period',prog:'Programme',dsw:'Discounts are tagged only on some bookings and as free text. Figures below are a lower bound.',
 dsn:'Discounted bookings',dsr:'Discounted revenue',dsp:'Programmes',ofbk:'of all bookings',ofrev:'of revenue',
 pl_t:'Unit P&L by month, AED',pl_line:'P&L line',
 dq_t:'Data completeness by month',withrev:'With revenue',blocked:'Blocked / no revenue',source:'Source',
 dq_r:'Canonical layer: rules and limits',
 timeline:'Day grid: court × time',bkday:'Bookings on this day',free:'Free slots and upside',
 vsdow:'vs average for this weekday',vsly:'vs same day prior year',
 dowavg:'Average {0} over 8 weeks',slot:'Slot',pot:'Upside AED',
 wk_t:'Weeks: week-over-week dynamics',wk_dow:'Week profile: day × hour',
 wk_plan:'Planning: gaps vs best of last 8 weeks',gap:'Gap, court-hours',best8:'Best of 8',
 ci_t:'Coach profile: activities by month',ci_cmp:'Benchmark against coach average',
 ci_me:'Coach',ci_avg:'Average coach',ci_ix:'Index',ci_heat:'When they work: day × hour',
 ci_slots:'Demand exists, coach absent',metric:'Metric',
 preset:'Preset',p_work:'Working 6',p_in:'Indoor 5',
 t_fw:'Forward book',fw_n:'Bookings ahead',fw_last:'Last date',fw_mo:'Months ahead',
 fw_after:'after',fw_bym:'Forward book by month',
 fw_byt:'By booking type',fw_byh:'By hour of day',
 t_fl:'Upside',fl_h:'Free hours: where the upside is',
 free_ch:'Free court-hours',pot_aed:'Upside AED',dead:'Dead hours (<25%)',
 occ_avg:'Average utilisation',med:'Median AED/h',busy:'Busy',cap:'Capacity',
 fl_dow:'Free court-hours: weekday × hour',fl_d:'By weekday',
 lead_t:'Booking lead time: how far ahead people book',
 lead_24:'< 24 h',lead_72:'24–72 h',lead_7:'3–7 days',lead_l:'> 7 days',lead_med:'Median, h',
 cli_t:'Clients in the period',cli_u:'Unique',cli_1:'One booking only',cli_5:'5+ bookings',
 cli_top:'Top-10 clients, revenue share',
 cbase:'Commission base',cbgap:'Shortfall 0.95 vs 1.05',
 vatg:'VAT-inclusive (cash)',vatn:'Ex-VAT (P&L)',vatbasis:'Basis',vat:'VAT 5%',
 rec_t:'P&L reconciliation: booking revenue against comparable P&L lines (ex-VAT)',
 rec_b:'Bookings ex-VAT',rec_p:'P&L booking lines',rec_r:'Ratio',
 gross:'List price',net:'Collected',disc:'Discount AED',discp:'Discount %',notag:'Untagged',
 dcov:'List price known',dsn2:'Discounted bookings',
 coachh2:'Coach-hours',overlap:'Overlap',cycle:'Commission cycle',cph2:'Cost per coach-hour',
 ly:'Prior year',dow8:'Average weekday (8 wks)',thisd:'This day',thisw:'This week',
 d_cmp:'Comparison: this day, average weekday, prior year',w_cmp:'Comparison with the same week a year ago',
 cyc_t:'Commission cycles (26th → 25th)',novy:'no prior-year data',
 sesm:'Sessions and revenue by month',
 mon:['Mon','Tue','Wed','Thu','Fri','Sat','Sun'],
 mn:['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'],
 tp:{},
 rules:[['Perimeter','9 padel courts. Tennis, table tennis and GYM excluded.'],
  ['Source boundary','Playtomic before 01.11.2025, PAIC from 01.11.2025.'],
  ['Cancellations and no-shows','Absent from PAIC exports as a data class.'],
  ['Revenue','Cash actually received: card + cash + vouchers + payment links + transfer. List price is used only when no payment is recorded in any source.'],
  ['VAT 5%','All booking-system amounts include VAT. Header toggle: “VAT-inclusive (cash)” as received; “Ex-VAT (P&L)” divided by 1.05, comparable to the accounting P&L. Ex-VAT is the default.'],
  ['Commission base','0.95 × list price, or 0.95 × the received payment when absent. Ex-VAT and BEFORE discount. The VAT toggle does not affect it. A 0.95 multiplier instead of dividing by 1.05 understates the base by 0.25%.'],
  ['Discount','List price minus revenue, computed where the list price is known (finance view). The text Discount tag misses roughly half of all discounts.'],
  ['Playtomic before Nov 2025','No separate payment amounts — revenue equals the Price field. Discounts cannot be reconstructed for that period.'],
  ['Court blocks','Playtomic Free Booking at zero price — separate stream, off by default.'],
  ['Capacity','16.5 h/day (07:00–23:30) × days × selected courts.'],
  ['Clients','Client names are not shown in the dashboard — see bookings.csv and padel.sqlite.']]}};
let LANG=(localStorage.getItem('padel_lang')||'ru');
let VATB=(localStorage.getItem('padel_vat')||'net');      // 'net' = ex-VAT, 'gross' = с VAT
const VF=()=>VATB==='net'?1/(1+(D.VAT||0.05)):1;
function setVat(v){VATB=v;localStorage.setItem('padel_vat',v);buildBar();render();}
const T=k=>(TXT[LANG][k]!==undefined?TXT[LANG][k]:k);
const TF=(k,...a)=>String(T(k)).replace(/\{(\d)\}/g,(m,i)=>a[i]);
const TPn=t=>(TXT[LANG].tp&&TXT[LANG].tp[t])||t;
function setLang(l){LANG=l;localStorage.setItem('padel_lang',l);buildBar();buildTabs();render();}

/* ===================== helpers ===================== */
const LOC=()=>LANG==='ru'?'ru-RU':'en-GB';
const F=(n,d=0)=>n==null||isNaN(n)?'—':n.toLocaleString(LOC(),{minimumFractionDigits:d,maximumFractionDigits:d});
const PC=n=>n==null||isNaN(n)?'—':(n*100).toLocaleString(LOC(),{minimumFractionDigits:1,maximumFractionDigits:1})+'%';
const SG=n=>n==null||isNaN(n)?'—':(n>0?'+':'')+PC(n);
const PP=n=>n==null||isNaN(n)?'—':(n>0?'+':'')+(n*100).toLocaleString(LOC(),{minimumFractionDigits:1,maximumFractionDigits:1})+(LANG==='ru'?' п.п.':' pp');
const CL=v=>v==null?'':(v<0?'dn':'up');
const lab=y=>TXT[LANG].mn[+y.slice(5,7)-1]+' '+y.slice(2,4);
const PAL=['#1f3864','#2e75b6','#5b9bd5','#e08a2e','#0a7d3f','#c0392b','#7d4f9c','#8a9bb0','#c9a227'];
const TPC={};D.TP.forEach((t,i)=>TPC[i]=PAL[i%PAL.length]);
const hm=s=>Math.floor(s/4)+':'+String((s%4)*15).padStart(2,'0');
const YMof=d=>D.DT[d].slice(0,7);
const ymIdx={};D.YM.forEach((y,i)=>ymIdx[y]=i);
const dowOf=d=>(new Date(D.DT[d]+'T00:00:00').getDay()+6)%7;
const dateIdx={};D.DT.forEach((s,i)=>dateIdx[s]=i);
function isoWeek(s){const dt=new Date(s+'T00:00:00');const d=new Date(Date.UTC(dt.getFullYear(),dt.getMonth(),dt.getDate()));
  const dn=d.getUTCDay()||7;d.setUTCDate(d.getUTCDate()+4-dn);const y0=new Date(Date.UTC(d.getUTCFullYear(),0,1));
  return d.getUTCFullYear()+'-W'+String(Math.ceil(((d-y0)/86400000+1)/7)).padStart(2,'0');}
const WK=D.DT.map(isoWeek);
const WKS=[...new Set(WK)];
const wkDays={};WK.forEach((w,i)=>{(wkDays[w]=wkDays[w]||[]).push(i);});
// индексы броней по дню
const byDay={};D.B.forEach((r,i)=>{(byDay[r[0]]=byDay[r[0]]||[]).push(i);});
// сдвиг даты в днях (−364 сохраняет день недели)
function shiftD(di,days){const t=new Date(D.DT[di]+'T00:00:00');t.setDate(t.getDate()+days);
  const y=t.getFullYear(),m=String(t.getMonth()+1).padStart(2,'0'),d=String(t.getDate()).padStart(2,'0');
  const k=dateIdx[y+'-'+m+'-'+d];return k===undefined?-1:k;}
// цикл начисления комиссий: 26-е предыдущего → 25-е текущего месяца
function cycOf(di){const s=D.DT[di];let y=+s.slice(0,4),m=+s.slice(5,7);
  if(+s.slice(8,10)>=26){m++;if(m>12){m=1;y++;}}return y+'-'+String(m).padStart(2,'0');}
const CYC={};D.DT.forEach((_,i)=>{const k=cycOf(i);(CYC[k]=CYC[k]||[]).push(i);});
const CYCS=Object.keys(CYC).sort();
function cycLab(k){const y=+k.slice(0,4),m=+k.slice(5,7);let pm=m-1;if(pm<1)pm=12;
  return TXT[LANG].mn[m-1]+' '+String(y).slice(2)+' · 26.'+String(pm).padStart(2,'0')+'–25.'+String(m).padStart(2,'0');}
// коуч-часы = объединение интервалов тренера внутри дня (параллельные корты не удваиваются)
function coachHoursAll(dayList){
  const acc={};
  for(const d of dayList){const arr=byDay[d];if(!arr)continue;const per={};
    for(const i of arr){const r=D.B[i];
      if(r[5]<0||!S.ct.has(r[3])||!S.tp.has(r[4])||!inHr(r))continue;
      (per[r[5]]=per[r[5]]||[]).push([r[1],r[1]+r[2]]);}
    for(const c in per){const iv=per[c].sort((a,b)=>a[0]-b[0]);
      let cs=iv[0][0],ce=iv[0][1],t=0;
      for(let k=1;k<iv.length;k++){const a=iv[k][0],b=iv[k][1];
        if(a<=ce)ce=Math.max(ce,b);else{t+=ce-cs;cs=a;ce=b;}}
      t+=ce-cs;acc[c]=(acc[c]||0)+t/4;}}
  return acc;}
const coachHours=(c,dl)=>coachHoursAll(dl)[c]||0;

/* ===================== state / filters ===================== */
let S={t:'ov'};
function buildBar(){
  const X=TXT[LANG];
  const opt=(a,sel)=>a.map(([v,n])=>`<option value="${v}"${v==sel?' selected':''}>${n}</option>`).join('');
  const ymo=D.YM.map((y,i)=>[i,lab(y)]);
  const per=`<div class="fld"><label>${X.from}</label><select id="f1">${opt(ymo,S.a)}</select></div>
    <div class="fld"><label>${X.to}</label><select id="f2">${opt(ymo,S.b)}</select></div>`;
  const win=`<div class="fld"><label>${X.win}</label><select id="fw">${opt(
    [['all',X.w_all],['off',X.w_off],['prime',X.w_prime],['morn',X.w_morn]],S.w)}</select></div>`;
  const cts=`<div class="fld"><label>${X.courts}</label><select id="fc" multiple>${
    D.CT.map((c,i)=>`<option value="${i}"${(!S.ct||S.ct.has(i))?' selected':''}>${c}</option>`).join('')}</select></div>`;
  const tps=`<div class="fld"><label>${X.streams}</label><select id="ft" multiple>${
    D.TP.map((t,i)=>`<option value="${i}"${(!S.tp||S.tp.has(i))?' selected':''}>${TPn(t)}</option>`).join('')}</select></div>`;
  const btn=`<div class="fld"><label>${X.preset}</label><div class="nav">
      <button onclick="setCourts('all')">9</button>
      <button onclick="setCourts('work')">${X.p_work}</button>
      <button onclick="setCourts('in')">${X.p_in}</button></div></div>
    <div class="fld"><label>&nbsp;</label><button onclick="reset()">${X.reset}</button></div>
    <div class="fld"><label>&nbsp;</label><button onclick="last12()">${X.l12}</button></div>`;
  let extra='';
  if(S.t==='dy'){const ds=D.DT.map((d,i)=>[i,d+' · '+X.mon[dowOf(i)]]);
    extra=`<div class="fld"><label>${X.day}</label><select id="fd">${opt(ds,S.d)}</select></div>
      <div class="fld"><label>&nbsp;</label><div class="nav">
      <button onclick="stepDay(-7)">−7</button><button onclick="stepDay(-1)">‹</button>
      <button onclick="stepDay(1)">›</button><button onclick="stepDay(7)">+7</button></div></div>`;}
  if(S.t==='wk'){const ws=WKS.map((w,i)=>[i,w]);
    extra=`<div class="fld"><label>${X.week}</label><select id="fk">${opt(ws,S.k)}</select></div>
      <div class="fld"><label>&nbsp;</label><div class="nav">
      <button onclick="stepWk(-1)">‹</button><button onclick="stepWk(1)">›</button></div></div>`;}
  if(S.t==='co'){extra=`<div class="fld"><label>${X.coach}</label><select id="fo">${
    opt([[-1,X.all]].concat(D.CO.map((c,i)=>[i,c])),S.co)}</select></div>`;}
  const showPer=!['dy'].includes(S.t);
  document.getElementById('bar').className='bar';
  document.getElementById('bar').innerHTML=(showPer?per:'')+extra+win+cts+tps+btn;
  ['f1','f2','fw','fc','ft','fd','fk','fo'].forEach(id=>{const e=document.getElementById(id);
    if(e)e.onchange=()=>{readBar();render();};});
  document.getElementById('lru').className=LANG==='ru'?'on':'';
  document.getElementById('len').className=LANG==='en'?'on':'';
  document.getElementById('vsw').innerHTML=
    `<button class="${VATB==='gross'?'on':''}" onclick="setVat('gross')">${T('vatg')}</button>`
   +`<button class="${VATB==='net'?'on':''}" onclick="setVat('net')">${T('vatn')}</button>`;
  document.getElementById('ttl').textContent=X.ttl;
}
function readBar(){
  const g=id=>document.getElementById(id);
  if(g('f1')){S.a=Math.min(+g('f1').value,+g('f2').value);S.b=Math.max(+g('f1').value,+g('f2').value);}
  if(g('fw'))S.w=g('fw').value;
  if(g('fc'))S.ct=new Set([...g('fc').selectedOptions].map(o=>+o.value));
  if(g('ft'))S.tp=new Set([...g('ft').selectedOptions].map(o=>+o.value));
  if(g('fd'))S.d=+g('fd').value;
  if(g('fk'))S.k=+g('fk').value;
  if(g('fo'))S.co=+g('fo').value;
  S.hr={all:[7,24],off:[12,15],prime:[18,23],morn:[7,12]}[S.w||'all'];
}
function reset(){
  S.a=Math.max(0,D.YM.length-13);S.b=D.YM.length-1;S.w='all';
  S.ct=new Set(D.CT.map((_,i)=>i));
  S.tp=new Set(D.TP.map((t,i)=>t==='Blocked / Free'?-1:i).filter(i=>i>=0));
  S.d=D.DT.length-1;S.k=WKS.length-1;S.co=-1;S.hr=[7,24];
  buildBar();render();
}
function last12(){S.a=Math.max(0,D.YM.length-12);S.b=D.YM.length-1;buildBar();render();}
const IND=['Court 1','Court 2','Court 3','Court 4','Court 5'];
function setCourts(m){
  S.ct=new Set(D.CT.map((c,i)=>{
    if(m==='all')return i;
    if(m==='work')return (IND.includes(c)||c==='Central Court')?i:-1;
    return IND.includes(c)?i:-1;}).filter(i=>i>=0));
  buildBar();render();}
function stepDay(n){S.d=Math.max(0,Math.min(D.DT.length-1,S.d+n));buildBar();render();}
function stepWk(n){S.k=Math.max(0,Math.min(WKS.length-1,S.k+n));buildBar();render();}

/* ===================== aggregation ===================== */
// фильтр брони: r=[d,s,l,ct,tp,co,rev,fl,ds,src]
const okF=r=>S.ct.has(r[3])&&S.tp.has(r[4]);
const inHr=r=>{const h=r[1]/4;return h>=S.hr[0]&&h<S.hr[1];};
function scanDays(dayList,opt={}){
  const o={n:0,ch:0,rev:0,nrev:0,blk:0,gross:0,disc:0,ngross:0,ndisc:0,cl:{},ld:[],
           tp:{},ct:{},h:{},co:{},ds:{},src:{},dow:{}};
  for(const d of dayList){const arr=byDay[d];if(!arr)continue;
    for(const i of arr){const r=D.B[i];
      if(!S.ct.has(r[3]))continue;
      if(!opt.allTp&&!S.tp.has(r[4]))continue;
      // корт-часы = пересечение брони с окном, а не «вся бронь по часу старта»
      let frac=1,ch=r[2]/4;
      if(!opt.allHr){
        const a=Math.max(r[1],S.hr[0]*4),z=Math.min(r[1]+r[2],S.hr[1]*4);
        if(z<=a)continue;
        frac=(z-a)/r[2];ch=(z-a)/4;
      }
      const vf=VF(),rv=r[6]*vf*frac,gr=(r[10]||0)*vf*frac,dc=gr>rv?gr-rv:0;
      o.n++;o.ch+=ch;o.rev+=rv;if(r[7]&2)o.nrev++;if(r[7]&1)o.blk++;
      if(gr>0){o.gross+=gr;o.ngross++;if(dc>0){o.disc+=dc;o.ndisc++;}}
      const A=(m,k)=>{(m[k]=m[k]||{n:0,ch:0,rev:0});m[k].n++;m[k].ch+=ch;m[k].rev+=rv;};
      if(opt.clients&&r[11]>=0)o.cl[r[11]]=(o.cl[r[11]]||0)+1;
      if(opt.lead&&r[12]>=0)o.ld.push(r[12]);
      A(o.tp,r[4]);A(o.ct,r[3]);A(o.h,Math.floor(r[1]/4));A(o.src,r[9]);A(o.dow,dowOf(d));
      if(r[5]>=0){A(o.co,r[5]);const t=o.co[r[5]];
        t.revg=(t.revg||0)+r[6];
        const sg=(r[10]||0)>0?r[10]:r[6];
        t.cbase=(t.cbase||0)+sg*0.95;      // как фактически платят
        t.cbase2=(t.cbase2||0)+sg/1.05;}   // формально корректная база
      const dk=r[8]>=0?r[8]:-1;
      (o.ds[dk]=o.ds[dk]||{n:0,nd:0,rev:0,gross:0,disc:0});
      if(gr>0||dc>0){const t=o.ds[dk];t.n++;t.rev+=rv;t.gross+=gr;t.disc+=dc;if(dc>0)t.nd++;}}}
  return o;
}
const daysOfYm=i=>{const y=D.YM[i];const out=[];
  for(let j=0;j<D.DT.length;j++)if(D.DT[j].startsWith(y))out.push(j);return out;};
let _ymDays=null;const ymDays=i=>{if(!_ymDays)_ymDays=D.YM.map((_,k)=>daysOfYm(k));return _ymDays[i];};
const rangeDays=(a,b)=>{let o=[];for(let i=a;i<=b;i++)o=o.concat(ymDays(i));return o;};
const capOf=(a,b)=>{let c=0;for(let i=a;i<=b;i++)c+=D.DAYS[i]*(S.hr[1]-S.hr[0])*S.ct.size;return c;};
const capYm=i=>D.DAYS[i]*(S.hr[1]-S.hr[0])*S.ct.size;
const capDays=n=>n*(S.hr[1]-S.hr[0])*S.ct.size;
const shiftYm=(i,k)=>{const y=D.YM[i];if(!y)return -1;return ymIdx[(+y.slice(0,4)+k)+'-'+y.slice(5,7)]??-1;};

/* ===================== charts ===================== */
function chart(series,labels,{h=210,type='line',pct=false,fmt=F,fmt2=F}={}){
  const W=920,PLf=56,dual=series.some(s=>s.ax===1),PR=dual?58:14,PT=12,PB=30,iw=W-PLf-PR,ih=h-PT-PB;
  let mx=0,mx2=0;
  series.forEach(s=>s.v.forEach(v=>{if(v==null)return;if(s.ax===1){if(v>mx2)mx2=v}else if(v>mx)mx=v}));
  if(mx<=0)mx=1;mx*=1.12;if(mx2<=0)mx2=1;mx2*=1.15;
  const n=labels.length||1,bw=iw/n,X=i=>PLf+bw*(i+.5);
  const Y=(v,ax)=>PT+ih-(v/(ax===1?mx2:mx))*ih;
  let g='';
  for(let k=0;k<=4;k++){const y=Y(mx*k/4,0);
    g+=`<line x1="${PLf}" y1="${y}" x2="${W-PR}" y2="${y}" stroke="#edf1f6"/>`
     +`<text x="${PLf-7}" y="${y+3.5}" text-anchor="end" font-size="10" fill="#8a9bb0">${pct?PC(mx*k/4):fmt(mx*k/4)}</text>`;
    if(dual)g+=`<text x="${W-PR+7}" y="${y+3.5}" font-size="10" fill="#e08a2e">${fmt2(mx2*k/4)}</text>`;}
  const step=Math.ceil(n/24);
  labels.forEach((l,i)=>{if(i%step===0)g+=`<text x="${X(i)}" y="${h-9}" text-anchor="middle" font-size="10" fill="#8a9bb0">${l}</text>`;});
  const nb=series.filter(s=>(s.type||type)==='bar').length;let bi=0;
  series.forEach((s,si)=>{const c=s.c||PAL[si%PAL.length],ty=s.type||type,ax=s.ax||0,ff=ax===1?fmt2:(pct?PC:fmt);
    if(ty==='bar'){const w=Math.max(2,bw/Math.max(1,nb)-2),off=bi++;
      s.v.forEach((v,i)=>{if(v==null)return;const y=Y(v,ax);
        g+=`<rect x="${X(i)-bw/2+2+off*(w+1)}" y="${y}" width="${w}" height="${Math.max(0,PT+ih-y)}" fill="${c}" rx="1"><title>${labels[i]} — ${s.name}: ${ff(v)}</title></rect>`;});
    }else{let d='',f=true;
      s.v.forEach((v,i)=>{if(v==null){f=true;return;}d+=(f?'M':'L')+X(i)+' '+Y(v,ax);f=false;});
      g+=`<path d="${d}" fill="none" stroke="${c}" stroke-width="2.1" stroke-linejoin="round"${s.dash?' stroke-dasharray="5 4"':''}/>`;
      s.v.forEach((v,i)=>{if(v==null)return;
        g+=`<circle cx="${X(i)}" cy="${Y(v,ax)}" r="2.7" fill="${c}"><title>${labels[i]} — ${s.name}: ${ff(v)}</title></circle>`;});}});
  return `<svg viewBox="0 0 ${W} ${h}">${g}</svg><div class="lg">`
    +series.map((s,i)=>`<span><i style="background:${s.c||PAL[i%PAL.length]}"></i>${s.name}${s.ax===1?' →':''}</span>`).join('')+`</div>`;
}
// таблица сравнения: [[метка, знач-текущее, знач-сравнение1, знач-сравнение2]]
function cmpTable(head,rows){
  return tbl(head,rows.map(r=>{
    const o=[r[0]];for(let i=1;i<r.length;i++)o.push(r[i]);return o;}));
}
function heat(rows,cols,vals,fmt=PC){
  const cw=Math.max(28,Math.min(58,800/cols.length)),rh=22,LW=120,W=LW+cw*cols.length,H=22+rh*rows.length;
  let mx=0;vals.forEach(r=>r.forEach(v=>{if(v>mx)mx=v}));if(!mx)mx=1;
  let g='';
  cols.forEach((c,j)=>g+=`<text x="${LW+cw*j+cw/2}" y="14" text-anchor="middle" font-size="9.5" fill="#6b7a90">${c}</text>`);
  rows.forEach((r,i)=>{g+=`<text x="${LW-7}" y="${22+rh*i+15}" text-anchor="end" font-size="11">${r}</text>`;
    cols.forEach((c,j)=>{const v=vals[i][j]||0,t=Math.min(1,v/mx);
      g+=`<rect x="${LW+cw*j}" y="${22+rh*i}" width="${cw-1.5}" height="${rh-1.5}" fill="rgba(31,56,100,${(.06+t*.9).toFixed(3)})" rx="2"><title>${r} / ${c}: ${fmt(v)}</title></rect>`
       +`<text x="${LW+cw*j+cw/2-.7}" y="${22+rh*i+15}" text-anchor="middle" font-size="9.5" fill="${t>.55?'#fff':'#16233a'}">${v?fmt(v).replace('%',''):''}</text>`;});});
  return `<svg viewBox="0 0 ${W} ${H}">${g}</svg>`;
}
const tbl=(head,rows,tot)=>`<div class="scroll"><table><thead><tr>${head.map(h=>`<th>${h}</th>`).join('')}</tr></thead><tbody>`
  +rows.map(r=>`<tr>${r.map(c=>`<td>${c}</td>`).join('')}</tr>`).join('')
  +(tot?`<tr class="tot">${tot.map(c=>`<td>${c}</td>`).join('')}</tr>`:'')+`</tbody></table></div>`;
const card=(t,inner,note)=>`<div class="card"><h3>${t}</h3>${inner}${note?`<div class="note">${note}</div>`:''}</div>`;
const kpi=(t,v,d,cls)=>`<div class="kpi"><div class="t">${t}</div><div class="v">${v}</div><div class="d ${cls||''}">${d||''}</div></div>`;

/* ===================== tabs ===================== */
function ov(){
  const cur=scanDays(rangeDays(S.a,S.b)),cap=capOf(S.a,S.b);
  const pa=shiftYm(S.a,-1),pb=shiftYm(S.b,-1);
  const py=(pa>=0&&pb>=0)?scanDays(rangeDays(pa,pb)):null,pcap=(pa>=0&&pb>=0)?capOf(pa,pb):0;
  let k=kpi(T('rev'),F(cur.rev)+' AED',py?SG(cur.rev/py.rev-1)+' '+T('yoy'):'',py?CL(cur.rev/py.rev-1):'');
  k+=kpi(T('occ'),PC(cur.ch/cap),py?PP(cur.ch/cap-py.ch/pcap)+' '+T('yoy'):'',py?CL(cur.ch/cap-py.ch/pcap):'');
  k+=kpi(T('ch'),F(cur.ch,1),TF('ofcap',F(cap)));
  k+=kpi(T('bk'),F(cur.n),py?SG(cur.n/py.n-1)+' '+T('yoy'):'',py?CL(cur.n/py.n-1):'');
  k+=kpi(T('aedch'),F(cur.ch?cur.rev/cur.ch:0));
  k+=kpi(T('tick'),F(cur.n?cur.rev/cur.n:0),T('onbk'));
  k+=kpi(T('norev'),PC(cur.n?1-cur.nrev/cur.n:0),F(cur.n-cur.nrev)+' '+T('bk').toLowerCase());
  const yms=[];for(let i=S.a;i<=S.b;i++)yms.push(i);
  const L=yms.map(i=>lab(D.YM[i]));
  const mo=yms.map(i=>scanDays(ymDays(i)));
  const prev=yms.map(i=>{const j=shiftYm(i,-1);return j>=0?scanDays(ymDays(j)).rev||null:null;});
  let h=`<div class="kpis">${k}</div>`;
  h+=card(T('revm'),chart([{name:T('cur'),v:mo.map(o=>o.rev)},{name:T('prev'),v:prev,c:'#8a9bb0'}],L));
  h+=card(T('occm'),chart([{name:T('occ'),v:yms.map((i,x)=>{const c=capYm(i);return c?mo[x].ch/c:null;})}],L,{pct:true}));
  const tps=Object.keys(cur.tp).sort((a,b)=>cur.tp[b].rev-cur.tp[a].rev);
  h+=card(T('structure'),tbl([T('stream'),T('bk'),T('ch'),T('rev')+' AED',T('share'),'AED/'+(LANG==='ru'?'ч':'h')],
    tps.map(t=>{const o=cur.tp[t];return[TPn(D.TP[t]),F(o.n),F(o.ch,1),F(o.rev),PC(cur.rev?o.rev/cur.rev:0),F(o.ch?o.rev/o.ch:0)];}),
    [T('total'),F(cur.n),F(cur.ch,1),F(cur.rev),'100,0%',F(cur.ch?cur.rev/cur.ch:0)]));
  return h;
}
function dy(){
  const d=S.d,ds=D.DT[d],dw=dowOf(d);
  const cur=scanDays([d]),cap=capDays(1);
  // средний по этому дню недели за 8 предыдущих таких же дней
  const same=[];for(let i=d-7;i>=0&&same.length<8;i-=7)if(dowOf(i)===dw)same.push(i);
  const avg=same.length?scanDays(same):null;
  const ly=shiftD(d,-364);                       // тот же день недели год назад
  const lyo=(ly>=0)?scanDays([ly]):null;
  const A=avg?{n:avg.n/same.length,ch:avg.ch/same.length,rev:avg.rev/same.length}:null;
  let k=kpi(T('rev'),F(cur.rev)+' AED',
    lyo&&lyo.rev?SG(cur.rev/lyo.rev-1)+' '+T('yoy'):(A?SG(A.rev?cur.rev/A.rev-1:null)+' '+T('vsdow'):''),
    lyo&&lyo.rev?CL(cur.rev/lyo.rev-1):(A?CL(A.rev?cur.rev/A.rev-1:null):''));
  k+=kpi(T('occ'),PC(cur.ch/cap),
    lyo?PP(cur.ch/cap-lyo.ch/cap)+' '+T('yoy'):(A?PP(cur.ch/cap-A.ch/cap)+' '+T('vsdow'):''),
    lyo?CL(cur.ch/cap-lyo.ch/cap):(A?CL(cur.ch/cap-A.ch/cap):''));
  k+=kpi(T('ch'),F(cur.ch,1),TF('ofcap',F(cap)));
  k+=kpi(T('bk'),F(cur.n),lyo?SG(lyo.n?cur.n/lyo.n-1:null)+' '+T('yoy'):'',lyo?CL(lyo.n?cur.n/lyo.n-1:null):'');
  k+=kpi(T('tick'),F(cur.n?cur.rev/cur.n:0),A?T('dow8')+': '+F(A.n?A.rev/A.n:0):'');
  k+=kpi(T('aedch'),F(cur.ch?cur.rev/cur.ch:0),A?T('dow8')+': '+F(A.ch?A.rev/A.ch:0):'');
  k+=kpi(T('vsly'),lyo?F(lyo.rev)+' AED':'—',lyo?D.DT[ly]:T('novy'));
  let h=`<div class="tip"><b>${ds} · ${TXT[LANG].mon[dw]}</b>`
    +(A?` — ${TF('dowavg',TXT[LANG].mon[dw])}: ${T('rev')} ${F(A.rev)} AED, ${T('occ')} ${PC(A.ch/cap)}`:'')
    +(lyo?` · ${T('ly')} (${D.DT[ly]}): ${T('rev')} ${F(lyo.rev)} AED, ${T('occ')} ${PC(lyo.ch/cap)}`:'')+`</div>`;
  h+=`<div class="kpis">${k}</div>`;
  // сравнительная таблица
  const dcmp=[[T('rev')+' AED',cur.rev,A?A.rev:null,lyo?lyo.rev:null,0],
    [T('ch'),cur.ch,A?A.ch:null,lyo?lyo.ch:null,1],
    [T('occ'),cur.ch/cap,A?A.ch/cap:null,lyo?lyo.ch/cap:null,2],
    [T('bk'),cur.n,A?A.n:null,lyo?lyo.n:null,0],
    [T('tick'),cur.n?cur.rev/cur.n:0,A&&A.n?A.rev/A.n:null,lyo&&lyo.n?lyo.rev/lyo.n:null,0],
    [T('aedch'),cur.ch?cur.rev/cur.ch:0,A&&A.ch?A.rev/A.ch:null,lyo&&lyo.ch?lyo.rev/lyo.ch:null,0]];
  const fv=(v,m)=>v==null?'—':m===2?PC(v):F(v,m===1?1:0);
  const dl=(a,b,m)=>b==null||a==null?'—':m===2?`<span class="${CL(a-b)}">${PP(a-b)}</span>`
    :(b?`<span class="${CL(a/b-1)}">${SG(a/b-1)}</span>`:'—');
  h+=card(T('d_cmp'),tbl([T('metric'),T('thisd'),T('dow8'),'Δ',T('ly'),'Δ '+T('yoy')],
    dcmp.map(r=>[r[0],fv(r[1],r[4]),fv(r[2],r[4]),dl(r[1],r[2],r[4]),fv(r[3],r[4]),dl(r[1],r[3],r[4])])),
    LANG==='ru'?'Год назад — тот же день недели, дата минус 364 дня. Так сравнение не съезжает с выходных на будни.'
              :'Prior year is the same weekday, i.e. the date minus 364 days, so the comparison does not slip between weekdays and weekends.');
  // сетка дня
  const cts=[...S.ct].sort((a,b)=>D.CT[a]<D.CT[b]?-1:1);
  const slots=[];for(let s=28;s<94;s+=2)slots.push(s);
  const occ={};(byDay[d]||[]).forEach(i=>{const r=D.B[i];if(!S.ct.has(r[3])||!S.tp.has(r[4]))return;
    for(let s=r[1];s<r[1]+r[2];s++)occ[r[3]+'|'+s]=r;});
  const cw=Math.max(11,Math.min(24,780/slots.length)),rh=24,LW=125,W=LW+cw*slots.length,H=26+rh*cts.length;
  let g='';
  slots.forEach((s,j)=>{if(s%4===0)g+=`<text x="${LW+cw*j}" y="16" font-size="9.5" fill="#6b7a90">${hm(s)}</text>`;});
  cts.forEach((c,i)=>{g+=`<text x="${LW-7}" y="${26+rh*i+16}" text-anchor="end" font-size="11">${D.CT[c]}</text>`;
    slots.forEach((s,j)=>{const r=occ[c+'|'+s]||occ[c+'|'+(s+1)];
      const fill=r?TPC[r[4]]:'#f2f5f9';
      const ttl=r?`${D.CT[c]} ${hm(r[1])} · ${TPn(D.TP[r[4]])}${r[5]>=0?' · '+D.CO[r[5]]:''} · ${F(r[6])} AED`:`${D.CT[c]} ${hm(s)} — ${LANG==='ru'?'свободно':'free'}`;
      g+=`<rect x="${LW+cw*j}" y="${26+rh*i}" width="${cw-1}" height="${rh-2}" fill="${fill}" rx="1.5"><title>${ttl}</title></rect>`;});});
  h+=card(T('timeline'),`<svg viewBox="0 0 ${W} ${H}">${g}</svg><div class="lg">`
    +[...new Set(Object.values(occ).map(r=>r[4]))].map(t=>`<span><i style="background:${TPC[t]}"></i>${TPn(D.TP[t])}</span>`).join('')
    +`<span><i style="background:#f2f5f9;border:1px solid #dde3ec"></i>${LANG==='ru'?'свободно':'free'}</span></div>`,
    LANG==='ru'?'Наведи на ячейку — тип, тренер и выручка брони. Шаг сетки 30 минут.':'Hover a cell for type, coach and revenue. Grid step is 30 minutes.');
  // брони дня
  const rows=(byDay[d]||[]).map(i=>D.B[i]).filter(r=>S.ct.has(r[3])&&S.tp.has(r[4]))
    .sort((a,b)=>a[1]-b[1]||(D.CT[a[3]]<D.CT[b[3]]?-1:1))
    .map(r=>{const gr=r[10]||0,dc=gr>r[6]?gr-r[6]:0;
      return[hm(r[1])+'–'+hm(r[1]+r[2]),D.CT[r[3]],TPn(D.TP[r[4]]),r[5]>=0?D.CO[r[5]]:'—',
        F(r[2]/4,2),gr?F(gr):'—',F(r[6]),dc?`<span class="dn">${F(dc)}</span>`:'—',
        F(r[2]?r[6]/(r[2]/4):0),r[8]>=0?D.DS[r[8]]:(dc?T('notag'):'—')];});
  h+=card(T('bkday'),tbl([T('slot'),T('court'),T('type'),T('coach'),T('ch'),T('gross'),T('net'),
      T('disc'),'AED/'+(LANG==='ru'?'ч':'h'),T('prog')],rows,
    [T('total'),'','','',F(cur.ch,1),cur.gross?F(cur.gross):'—',F(cur.rev),
     cur.disc?F(cur.disc):'—',F(cur.ch?cur.rev/cur.ch:0),'']),
    LANG==='ru'?'Прайс-лист — цена до скидки. Выручка — фактически полученные деньги (карта, наличные, ваучеры, платёжные ссылки, перевод). Все метрики дашборда считаются по выручке, не по прайсу.'
              :'List price is the price before discount. Revenue is cash actually received (card, cash, vouchers, payment links, transfer). Every dashboard metric uses revenue, not list price.');
  // свободные слоты и потенциал (медиана AED/ч того же часа и дня недели за 8 недель)
  const rate={};if(same.length){for(const dd of same)for(const i of(byDay[dd]||[])){const r=D.B[i];
    if(!S.ct.has(r[3]))continue;const hh=Math.floor(r[1]/4);(rate[hh]=rate[hh]||[]).push(r[2]?r[6]/(r[2]/4):0);}}
  const med=hh=>{const a=(rate[hh]||[]).filter(x=>x>0).sort((x,y)=>x-y);return a.length?a[Math.floor(a.length/2)]:0;};
  const fr=[];let potT=0,freeT=0;
  for(let hh=7;hh<24;hh++){if(hh<S.hr[0]||hh>=S.hr[1])continue;
    let free=0;cts.forEach(c=>{if(!occ[c+'|'+(hh*4)]&&!occ[c+'|'+(hh*4+2)])free++;});
    if(!free)continue;
    const pot=free*med(hh);potT+=pot;freeT+=free;
    fr.push([hh+':00',F(free),F(cts.length),PC(1-free/cts.length),F(med(hh)),F(pot)]);}
  h+=card(T('free'),tbl([T('hour'),LANG==='ru'?'Свободно кортов':'Free courts',LANG==='ru'?'Всего кортов':'Courts total',
      T('occ'),LANG==='ru'?'Медиана AED/ч':'Median AED/h',T('pot')],fr,
    [T('total'),F(freeT),'','','',F(potT)]),
    LANG==='ru'?'Медиана AED/корт-час взята по этому же дню недели и часу за 8 предыдущих недель. Потенциал = свободные корты × медиана.'
              :'Median AED per court-hour taken from the same weekday and hour over the previous 8 weeks. Upside = free courts × median.');
  return h;
}
function wk(){
  const w=WKS[S.k],dl=wkDays[w]||[];
  const cur=scanDays(dl),cap=capDays(dl.length);
  const pw=WKS[S.k-1],pl=pw?(wkDays[pw]||[]):[];
  const prev=pl.length?scanDays(pl):null,pcap=capDays(pl.length);
  const lw=(+w.slice(0,4)-1)+w.slice(4), ll=wkDays[lw]||[];   // та же неделя ISO год назад
  const lyo=ll.length?scanDays(ll):null,lcap=capDays(ll.length);
  let k=kpi(T('rev'),F(cur.rev)+' AED',(prev?SG(cur.rev/prev.rev-1)+' '+T('wow'):'')
    +(lyo&&lyo.rev?' · '+SG(cur.rev/lyo.rev-1)+' '+T('yoy'):''),prev?CL(cur.rev/prev.rev-1):'');
  k+=kpi(T('occ'),PC(cur.ch/cap),(prev?PP(cur.ch/cap-prev.ch/pcap)+' '+T('wow'):'')
    +(lyo?' · '+PP(cur.ch/cap-lyo.ch/lcap)+' '+T('yoy'):''),prev?CL(cur.ch/cap-prev.ch/pcap):'');
  k+=kpi(T('ch'),F(cur.ch,1),TF('ofcap',F(cap)));
  k+=kpi(T('bk'),F(cur.n),(prev?SG(cur.n/prev.n-1)+' '+T('wow'):'')
    +(lyo&&lyo.n?' · '+SG(cur.n/lyo.n-1)+' '+T('yoy'):''),prev?CL(cur.n/prev.n-1):'');
  k+=kpi(T('aedch'),F(cur.ch?cur.rev/cur.ch:0),lyo&&lyo.ch?T('ly')+': '+F(lyo.rev/lyo.ch):'');
  k+=kpi(T('tick'),F(cur.n?cur.rev/cur.n:0),lyo&&lyo.n?T('ly')+': '+F(lyo.rev/lyo.n):'');
  let h=`<div class="tip"><b>${w}</b> · ${dl.length?D.DT[dl[0]]+' — '+D.DT[dl[dl.length-1]]:''}`
    +(lyo?` · ${T('ly')}: ${lw} (${ll.length} ${LANG==='ru'?'дн':'d'})`:` · ${T('novy')}`)+`</div><div class="kpis">${k}</div>`;
  if(lyo){const wc=[[T('rev')+' AED',cur.rev,lyo.rev,0],[T('ch'),cur.ch,lyo.ch,1],
      [T('occ'),cur.ch/cap,lyo.ch/lcap,2],[T('bk'),cur.n,lyo.n,0],
      [T('tick'),cur.n?cur.rev/cur.n:0,lyo.n?lyo.rev/lyo.n:0,0],
      [T('aedch'),cur.ch?cur.rev/cur.ch:0,lyo.ch?lyo.rev/lyo.ch:0,0]];
    const fv=(v,m)=>v==null?'—':m===2?PC(v):F(v,m===1?1:0);
    h+=card(T('w_cmp'),tbl([T('metric'),T('thisw'),lw,'Δ'],
      wc.map(r=>[r[0],fv(r[1],r[3]),fv(r[2],r[3]),
        r[3]===2?`<span class="${CL(r[1]-r[2])}">${PP(r[1]-r[2])}</span>`
                :(r[2]?`<span class="${CL(r[1]/r[2]-1)}">${SG(r[1]/r[2]-1)}</span>`:'—')])),
      LANG==='ru'?'Сравнение по номеру недели ISO — тот же календарный отрезок, что и год назад.'
                :'Compared by ISO week number — the same calendar slot as a year ago.');}
  // последние 16 недель
  const idxs=[];for(let i=Math.max(0,S.k-15);i<=S.k;i++)idxs.push(i);
  const os=idxs.map(i=>{const dd=wkDays[WKS[i]]||[];return{w:WKS[i],dd,o:scanDays(dd),c:capDays(dd.length)};});
  const wins={off:[12,15],prime:[18,23]};
  const hr0=S.hr;
  const wo=idxs.map((i,x)=>{const dd=os[x].dd;const r={};
    for(const[kk,hh]of Object.entries(wins)){S.hr=hh;const o=scanDays(dd);r[kk]=o.ch/capDays(dd.length);}
    S.hr=hr0;return r;});
  h+=card(T('wk_t'),tbl([T('week'),T('bk'),T('ch'),T('occ'),'Off-peak','Prime',T('rev')+' AED','AED/'+(LANG==='ru'?'ч':'h'),T('wow'),T('yoy')],
    os.map((s,x)=>{const p=x?os[x-1]:null;const dv=p&&p.o.rev?s.o.rev/p.o.rev-1:null;
      const lk=(+s.w.slice(0,4)-1)+s.w.slice(4),ld=wkDays[lk]||[];
      const lo=ld.length?scanDays(ld):null,yv=lo&&lo.rev?s.o.rev/lo.rev-1:null;
      return[s.w,F(s.o.n),F(s.o.ch,1),PC(s.c?s.o.ch/s.c:0),PC(wo[x].off),PC(wo[x].prime),F(s.o.rev),
             F(s.o.ch?s.o.rev/s.o.ch:0),dv==null?'—':`<span class="${CL(dv)}">${SG(dv)}</span>`,
             yv==null?'—':`<span class="${CL(yv)}">${SG(yv)}</span>`];}).reverse()));
  h+=card(T('rev')+' / '+T('occ'),chart([{name:T('rev'),v:os.map(s=>s.o.rev)}],os.map(s=>s.w.slice(5)),{type:'bar',h:200}));
  // день × час за выбранную неделю
  const hrs=[];for(let x=7;x<24;x++)hrs.push(x);
  const vals=[0,1,2,3,4,5,6].map(dw=>{const dd=dl.filter(i=>dowOf(i)===dw);
    return hrs.map(hh=>{if(!dd.length)return 0;S.hr=[hh,hh+1];const o=scanDays(dd);const c=capDays(dd.length);S.hr=hr0;return c?o.ch/c:0;});});
  h+=card(T('wk_dow'),heat(TXT[LANG].mon,hrs.map(x=>x+':00'),vals));
  // планирование: недобор против лучшей из 8 недель по (день недели × окно)
  const last8=idxs.slice(-9,-1);
  const plan=[0,1,2,3,4,5,6].map(dw=>{
    const cd=dl.filter(i=>dowOf(i)===dw);S.hr=hr0;
    const co=cd.length?scanDays(cd):{ch:0,rev:0};
    let best=0,bestW='';
    last8.forEach(i=>{const dd=(wkDays[WKS[i]]||[]).filter(j=>dowOf(j)===dw);
      if(!dd.length)return;const o=scanDays(dd);if(o.ch>best){best=o.ch;bestW=WKS[i];}});
    return[TXT[LANG].mon[dw],F(co.ch,1),F(best,1)+(bestW?' ('+bestW.slice(5)+')':''),
      best>co.ch?`<span class="dn">${F(best-co.ch,1)}</span>`:'—',F(co.rev)];});
  h+=card(T('wk_plan'),tbl([T('day'),T('ch'),T('best8'),T('gap'),T('rev')+' AED'],plan),
    LANG==='ru'?'Недобор показывает, сколько корт-часов не хватает до лучшего такого дня недели за последние 8 недель. Это и есть реалистичный таргет команде.'
              :'The gap shows how many court-hours are missing versus the best same weekday over the last 8 weeks. That is a realistic team target.');
  return h;
}
function oc(){
  const yms=[];for(let i=S.a;i<=S.b;i++)yms.push(i);
  const L=yms.map(i=>lab(D.YM[i])),hr0=S.hr;
  const wins=[[T('w_all'),[7,24]],[T('w_off'),[12,15]],[T('w_prime'),[18,23]],[T('w_morn'),[7,12]]];
  const ser=wins.map(([nm,hh])=>{S.hr=hh;
    const v=yms.map(i=>{const o=scanDays(ymDays(i)),c=capYm(i);return c?o.ch/c:null;});S.hr=hr0;return{name:nm,v};});
  let h=card(T('occw'),chart(ser,L,{pct:true,h:240}));
  const cur=scanDays(rangeDays(S.a,S.b));
  let cc=0;for(let i=S.a;i<=S.b;i++)cc+=D.DAYS[i]*(S.hr[1]-S.hr[0]);
  const cts=[...S.ct].sort((a,b)=>(cur.ct[b]||{ch:0}).ch-(cur.ct[a]||{ch:0}).ch);
  h+=card(T('occc'),tbl([T('court'),T('bk'),T('ch'),T('occ'),T('rev')+' AED','AED/'+(LANG==='ru'?'ч':'h')],
    cts.map(c=>{const o=cur.ct[c]||{n:0,ch:0,rev:0};
      return[D.CT[c],F(o.n),F(o.ch,1),PC(cc?o.ch/cc:0),F(o.rev),F(o.ch?o.rev/o.ch:0)];}),
    [T('total'),F(cur.n),F(cur.ch,1),PC(capOf(S.a,S.b)?cur.ch/capOf(S.a,S.b):0),F(cur.rev),F(cur.ch?cur.rev/cur.ch:0)]));
  const hrs=[];for(let x=7;x<24;x++)hrs.push(x);
  const vals=yms.map(i=>hrs.map(hh=>{S.hr=[hh,hh+1];const o=scanDays(ymDays(i)),c=capYm(i);S.hr=hr0;return c?o.ch/c:0;}));
  h+=card(T('heat'),heat(L,hrs.map(x=>x+':00'),vals));
  const prof=hrs.map(hh=>{S.hr=[hh,hh+1];const o=scanDays(rangeDays(S.a,S.b)),c=capOf(S.a,S.b);S.hr=hr0;return c?o.ch/c:0;});
  const pa=shiftYm(S.a,-1),pb=shiftYm(S.b,-1);
  const pp=(pa>=0&&pb>=0)?hrs.map(hh=>{S.hr=[hh,hh+1];const o=scanDays(rangeDays(pa,pb)),c=capOf(pa,pb);S.hr=hr0;return c?o.ch/c:0;}):null;
  h+=card(T('prof'),chart([{name:T('period'),v:prof}].concat(pp?[{name:T('prev'),v:pp,c:'#8a9bb0'}]:[]),
    hrs.map(x=>x+':00'),{pct:true,type:'bar',h:230}));
  return h;
}
function rv(){
  const yms=[];for(let i=S.a;i<=S.b;i++)yms.push(i);
  const L=yms.map(i=>lab(D.YM[i])),mo=yms.map(i=>scanDays(ymDays(i)));
  const cur=scanDays(rangeDays(S.a,S.b));
  const tps=Object.keys(cur.tp).sort((a,b)=>cur.tp[b].rev-cur.tp[a].rev).slice(0,6);
  let h=card(T('revst'),chart(tps.map(t=>({name:TPn(D.TP[t]),v:mo.map(o=>(o.tp[t]||{rev:0}).rev)})),L,{h:250}));
  h+=card(T('revtick'),tbl([T('month'),T('bk'),T('ch'),T('rev')+' AED',T('onbk'),'AED/'+(LANG==='ru'?'ч':'h'),T('yoy')],
    yms.map((i,x)=>{const o=mo[x],j=shiftYm(i,-1),p=j>=0?scanDays(ymDays(j)).rev:null;
      const dv=p?o.rev/p-1:null;
      return[lab(D.YM[i]),F(o.n),F(o.ch,1),F(o.rev),F(o.n?o.rev/o.n:0),F(o.ch?o.rev/o.ch:0),
        dv==null?'—':`<span class="${CL(dv)}">${SG(dv)}</span>`];}),
    [T('total'),F(cur.n),F(cur.ch,1),F(cur.rev),F(cur.n?cur.rev/cur.n:0),F(cur.ch?cur.rev/cur.ch:0),'']));
  return h;
}
function coachCost(a,b){
  const months=b-a+1,dl=rangeDays(a,b);const o=scanDays(dl),chh=coachHoursAll(dl);
  let cost=0,fix=0,ch=0,coh=0;
  Object.entries(o.co).forEach(([c,v])=>{const[f,r]=D.RATES[c];
    fix+=f*months;cost+=f*months+(v.cbase||0)*r;ch+=v.ch;coh+=chh[c]||0;});
  return{cost,fix,ch,coh,cph:ch?cost/ch:0,cph2:coh?cost/coh:0};
}
function ue(){
  const cur=scanDays(rangeDays(S.a,S.b)),cc=coachCost(S.a,S.b);
  const COACHED=new Set(D.TP.map((t,i)=>/lesson|ladies|academy|camp/i.test(t)?i:-1).filter(i=>i>=0));
  const rows=Object.keys(cur.tp).sort((a,b)=>cur.tp[b].ch-cur.tp[a].ch).map(t=>{
    const o=cur.tp[t],rph=o.ch?o.rev/o.ch:0,c=COACHED.has(+t)?cc.cph:0;
    return{t:TPn(D.TP[t]),ch:o.ch,rev:o.rev,rph,c,gp:rph-c,tot:(rph-c)*o.ch};});
  const best=Math.max(...rows.map(r=>r.gp));
  let h=`<div class="kpis">${kpi(T('coachch'),F(cc.cph)+' AED',T('cfix')+' '+F(cc.fix))}
    ${kpi(T('cph2'),F(cc.cph2)+' AED',T('coachh2')+' '+F(cc.coh,1))}
    ${kpi(T('coachh'),F(cc.ch,1),T('overlap')+' '+PC(cc.ch?1-cc.coh/cc.ch:0))}
    ${kpi(T('bestgp'),F(best)+' AED')}</div>`;
  h+=card(T('ue_t'),tbl([T('type'),T('ch'),T('rev')+' AED','AED/'+(LANG==='ru'?'ч':'h'),T('coach')+' AED/'+(LANG==='ru'?'ч':'h'),T('gph'),T('gpall'),T('lag')],
    rows.map(r=>[r.t,F(r.ch,1),F(r.rev),F(r.rph),r.c?F(r.c):'—',`<b>${F(r.gp)}</b>`,F(r.tot),
      r.gp<best?`<span class="dn">−${F(best-r.gp)}</span>`:'—']),
    [T('total'),F(cur.ch,1),F(cur.rev),F(cur.ch?cur.rev/cur.ch:0),'','',F(rows.reduce((a,r)=>a+r.tot,0)),'']),
    LANG==='ru'?'GP на корт-час = выручка часа минус прямые затраты тренера. Аренда DSC и косвенные расходы не распределены.'
              :'GP per court-hour = hourly revenue minus direct coach cost. DSC lease and indirect costs are not allocated.');
  h+=card(T('contrib'),chart([{name:T('gpall'),v:rows.map(r=>r.tot)}],rows.map(r=>r.t),{type:'bar',h:210}));
  return h;
}
function co(){
  const yms=[];for(let i=S.a;i<=S.b;i++)yms.push(i);
  const months=yms.length,hr0=S.hr;
  const cur=scanDays(rangeDays(S.a,S.b));
  const all=Object.keys(cur.co);
  if(S.co>=0&&all.includes(String(S.co)))return coachOne(String(S.co),yms,cur,months);
  let TR=0,TC=0,TH=0,TN=0,TO=0;
  const chh=coachHoursAll(rangeDays(S.a,S.b));
  const rows=all.sort((a,b)=>cur.co[b].rev-cur.co[a].rev).map(c=>{
    const o=cur.co[c],[f,r]=D.RATES[c],fx=f*months,vr=(o.cbase||0)*r,tot=fx+vr,coh=chh[c]||0;
    TR+=o.rev;TC+=tot;TH+=o.ch;TN+=o.n;TO+=coh;
    return[D.CO[c],F(o.n),F(o.ch,1),`<b>${F(coh,1)}</b>`,PC(o.ch?1-coh/o.ch:0),F(o.rev),F(coh?o.rev/coh:0),
      f?F(fx):`<span class="dn">${T('noscheme')}</span>`,f?F(vr):'—',f?`<b>${F(tot)}</b>`:'—',
      f?PC(o.rev?tot/o.rev:0):'—',f&&coh?F(tot/coh):'—'];});
  let h=`<div class="kpis">${kpi(T('co_rev'),F(TR)+' AED')}
    ${kpi(T('co_cost'),F(TC)+' AED',PC(TR?TC/TR:0)+' '+T('ofrev'),TC/TR>.5?'dn':'')}
    ${kpi(T('coachh'),F(TH,1))}${kpi(T('coachh2'),F(TO,1),T('overlap')+' '+PC(TH?1-TO/TH:0))}
    ${kpi(T('cph2'),F(TO?TC/TO:0)+' AED',T('coachch')+' '+F(TH?TC/TH:0))}</div>`;
  h+=card(T('co_t'),tbl([T('coach'),T('sessions'),T('ch'),T('coachh2'),T('overlap'),T('rev')+' AED',
      'AED/'+(LANG==='ru'?'коуч-ч':'coach-h'),T('cfix'),T('cvar'),T('ctot'),T('cpct'),T('cph2')],rows,
    [T('total'),F(TN),F(TH,1),F(TO,1),PC(TH?1-TO/TH:0),F(TR),F(TO?TR/TO:0),'','',F(TC),PC(TR?TC/TR:0),F(TO?TC/TO:0)]),
    LANG==='ru'?'Корт-часы считают каждый корт отдельно. Коуч-часы — объединение интервалов внутри дня: два корта с 10:00 до 11:30 = 3 корт-часа и 1,5 коуч-часа. Фикс: Jordi 15 000, Dani Casanova 8 000, остальные 6 000 AED/мес; переменная: Jordi 30%, остальные 25% от базы. База = 0,95 × прайс-лист, то есть ex-VAT и ДО скидки: скидку поглощает клуб, тренер получает процент от полной цены. Выбери тренера в фильтре сверху для глубокого разреза.'
              :'Court-hours count every court separately. Coach-hours merge intervals within a day: a coach running two courts from 10:00 to 11:30 is 3 court-hours but 1.5 coach-hours. Commission and productivity use coach-hours; court unit economics uses court-hours. Fixed: Jordi 15,000, Dani Casanova 8,000, others 6,000 AED/month; variable: Jordi 30%, others 25%. Pick a coach in the filter above for a deep dive.');
  h+=cycleCard(null);
  const top=all.slice(0,6);
  h+=card(T('co_m'),chart(top.map(c=>({name:D.CO[c],
    v:yms.map(i=>(scanDays(ymDays(i)).co[c]||{rev:0}).rev)})),yms.map(i=>lab(D.YM[i])),{h:240}));
  return h;
}
// таблица по циклам начисления комиссий (26-е → 25-е). c=null → все тренеры
function cycleCard(c){
  const ya=D.YM[S.a],yb=D.YM[S.b];
  const cs=CYCS.filter(k=>k>=ya&&k<=yb);
  if(!cs.length)return '';
  let TN=0,TH=0,TO=0,TR=0,TC=0,TB=0,TG=0;
  const rows=cs.map(k=>{
    const dl=CYC[k],o=scanDays(dl),chh=coachHoursAll(dl);
    let n=0,ch=0,coh=0,rev=0,cost=0,fx=0,vr=0,cb=0,gap=0;
    const keys=c==null?Object.keys(o.co):(o.co[c]?[String(c)]:[]);
    keys.forEach(cc=>{const v=o.co[cc],[f,r]=D.RATES[cc];
      n+=v.n;ch+=v.ch;coh+=chh[cc]||0;rev+=v.rev;fx+=f;vr+=(v.cbase||0)*r;
      cb+=v.cbase||0;gap+=((v.cbase2||0)-(v.cbase||0))*r;});
    cost=fx+vr;TN+=n;TH+=ch;TO+=coh;TR+=rev;TC+=cost;TB+=cb;TG+=gap;
    return[cycLab(k),F(n),F(coh,1),F(rev),F(cb),F(fx),F(vr),`<b>${F(cost)}</b>`,
      PC(rev?cost/rev:0),F(coh?cost/coh:0),F(gap)];});
  return card(T('cyc_t'),tbl([T('cycle'),T('sessions'),T('coachh2'),T('rev')+' AED',T('cbase'),
      T('cfix'),T('cvar'),T('ctot'),T('cpct'),T('cph2'),T('cbgap')],rows,
    [T('total'),F(TN),F(TO,1),F(TR),F(TB),'','',F(TC),PC(TR?TC/TR:0),F(TO?TC/TO:0),F(TG)]),
    LANG==='ru'?'Цикл — с 26-го числа предыдущего месяца по 25-е текущего, как в commission-файлах. Фикс берётся один раз за цикл. База комиссии = 0,95 × прайс-лист, а при его отсутствии — 0,95 × полученный платёж. Именно так считает выгрузка, проверено построчно. Последняя колонка — сколько тренеры недополучают из-за множителя 0,95 вместо корректного деления на 1,05.'
              :'A cycle runs from the 26th of the previous month to the 25th of the current one, matching the commission exports. Fixed pay is counted once per cycle. Commission base = 0.95 × list price, or 0.95 × the received payment when the list price is missing. That is exactly how the export computes it, verified row by row. The last column shows how much coaches lose from the 0.95 multiplier instead of a correct division by 1.05.');
}
function coachOne(c,yms,cur,months){
  const hr0=S.hr,o=cur.co[c],[fx,rt]=D.RATES[c];
  const nCo=Object.keys(cur.co).length;
  const A={n:cur.n?0:0};
  // средний тренер
  let sn=0,sch=0,srev=0;Object.values(cur.co).forEach(v=>{sn+=v.n;sch+=v.ch;srev+=v.rev;});
  const avg={n:sn/nCo,ch:sch/nCo,rev:srev/nCo};
  const cost=fx*months+(o.cbase||0)*rt;
  const chh=coachHoursAll(rangeDays(S.a,S.b));
  const coh=chh[c]||0;let scoh=0;Object.values(chh).forEach(v=>scoh+=v);
  const acoh=scoh/nCo;
  let k=kpi(T('sessions'),F(o.n),SG(avg.n?o.n/avg.n-1:null)+' '+T('ci_avg'),CL(avg.n?o.n/avg.n-1:null));
  k+=kpi(T('coachh2'),F(coh,1),SG(acoh?coh/acoh-1:null)+' '+T('ci_avg'),CL(acoh?coh/acoh-1:null));
  k+=kpi(T('ch'),F(o.ch,1),T('overlap')+' '+PC(o.ch?1-coh/o.ch:0));
  k+=kpi(T('rev'),F(o.rev)+' AED',SG(avg.rev?o.rev/avg.rev-1:null)+' '+T('ci_avg'),CL(avg.rev?o.rev/avg.rev-1:null));
  k+=kpi('AED/'+(LANG==='ru'?'коуч-ч':'coach-h'),F(coh?o.rev/coh:0),T('ci_avg')+': '+F(scoh?srev/scoh:0));
  k+=kpi(T('ctot'),fx?F(cost)+' AED':'—',fx?PC(o.rev?cost/o.rev:0)+' '+T('ofrev'):T('noscheme'),fx&&cost/o.rev>.5?'dn':'');
  k+=kpi(LANG==='ru'?'Коуч-часов в месяц':'Coach-hours per month',F(months?coh/months:0,1));
  let h=`<div class="tip"><b>${D.CO[c]}</b> · ${fx?F(fx)+' AED '+T('cfix').toLowerCase()+' + '+PC(rt):T('noscheme')}</div><div class="kpis">${k}</div>`;
  // активности по месяцам
  const mo=yms.map(i=>scanDays(ymDays(i)).co[c]||{n:0,ch:0,rev:0});
  const perTp={};yms.forEach((i,x)=>{const dd=ymDays(i);
    for(const dj of dd)for(const bi of(byDay[dj]||[])){const r=D.B[bi];
      if(r[5]!=+c||!S.ct.has(r[3])||!S.tp.has(r[4])||!inHr(r))continue;
      (perTp[r[4]]=perTp[r[4]]||{n:0,ch:0,rev:0});perTp[r[4]].n++;perTp[r[4]].ch+=r[2]/4;perTp[r[4]].rev+=r[6];}});
  const tps=Object.keys(perTp).sort((a,b)=>perTp[b].rev-perTp[a].rev);
  h+=card(T('ci_t'),tbl([T('type'),T('sessions'),T('ch'),T('rev')+' AED','AED/'+(LANG==='ru'?'ч':'h'),T('share')],
    tps.map(t=>{const v=perTp[t];return[TPn(D.TP[t]),F(v.n),F(v.ch,1),F(v.rev),F(v.ch?v.rev/v.ch:0),PC(o.rev?v.rev/o.rev:0)];}),
    [T('total'),F(o.n),F(o.ch,1),F(o.rev),F(o.ch?o.rev/o.ch:0),'100,0%']));
  const mcoh=yms.map(i=>coachHoursAll(ymDays(i))[c]||0);
  h+=card(T('sesm'),chart([{name:T('rev')+', AED',v:mo.map(m=>m.rev),type:'bar',c:'#2e75b6'},
    {name:T('sessions'),v:mo.map(m=>m.n),c:'#e08a2e',ax:1,type:'line'},
    {name:T('coachh2'),v:mcoh,c:'#0a7d3f',ax:1,type:'line',dash:true}],
    yms.map(i=>lab(D.YM[i])),{h:250,fmt2:v=>F(v,0)}),
    LANG==='ru'?'Выручка — левая ось и столбцы. Сессии и коуч-часы — правая ось, линии. Так видно, растёт ли выручка за счёт числа сессий или за счёт цены.'
              :'Revenue is the left axis and bars. Sessions and coach-hours are the right axis, lines. This shows whether revenue grows through volume or price.');
  // сравнение со средним
  const cmp=[[T('sessions'),o.n,avg.n],[T('coachh2'),coh,acoh],[T('ch'),o.ch,avg.ch],
    [T('rev'),o.rev,avg.rev],
    ['AED/'+(LANG==='ru'?'коуч-ч':'coach-h'),coh?o.rev/coh:0,scoh?srev/scoh:0],
    [T('onbk'),o.n?o.rev/o.n:0,sn?srev/sn:0],
    [LANG==='ru'?'Часов на сессию':'Hours per session',o.n?o.ch/o.n:0,sn?sch/sn:0],
    [T('overlap')+' %',o.ch?(1-coh/o.ch)*100:0,sch?(1-scoh/sch)*100:0]];
  h+=card(T('ci_cmp'),tbl([T('metric'),T('ci_me'),T('ci_avg'),T('ci_ix')],
    cmp.map(([nm,a,b])=>[nm,F(a,1),F(b,1),b?`<span class="${a<b?'dn':'up'}">${F(a/b*100)}</span>`:'—'])),
    LANG==='ru'?'Индекс 100 = уровень среднего тренера за тот же период. Ниже 100 — есть куда расти.'
              :'Index 100 = the average coach for the same period. Below 100 means room to grow.');
  // когда работает
  const hrs=[];for(let x=7;x<24;x++)hrs.push(x);
  const grid=[0,1,2,3,4,5,6].map(dw=>hrs.map(()=>0));
  rangeDays(S.a,S.b).forEach(dj=>{for(const bi of(byDay[dj]||[])){const r=D.B[bi];
    if(r[5]!=+c||!S.ct.has(r[3]))continue;const hh=Math.floor(r[1]/4);
    if(hh>=7&&hh<24)grid[dowOf(dj)][hh-7]+=r[2]/4;}});
  h+=card(T('ci_heat'),heat(TXT[LANG].mon,hrs.map(x=>x+':00'),grid,v=>F(v,0)));
  // где спрос есть, а тренера нет
  const dem=hrs.map(hh=>{S.hr=[hh,hh+1];const t=scanDays(rangeDays(S.a,S.b));S.hr=hr0;return t.ch;});
  const mine=hrs.map((hh,x)=>grid.reduce((a,g)=>a+g[x],0));
  const rows=hrs.map((hh,x)=>({hh,dem:dem[x],mine:mine[x],sh:dem[x]?mine[x]/dem[x]:0}))
    .filter(r=>r.dem>0).sort((a,b)=>(b.dem-b.mine)-(a.dem-a.mine)).slice(0,8);
  h=h.replace('<!--CYC-->','');h+=cycleCard(+c);
  h+=card(T('ci_slots'),tbl([T('hour'),LANG==='ru'?'Спрос, корт-часы':'Demand, court-hours',
      LANG==='ru'?'Его часы':'Their hours',T('share'),LANG==='ru'?'Свободный спрос':'Unserved demand'],
    rows.map(r=>[r.hh+':00',F(r.dem,1),F(r.mine,1),PC(r.sh),F(r.dem-r.mine,1)])),
    LANG==='ru'?'Часы, где площадка загружена, а доля этого тренера мала. Это конкретный разговор: какие слоты добавить.'
              :'Hours where the venue is busy but this coach has a small share. A concrete conversation: which slots to add.');
  return h;
}
function ds(){
  const cur=scanDays(rangeDays(S.a,S.b));
  const ks=Object.keys(cur.ds).sort((a,b)=>cur.ds[b].disc-cur.ds[a].disc);
  const nm=k=>(+k<0?T('notag'):D.DS[k]);
  let h=`<div class="warn">${T('dsw')}</div><div class="kpis">
    ${kpi(T('disc'),F(cur.disc)+' AED',PC(cur.gross?cur.disc/cur.gross:0)+' '+(LANG==='ru'?'от прайс-листа':'of list price'),cur.disc>0?'dn':'')}
    ${kpi(T('dsn2'),F(cur.ndisc),PC(cur.ngross?cur.ndisc/cur.ngross:0)+' '+(LANG==='ru'?'из тех, где прайс известен':'of bookings with a known list price'))}
    ${kpi(T('gross'),F(cur.gross)+' AED')}
    ${kpi(T('net'),F(cur.rev)+' AED')}
    ${kpi(T('dcov'),PC(cur.n?cur.ngross/cur.n:0),F(cur.ngross)+' / '+F(cur.n))}</div>`;
  let sn=0,snd=0,sg=0,sr=0,sd=0;ks.forEach(k=>{const o=cur.ds[k];sn+=o.n;snd+=o.nd;sg+=o.gross;sr+=o.rev;sd+=o.disc;});
  h+=card(T('ds_t'),tbl([T('prog'),T('bk'),T('dsn2'),T('gross')+' AED',T('net')+' AED',T('disc'),T('discp'),
      LANG==='ru'?'Доля всех скидок':'Share of all discounts'],
    ks.map(k=>{const o=cur.ds[k];return[nm(k),F(o.n),F(o.nd),F(o.gross),F(o.rev),F(o.disc),
      PC(o.gross?o.disc/o.gross:0),PC(cur.disc?o.disc/cur.disc:0)];}),
    [T('total'),F(sn),F(snd),F(sg),F(sr),F(sd),PC(sg?sd/sg:0),'100,0%']),
    LANG==='ru'?'Таблица построена только по броням, где известен прайс-лист, поэтому её итог меньше общей выручки периода. Скидка = прайс-лист минус фактически полученные деньги, а не текстовый тег. В строке «Без тега» колонка «Броней со скидкой» показывает, сколько скидок дано без указания программы.'
              :'The table covers only bookings with a known list price, so its total is below the period revenue. Discount = list price minus cash actually received, not the text tag. In the “Untagged” row, the “Discounted bookings” column shows how many discounts were granted without a programme.');
  const yms=[];for(let i=S.a;i<=S.b;i++)yms.push(i);
  const mo=yms.map(i=>scanDays(ymDays(i)));
  h+=card(T('disc')+' / '+T('discp'),chart([
    {name:T('disc')+', AED',v:mo.map(o=>o.disc),type:'bar',c:'#c0392b'},
    {name:T('discp'),v:mo.map(o=>o.gross?o.disc/o.gross:null),c:'#1f3864',ax:1,type:'line'}],
    yms.map(i=>lab(D.YM[i])),{h:230,fmt2:v=>PC(v)}));
  return h;
}
function pl(){
  if(!D.PNL.length)return card('P&L','—');
  const yms=[];for(let i=S.a;i<=S.b;i++)yms.push(D.YM[i]);
  const m={};D.PNL.forEach(([ym,li,v])=>{(m[li]=m[li]||{})[ym]=v;});
  const order=['Total Padel Income','Padel Court Rentals','Padel Coaching Sessions','Padel Academy',
    'Padel Events','Padel Corporate Events','Padel Retail Shop','Padel Racket Rentals','Padel Gym Access',
    'Padel Camps','Padel School Bookings','Sponsorship','Gross Profit','Padel Coaches Commission',
    'Salaries','Salaries Shared','DSC Minimum Guarantee - SP','DSC Variable Revenue Share - SP',
    'DEWA Expense','General Repairs and Maintenance','GM Net Profit Commission',
    'Digital Marketing Expense','Net Earnings Before Depreciation'];
  const lines=order.map(n=>D.PL.indexOf(n)).filter(i=>i>=0)
    .concat(D.PL.map((n,i)=>order.includes(n)?-1:i).filter(i=>i>=0));
  const head=[T('pl_line')].concat(yms.map(lab)).concat([T('total'),T('yoy')]);
  const rows=lines.map(li=>{const vs=yms.map(y=>m[li][y]);const tot=vs.reduce((a,b)=>a+(b||0),0);
    const pt=yms.map(y=>m[li][(+y.slice(0,4)-1)+y.slice(4)]).reduce((a,b)=>a+(b||0),0);
    const nm=D.PL[li],bold=/^(Total Padel Income|Gross Profit|Net Earnings)/.test(nm);
    const dv=pt?tot/pt-1:null;
    return[bold?`<b>${nm}</b>`:nm].concat(vs.map(v=>v==null?'—':F(v)))
      .concat([bold?`<b>${F(tot)}</b>`:F(tot),dv==null?'—':`<span class="${CL(dv)}">${SG(dv)}</span>`]);});
  return card(T('pl_t')+' — ex-VAT',tbl(head,rows),
    LANG==='ru'?'P&L ведётся без VAT, поэтому переключатель «С VAT / Ex-VAT» на эту вкладку не влияет. Источник: Hist_PnL_Padel с проверенными поправками за янв–июн 2026 (см. Baseline Lock, D7). Только ISD Sports Academy LLC.'
              :'Source: Hist_PnL_Padel with verified corrections for Jan–Jun 2026 (see Baseline Lock, D7). ISD Sports Academy LLC only.');
}
function dq(){
  const yms=[];for(let i=S.a;i<=S.b;i++)yms.push(i);
  const rows=yms.map(i=>{const o=scanDays(ymDays(i),{allTp:true,allHr:true});
    const src=Object.entries(o.src).map(([k,v])=>D.SR[k]+': '+F(v.n)).join(', ');
    return[lab(D.YM[i]),F(o.n),F(o.ch,1),PC(o.n?o.nrev/o.n:0),PC(o.n?o.blk/o.n:0),F(o.rev),
      PC(o.n?o.ngross/o.n:0),o.disc?F(o.disc):'—',src];});
  let h=card(T('dq_t'),tbl([T('month'),T('bk'),T('ch'),T('withrev'),T('blocked'),T('rev')+' AED',
      T('dcov'),T('disc'),T('source')],rows),
    LANG==='ru'?'Фильтры потоков и окна в этой вкладке не применяются.':'Stream and window filters are not applied on this tab.');
  // сверка с P&L
  const BL=['Padel Court Rentals','Padel Coaching Sessions','Padel Academy','Padel Events',
            'Padel Corporate Events','Padel Camps','Padel School Bookings'];
  const li=BL.map(n=>D.PL.indexOf(n)).filter(i=>i>=0);
  const pm={};D.PNL.forEach(([ym,l,v])=>{if(li.includes(l))pm[ym]=(pm[ym]||0)+v;});
  const vf0=VF(),ex=1/(1+(D.VAT||0.05));
  let sb=0,sp=0;
  const rr=yms.map(i=>{const y=D.YM[i];
    const o=scanDays(ymDays(i),{allHr:true});
    const bex=o.rev/vf0*ex;                  // всегда ex-VAT, независимо от переключателя
    const pv=pm[y];if(pv){sb+=bex;sp+=pv;}
    const rt=pv?bex/pv:null;
    return[lab(y),F(bex),pv?F(pv):'—',rt==null?'—':`<span class="${Math.abs(rt-1)>0.08?'dn':'up'}">${F(rt*100,1)}</span>`,
      pv?F(bex-pv):'—'];});
  h+=card(T('rec_t'),tbl([T('month'),T('rec_b'),T('rec_p'),T('rec_r'),'Δ AED'],rr,
    [T('total'),F(sb),F(sp),sp?F(sb/sp*100,1):'—',F(sb-sp)]),
    LANG==='ru'?'Отношение 100 = полное совпадение. Строки P&L: Court Rentals, Coaching Sessions, Academy, Events, Corporate Events, Camps, School Bookings — то есть только то, что вообще проходит через букинг-систему. Retail, Racket Rentals и Gym Access исключены. Расхождение НЕ объясняется VAT: до ноя 2025 брони выше P&L примерно на 19% (в Playtomic 21 073 брони со статусом On Account, то есть не оплачено), с ноя 2025 ниже примерно на 14% (17–30% броней в месяц без зафиксированного платежа: пакеты, членства, предоплата вне брони).'
              :'A ratio of 100 means an exact match. P&L lines used: Court Rentals, Coaching Sessions, Academy, Events, Corporate Events, Camps, School Bookings — only what actually flows through the booking system. Retail, Racket Rentals and Gym Access are excluded. The gap is NOT explained by VAT: before Nov 2025 bookings run about 19% above the P&L (Playtomic has 21,073 bookings flagged On Account, i.e. unsettled); from Nov 2025 they run about 14% below (17–30% of bookings per month carry no recorded payment: packages, memberships, prepayment outside the booking).');
  h+=card(T('dq_r'),`<table><tbody>${TXT[LANG].rules.map(([a,b])=>`<tr><td>${a}</td><td>${b}</td></tr>`).join('')}</tbody></table>`);
  return h;
}
function fl(){
  const hr0=S.hr,dl=rangeDays(S.a,S.b),nd=dl.length,nc=S.ct.size;
  const hrs=[];for(let x=7;x<24;x++)hrs.push(x);
  // по часам: занято / ёмкость / медиана AED за занятый час
  const per=hrs.map(h=>{S.hr=[h,h+1];const o=scanDays(dl);S.hr=hr0;
    const cap=nd*nc, rate=o.ch>0?o.rev/o.ch:0;
    return {h,ch:o.ch,cap,free:Math.max(0,cap-o.ch),occ:cap?o.ch/cap:0,rate,pot:Math.max(0,cap-o.ch)*rate};});
  const totFree=per.reduce((a,x)=>a+x.free,0), totPot=per.reduce((a,x)=>a+x.pot,0);
  const totCh=per.reduce((a,x)=>a+x.ch,0), totCap=per.reduce((a,x)=>a+x.cap,0);
  const deadN=per.filter(x=>x.occ<0.25).length;
  let h=`<div class="tip">${LANG==='ru'
    ? 'Потенциал = свободные корт-часы × фактическая выручка на корт-час в этот же час за выбранный период. Это не прогноз, а цена простоя. Переключи пресет кортов на «Рабочие 6», если считаешь летние месяцы: аутдор в жару не работает и занижает картину.'
    : 'Upside = free court-hours × the actual revenue per court-hour achieved in that same hour over the selected period. It is not a forecast, it is the cost of idle capacity. Switch the court preset to “Working 6” for summer months: outdoor courts are unusable in the heat and drag the picture down.'}</div>`;
  h+=`<div class="kpis">
    ${kpi(T('free_ch'),F(totFree,1),F(totCap,0)+' '+T('cap').toLowerCase())}
    ${kpi(T('pot_aed'),F(totPot)+' AED',LANG==='ru'?'если заполнить всё':'if fully filled')}
    ${kpi(T('occ_avg'),PC(totCap?totCh/totCap:0),nc+' '+T('courts').toLowerCase()+' · '+nd+(LANG==='ru'?' дн':' d'))}
    ${kpi(T('dead'),F(deadN),LANG==='ru'?'часов из 17':'hours of 17')}</div>`;
  const rows=[...per].sort((a,b)=>b.pot-a.pot).map(x=>[
    `${String(x.h).padStart(2,'0')}:00`,F(x.ch,1),F(x.cap,0),
    `<span class="${x.occ<0.25?'dn':(x.occ>0.6?'up':'')}">${PC(x.occ)}</span>`,
    `<b>${F(x.free,1)}</b>`,F(x.rate),`<b>${F(x.pot)}</b>`]);
  h+=card(T('fl_h'),tbl([T('hour'),T('busy'),T('cap'),T('occ'),T('free_ch'),T('med'),T('pot_aed')],rows,
    [T('total'),F(totCh,1),F(totCap,0),PC(totCap?totCh/totCap:0),F(totFree,1),
     F(totCh?per.reduce((a,x)=>a+x.rev||0,0)/totCh:0),F(totPot)]),
    LANG==='ru'?'Отсортировано по потенциалу. Красное — загрузка ниже 25%, зелёное — выше 60%.'
              :'Sorted by upside. Red is below 25% utilisation, green is above 60%.');
  // тепловая карта свободных часов
  const grid=[0,1,2,3,4,5,6].map(dw=>{const dd=dl.filter(i=>dowOf(i)===dw);
    return hrs.map(hh=>{if(!dd.length)return 0;S.hr=[hh,hh+1];const o=scanDays(dd);S.hr=hr0;
      return Math.max(0,dd.length*nc-o.ch);});});
  h+=card(T('fl_dow'),heat(TXT[LANG].mon,hrs.map(x=>x+':00'),grid,v=>F(v,0)),
    LANG==='ru'?'Тёмное = больше пустых корт-часов. Это карта, куда ставить акции.'
              :'Darker means more empty court-hours. This is the map of where to run promotions.');
  // по дням недели
  const dws=[0,1,2,3,4,5,6].map(dw=>{const dd=dl.filter(i=>dowOf(i)===dw);
    if(!dd.length)return null;const o=scanDays(dd),cap=dd.length*nc*(hr0[1]-hr0[0]);
    return[TXT[LANG].mon[dw],F(dd.length),F(o.ch,1),PC(cap?o.ch/cap:0),F(Math.max(0,cap-o.ch),1),
      F(o.rev),F(o.ch?o.rev/o.ch:0)];}).filter(Boolean);
  h+=card(T('fl_d'),tbl([T('day'),LANG==='ru'?'Дней':'Days',T('busy'),T('occ'),T('free_ch'),
    T('rev')+' AED','AED/'+(LANG==='ru'?'ч':'h')],dws));
  // глубина бронирования
  const lo=scanDays(dl,{lead:true,allHr:true});
  if(lo.ld.length){const L=lo.ld,n=L.length;
    const q=[L.filter(x=>x<24).length,L.filter(x=>x>=24&&x<72).length,
             L.filter(x=>x>=72&&x<168).length,L.filter(x=>x>=168).length];
    const srt=[...L].sort((a,b)=>a-b),med=srt[Math.floor(n/2)];
    h+=card(T('lead_t'),`<div class="kpis">
      ${kpi(T('lead_24'),PC(q[0]/n),F(q[0]))}${kpi(T('lead_72'),PC(q[1]/n),F(q[1]))}
      ${kpi(T('lead_7'),PC(q[2]/n),F(q[2]))}${kpi(T('lead_l'),PC(q[3]/n),F(q[3]))}
      ${kpi(T('lead_med'),F(med))}</div>`,
      LANG==='ru'?'Если половина броней делается менее чем за 3 дня, кампании с горизонтом в две недели не работают. Акция должна попадать на слот через 2–4 дня.'
                :'If half of all bookings are made less than 3 days out, two-week campaigns do not work. A promotion has to target a slot 2–4 days ahead.');}
  // клиенты
  const co2=scanDays(dl,{clients:true,allHr:true});
  const ks=Object.keys(co2.cl);
  if(ks.length){const one=ks.filter(k=>co2.cl[k]===1).length,five=ks.filter(k=>co2.cl[k]>=5).length;
    h+=card(T('cli_t'),`<div class="kpis">
      ${kpi(T('cli_u'),F(ks.length))}
      ${kpi(T('cli_1'),F(one),PC(one/ks.length),one/ks.length>0.5?'dn':'')}
      ${kpi(T('cli_5'),F(five),PC(five/ks.length))}</div>`,
      LANG==='ru'?'Клиенты с одной бронью — самый дешёвый источник загрузки: контакт уже есть, привлекать заново не нужно.'
                :'One-booking clients are the cheapest source of utilisation: you already have the contact, no acquisition needed.');}
  return h;
}
/* ===================== Форвард: что уже стоит вперёд ===================== */
function fwd(){
  if(!D.FW||!D.FW.length) return card(T('t_fw'),'<p>'+(LANG==='ru'
    ?'В выгрузке нет броней вперёд. Такие строки появляются, когда экспорт включает будущие и повторяющиеся брони.'
    :'No forward bookings in the export. These appear when the export includes future and recurring bookings.')+'</p>');
  const byM={},byT={},byH={};
  D.FW.forEach(r=>{const m=D.FWD[r[0]],t=D.FWT[r[1]];
    (byM[m]=byM[m]||{h:0,n:0,rv:0});byM[m].h+=r[2];byM[m].n+=r[3];byM[m].rv+=r[4];
    (byT[t]=byT[t]||{h:0,n:0,rv:0});byT[t].h+=r[2];byT[t].n+=r[3];byT[t].rv+=r[4];
    (byH[r[5]]=byH[r[5]]||{h:0,n:0});byH[r[5]].h+=r[2];byH[r[5]].n+=r[3];});
  const ms=Object.keys(byM).sort(),ts=Object.keys(byT).sort((a,b)=>byT[b].h-byT[a].h);
  let h='<div class="kpis">'
    +kpi(T('fw_n'),F(D.FWN),T('fw_after')+' '+D.ASOF)
    +kpi(T('ch'),F(D.FWH,1))
    +kpi(T('fw_last'),D.FWMAX)
    +kpi(T('fw_mo'),F(ms.length))+'</div>';
  h+=card(T('fw_bym'),tbl([T('month'),T('bk'),T('ch'),T('rev')+' AED'],
    ms.map(m=>[lab(m),F(byM[m].n),F(byM[m].h,1),F(byM[m].rv)]),
    [T('total'),F(D.FWN),F(D.FWH,1),F(ms.reduce((s,m)=>s+byM[m].rv,0))]));
  h+='<div class="g2">'+card(T('fw_byt'),tbl([T('type'),T('bk'),T('ch')],
    ts.map(t=>[TPn(t),F(byT[t].n),F(byT[t].h,1)])));
  const hs=Object.keys(byH).map(Number).sort((a,b)=>a-b),mx=Math.max(...hs.map(x=>byH[x].h));
  h+=card(T('fw_byh'),tbl([T('hour'),T('ch'),''],
    hs.map(x=>[String(x).padStart(2,'0')+':00',F(byH[x].h,1),
      '<div style="background:#2e75b6;height:9px;border-radius:2px;width:'
      +(byH[x].h/mx*100).toFixed(0)+'%"></div>'])))+'</div>';
  h+='<div class="tip">'+(LANG==='ru'
    ? 'Это брони, уже стоящие в системе после <b>'+D.ASOF+'</b>. Они исключены из всех фактических метрик на остальных вкладках — иначе будущее считалось бы как факт. Смотреть здесь надо две вещи: <b>есть ли вообще записи на сентябрь</b> по академии и женским группам, и не пусто ли в дневных часах. Если типа нет в таблице — вперёд на этот продукт не записан никто.'
    : 'Bookings already in the system after <b>'+D.ASOF+'</b>. They are excluded from every actual metric on the other tabs, otherwise the future would count as fact. Two things to look for: <b>whether September exists at all</b> for the academy and ladies groups, and whether the midday hours are empty. A type missing from the table means nobody is booked forward for that product.')+'</div>';
  return h;
}
const VIEW={ov,dy,wk,fl,fwd,oc,rv,ue,co,ds,pl,dq};
const TABS=[['ov','t_ov'],['dy','t_dy'],['wk','t_wk'],['fl','t_fl'],['fwd','t_fw'],['oc','t_oc'],
            ['rv','t_rv'],['ue','t_ue'],['co','t_co'],['ds','t_ds'],['pl','t_pl'],['dq','t_dq']];
function buildTabs(){
  const tb=document.getElementById('tabs');tb.innerHTML='';
  TABS.forEach(([k,lk])=>{const b=document.createElement('button');b.textContent=T(lk);b.dataset.k=k;
    b.className=(k===S.t?'act':'');b.onclick=()=>{S.t=k;buildBar();buildTabs();render();};tb.appendChild(b);});
}
function render(){
  readBar();
  document.getElementById('hdr').textContent=
    (S.t==='dy'?D.DT[S.d]:S.t==='wk'?WKS[S.k]:lab(D.YM[S.a])+' — '+lab(D.YM[S.b]))
    +' · '+S.ct.size+' '+T('courts').toLowerCase()+' · '+D.BUILT;
  document.getElementById('body').innerHTML=VIEW[S.t]();
}
reset();buildTabs();
</script></body></html>
"""

if __name__ == '__main__':
    main()
