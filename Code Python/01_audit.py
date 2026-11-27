"""Bước 1: kiểm tra chất lượng dữ liệu GỐC. Xuất audit_report.csv + audit_nulls.csv."""
import unicodedata
from config import *
import json, numpy as np
src = "data_raw.csv"
d = pd.read_csv(src, low_memory=False); R = []
def add(k, v, note=''):
    R.append((k, v, note)); print(f'{k:<52}{v}   {note}')

add('Số dòng / số cột', f'{len(d)} / {d.shape[1]}')
key = [c for c in d.columns if c != 'id']
add('id trùng', int(d.id.duplicated().sum()))
dup = int(d.duplicated(subset=key).sum()); add('Dòng trùng hoàn toàn (trừ id)', dup, f'{dup/len(d):.2%} -> loại bỏ')
add('device_id thiếu', f'{d.device_id.isna().mean():.2%}', 'không đếm được funnel theo device')
pr = d[d.screen_name == 'payment_result']
add('payment_result thiếu transaction_status', f'{pr.transaction_status.isna().mean():.2%}')
add('Giá trị transaction_status', d.transaction_status.value_counts(dropna=False).to_dict())
add('Giá trị coupon_status', d.coupon_status.value_counts(dropna=False).to_dict())
add('coupon_code có giá trị (dạng bytes, bỏ)', int(d.coupon_code.notna().sum()))
# thời gian
for c in ['event_time', 'trip_search_date', 'trip_departure_time']:
    t = pd.to_datetime(d[c].astype(str).str[:19], errors='coerce')
    add(f'{c} không parse được', int((t.isna() & d[c].notna()).sum()))
et = pd.to_datetime(d.event_time.astype(str).str[:19], errors='coerce')
sd = pd.to_datetime(d.trip_search_date.astype(str).str[:19], errors='coerce')
add('Khoảng event_time', f'{et.min()} -> {et.max()}')
lead = (sd.dt.normalize() - et.dt.normalize()).dt.days
add('Ngày đi < ngày tìm (lead_days<0)', int((lead < 0).sum()), 'dữ liệu lỗi/ngày quá khứ')
add('lead_days > 365', int((lead > 365).sum()))
# tên địa điểm
nm = pd.concat([d.from_search_name, d.to_search_name]).dropna(); u = pd.Series(nm.unique())
add('Tên tìm kiếm khác nhau (raw)', len(u), 'text tự do')
add('  - thừa khoảng trắng đầu/cuối/giữa', int((u != u.str.replace(r'\s+', ' ', regex=True).str.strip()).sum()))
add('  - không ở dạng Unicode NFC', int(sum(unicodedata.normalize('NFC', x) != x for x in u)))
add('  - chứa ký tự Ð (sai Đ)', int(u.str.contains('Ð|ð').sum()))
add('  - dấu thanh kiểu cũ (Hoà/Thanh Hoá...)', int(u.str.contains(r'oà\b|oá\b|uý\b').sum()))
add('  - có tiền tố Ga / Bến xe / Sân bay / Tx. / H.', int(u.str.contains(r'^(?:Ga|Bến xe|Sân bay|Tx\.|H\.)', case=False).sum()))
cf = u.map(clean_text).groupby(u.map(clean_text).str.casefold()).size()
g = pd.DataFrame({'raw': u, 'c': u.map(clean_text)}).groupby('c').raw.nunique()
add('  - tên cùng nghĩa nhưng nhiều cách viết', int((g > 1).sum()))
rt = set(pd.concat([d[d.screen_name == 'route'].from_search_name, d[d.screen_name == 'route'].to_search_name]).dropna())
ot = set(pd.concat([d[d.screen_name != 'route'].from_search_name, d[d.screen_name != 'route'].to_search_name]).dropna())
add('Tên ở màn route / ở màn thanh toán', f'{len(rt)} / {len(ot)}', 'hai màn dùng hệ tên khác nhau (vd Sài Gòn vs Hồ Chí Minh)')
add('Tên chỉ có ở màn thanh toán', len(ot - rt))
st = pd.concat([d.trip_from_state, d.trip_to_state]).dropna()
add('Số tỉnh (trip_*_state)', st.nunique(), 'chỉ cover 1 phần so với tên tìm kiếm')
# JSON
for c in ['product_trip', 'sort', 'filter', 'route_page_result']:
    s = d[c].dropna(); bad = 0
    for x in s.sample(min(len(s), 20000), random_state=0):
        try: json.loads(x)
        except Exception: bad += 1
    add(f'{c}: thiếu / JSON lỗi (mẫu 20k)', f'{d[c].isna().mean():.1%} / {bad}')
# số liệu bất thường
q = ['adult_quantity', 'children_quantity', 'senior_quantity', 'student_quantity', 'union_member_quantity']
add('Số khách âm', int((d[q] < 0).any(axis=1).sum()))
add('Dòng trip_select có 0 khách', int(((d.event_name == 'trip_select') & (d[q].fillna(0).sum(axis=1) == 0)).sum()))
add('duration <=0 hoặc >4320 phút', int(((d.duration <= 0) | (d.duration > 4320)).sum()))
# tracking
paid = set(d[d.transaction_status == 'successful'].order_id.dropna()); co = set(d[d.event_name == 'checkout'].order_id.dropna())
add('Order thanh toán thành công / có event checkout', f'{len(paid)} / {len(co)}', 'THIẾU tracking checkout')
add('  - order paid không có checkout', len(paid - co))
dv = d.dropna(subset=['device_id']); pd_ = set(dv[dv.transaction_status == 'successful'].device_id)
ts = set(dv[dv.event_name == 'trip_select'].device_id); ss = set(dv[dv.event_name == 'seat_select'].device_id)
add('Device paid nhưng không có trip_select / seat_select', f'{len(pd_ - ts)} / {len(pd_ - ss)}', 'funnel theo device bị lệch')
add('Order_id trùng nhiều device', int((d.dropna(subset=['order_id', 'device_id']).groupby('order_id').device_id.nunique() > 1).sum()))
pd.DataFrame(R, columns=['check', 'value', 'note']).astype(str).to_csv(f'{OUT}/audit_report.csv', index=False, encoding='utf-8-sig')
(d.isna().mean().round(4).rename('null_pct').reset_index().rename(columns={'index': 'column'})
   .to_csv(f'{OUT}/audit_nulls.csv', index=False, encoding='utf-8-sig'))
