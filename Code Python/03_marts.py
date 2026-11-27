"""Bước 3: tạo các bảng tổng hợp nhỏ cho Power BI (devices, orders, funnel, daily, routes, ...)."""
from config import *
d = pd.read_csv(f'{OUT}/events_clean.csv', low_memory=False, parse_dates=['event_time'])
d['date'] = pd.to_datetime(d['date'])
E = d.event_name; S = d.screen_name
d['f_route'] = ((E == 'view_load') & (S == 'route')).astype(int)
d['f_trip'] = (E == 'trip_select').astype(int); d['f_seat'] = (E == 'seat_select').astype(int)
d['f_info'] = (E == 'information_fill').astype(int); d['f_pay'] = (E == 'payment_method_select').astype(int)
d['f_checkout'] = (E == 'checkout').astype(int); d['f_cancel'] = (E == 'server_cancel').astype(int)
d['f_noresult'] = (d.f_route.astype(bool) & (d.total_trip == 0)).astype(int)
F = ['f_route', 'f_trip', 'f_seat', 'f_info', 'f_pay', 'f_checkout', 'f_cancel', 'f_noresult', 'is_paid', 'coupon_applied']

# ---- devices (mỗi device 1 dòng, cờ đã đi tới từng bước)
e = d[d.device_id.notna()]
dev = e.groupby('device_id').agg(**{c: (c, 'max') for c in F}, first_date=('date', 'min'), events=('id', 'size'),
                                 device_type=('device_type', 'first'))
r = e[e.f_route == 1].groupby('device_id').agg(first_trip_type=('trip_search_type', 'first'), first_route=('route_prov', 'first'),
                                              first_pax=('pax', 'first'), first_lead_bucket=('lead_bucket', 'first'))
dev = dev.join(r).reset_index(); dev.to_csv(f'{OUT}/devices.csv', index=False, encoding='utf-8-sig')

# ---- funnel dài (tổng + theo loại chuyến)
steps = [('1 Route view', 'f_route'), ('2 Trip select', 'f_trip'), ('3 Seat select', 'f_seat'),
         ('4 Info fill', 'f_info'), ('5 Pay method', 'f_pay'), ('6 Paid', 'is_paid')]
rows = []
for seg, g in [('All', dev)] + [(k, v) for k, v in dev.groupby('first_trip_type')]:
    for i, (n, c) in enumerate(steps, 1): rows.append((seg, i, n, int(g[c].sum())))
fn = pd.DataFrame(rows, columns=['segment', 'step_order', 'step', 'devices'])
fn['pct_prev'] = fn.groupby('segment').devices.pct_change().add(1).fillna(1).round(4)
fn['pct_first'] = (fn.devices / fn.groupby('segment').devices.transform('first')).round(4)
fn.to_csv(f'{OUT}/funnel.csv', index=False, encoding='utf-8-sig')

# ---- orders
o = d[d.order_id.notna()].sort_values('event_time').groupby('order_id').agg(
    device_id=('device_id', 'first'), first_time=('event_time', 'min'), route_prov=('route_prov', 'first'),
    trip_type=('trip_search_type', 'first'), pax=('pax', 'max'), is_paid=('is_paid', 'max'), has_checkout=('f_checkout', 'max'),
    is_cancelled=('f_cancel', 'max'), coupon_applied=('coupon_applied', 'max'), lead_days=('lead_days', 'first'),
    lead_bucket=('lead_bucket', 'first'), final_status=('transaction_status', 'last')).reset_index()
o['date'] = pd.to_datetime(o.first_time).dt.normalize(); o.to_csv(f'{OUT}/orders.csv', index=False, encoding='utf-8-sig')

# ---- daily / giờ x thứ
dd = d.groupby('date').agg(events=('id', 'size'), devices=('device_id', 'nunique'), route_views=('f_route', 'sum'),
                           trip_selects=('f_trip', 'sum')).join(o.groupby('date').agg(orders=('order_id', 'size'), paid_orders=('is_paid', 'sum')))
dd.fillna(0).reset_index().to_csv(f'{OUT}/daily.csv', index=False)
d.groupby(['weekday_no', 'weekday', 'hour']).agg(events=('id', 'size'), route_views=('f_route', 'sum')).reset_index() \
 .to_csv(f'{OUT}/hour_weekday.csv', index=False)

# ---- routes (theo tỉnh)
rt = d[d.f_route == 1].groupby('route_prov').agg(route_views=('f_route', 'sum'), no_result_views=('f_noresult', 'sum'))
rt = rt.join(d[d.f_trip == 1].groupby('route_prov').agg(trip_selects=('f_trip', 'sum'), avg_occupancy=('occupancy', 'mean'), avg_min_price=('min_price', 'mean')))
rt = rt.join(o.groupby('route_prov').agg(orders=('order_id', 'size'), paid_orders=('is_paid', 'sum'))).fillna(0)
rt['no_result_pct'] = (rt.no_result_views / rt.route_views).round(4); rt['paid_per_view'] = (rt.paid_orders / rt.route_views).round(4)
rt.sort_values('route_views', ascending=False).reset_index().to_csv(f'{OUT}/routes.csv', index=False, encoding='utf-8-sig')

# ---- lead time, coupon, sort/filter
lb = d[d.f_route == 1].groupby('lead_bucket', observed=True).size().rename('route_views').to_frame() \
      .join(o.groupby('lead_bucket', observed=True).agg(orders=('order_id', 'size'), paid_orders=('is_paid', 'sum'))).fillna(0)
lb = lb.reset_index(); lb['lead_order'] = lb.lead_bucket.map({'Lỗi (<0)': 1, '0-1 ngày': 2, '2-7 ngày': 3, '8-30 ngày': 4, '>30 ngày': 5})
lb.to_csv(f'{OUT}/lead_bucket.csv', index=False, encoding='utf-8-sig')
c = dev[dev.f_pay == 1].groupby('coupon_applied').agg(devices=('device_id', 'size'), paid=('is_paid', 'sum')).reset_index()
c['paid_rate'] = (c.paid / c.devices).round(4); c['group'] = c.coupon_applied.map({0: 'Không coupon', 1: 'Có coupon'})
c.to_csv(f'{OUT}/coupon_effect.csv', index=False, encoding='utf-8-sig')
us = pd.concat([d.sort_type.dropna().value_counts().rename_axis('value').reset_index().assign(kind='sort'),
                d.filter_seat_type.dropna().value_counts().rename_axis('value').reset_index().assign(kind='filter_seat_type')])
us.rename(columns={'count': 'events', 'sort_type': 'events'}).to_csv(f'{OUT}/sort_filter_usage.csv', index=False, encoding='utf-8-sig')
dt = pd.DataFrame({'date': pd.date_range(d.date.min(), d.date.max())})
dt['weekday'] = dt.date.dt.day_name(); dt['weekday_no'] = dt.date.dt.dayofweek + 1
dt['week'] = dt.date.dt.isocalendar().week.astype(int); dt['month'] = dt.date.dt.strftime('%Y-%m')
dt.to_csv(f'{OUT}/dim_date.csv', index=False)
print(fn[fn.segment == 'All'].to_string(index=False)); print(c.to_string(index=False)); print(sorted(__import__('os').listdir(OUT)))
