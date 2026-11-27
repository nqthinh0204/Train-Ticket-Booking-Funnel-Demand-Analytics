"""Cấu hình + hàm dùng chung. Đặt file CSV gốc cạnh các script, hoặc dùng biến môi trường VX_SRC / VX_OUT."""
import os, re, unicodedata, pandas as pd
SRC = os.environ.get('VX_SRC', 'data_raw.csv')
OUT = os.environ.get('VX_OUT', 'output')
os.makedirs(OUT, exist_ok=True)
PURITY_MIN = 0.8   # tên địa điểm map tự động chỉ tin khi >=80% dòng cùng một tỉnh

# Bỏ dấu thanh kiểu cũ -> kiểu mới, CHỈ ở cuối từ (tránh làm hỏng "Hoàng", "Hoàn")
TONE = [(r'oà\b','òa'),(r'oá\b','óa'),(r'oả\b','ỏa'),(r'oã\b','õa'),(r'oạ\b','ọa'),
        (r'uý\b','úy'),(r'uỳ\b','ùy'),(r'uỷ\b','ủy')]

def clean_text(x):
    """NFC -> sửa Ð -> bỏ khoảng trắng thừa -> thống nhất dấu thanh -> Title Case."""
    if pd.isna(x): return x
    t = unicodedata.normalize('NFC', str(x)).replace('Ð', 'Đ').replace('ð', 'đ')
    t = re.sub(r'\s+', ' ', t).strip()
    for p, r in TONE: t = re.sub(p, r, t)
    return t.title()

PREFIX = re.compile(r'^(Ga|Bến Xe|Sân Bay|Tx\.|H\.|Tp\.|Thị Trấn|Tt\.)\s+')
def core(n):  # "Ga Bắc Giang" -> "Bắc Giang"
    return PREFIX.sub('', n) if isinstance(n, str) else n

# ---- Bảng map thủ công: tên (viết thường cũng được) -> TỈNH. Dùng tên tỉnh theo dữ liệu gốc (trước sáp nhập 2025).
_MANUAL = {
 # biến thể của TP.HCM (khớp trip_*_state = "Hồ Chí Minh")
 'Tp.Hcm':'Hồ Chí Minh','Tp. Hcm':'Hồ Chí Minh','Tp. Hồ Chí Minh':'Hồ Chí Minh','Tp Hồ Chí Minh':'Hồ Chí Minh',
 'Hcm':'Hồ Chí Minh','Sài Gòn':'Hồ Chí Minh','Thành Phố Hồ Chí Minh':'Hồ Chí Minh',
 # tên không thuần (ga của chuyến lệch tỉnh với địa danh) -> chọn tỉnh của địa danh
 'Hội An':'Quảng Nam','Thủ Đức':'Hồ Chí Minh','Tân Phú':'Hồ Chí Minh','Hiệp Bình':'Hồ Chí Minh',
 'Đại Lộc':'Quảng Nam','Đức Hòa':'Long An','Vũng Tàu':'Bà Rịa-Vũng Tàu','Pleiku':'Gia Lai',
 'Phúc Yên':'Vĩnh Phúc','Lao Bảo':'Quảng Trị','Bình Phước':'Bình Phước','Cần Thơ':'Cần Thơ','Long An':'Long An',
 'Lâm Đồng':'Lâm Đồng','Tây Ninh':'Tây Ninh',
 # chưa có trong dữ liệu chuyến
 'Bắc Giang':'Bắc Giang','Lạng Sơn':'Lạng Sơn','Đồng Đăng':'Lạng Sơn','Bắc Ninh':'Bắc Ninh','Quế Võ':'Bắc Ninh',
 'Từ Sơn':'Bắc Ninh','Yên Phong':'Bắc Ninh','Thái Nguyên':'Thái Nguyên','Phổ Yên':'Thái Nguyên','Sông Công':'Thái Nguyên',
 'Bến Xe Trung Tâm Thái Nguyên':'Thái Nguyên','Tuyên Quang':'Tuyên Quang','Hà Giang':'Hà Giang','Phú Thọ':'Phú Thọ',
 'Đền Hùng - Phú Thọ':'Phú Thọ','Tiên Kiên':'Phú Thọ','Nghĩa Lộ':'Yên Bái','Lục Ngạn':'Bắc Giang',
 'Đức Trọng':'Lâm Đồng','Đơn Dương':'Lâm Đồng','Lâm Hà':'Lâm Đồng','Bảo Lộc':'Lâm Đồng','Liên Khương':'Lâm Đồng',
 'Bến Xe Liên Tỉnh Đà Lạt':'Lâm Đồng','Xuân Hương - Đà Lạt':'Lâm Đồng','Lang Biang - Đà Lạt':'Lâm Đồng','Lâm Viên - Đà Lạt':'Lâm Đồng',
 'Gia Ray':'Đồng Nai','Dầu Giây':'Đồng Nai','Ngã Ba Trị An':'Đồng Nai','Phú Giáo':'Bình Dương','Sóng Thần':'Bình Dương',
 'Đức Linh':'Bình Thuận','Liên Hương':'Bình Thuận','Quảng Trị':'Quảng Trị','Hải Lăng':'Quảng Trị','Diên Sanh':'Quảng Trị',
 'Lăng Cô':'Thừa Thiên Huế','Phú Lộc':'Thừa Thiên Huế','Điện Bàn':'Quảng Nam','Măng Đen':'Kon Tum',
 'Cát Bà':'Hải Phòng','Vĩnh Bảo':'Hải Phòng','Lê Chân':'Hải Phòng','An Dương':'Hải Phòng','Ngô Quyền':'Hải Phòng',
 'Cát Bi':'Hải Phòng','Bến Xe Vĩnh Niệm':'Hải Phòng','Vĩnh Niệm':'Hải Phòng',
 'Hạ Long':'Quảng Ninh','Uông Bí':'Quảng Ninh','Cẩm Phả':'Quảng Ninh','Núi Yên Tử':'Quảng Ninh','Đông Triều':'Quảng Ninh',
 'Bãi Cháy':'Quảng Ninh','Mạo Khê':'Quảng Ninh','Quảng Yên':'Quảng Ninh',
 'Kỳ Anh':'Hà Tĩnh','Hà Tĩnh':'Hà Tĩnh','Can Lộc':'Hà Tĩnh','Cẩm Xuyên':'Hà Tĩnh','Bến Xe Hà Tĩnh':'Hà Tĩnh',
 'Hưng Nguyên':'Nghệ An','Cầu Giát':'Nghệ An','Thái Hòa':'Nghệ An','Nghĩa Hưng':'Nam Định',
 'Sông Cầu':'Phú Yên','Hòai Ân':'Bình Định','Đại Lãnh':'Khánh Hòa','Đảo Bình Hưng':'Khánh Hòa',
 'Kim Liên':'Hà Nội','Ngọc Hồi':'Hà Nội',
 # ---- bổ sung từ needs_review (tỉnh theo địa giới cũ, khớp dữ liệu gốc)
 'Phú Cang':'Khánh Hòa','Đức Lạc':'Hà Tĩnh','Ma Lâm':'Bình Thuận','Thuận Bắc':'Ninh Thuận','Ninh Phước':'Ninh Thuận',
 'Hoài Ân':'Bình Định','Bằng Tường':'Nước ngoài','Cửa Khẩu Quốc Tế Hữu Nghị':'Lạng Sơn',
 'Kiến Xương':'Thái Bình','Đông Hưng':'Thái Bình','Thái Thụy':'Thái Bình','Quỳnh Phụ':'Thái Bình',
 'Hà Tiên':'Kiên Giang','Rạch Giá':'Kiên Giang','Châu Đốc':'An Giang','Tiền Giang':'Tiền Giang','Vĩnh Long':'Vĩnh Long',
 'Đăk Nông':'Đắk Nông','Nghĩa Đàn':'Nghệ An','Như Thanh':'Thanh Hóa','Hoàn Lão':'Quảng Bình','Quy Đạt':'Quảng Bình',
 'Bến Xe Quy Đạt':'Quảng Bình','Bến Xe Khách Bắc Giang':'Bắc Giang','Việt Yên':'Bắc Giang',
 'Quan Lạn':'Quảng Ninh','Cái Rồng':'Quảng Ninh','Tuần Châu':'Quảng Ninh','Móng Cái':'Quảng Ninh','Tiên Yên':'Quảng Ninh',
 'Ấm Thượng':'Phú Thọ','Hạ Hòa':'Phú Thọ','Thanh Ba':'Phú Thọ','Cẩm Khê':'Phú Thọ','Lâm Thao':'Phú Thọ',
 'Quán Triều':'Thái Nguyên','Phú Bình':'Thái Nguyên','Đại Từ':'Thái Nguyên','Na Dương':'Lạng Sơn','Cao Bằng':'Cao Bằng',
 'Bảo Yên':'Lào Cai','Hòa Bình':'Hòa Bình','Hồ Xá':'Quảng Trị','Quế Sơn':'Quảng Nam',
 'Văn Điển':'Hà Nội','Cổ Loa':'Hà Nội','Nội Bài':'Hà Nội','Chuyên Mỹ':'Hà Nội',
 'Resort Flamingo Đại Lải':'Vĩnh Phúc','Tam Dương':'Vĩnh Phúc','Kim Bảng':'Hà Nam','Ninh Giang':'Hải Dương',
 'Yên Mô':'Ninh Bình','Thuận Thành':'Bắc Ninh','Yên Mỹ':'Hưng Yên','Mỹ Hào':'Hưng Yên','Khoái Châu':'Hưng Yên',
 'Cam Ly - Đà Lạt':'Lâm Đồng','Di Linh':'Lâm Đồng','Trị An - Vĩnh Cửu':'Đồng Nai','Bàu Hàm':'Đồng Nai','Gia Kiệm':'Đồng Nai',
 'Cổng Bến Xe Phía Bắc Nha Trang':'Khánh Hòa','Đảo Bình Ba':'Khánh Hòa',
}
MANUAL = {clean_text(k): v for k, v in _MANUAL.items()}
