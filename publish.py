#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Собирает папку docs/ для GitHub Pages из последних сгенерированных файлов.

Запуск:  python publish.py
Дальше:  git add docs && git commit -m "data update" && git push

Кладём в docs/ только готовые HTML. Базу, выгрузки и Excel — никогда:
они большие и содержат персональные данные клиентов.
"""
import os, re, shutil, glob, datetime

BASE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.join(BASE, 'docs')

# что публикуем: (маска в корне, имя в docs/, подпись на главной)
ITEMS = [
    ('Padel_Dashboard.html',        'dashboard.html', 'Операционный дашборд'),
    ('Weekly_Report_*.html',        'report.html',    'Недельный отчёт для CEO'),
    ('Ops_Meeting_Script_*.html',   'meeting.html',   'Скрипт ops-встречи'),
    ('Ресепшн_смены_и_зоны.html',   'shifts.html',    'Смены ресепшна и зоны ответственности'),
]

def newest(pattern):
    hits = [p for p in glob.glob(os.path.join(BASE, pattern)) if os.path.isfile(p)]
    return max(hits, key=os.path.getmtime) if hits else None

def human(n):
    return f'{n/1024/1024:.2f} MB' if n > 1024*1024 else f'{n/1024:.0f} KB'

def main():
    os.makedirs(DOCS, exist_ok=True)
    published = []
    for pattern, target, title in ITEMS:
        src = newest(pattern)
        if not src:
            print(f'  — пропуск: {pattern} не найден')
            continue
        dst = os.path.join(DOCS, target)
        shutil.copyfile(src, dst)
        ts = datetime.datetime.fromtimestamp(os.path.getmtime(src))
        published.append((target, title, ts.strftime('%d.%m.%Y %H:%M'), os.path.getsize(dst)))
        print(f'  + {target:16s} <- {os.path.basename(src):40s} {human(os.path.getsize(dst))}')

    # .nojekyll — иначе GitHub Pages может съесть файлы, начинающиеся с подчёркивания
    open(os.path.join(DOCS, '.nojekyll'), 'w').close()

    cards = '\n'.join(
        f'''    <a class="card" href="{t}">
      <div class="ttl">{title}</div>
      <div class="meta">обновлено {ts} · {human(sz)}</div>
    </a>''' for t, title, ts, sz in published)

    index = f'''<!DOCTYPE html>
<html lang="ru"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow">
<title>ISD Padel — отчётность</title>
<style>
*{{box-sizing:border-box}}
body{{margin:0;background:#eef1f5;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Arial,sans-serif;color:#16233a}}
.wrap{{max-width:760px;margin:0 auto;padding:28px 18px 40px}}
h1{{font-size:22px;margin:0 0 4px}}
.sub{{color:#6b7280;font-size:13px;margin:0 0 22px}}
.card{{display:block;background:#fff;border:1px solid #dde3ea;border-radius:10px;
      padding:16px 18px;margin-bottom:12px;text-decoration:none;color:inherit;
      transition:border-color .12s, transform .12s}}
.card:hover{{border-color:#0e7c7b;transform:translateY(-1px)}}
.ttl{{font-size:16px;font-weight:600}}
.meta{{font-size:12px;color:#6b7280;margin-top:3px}}
.foot{{font-size:11px;color:#8b95a4;margin-top:24px;line-height:1.5}}
</style></head><body>
<div class="wrap">
  <h1>ISD Padel — отчётность</h1>
  <p class="sub">Собрано {datetime.datetime.now().strftime('%d.%m.%Y %H:%M')} · открывается с любого устройства</p>
{cards}
  <p class="foot">Внутренний материал ISD Projects. Персональных данных клиентов здесь нет —
  только агрегаты и имена тренеров. Финансовые показатели конфиденциальны:
  не публикуйте эту страницу в открытом репозитории, если это не согласовано.</p>
</div></body></html>
'''
    open(os.path.join(DOCS, 'index.html'), 'w', encoding='utf-8').write(index)
    total = sum(sz for *_ , sz in published)
    print(f'\ndocs/ готова: {len(published)} файлов, {human(total)}')
    print('Дальше:  git add docs && git commit -m "data update" && git push')

if __name__ == '__main__':
    main()
