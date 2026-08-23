#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Padel Tracking System v1 - ETL
Приводит все источники к каноническому слою и пишет padel.sqlite + bookings.csv

Запуск (понедельничный ритуал):
    python padel_etl.py
Скрипт сам находит файлы в своей папке по маске имени.
"""
import os, re, sys, glob, sqlite3, warnings
from collections import Counter
import pandas as pd, numpy as np
warnings.filterwarnings('ignore')

BASE = os.environ.get('PADEL_DIR') or os.path.dirname(os.path.abspath(__file__))
OUTDIR = os.environ.get('PADEL_OUT') or BASE
OUT_DB = os.path.join(OUTDIR, 'padel.sqlite')

OPEN_FROM, OPEN_TO = 7.0, 23.5          # часы работы
OPEN_HOURS = OPEN_TO - OPEN_FROM         # 16.5
PAIC_FROM = pd.Timestamp('2025-11-01')   # с этой даты факт берём из PAIC (калибровка ноя-дек'25)
VAT_RATE = 0.05                          # ОАЭ. Суммы в букинг-системах включают VAT, P&L — без него
# База начисления комиссий тренерам, как это фактически делается в commission-файле:
# 0,95 × (Price, если заполнен, иначе полученные платежи). Проверено построчно: множитель
# ровно 0,950 в 88,7% строк. Формально корректное снятие 5% VAT — деление на 1,05
# (× 0,952381), поэтому фактическая база занижена на 0,25%.
COMM_VAT_FACTOR = 0.95

PADEL9 = ['Court 1','Court 2','Court 3','Court 4','Court 5','Central Court',
          'Outdoor Court 6','Outdoor Court 7','Outdoor Court 8']
COURT_GROUP = {**{c:'Indoor' for c in ['Court 1','Court 2','Court 3','Court 4','Court 5']},
               'Central Court':'Central',
               **{c:'Outdoor' for c in ['Outdoor Court 6','Outdoor Court 7','Outdoor Court 8']}}

COURT_MAP = {
    'Court 1':'Court 1','Indoor Court 1':'Court 1',
    'Court 2':'Court 2','Indoor Court 2':'Court 2',
    'Court 3':'Court 3','Indoor Court 3':'Court 3',
    'Court 4':'Court 4','Indoor Court 4':'Court 4',
    'Court 5':'Court 5','Indoor Court 5':'Court 5',
    'Central Court':'Central Court',
    'Outdoor Court 6':'Outdoor Court 6',
    'Outdoor Court 7':'Outdoor Court 7',
    'Outdoor Court 8 (Singles)':'Outdoor Court 8',
    'Outdoor Court 8 (Single)':'Outdoor Court 8',
}
# ставки тренеров: (фикс AED/мес, % от выручки)
COACH_RATES = {
    'Jordi Casanova': (15000, 0.30),
    'Dani Casanova':  (8000,  0.25),
    'Dani Moreno':    (6000,  0.25),
    'Jeremias Alves': (6000,  0.25),
    'Rafa Chaves':    (6000,  0.25),
    'Vicente Lopez':  (6000,  0.25),
}
COACH_ALIAS = {'Jeremias':'Jeremias Alves','Rafa':'Rafa Chaves','Vicente':'Vicente Lopez',
               'Jordi':'Jordi Casanova','Dani Casanova':'Dani Casanova','Dani Moreno':'Dani Moreno'}
NON_ROSTER = {'Angelina'}   # sponsored athlete, вне ростера с 31.07.2026

def log(*a): print(*a, flush=True)

DATA_DIR = os.path.join(BASE, 'data')

def find(pattern):
    """Ищет и в папке скрипта, и в подпапке data/ (рекурсивно).
    Один и тот же файл, лежащий в двух местах, читается один раз."""
    hits = glob.glob(os.path.join(BASE, pattern))
    hits += glob.glob(os.path.join(DATA_DIR, '**', pattern), recursive=True)
    seen, out = set(), []
    for p in sorted(set(hits)):
        try: sig = (os.path.basename(p).lower(), os.path.getsize(p))
        except OSError: continue
        if sig in seen: continue
        seen.add(sig); out.append(p)
    return out

def newest(paths):
    """Самый свежий файл по времени изменения."""
    return max(paths, key=os.path.getmtime) if paths else None

def num(s):
    return pd.to_numeric(pd.Series(s).astype(str)
                         .str.replace('AED','',regex=False)
                         .str.replace(',','',regex=False)
                         .str.strip(), errors='coerce').fillna(0.0)

def dedupe_cols(cols):
    cnt, out = Counter(), []
    for c in cols:
        cnt[c] += 1
        out.append(c if cnt[c] == 1 else f'{c}#{cnt[c]}')
    return out

# ---------------------------------------------------------------- Playtomic
PLAY_TYPE = [
    (r'free booking',                 'Blocked / Free'),
    (r'private lesson|^coach|lesson', 'Lessons'),
    (r'tournament',                   'Tournaments'),
    (r'school',                       'School'),
    (r"online booking|multiple booking|i'm in", 'Courts Rental'),
]
def play_type(v):
    s = str(v).lower()
    for pat, out in PLAY_TYPE:
        if re.search(pat, s): return out
    return 'Unclassified'

def play_coach(v):
    m = re.match(r'\s*coach\s+(.+?)(?:\s*-\s*private lesson)?\s*$', str(v), re.I)
    if not m: return None
    name = m.group(1).strip()
    return COACH_ALIAS.get(name, name)

def load_playtomic():
    files = find('Reservations*Playtomic*.csv') + find('Reservations*.csv')
    files = sorted(set(files))
    if not files:
        log('  ! Playtomic не найден'); return pd.DataFrame()
    frames = []
    for f in files:
        d = pd.read_csv(f, sep=';', dtype=str, low_memory=False, encoding='latin-1')
        d.columns = dedupe_cols(d.columns)
        frames.append(d)
    d = pd.concat(frames, ignore_index=True).drop_duplicates('Reference')
    st = pd.to_datetime(d['Start'], format='%m/%d/%Y %I:%M %p', errors='coerce')
    en = pd.to_datetime(d['End'],   format='%m/%d/%Y %I:%M %p', errors='coerce')
    out = pd.DataFrame({
        'source':       'Playtomic',
        'booking_id':   'PT-' + d['Reference'].astype(str),
        'dt':           st,
        'duration_h':   (en - st).dt.total_seconds() / 3600,
        'court_raw':    d['Facility'],
        'sport':        d['Sport'],
        'type':         d['Reservation type'].map(play_type),
        'coach':        d['Reservation type'].map(play_coach),
        'client':       d['Name'].fillna(d['Client']),
        'client_class': d['Client type'],
        'status':       d['Status'],
        'price':        num(d['Price']),
        'discount_raw': None,
        'created_at':   pd.to_datetime(d['Created on'], format='%m/%d/%Y %I:%M %p', errors='coerce'),
        'created_by':   d['Created by'],
        'channel':      d['Type'],
    })
    out['revenue'] = out['price']        # в Playtomic нет отдельных сумм платежей — только Price
    out['price_list'] = out['price']
    out['rev_src'] = np.where(out['price'] > 0, 'price_only', 'none')
    log(f'  Playtomic: {len(out):,} броней из {len(files)} файлов (выручка = Price, платежных полей нет)')
    return out

# -------------------------------------------------------------------- PAIC
def load_paic():
    arc = find('Archive from PAIC*.csv')
    if not arc:
        log('  ! PAIC Archive не найден'); return pd.DataFrame()
    af = newest(arc)
    if len(arc) > 1:
        log(f'  ! найдено {len(arc)} файлов Archive, беру самый свежий: {os.path.basename(af)}')
    a = pd.read_csv(af, dtype=str, encoding='latin-1', low_memory=False)
    a['dt'] = pd.to_datetime(a['dateAndTime'], format='%d/%m/%Y, %H:%M', errors='coerce')
    pay = num(a['Credit card']) + num(a['Cash']) + num(a['Payment links']) + num(a['Vouchers deduction'])
    out = pd.DataFrame({
        'source':       'PAIC',
        'booking_id':   'PA-' + a['Booking id'].astype(str),
        'dt':           a['dt'],
        'duration_h':   pd.to_numeric(a['Duration'].str.extract(r'(\d+)')[0], errors='coerce') / 60,
        'court_raw':    a['Facility'],
        'sport':        None,
        'type':         a['Type'].fillna('Unclassified'),
        'coach':        a['Coach'],
        'client':       a['Client'],
        'client_class': None,
        'status':       'Reserved',
        'price':        0.0,
        'discount_raw': None,
        'created_at':   pd.to_datetime(a['Created at'], format='%d/%m/%Y, %H:%M', errors='coerce'),
        'created_by':   a['Created by'],
        'channel':      np.where(a['AI Booking'].astype(str).str.lower() == 'true', 'AI Booking', 'Manual'),
    })
    out['revenue'] = pay.values          # NET: фактически полученные деньги
    out['price_list'] = 0.0              # прайс-лист (gross) — только из finance view
    out['rev_src'] = np.where(pay.values > 0, 'payment', 'none')
    log(f'  PAIC Archive: {len(out):,} броней, выручка = платёжные поля (net)')

    ex = read_paic_exports()
    if ex is None or not len(ex):
        return out

    keyf = lambda dt, fac, cl: (dt.astype(str) + '|' + fac.astype(str) + '|'
                                + cl.astype(str).str.strip().str.lower())
    out['k'] = keyf(out['dt'], out['court_raw'], out['client'])
    out = out.merge(ex.drop(columns=['dur', 'typ', 'dtv', 'fac', 'cl']), on='k', how='left')
    hit = out['x_pay'].notna()
    fp, fpr = out['x_pay'].fillna(0.0), out['x_price'].fillna(0.0)
    netpay = np.maximum(out['revenue'].values, fp.values)
    out['price_list'] = fpr.values
    fb = (netpay <= 0) & (fpr.values > 0)
    out['revenue'] = np.where(fb, fpr.values, netpay)
    out['rev_src'] = np.where(netpay > 0, 'payment', np.where(fb, 'price_fallback', 'none'))
    out['discount_raw'] = out['x_disc']
    empt = out['coach'].isna() | out['coach'].astype(str).str.strip().isin(['', 'nan', 'None'])
    out.loc[empt & out['x_coach'].notna(), 'coach'] = out.loc[empt & out['x_coach'].notna(), 'x_coach']
    out['wa_id'] = out['x_wa'] if 'x_wa' in out.columns else None
    out['cancelled_by'] = out['x_canc'] if 'x_canc' in out.columns else None
    matched = set(out.loc[hit, 'k'])
    out = out.drop(columns=[c for c in ('x_pay','x_price','x_disc','x_coach','x_wa','x_canc','k')
                            if c in out.columns])
    log(f'  выгрузки: сопоставлено {int(hit.sum()):,} строк; прайс-лист у {int((fpr > 0).sum()):,}; '
        f'выручка из прайса у {int(fb.sum()):,}; WhatsApp id у {int(out["wa_id"].notna().sum()):,}')

    # брони, которых нет в Archive
    extra = ex[~ex['k'].isin(matched)].copy()
    extra = extra[extra['dur'].notna() & (extra['dur'] > 0)]
    slot_arc = set(out['dt'].astype(str) + '|' + out['court_raw'].astype(str))
    dup = (extra['dtv'].astype(str) + '|' + extra['fac'].astype(str)).isin(slot_arc)
    if int(dup.sum()):
        log(f'    - отброшено {int(dup.sum())} строк: слот уже занят в Archive '
            f'(несовпадение написания клиента, не новая бронь)')
    extra = extra[~dup.values]
    if len(extra):
        add = pd.DataFrame({
            'source':       'PAIC-fv',
            'booking_id':   'FV-' + extra['k'].map(lambda x: format(abs(hash(x)) % (10 ** 10), '010d')),
            'dt':           extra['dtv'],
            'duration_h':   extra['dur'],
            'court_raw':    extra['fac'],
            'sport':        None,
            'type':         extra['typ'].fillna('Unclassified'),
            'coach':        extra['x_coach'],
            'client':       extra['cl'],
            'client_class': None,
            'status':       'Reserved',
            'price':        0.0,
            'discount_raw': extra['x_disc'],
            'created_at':   pd.NaT,
            'created_by':   None,
            'channel':      'Manual',
            'wa_id':        extra['x_wa'].values if 'x_wa' in extra.columns else None,
            'cancelled_by': extra['x_canc'].values if 'x_canc' in extra.columns else None,
        })
        add['price_list'] = extra['x_price'].values
        pay2, pr2 = extra['x_pay'].values, extra['x_price'].values
        add['revenue'] = np.where(pay2 > 0, pay2, np.where(pr2 > 0, pr2, 0.0))
        add['rev_src'] = np.where(pay2 > 0, 'payment', np.where(pr2 > 0, 'price_fallback', 'none'))
        nc = int(add['coach'].notna().sum())
        log(f"  + добавлено {len(add):,} броней, которых нет в Archive "
            f"({extra['dtv'].min().date()} .. {extra['dtv'].max().date()}); с тренером: {nc}")
        out = pd.concat([out, add], ignore_index=True)
    return out

# ---------------------------- единый читатель любых выгрузок PAIC (кроме Archive)
DOW = {'mon':0,'tue':1,'wed':2,'thu':3,'fri':4,'sat':5,'sun':6}
PAY_COLS = ['Credit Card','Credit card','Cash','Vouchers Deduction','Vouchers deduction',
            'Payment Links','Payment links','Bank Transfer','Bank transfer']

def _dt_from_parts(datestr, timestr, year_hint):
    """'Thu 6 Aug' + '8:30 AM' -> Timestamp. Год подбирается по совпадению дня недели."""
    m = re.match(r'\s*([A-Za-z]{3})[a-z]*\s+(\d{1,2})\s+([A-Za-z]{3})', str(datestr))
    if not m: return pd.NaT
    dow, day, mon = m.group(1).lower(), int(m.group(2)), m.group(3)[:3].title()
    for y in (year_hint, year_hint + 1, year_hint - 1):
        try: d = pd.Timestamp(f'{day} {mon} {y} {timestr}')
        except Exception: continue
        if DOW.get(dow) is None or d.dayofweek == DOW[dow]: return d
    return pd.NaT

def _pick(d, *names):
    """Колонка по имени без учёта регистра и пробелов. None, если не найдена."""
    norm = {str(c).strip().lower(): c for c in d.columns}
    for n in names:
        c = norm.get(n.strip().lower())
        if c is not None: return d[c]
    return None

def _parse_dt(s):
    """dateAndTime приходит и в 24-часовом, и в 12-часовом виде. Пробуем оба."""
    s = s.astype(str).str.strip()
    best = pd.Series(pd.NaT, index=s.index)
    for fmt in ('%d/%m/%Y, %H:%M', '%d/%m/%Y, %I:%M %p', '%d/%m/%Y %H:%M', '%d/%m/%Y %I:%M %p'):
        best = best.fillna(pd.to_datetime(s, format=fmt, errors='coerce'))
        if best.notna().all(): break
    if best.isna().any():
        best = best.fillna(pd.to_datetime(s, errors='coerce', dayfirst=True))
    return best

def read_paic_exports():
    """Любые выгрузки PAIC в схеме бронирований. Возвращает одну таблицу с ключом.
    Имена колонок сопоставляются без учёта регистра: PAIC отдаёт то 'date', то 'Date'."""
    frames = []
    for f in find('*.csv'):
        base = os.path.basename(f)
        if base.startswith('Archive from PAIC'): continue
        head = None
        for enc in ('utf-8-sig', 'latin-1'):
            try: head = pd.read_csv(f, dtype=str, encoding=enc, nrows=0); break
            except Exception: continue
        if head is None: continue
        low = {str(c).strip().lower() for c in head.columns}
        if not {'client', 'facility', 'duration'} <= low: continue
        if 'dateandtime' not in low and not {'date', 'time'} <= low: continue
        d = None
        for enc in ('utf-8-sig', 'latin-1'):
            try: d = pd.read_csv(f, dtype=str, encoding=enc, low_memory=False); break
            except Exception: continue
        if d is None: continue

        dat = _pick(d, 'dateAndTime')
        if dat is not None and dat.notna().any():
            dt = _parse_dt(dat)
        else:
            ca = _pick(d, 'createdAt', 'Created at')
            yh = _parse_dt(ca) if ca is not None else pd.Series(pd.NaT, index=d.index)
            yy = yh.dt.year.fillna(pd.Timestamp.now().year).astype(int)
            dt = pd.Series([_dt_from_parts(a, b, y) for a, b, y in
                            zip(_pick(d, 'date'), _pick(d, 'time'), yy)], index=d.index)
        pay = sum((num(d[c]) for c in PAY_COLS if c in d.columns), pd.Series(0.0, index=d.index))
        coach, price = _pick(d, 'Coach'), _pick(d, 'Price')
        canc, wa = _pick(d, 'cancelledBy', 'cancelled by'), _pick(d, 'Wa id', 'waId', 'wa_id')
        clean = lambda s: s.astype(str).str.strip().replace({'nan': None, '': None, 'None': None})
        g = pd.DataFrame({
            'dtv':     dt,
            'fac':     _pick(d, 'facility'),
            'cl':      _pick(d, 'Client'),
            'dur':     pd.to_numeric(_pick(d, 'duration').astype(str).str.extract(r'(\d+)')[0],
                                     errors='coerce') / 60,
            'typ':     _pick(d, 'Type'),
            'x_pay':   pay,
            'x_price': num(price) if price is not None else 0.0,
            'x_disc':  _pick(d, 'Discount'),
            'x_coach': (clean(coach).map(lambda v: COACH_ALIAS.get(v, v) if v else None)
                        if coach is not None else None),
            'x_wa':    clean(wa) if wa is not None else None,
            'x_canc':  clean(canc) if canc is not None else None,
        })
        n_all = len(g)
        g = g[g['dtv'].notna()]
        if not len(g): log(f'    ! {base}: ни одной разобранной даты, файл пропущен'); continue
        extras = [k for k, v in (('Price', price is not None), ('Coach', coach is not None),
                                 ('Wa id', wa is not None), ('cancelledBy', canc is not None)) if v]
        log(f"    + {base}: {len(g)} строк, {g['dtv'].min().date()} .. {g['dtv'].max().date()}"
            + (f"; есть {', '.join(extras)}" if extras else '')
            + (f"; ! {n_all - len(g)} строк без даты" if n_all != len(g) else ''))
        frames.append(g)
    if not frames: return None
    b = pd.concat(frames, ignore_index=True)
    b['k'] = (b['dtv'].astype(str) + '|' + b['fac'].astype(str) + '|'
              + b['cl'].astype(str).str.strip().str.lower())
    first = lambda s: next((x for x in s if pd.notna(x)), None)
    return b.groupby('k').agg(dtv=('dtv','first'), fac=('fac','first'), cl=('cl','first'),
                              dur=('dur','max'), typ=('typ', first),
                              x_pay=('x_pay','max'), x_price=('x_price','max'),
                              x_disc=('x_disc', first), x_coach=('x_coach', first),
                              x_wa=('x_wa', first), x_canc=('x_canc', first)).reset_index()

# ---------------------------------------------------------------- скидки
def parse_discount(v):
    if v is None or (isinstance(v, float) and np.isnan(v)): return (None, np.nan)
    s = str(v).strip()
    if not s or s.lower() == 'nan': return (None, np.nan)
    m = re.search(r'(\d+(?:\.\d+)?)\s*%?', s)
    pct = float(m.group(1)) if m else np.nan
    low = s.lower()
    if 'apc' in low:   scheme = 'APC'
    elif 'faz' in low: scheme = 'Fazaa'
    elif 'esaad' in low: scheme = 'Esaad'
    elif m and m.group(0).strip() == s: scheme = 'Ad-hoc %'
    else: scheme = s
    return (scheme, pct)

# ---------------------------------------------------------------- сборка
def build():
    log('ETL Padel Tracking System v1')
    log('источники:')
    play, paic = load_playtomic(), load_paic()
    df = pd.concat([x for x in (play, paic) if len(x)], ignore_index=True)

    df = df[df['dt'].notna() & df['duration_h'].notna() & (df['duration_h'] > 0)]
    df['court'] = df['court_raw'].map(COURT_MAP)
    df['is_padel'] = df['court'].notna()
    if 'sport' in df:
        df.loc[df['sport'].notna() & (df['sport'] != 'ISD Padel'), 'is_padel'] = False

    # приоритет источника на перекрытии
    keep = (((df['source'] == 'Playtomic') & (df['dt'] < PAIC_FROM)) |
            (df['source'].astype(str).str.startswith('PAIC') & (df['dt'] >= PAIC_FROM)))
    dropped = len(df) - int(keep.sum())
    df = df[keep].copy()
    log(f'  дедупликация перекрытия: снято {dropped:,} строк (граница {PAIC_FROM.date()})')

    df['court_group'] = df['court'].map(COURT_GROUP)
    df['date']  = df['dt'].dt.date.astype(str)
    df['ym']    = df['dt'].dt.strftime('%Y-%m')
    df['year']  = df['dt'].dt.year
    df['month'] = df['dt'].dt.month
    df['dow']   = df['dt'].dt.dayofweek
    df['hour']  = df['dt'].dt.hour + df['dt'].dt.minute / 60
    df['hour_slot'] = df['dt'].dt.hour
    df['window'] = np.select(
        [(df['hour'] >= 12) & (df['hour'] < 15), (df['hour'] >= 18) & (df['hour'] < 23)],
        ['Off-peak 12-15', 'Prime 18-23'], default='Прочее')
    df['revenue'] = df['revenue'].fillna(0.0).clip(lower=0)
    df['price_list'] = df['price_list'].fillna(0.0).clip(lower=0)
    df['rev_src'] = df['rev_src'].fillna('none')
    # фактическая скидка в AED: прайс-лист минус полученные деньги
    df['discount_aed'] = np.where((df['price_list'] > 0) & (df['revenue'] > 0)
                                  & (df['price_list'] > df['revenue']),
                                  df['price_list'] - df['revenue'], 0.0)
    df['discount_eff'] = np.where(df['price_list'] > 0, df['discount_aed'] / df['price_list'], np.nan)
    # VAT: всё, что приходит из букинг-систем, включает 5% VAT; P&L ведётся без VAT
    df['revenue_exvat']    = (df['revenue']    / (1 + VAT_RATE)).round(2)
    df['price_list_exvat'] = (df['price_list'] / (1 + VAT_RATE)).round(2)
    df['vat_amount']       = (df['revenue'] - df['revenue_exvat']).round(2)
    # база комиссий: прайс-лист приоритетнее фактического платежа (скидку поглощает клуб)
    src = np.where(df['price_list'] > 0, df['price_list'], df['revenue'])
    df['comm_base']         = (src * COMM_VAT_FACTOR).round(2)          # как платят сейчас
    df['comm_base_correct'] = (src / (1 + VAT_RATE)).round(2)           # формально верно
    df['comm_base_gap']     = (df['comm_base_correct'] - df['comm_base']).round(2)
    # --- отмены и будущие брони -------------------------------------------------
    # Выгрузки PAIC содержат будущие (в т.ч. повторяющиеся) брони. Их нельзя
    # смешивать с фактом: иначе загрузка и выручка будущих месяцев поедут.
    if 'cancelled_by' not in df.columns: df['cancelled_by'] = None
    if 'wa_id' not in df.columns: df['wa_id'] = None
    df['is_cancelled'] = df['cancelled_by'].notna()
    AS_OF = pd.Timestamp(os.environ.get('PADEL_ASOF') or pd.Timestamp.now().normalize())
    df['is_future'] = df['dt'] > AS_OF + pd.Timedelta(days=1) - pd.Timedelta(seconds=1)
    df['is_actual'] = (~df['is_future']) & (~df['is_cancelled'])

    df['is_reserved'] = df['status'].fillna('Reserved').eq('Reserved') & ~df['is_cancelled']
    # Настоящая блокировка корта — это тип брони, а не отсутствие денег.
    # Академия и женские группы оплачиваются вне букинг-системы: это реальные
    # брони с нулём в поле оплаты, и считать их блокировками неверно.
    df['is_court_block'] = df['type'].eq('Blocked / Free')
    df['is_unpaid_in_system'] = df['is_reserved'] & ~df['is_court_block'] & (df['revenue'] <= 0)
    df['is_blocked']  = df['is_court_block']          # оставлено для совместимости
    df['is_revenue_bearing'] = df['is_reserved'] & (df['revenue'] > 0)
    dsc = df['discount_raw'].map(parse_discount)
    df['discount_scheme'] = [x[0] for x in dsc]
    df['discount_pct']    = [x[1] for x in dsc]
    df['coach'] = df['coach'].replace({'nan': None, '': None})
    df['in_roster'] = df['coach'].notna() & ~df['coach'].isin(NON_ROSTER)
    df['court_hours'] = np.where(df['is_reserved'], df['duration_h'], 0.0)
    df['rev_per_ch'] = np.where(df['court_hours'] > 0, df['revenue'] / df['court_hours'], np.nan)
    # Личность клиента. WhatsApp id надёжнее имени: одного человека заводят как
    # "Ivan", "ivan p.", "Ivan Petrov" — по имени это три клиента.
    # Но телефон заполнен не везде, поэтому сначала строим карту имя -> телефон
    # и разносим телефон на все брони этого имени. Иначе один и тот же человек
    # разделился бы на "wa:971..." и "nm:ivan" и счёт клиентов только вырос бы.
    nm = (df['client'].astype(str).str.strip().str.lower()
            .str.replace(r'[^\w\s]', '', regex=True).str.replace(r'\s+', ' ', regex=True)
            .replace({'nan': None, '': None, 'none': None}))
    wa = (df['wa_id'].astype(str).str.replace(r'\D', '', regex=True)
            .replace({'': None, 'nan': None}))
    known = pd.DataFrame({'nm': nm, 'wa': wa}).dropna()
    if len(known):
        name2wa = known.groupby('nm')['wa'].agg(lambda s: s.value_counts().idxmax())
        wa_full = wa.fillna(nm.map(name2wa))
    else:
        wa_full = wa
    df['client_key'] = np.where(wa_full.notna(), 'wa:' + wa_full.astype(str),
                        np.where(nm.notna(), 'nm:' + nm.astype(str), None))
    df.loc[df['client_key'].isin(['wa:nan', 'nm:nan']), 'client_key'] = None

    cols = ['booking_id','source','dt','date','ym','year','month','dow','hour','hour_slot','window',
            'court','court_raw','court_group','is_padel','type','coach','in_roster','client','client_class',
            'client_key','wa_id','status','is_reserved','is_blocked','is_court_block',
            'is_unpaid_in_system','is_cancelled','is_future','is_actual','is_revenue_bearing',
            'duration_h','court_hours',
            'price','price_list','price_list_exvat','revenue','revenue_exvat','vat_amount',
            'rev_src','discount_aed','discount_eff','comm_base','comm_base_correct','comm_base_gap',
            'rev_per_ch','discount_raw','discount_scheme','discount_pct',
            'channel','created_at','created_by','cancelled_by']
    df = df[cols].sort_values('dt').reset_index(drop=True)
    act = df[df['is_actual']]
    log(f'  канонический слой: {len(df):,} броней, {df["ym"].min()} .. {df["ym"].max()}')
    log(f'    факт: {len(act):,} ({act["ym"].min()} .. {act["ym"].max()})'
        f' | будущие: {int(df["is_future"].sum()):,}'
        f' | отменённые: {int(df["is_cancelled"].sum()):,}')
    if int(df['is_future'].sum()):
        fut = df[df['is_future']]
        log(f'    будущие брони исключены из всех фактических метрик '
            f'({fut["dt"].min().date()} .. {fut["dt"].max().date()})')
    return df

# ------------------------------------------------------- календарь ёмкости
def build_capacity(df):
    # только фактические дни: будущие брони не должны раздувать знаменатель загрузки
    pad = df[df['is_padel'] & df['is_actual']]
    days = pd.date_range(pad['dt'].min().normalize(), pad['dt'].max().normalize(), freq='D')
    rows = []
    for c in PADEL9:
        for d in days:
            rows.append((c, str(d.date()), d.strftime('%Y-%m'), OPEN_HOURS))
    cap = pd.DataFrame(rows, columns=['court','date','ym','open_hours'])
    return cap

# ----------------------------------------------------------------- P&L
PNL_KEEP = ['Padel Academy','Padel Camps','Padel Coaching Sessions','Padel Court Rentals',
            'Padel Events','Padel Gym Access','Padel Racket Rentals','Padel Retail Shop',
            'Padel School Bookings','Total Padel Income','Sponsorship','Gross Profit',
            'Padel Coaches Commission','Salaries','Salaries Shared','DSC Variable Revenue Share - SP',
            'DSC Minimum Guarantee - SP','DEWA Expense','General Repairs and Maintenance',
            'Total for General and Admin Expenses','Total General and Admin Expenses',
            'Net Earnings Before Depreciation','Padel Corporate Events','Padel Direct Cost',
            'Padel Retail Shop Cost','GM Net Profit Commission','Digital Marketing Expense']

def load_pnl():
    f = find('Hist_PnL_Padel*.xlsx')
    if not f: log('  ! Hist_PnL_Padel не найден'); return pd.DataFrame()
    h = pd.read_excel(f[-1], sheet_name=0, header=None)
    hdr = pd.to_datetime(h.iloc[3], errors='coerce')
    cidx = [i for i in range(1, h.shape[1]) if pd.notna(hdr.iloc[i])]
    per = [hdr.iloc[i].strftime('%Y-%m') for i in cidx]
    rows = []
    for r in range(h.shape[0]):
        lab = h.iloc[r, 0]
        if pd.isna(lab): continue
        lab = str(lab).strip()
        if lab not in PNL_KEEP: continue
        vals = pd.to_numeric(h.iloc[r, cidx], errors='coerce')
        for p, v in zip(per, vals):
            if pd.notna(v) and v != 0:
                rows.append({'ym': p, 'line': lab, 'value': float(v)})
    pnl = pd.DataFrame(rows)
    # проверенные поправки к янв-июн 2026 (см. baseline lock, D7)
    corr = [('GM Net Profit Commission', {'2026-03':52664,'2026-05':21000,'2026-06':21000}),
            ('General Repairs and Maintenance',
             {'2026-01':9332,'2026-02':17464,'2026-03':18000,'2026-04':22220,'2026-05':50516,'2026-06':39224})]
    for line, fix in corr:
        for ym, v in fix.items():
            m = (pnl['line'] == line) & (pnl['ym'] == ym)
            if m.any(): pnl.loc[m, 'value'] = v
            else: pnl = pd.concat([pnl, pd.DataFrame([{'ym':ym,'line':line,'value':v}])], ignore_index=True)
    pnl['corrected'] = pnl['line'].isin([c[0] for c in corr]) & pnl['ym'].str.startswith('2026')
    log(f'  P&L: {pnl["ym"].nunique()} месяцев, {pnl["line"].nunique()} строк (поправки D7 применены)')
    return pnl

# ------------------------------------------------------------ комиссии
def build_coach(df):
    d = df[df['is_padel'] & df['is_reserved'] & df['coach'].notna()].copy()
    if not len(d): return pd.DataFrame()
    g = (d.groupby(['ym','coach','type'])
           .agg(bookings=('booking_id','size'), court_hours=('court_hours','sum'),
                revenue=('revenue','sum'), comm_base=('comm_base','sum')).reset_index())
    tot = g.groupby(['ym','coach']).agg(revenue=('revenue','sum'),
                                        comm_base=('comm_base','sum')).reset_index()
    tot['fixed'] = tot['coach'].map(lambda c: COACH_RATES.get(c, (0, 0))[0])
    tot['rate']  = tot['coach'].map(lambda c: COACH_RATES.get(c, (0, 0))[1])
    tot['variable'] = (tot['comm_base'] * tot['rate']).round(2)
    tot['total_cost'] = tot['fixed'] + tot['variable']
    tot['on_scheme'] = tot['coach'].isin(COACH_RATES)
    return g.merge(tot[['ym','coach','comm_base','fixed','rate','variable','total_cost','on_scheme']],
                   on=['ym','coach'], how='left', suffixes=('','_tot'))

# ----------------------------------------------------------------- main
def prev_state():
    """Что было в базе до этого прогона — чтобы показать, что именно добавилось."""
    if not os.path.exists(OUT_DB): return None
    try:
        con = sqlite3.connect(OUT_DB)
        q = pd.read_sql('SELECT date, count(*) n FROM bookings WHERE is_padel=1 GROUP BY date', con)
        con.close()
        return dict(zip(q['date'], q['n']))
    except Exception:
        return None

def main():
    before = prev_state()
    df   = build()
    cap  = build_capacity(df)
    pnl  = load_pnl()
    coach = build_coach(df)

    try:
        if os.path.exists(OUT_DB): os.remove(OUT_DB)
    except OSError:
        pass
    con = sqlite3.connect(OUT_DB)
    RP = dict(index=False, if_exists='replace', chunksize=5000)
    df.assign(dt=df['dt'].astype(str), created_at=df['created_at'].astype(str)).to_sql('bookings', con, **RP)
    cap.to_sql('capacity', con, **RP)
    if len(pnl):   pnl.to_sql('pnl', con, **RP)
    if len(coach): coach.to_sql('coach_month', con, **RP)
    pd.DataFrame([{'key':'open_hours_per_day','value':OPEN_HOURS},
                  {'key':'padel_courts','value':len(PADEL9)},
                  {'key':'paic_from','value':str(PAIC_FROM.date())},
                  {'key':'built_at','value':str(pd.Timestamp.now())[:19]}]).to_sql('meta', con, **RP)
    for q in ['CREATE INDEX IF NOT EXISTS i1 ON bookings(ym)','CREATE INDEX IF NOT EXISTS i2 ON bookings(court)',
              'CREATE INDEX IF NOT EXISTS i3 ON bookings(type)','CREATE INDEX IF NOT EXISTS i4 ON bookings(coach)']:
        con.execute(q)
    con.commit(); con.close()

    df.to_csv(os.path.join(OUTDIR, 'bookings.csv'), index=False, encoding='utf-8-sig')
    log(f'\nЗаписано: padel.sqlite (таблицы bookings/capacity/pnl/coach_month/meta) + bookings.csv')

    pad = df[df['is_padel'] & df['is_reserved'] & df['is_actual']]
    log('\nконтроль по годам (падел, состоявшиеся, без будущих):')
    st = pad.groupby('year').agg(броней=('booking_id','size'), корт_часы=('court_hours','sum'),
                                 получено_с_VAT=('revenue','sum'), ex_VAT=('revenue_exvat','sum'),
                                 VAT=('vat_amount','sum'), скидки=('discount_aed','sum'))
    log(st.round(0).to_string())
    log('\nисточник выручки (падел, состоявшиеся):')
    log(pad.groupby('rev_src').agg(строк=('booking_id','size'), выручка=('revenue','sum')).round(0).to_string())

    # ---- что изменилось с прошлого прогона ----
    pad_all = df[df['is_padel'] & df['is_actual']]      # будущие дни не считаем «новыми днями»
    now = pad_all.groupby('date').size().to_dict()
    log('\n' + '=' * 58)
    log(f"ПЕРИОД В БАЗЕ (факт): {min(now)} .. {max(now)}   ({len(now)} дней с бронями)")
    fut = df[df['is_padel'] & df['is_future']]
    if len(fut):
        log(f"ФОРВАРДНЫЙ ПОРТФЕЛЬ: {len(fut):,} броней вперёд, "
            f"{fut['dt'].min().date()} .. {fut['dt'].max().date()} — вкладка «Форвард»")
    if before is None:
        log('Первый прогон — сравнивать не с чем.')
    else:
        new_days = sorted(set(now) - set(before))
        chg = sorted(d for d in set(now) & set(before) if now[d] != before[d])
        if new_days:
            log(f'НОВЫЕ ДНИ: {len(new_days)} — {new_days[0]} .. {new_days[-1]}')
            log('  ' + ', '.join(f'{d} ({now[d]})' for d in new_days[-10:]))
        else:
            log('НОВЫХ ДНЕЙ НЕТ.')
        if chg:
            log(f'ИЗМЕНИЛОСЬ БРОНЕЙ в {len(chg)} ранее загруженных днях:')
            log('  ' + ', '.join(f'{d}: {before[d]}->{now[d]}' for d in chg[-10:]))
        gone = sorted(set(before) - set(now))
        if gone:
            log(f'! ПРОПАЛО {len(gone)} дней, которые были раньше: {gone[:5]}'
                f' — проверьте, не удалена ли выгрузка')
    # свежесть: сколько дней от последней брони до сегодня
    last = pd.Timestamp(max(now))
    gap = (pd.Timestamp.now().normalize() - last).days
    if gap > 2:
        log(f'! ПОСЛЕДНИЙ ДЕНЬ В ДАННЫХ {last.date()} — это {gap} дн. назад. Нужна свежая выгрузка.')
    log('=' * 58)

    return df, cap, pnl, coach

if __name__ == '__main__':
    main()
