"""Bước 2: làm sạch + chuẩn hóa tên + map về tỉnh + parse JSON + tạo cột phụ.
Xuất: events_clean.csv, dim_place_map.csv (bảng map), cleaning_log.csv"""
from config import *
import json, numpy as np
log = []
src = "data_raw.csv"
d = pd.read_csv(src, low_memory=False); log.append(('rows_raw', len(d)))
d = d.drop_duplicates(subset=[c for c in d.columns if c != 'id']).copy(); log.append(('rows_after_dedup', len(d)))

# --- thời gian
for c in ['event_time', 'trip_search_date', 'trip_departure_time', 'trip_arrival_time']:
    d[c] = pd.to_datetime(d[c].astype(str).str[:19], errors='coerce')

# --- mã ga '0' là giá trị giữ chỗ (lỗi tracking) -> coi như thiếu
bad = d.trip_from_station_code.astype(str).isin(['0', '0.0'])
log.append(('rows_station_code_0', int(bad.sum())))
d.loc[bad, ['trip_from_station_code', 'trip_to_station_code', 'duration']] = np.nan

# --- làm sạch text (tính trên giá trị duy nhất cho nhanh)
TXT = ['from_search_name', 'to_search_name', 'trip_from_station_name', 'trip_to_station_name',
       'trip_from_state', 'trip_to_state', 'trip_from_district', 'trip_to_district']
for c in TXT:
    m = {x: clean_text(x) for x in d[c].dropna().unique()}; d[c] = d[c].map(m)

# --- học map tên -> tỉnh từ các dòng có cả tên tìm kiếm lẫn tỉnh của ga
pairs = pd.concat([d[['from_search_name', 'trip_from_state']].dropna().set_axis(['name', 'state'], axis=1),
                   d[['to_search_name', 'trip_to_state']].dropna().set_axis(['name', 'state'], axis=1)])
vc = pairs.groupby(['name', 'state']).size().rename('n').reset_index()
top = vc.sort_values('n', ascending=False).drop_duplicates('name').set_index('name')
auto = top.state.to_dict(); purity = (top.n / vc.groupby('name').n.sum()).to_dict()
STATES = set(pairs.state)

def lookup(n):
    c = core(n)
    for k in (n, c):
        if k in MANUAL: return MANUAL[k], 'manual'
    for k in (n, c):
        if k in STATES: return k, 'province'
    for k in (n, c):
        if k in auto and purity[k] >= PURITY_MIN: return auto[k], 'auto'
    for k in (n, c):
        if k in auto: return auto[k], 'auto_low_purity'
    return n, 'unmapped'

cnt = pd.concat([d.from_search_name, d.to_search_name]).dropna().value_counts()
tbl = pd.DataFrame({'name': cnt.index, 'n_rows': cnt.values})
res = tbl.name.map(lookup)
tbl['province'] = [r[0] for r in res]; tbl['method'] = [r[1] for r in res]
tbl['purity'] = tbl.name.map(lambda n: round(purity.get(n, purity.get(core(n), np.nan)), 2))
tbl['auto_guess'] = tbl.name.map(lambda n: auto.get(n, auto.get(core(n))))
tbl.to_csv(f'{OUT}/dim_place_map.csv', index=False, encoding='utf-8-sig')
rev = tbl[tbl.method.isin(['unmapped', 'auto_low_purity'])]
rev.to_csv(f'{OUT}/needs_review.csv', index=False, encoding='utf-8-sig')
pm = tbl.set_index('name').province.to_dict(); mm = tbl.set_index('name').method.to_dict()
d['from_prov'] = d.from_search_name.map(pm).fillna(d.trip_from_state)
d['to_prov'] = d.to_search_name.map(pm).fillna(d.trip_to_state)
d['from_method'] = d.from_search_name.map(mm); d['to_method'] = d.to_search_name.map(mm)
d['route_prov'] = d.from_prov + ' → ' + d.to_prov
d['route_name'] = d.from_search_name + ' → ' + d.to_search_name
log += [('place_names', len(tbl)), ('names_need_review', len(rev)),
        ('rows_from_unmapped_pct', round(float(d.from_method.isin(['unmapped']).mean() * 100), 2))]

# --- parse JSON
def j(s):
    try: return json.loads(s)
    except Exception: return {}
def num(m): return {k: v for k, v in (m or {}).items() if isinstance(v, (int, float))}
pt = d.product_trip.dropna().map(j)
d.loc[pt.index, 'min_price'] = pt.map(lambda x: min(num(x.get('train_ticket_price')).values(), default=np.nan))
d.loc[pt.index, 'avail_seats'] = pt.map(lambda x: sum(num(x.get('train_available_seat')).values()) if num(x.get('train_available_seat')) else np.nan)
d.loc[pt.index, 'total_seats'] = pt.map(lambda x: sum(num(x.get('train_total_seat')).values()) if num(x.get('train_total_seat')) else np.nan)
d['occupancy'] = (1 - d.avail_seats / d.total_seats).where(d.total_seats > 0)
d['total_trip'] = d.route_page_result.dropna().map(lambda s: j(s).get('total_trip'))
d['sort_type'] = d['sort'].dropna().map(lambda s: j(s).get('sort_type'))
d['filter_seat_type'] = d['filter'].dropna().map(lambda s: j(s).get('train_seat_type'))
d['has_price_filter'] = d['filter'].dropna().map(lambda s: j(s).get('price_range_filter') is not None)

# --- cột phụ
d['date'] = d.event_time.dt.date; d['hour'] = d.event_time.dt.hour
d['weekday'] = d.event_time.dt.day_name(); d['weekday_no'] = d.event_time.dt.dayofweek + 1
d['lead_days'] = (d.trip_search_date.dt.normalize() - d.event_time.dt.normalize()).dt.days
d['lead_bucket'] = pd.cut(d.lead_days, [-10**6, -1, 1, 7, 30, 10**6], labels=['Lỗi (<0)', '0-1 ngày', '2-7 ngày', '8-30 ngày', '>30 ngày'])
d['pax'] = d[['adult_quantity', 'children_quantity', 'senior_quantity', 'student_quantity', 'union_member_quantity']].sum(axis=1)
d['is_paid'] = (d.transaction_status == 'successful').astype(int)
d['coupon_applied'] = (d.event_name == 'coupon_apply').astype(int)
d['has_device'] = d.device_id.notna().astype(int)
d = d.drop(columns=['product_trip', 'sort', 'filter', 'route_page_result', 'coupon_code'])
d.to_csv(f'{OUT}/events_clean.csv', index=False, encoding='utf-8-sig')
log.append(('rows_events_clean', len(d)))
pd.DataFrame(log, columns=['item', 'value']).to_csv(f'{OUT}/cleaning_log.csv', index=False)
print(pd.DataFrame(log).to_string(index=False, header=False))
print(tbl.method.value_counts().to_dict())
