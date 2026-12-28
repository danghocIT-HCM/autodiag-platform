-- AutoDiag MVP Seed Data (Idempotent)
-- Bao gồm: 2 xe mẫu, 22 mã lỗi OBD-II (P/C/B/U), 1 phiên quét kèm Freeze-Frame JSONB,
-- 8 bản ghi lịch sử bảo dưỡng và 45 điểm dữ liệu cảm biến lịch sử.

-- 1. Hai xe mẫu
INSERT INTO vehicles (id, vin, make, model, year, engine_type, odometer_km) VALUES
    (1, 'JTDKARFU8K3084921', 'Toyota', 'Camry 2.5Q', 2019, '2.5L I4 Xăng (2AR-FE)', 68500),
    (2, 'RLHFC1650NY102834', 'Honda', 'CR-V 1.5L Turbo', 2022, '1.5L DOHC VTEC Turbo', 42300)
ON CONFLICT (vin) DO NOTHING;

-- 2. Kho 22 mã lỗi OBD-II chuẩn SAE J2012 (16 mã P, 2 mã C, 2 mã B, 2 mã U)
INSERT INTO dtc_catalog (
    code, category, ecu_module, title_vi, technical_description, severity,
    symptoms, probable_causes, repair_steps, required_tools
) VALUES
(
    'P0171', 'P', 'ECM',
    'Hệ thống nhiên liệu quá nghèo (Nhánh 1)',
    'ECU phát hiện tỷ lệ không khí/nhiên liệu ở nhánh 1 dư oxy kéo dài, buộc giá trị hiệu chỉnh nhiên liệu dài hạn (LTFT) và ngắn hạn (STFT) vượt +20%.',
    'HIGH',
    '["Động cơ rung nhẹ ở chế độ không tải", "Tăng tốc hụt hơi, trễ ga", "Đèn Check Engine (MIL) sáng cố định"]'::jsonb,
    '[{"cause": "Rò rỉ chân không cổ hút hoặc ống PCV bị nứt", "probability_pct": 42}, {"cause": "Cảm biến lưu lượng khí nạp (MAF) bám bẩn hoặc sai lệch", "probability_pct": 28}, {"cause": "Áp suất bơm xăng yếu hoặc lọc xăng tắc nghẽn", "probability_pct": 18}, {"cause": "Kim phun bẩn hoặc cảm biến O2 B1S1 phản hồi chậm", "probability_pct": 12}]'::jsonb,
    '[{"step": 1, "action": "Kiểm tra trực quan và thử khói toàn bộ đường ống chân không, cổ hút sau cảm biến MAF và van PCV.", "standard_spec": "Không rò khí; chân không không tải 17–21 inHg"}, {"step": 2, "action": "Đọc thông số Live Data cảm biến MAF và vệ sinh dây sấy MAF bằng dung dịch chuyên dụng.", "standard_spec": "MAF không tải 2.2–4.5 g/s (động cơ 2.0L–2.5L); tổng STFT + LTFT trong ±10%"}, {"step": 3, "action": "Đo áp suất nhiên liệu trên ống rail bằng đồng hồ đo áp suất cơ.", "standard_spec": "3.0–4.0 bar (43–58 psi) ổn định khi không tải và tăng ga"}, {"step": 4, "action": "Kiểm tra dạng sóng cảm biến O2 nhánh 1 trước bầu xúc tác và xóa lỗi chạy thử.", "standard_spec": "Điện áp dao động nhanh 0.1V – 0.9V"}]'::jsonb,
    '["Máy thử khói đường nạp", "Dung dịch vệ sinh cảm biến MAF", "Đồng hồ đo áp suất xăng", "Đồng hồ VOM"]'::jsonb
),
(
    'P0172', 'P', 'ECM',
    'Hệ thống nhiên liệu quá giàu (Nhánh 1)',
    'ECU phải cắt giảm lượng phun nhiên liệu (LTFT < -20%) nhưng hỗn hợp cháy ở nhánh 1 vẫn dư nhiên liệu.',
    'MEDIUM',
    '["Hao xăng bất thường", "Ống xả có mùi xăng sống hoặc khói đen", "Bugi bám muội than đen"]'::jsonb,
    '[{"cause": "Kim phun rò rỉ hoặc kẹt mở", "probability_pct": 35}, {"cause": "Cảm biến O2 / A/F báo sai trạng thái nghèo giả", "probability_pct": 30}, {"cause": "Áp suất nhiên liệu quá cao do lỗi van điều áp", "probability_pct": 20}, {"cause": "Lọc gió động cơ tắc bẩn nặng", "probability_pct": 15}]'::jsonb,
    '[{"step": 1, "action": "Kiểm tra lọc gió động cơ và đường ống nạp trước bướm ga.", "standard_spec": "Lọc gió sạch, không tắc nghẽn"}, {"step": 2, "action": "Đo áp suất nhiên liệu khi tắt máy để phát hiện tụt áp do rò kim phun.", "standard_spec": "Giữ áp tối thiểu 2.5 bar sau 10 phút tắt máy"}, {"step": 3, "action": "Kiểm tra van lọc hơi xăng EVAP có bị kẹt mở gây hút hơi xăng liên tục không.", "standard_spec": "Van đóng kín hoàn toàn khi chưa cấp điện kích hoạt"}]'::jsonb,
    '["Đồng hồ đo áp suất nhiên liệu", "Bơm chân không cầm tay", "Khẩu mở bugi"]'::jsonb
),
(
    'P0300', 'P', 'ECM',
    'Phát hiện bỏ máy ngẫu nhiên trên nhiều xi-lanh',
    'Cảm biến trục khuỷu (CKP) ghi nhận sự sụt giảm gia tốc góc quay không đều trên nhiều xi-lanh vượt ngưỡng quy định.',
    'CRITICAL',
    '["Động cơ rung giật mạnh, yếu công suất", "Đèn Check Engine nhấp nháy khi tăng tốc", "Nguy cơ hư hại bộ chuyển đổi xúc tác"]'::jsonb,
    '[{"cause": "Bugi mòn khe hở hoặc bô-bin đánh lửa yếu", "probability_pct": 38}, {"cause": "Hòa khí quá nghèo do rò rỉ chân không (đi kèm P0171)", "probability_pct": 32}, {"cause": "Áp suất nhiên liệu không ổn định hoặc kim phun bẩn", "probability_pct": 20}, {"cause": "Áp suất nén xi-lanh thấp hoặc sai lệch cam", "probability_pct": 10}]'::jsonb,
    '[{"step": 1, "action": "Ưu tiên xử lý các mã lỗi hòa khí (P0171/P0101) trước nếu cùng xuất hiện.", "standard_spec": "Fuel Trim tổng trong ngưỡng ±10%"}, {"step": 2, "action": "Tháo kiểm tra khe hở, màu sứ bugi và đo điện trở sơ/thứ cấp bô-bin.", "standard_spec": "Khe hở bugi 0.8–1.1 mm; không nứt sứ đánh lửa ra mass"}, {"step": 3, "action": "Thực hiện Active Test ngắt từng kim phun (Power Balance) để cô lập xi-lanh yếu.", "standard_spec": "Mỗi lần ngắt kim phun vòng tua sụt đồng đều 100–150 RPM"}, {"step": 4, "action": "Đo áp suất nén từng xi-lanh nếu phần đánh lửa và nhiên liệu đạt chuẩn.", "standard_spec": "10–13 bar, chênh lệch giữa các xi-lanh < 10%"}]'::jsonb,
    '["Bộ tuýp tháo bugi & thước lá", "Đồng hồ đo áp suất nén xi-lanh", "Đồng hồ VOM"]'::jsonb
),
(
    'P0301', 'P', 'ECM',
    'Phát hiện bỏ máy tại xi-lanh số 1',
    'ECU phát hiện sự suy giảm tốc độ quay trục khuỷu lặp lại tại chu kỳ nổ của xi-lanh số 1.',
    'HIGH',
    '["Máy rung giật theo nhịp đều", "Đèn MIL sáng hoặc nhấp nháy", "Tăng tốc kém"]'::jsonb,
    '[{"cause": "Hỏng bô-bin đánh lửa xi-lanh số 1", "probability_pct": 45}, {"cause": "Bugi xi-lanh số 1 hỏng hoặc nhiễm dầu", "probability_pct": 30}, {"cause": "Kim phun số 1 tắc hoặc hở mạch cuộn dây", "probability_pct": 15}, {"cause": "Mất áp suất nén xupap/xéc-măng xi-lanh 1", "probability_pct": 10}]'::jsonb,
    '[{"step": 1, "action": "Đổi chéo bô-bin xi-lanh 1 sang xi-lanh 2, xóa lỗi và kiểm tra mã lỗi có chuyển sang P0302 không.", "standard_spec": "Xác định nhanh lỗi thuộc bô-bin hay tại vị trí xi-lanh 1"}, {"step": 2, "action": "Đo điện trở cuộn dây kim phun số 1 và kiểm tra xung điều khiển từ ECU.", "standard_spec": "Điện trở kim phun 11–16 Ω (ở 20°C)"}, {"step": 3, "action": "Đo áp suất nén xi-lanh số 1 so với các xi-lanh còn lại.", "standard_spec": ">= 10.5 bar và chênh lệch < 10%"}]'::jsonb,
    '["Tuýp tháo bugi 16mm", "Đồng hồ VOM", "Đèn thử xung Noid light", "Đồng hồ đo nén"]'::jsonb
),
(
    'P0101', 'P', 'ECM',
    'Dải đo / Hiệu suất mạch cảm biến lưu lượng khí nạp (MAF)',
    'Giá trị lưu lượng khí nạp đo bởi cảm biến MAF sai lệch so với giá trị tính toán từ góc mở bướm ga (TPS) và vòng tua máy (RPM).',
    'MEDIUM',
    '["Xe yếu khi tăng tốc", "Chế độ không tải chập chờn", "Thường đi kèm lỗi P0171 hoặc P0172"]'::jsonb,
    '[{"cause": "Cảm biến MAF bám bụi dầu từ lọc gió bẩn", "probability_pct": 48}, {"cause": "Rách ống gió nối từ hộp lọc gió vào bướm ga", "probability_pct": 27}, {"cause": "Giắc cắm MAF lỏng, oxy hóa chân tiếp xúc", "probability_pct": 15}, {"cause": "Cảm biến MAF hỏng phần tử dây nhiệt", "probability_pct": 10}]'::jsonb,
    '[{"step": 1, "action": "Kiểm tra hộp lọc gió và ống nối cao su sau cảm biến MAF tìm vết nứt hoặc tuột cổ dê.", "standard_spec": "Đường ống kín tuyệt đối, lọc gió không ẩm dầu"}, {"step": 2, "action": "Kiểm tra nguồn cấp 12V/5V và mass tại giắc cảm biến MAF.", "standard_spec": "Nguồn cấp đạt chuẩn (12V hoặc 5V ±0.2V), sụt áp mass < 0.1V"}, {"step": 3, "action": "Vệ sinh cảm biến MAF và đối chiếu thông số Live Data ở 800 RPM và 2500 RPM.", "standard_spec": "800 RPM: 2.2–4.0 g/s; 2500 RPM không tải: 7.5–12.0 g/s"}]'::jsonb,
    '["Dung dịch vệ sinh MAF chuyên dụng", "Đồng hồ VOM", "Tô-vít mở cổ dê"]'::jsonb
),
(
    'P0118', 'P', 'ECM',
    'Mạch cảm biến nhiệt độ nước làm mát (ECT) tín hiệu cao',
    'Điện áp tín hiệu từ cảm biến nhiệt độ nước làm mát gửi về ECU vượt quá 4.9V (tương ứng nhiệt độ giả lập -40°C), dấu hiệu hở mạch hoặc đứt dây.',
    'HIGH',
    '["Quạt két nước chạy liên tục tốc độ cao ở chế độ dự phòng", "Khó khởi động khi máy nóng", "Kim đồng hồ nhiệt độ không lên"]'::jsonb,
    '[{"cause": "Tuột giắc hoặc đứt dây tín hiệu cảm biến ECT", "probability_pct": 50}, {"cause": "Cảm biến nhiệt điện trở NTC bị hở mạch bên trong", "probability_pct": 35}, {"cause": "Oxy hóa chân giắc cắm hoặc lỗi mass cảm biến ECU", "probability_pct": 15}]'::jsonb,
    '[{"step": 1, "action": "Kiểm tra giắc cắm và dây dẫn cảm biến ECT trên cổ nước làm mát.", "standard_spec": "Giắc cài chặt, dây không đứt gãy"}, {"step": 2, "action": "Đo điện áp tham chiếu 5V trên giắc khi rút cảm biến (bật khóa ON).", "standard_spec": "4.8V – 5.2V"}, {"step": 3, "action": "Đo điện trở trực tiếp hai chân cảm biến ECT ở trạng thái nguội và nóng.", "standard_spec": "20°C: 2.0–3.0 kΩ; 80°C: 0.25–0.40 kΩ"}]'::jsonb,
    '["Đồng hồ VOM", "Súng đo nhiệt độ hồng ngoại", "Sơ đồ mạch điện ECM"]'::jsonb
),
(
    'P0217', 'P', 'ECM',
    'Cảnh báo quá nhiệt động cơ (Nhiệt độ nước vượt ngưỡng an toàn)',
    'Nhiệt độ nước làm mát đo được vượt quá ngưỡng an toàn (> 108°C), tiềm ẩn nguy cơ cong vênh mặt máy hoặc thổi gioăng quy-lát.',
    'CRITICAL',
    '["Đèn cảnh báo nhiệt độ màu đỏ sáng", "Quạt làm mát chạy tối đa hoặc không quay", "Hơi nước bốc ra từ bình nước phụ"]'::jsonb,
    '[{"cause": "Quạt làm mát két nước hoặc rơ-le quạt không hoạt động", "probability_pct": 35}, {"cause": "Thiếu nước làm mát do rò rỉ két nước hoặc ống mềm", "probability_pct": 30}, {"cause": "Van hằng nhiệt kẹt đóng không cho nước qua két giải nhiệt", "probability_pct": 25}, {"cause": "Bơm nước hỏng cánh hoặc két nước tắc nghẽn", "probability_pct": 10}]'::jsonb,
    '[{"step": 1, "action": "Tắt máy để nguội hoàn toàn, kiểm tra mực nước làm mát và thử áp suất hệ thống tìm điểm rò.", "standard_spec": "Giữ áp suất 1.1 bar không tụt trong 5 phút"}, {"step": 2, "action": "Dùng Active Test kích hoạt quạt két nước ở trạng thái dừng xe an toàn.", "standard_spec": "Quạt quay mạnh, êm, dòng tiêu thụ 8–15A"}, {"step": 3, "action": "Kiểm tra chênh lệch nhiệt độ ống nước trên và dưới két để đánh giá van hằng nhiệt.", "standard_spec": "Van mở hoàn toàn tại 82–90°C, ống dưới nóng đều"}]'::jsonb,
    '["Bộ bơm thử áp suất két nước", "Súng đo nhiệt độ hồng ngoại", "Ampe kìm DC"]'::jsonb
),
(
    'P0128', 'P', 'ECM',
    'Nhiệt độ nước làm mát dưới mức điều chỉnh của van hằng nhiệt',
    'Động cơ vận hành đủ thời gian nhưng nhiệt độ nước làm mát không đạt ngưỡng làm việc chuẩn (thường < 75°C).',
    'LOW',
    '["Động cơ lâu nóng", "Mức tiêu hao nhiên liệu tăng nhẹ", "Sưởi cabin kém ấm"]'::jsonb,
    '[{"cause": "Van hằng nhiệt kẹt mở", "probability_pct": 70}, {"cause": "Cảm biến ECT sai lệch báo thấp hơn thực tế", "probability_pct": 20}, {"cause": "Quạt làm mát chạy sớm liên tục do lỗi rơ-le", "probability_pct": 10}]'::jsonb,
    '[{"step": 1, "action": "So sánh nhiệt độ ECT trên Live Data với súng đo nhiệt độ hồng ngoại tại cổ nước.", "standard_spec": "Sai lệch không quá ±3°C"}, {"step": 2, "action": "Kiểm tra ống nước ra két khi máy mới khởi động lạnh (nếu ấm sớm là van hằng nhiệt kẹt mở).", "standard_spec": "Ống dưới mát cho đến khi ECT đạt 82°C"}]'::jsonb,
    '["Súng đo nhiệt độ hồng ngoại", "Khay hứng nước làm mát"]'::jsonb
),
(
    'P0133', 'P', 'ECM',
    'Cảm biến oxy B1S1 phản hồi chậm',
    'Tốc độ chuyển đổi tín hiệu giàu/nghèo của cảm biến oxy nhánh 1 trước bầu xúc tác chậm hơn ngưỡng thiết kế.',
    'MEDIUM',
    '["Tăng tiêu thụ nhiên liệu", "Khí thải tăng nhẹ", "Đèn MIL sáng"]'::jsonb,
    '[{"cause": "Cảm biến O2 B1S1 lão hóa hoặc nhiễm bẩn chì/silicon", "probability_pct": 55}, {"cause": "Rò rỉ khí xả trước cảm biến O2", "probability_pct": 25}, {"cause": "Mạch sấy cảm biến O2 yếu", "probability_pct": 20}]'::jsonb,
    '[{"step": 1, "action": "Kiểm tra độ kín cổ góp xả và mặt bích trước bầu xúc tác.", "standard_spec": "Không có vết muội đen rò khí xả"}, {"step": 2, "action": "Theo dõi đồ thị điện áp cảm biến O2 ở 2000 RPM.", "standard_spec": "Tần số chuyển mạch >= 8 lần trong 10 giây giữa 0.1V và 0.85V"}]'::jsonb,
    '["Khẩu mở cảm biến O2 22mm", "Đồng hồ VOM"]'::jsonb
),
(
    'P0420', 'P', 'ECM',
    'Hiệu suất bộ chuyển đổi xúc tác dưới ngưỡng (Nhánh 1)',
    'Dạng sóng cảm biến O2 sau bầu xúc tác (B1S2) dao động gần giống cảm biến trước (B1S1), cho thấy khả năng lưu trữ oxy của bầu xúc tác suy giảm.',
    'MEDIUM',
    '["Đèn Check Engine sáng", "Mùi khí xả hăng hơn bình thường", "Khó đạt tiêu chuẩn khí thải đăng kiểm"]'::jsonb,
    '[{"cause": "Lõi gốm bộ chuyển đổi xúc tác bị lão hóa hoặc chảy do bỏ máy trước đó", "probability_pct": 60}, {"cause": "Rò rỉ khí xả gần cảm biến O2 B1S2", "probability_pct": 22}, {"cause": "Cảm biến O2 B1S2 sai lệch", "probability_pct": 18}]'::jsonb,
    '[{"step": 1, "action": "Đảm bảo không còn mã lỗi bỏ máy (P030x) hoặc hòa khí (P017x).", "standard_spec": "Hệ thống nhiên liệu hoạt động chuẩn"}, {"step": 2, "action": "Đo nhiệt độ đầu vào và đầu ra bầu xúc tác ở 2000 RPM.", "standard_spec": "Nhiệt độ đầu ra cao hơn đầu vào tối thiểu 30–50°C"}, {"step": 3, "action": "Quan sát tín hiệu O2 B1S2 trên Live Data khi máy đã nóng.", "standard_spec": "Ổn định quanh 0.6V – 0.75V, ít dao động"}]'::jsonb,
    '["Súng đo nhiệt độ hồng ngoại", "Thiết bị nội soi buồng xúc tác"]'::jsonb
),
(
    'P0442', 'P', 'ECM',
    'Phát hiện rò rỉ nhỏ hệ thống thu hồi hơi xăng (EVAP)',
    'ECU phát hiện sụt áp chân không nhỏ (tương đương lỗ hở ~1 mm) trong bình xăng hoặc đường ống hệ thống EVAP.',
    'LOW',
    '["Đèn MIL sáng", "Có thể thoảng mùi xăng quanh nắp bình nhiên liệu"]'::jsonb,
    '[{"cause": "Nắp bình xăng đóng không chặt hoặc gioăng cao su lão hóa", "probability_pct": 50}, {"cause": "Van lọc hơi xăng (EVAP Purge Valve) đóng không kín", "probability_pct": 30}, {"cause": "Nứt ống dẫn hơi xăng gần bầu lọc than hoạt tính", "probability_pct": 20}]'::jsonb,
    '[{"step": 1, "action": "Kiểm tra gioăng cao su nắp bình xăng và vặn chặt lại.", "standard_spec": "Gioăng không nứt, khớp khóa phát tiếng tạch rõ"}, {"step": 2, "action": "Dùng Active Test đóng/mở Van EVAP và kiểm tra độ kín bằng máy tạo khói áp thấp.", "standard_spec": "Không rò khói ở áp suất thử 13 inH2O"}]'::jsonb,
    '["Máy thử khói EVAP áp suất thấp", "Bơm chân không cầm tay"]'::jsonb
),
(
    'P0505', 'P', 'ECM',
    'Lỗi hệ thống điều khiển tốc độ không tải (Idle Control)',
    'Vòng tua không tải thực tế sai lệch quá ±200 RPM so với tốc độ mục tiêu của ECU trong thời gian dài.',
    'MEDIUM',
    '["Vòng tua không tải lên xuống thất thường (òa ga hoặc chết máy)", "Rung mạnh khi bật điều hòa"]'::jsonb,
    '[{"cause": "Cổ bướm ga điện tử bám cặn carbon dày", "probability_pct": 55}, {"cause": "Rò rỉ gió đường nạp sau bướm ga", "probability_pct": 25}, {"cause": "Mô-tơ bướm ga hoặc van ISC mòn kẹt", "probability_pct": 20}]'::jsonb,
    '[{"step": 1, "action": "Tháo vệ sinh cổ bướm ga bằng dung dịch vệ sinh chuyên dụng.", "standard_spec": "Cánh bướm sạch muội, đóng mở mượt"}, {"step": 2, "action": "Thực hiện quy trình học lại vị trí không tải (Idle Relearn) và kiểm tra góc mở TPS.", "standard_spec": "RPM ổn định 650–800 vòng/phút; góc mở bướm ga không tải 2–5%"}]'::jsonb,
    '["Dung dịch vệ sinh bướm ga", "Khăn không xơ", "Bộ dụng cụ tháo cổ hút"]'::jsonb
),
(
    'P0562', 'P', 'ECM',
    'Điện áp hệ thống điện thấp',
    'Điện áp nguồn cung cấp cho ECU giảm xuống dưới 10.5V khi động cơ đang hoạt động.',
    'HIGH',
    '["Đèn báo ắc quy sáng", "Đề nổ yếu, nhiều hệ thống điện tử báo lỗi phụ", "Đèn pha mờ"]'::jsonb,
    '[{"cause": "Máy phát điện (Alternator) yếu chổi than hoặc hỏng tiết chế IC", "probability_pct": 45}, {"cause": "Ắc quy 12V chai, sụt cell", "probability_pct": 35}, {"cause": "Cọc bình ắc quy lỏng, sunfat hóa hoặc đứt dây cu-roa máy phát", "probability_pct": 20}]'::jsonb,
    '[{"step": 1, "action": "Kiểm tra dây cu-roa máy phát, độ chặt cọc bình và dây mass thân máy.", "standard_spec": "Dây cu-roa đủ căng, sụt áp cọc dương/mass < 0.2V"}, {"step": 2, "action": "Đo điện áp ắc quy khi tắt máy và khi động cơ đang nổ bật đèn + điều hòa.", "standard_spec": "Tắt máy: 12.4–12.7V; Nổ máy có tải: 13.6–14.4V"}, {"step": 3, "action": "Đo dòng sạc và kiểm tra chỉ số CCA của ắc quy.", "standard_spec": "CCA thực tế >= 75% thông số định mức trên bình"}]'::jsonb,
    '["Máy kiểm tra ắc quy CCA", "Đồng hồ VOM", "Ampe kìm DC"]'::jsonb
),
(
    'P0627', 'P', 'ECM',
    'Hở mạch điều khiển bơm nhiên liệu A',
    'ECU phát hiện mạch điều khiển cuộn hút rơ-le bơm xăng hoặc mô-đun bơm xăng bị hở mạch.',
    'CRITICAL',
    '["Động cơ đề dai không nổ hoặc chết máy đột ngột", "Không nghe tiếng bơm xăng khi bật khóa ON"]'::jsonb,
    '[{"cause": "Hỏng rơ-le bơm xăng hoặc cháy cầu chì EFI/FUEL", "probability_pct": 45}, {"cause": "Đứt dây nguồn hoặc lỏng giắc bơm xăng dưới ghế sau", "probability_pct": 30}, {"cause": "Mô-tơ bơm xăng cháy chổi than", "probability_pct": 25}]'::jsonb,
    '[{"step": 1, "action": "Kiểm tra cầu chì bơm xăng và đổi thử rơ-le bơm xăng tương đương trong hộp cầu chì.", "standard_spec": "Cầu chì thông mạch, điện trở cuộn hút rơ-le 60–120 Ω"}, {"step": 2, "action": "Dùng Active Test kích hoạt rơ-le bơm xăng và đo nguồn 12V tại giắc bơm.", "standard_spec": "Có điện áp >= 11.8V tại giắc bơm khi kích hoạt"}]'::jsonb,
    '["Đồng hồ VOM", "Bút thử điện 12V", "Kìm rút cầu chì"]'::jsonb
),
(
    'P0700', 'P', 'TCM',
    'Yêu cầu bật đèn MIL từ hệ thống điều khiển hộp số tự động',
    'Hộp điều khiển hộp số (TCM) phát hiện lỗi nội bộ và gửi yêu cầu tới ECM bật đèn cảnh báo động cơ.',
    'HIGH',
    '["Hộp số chuyển số giật hoặc kẹt ở một cấp số (Limp Mode)", "Đèn MIL sáng"]'::jsonb,
    '[{"cause": "Lỗi van điện từ chuyển số (Shift Solenoid) trong thân van", "probability_pct": 45}, {"cause": "Dầu hộp số tự động (ATF) thiếu hoặc xuống cấp nặng", "probability_pct": 30}, {"cause": "Cảm biến tốc độ đầu vào/ra hộp số hỏng hoặc lỏng giắc", "probability_pct": 25}]'::jsonb,
    '[{"step": 1, "action": "Quét sâu mã lỗi chi tiết trực tiếp bên trong mô-đun TCM.", "standard_spec": "Xác định mã lỗi cụ thể (P07xx)"}, {"step": 2, "action": "Kiểm tra mức dầu và màu sắc dầu hộp số ATF ở nhiệt độ chuẩn.", "standard_spec": "Dầu đỏ trong, không có mùi khét hoặc mạt kim loại"}]'::jsonb,
    '["Cầu nâng ô tô", "Đồng hồ đo nhiệt độ dầu ATF", "Đồng hồ VOM"]'::jsonb
),
(
    'P0750', 'P', 'TCM',
    'Lỗi van điện từ chuyển số A (Shift Solenoid A)',
    'Mạch điều khiển hoặc hoạt động cơ khí của van điện từ chuyển số A không đáp ứng lệnh từ TCM.',
    'HIGH',
    '["Xe sang số giật mạnh hoặc không lên được số cao", "Tốc độ động cơ cao bất thường khi chạy nhanh"]'::jsonb,
    '[{"cause": "Cuộn dây van điện từ A đứt/chạm hoặc kẹt cơ khí do cặn dầu", "probability_pct": 55}, {"cause": "Đứt dây hoặc thấm dầu vào giắc hộp số", "probability_pct": 30}, {"cause": "Lỗi tầng công suất trong hộp TCM", "probability_pct": 15}]'::jsonb,
    '[{"step": 1, "action": "Kiểm tra giắc cắm hộp số tìm dấu hiệu thấm dầu hoặc oxy hóa.", "standard_spec": "Chân giắc sạch, khô ráo"}, {"step": 2, "action": "Đo điện trở cuộn dây van điện từ A tại giắc thân van.", "standard_spec": "11–15 Ω (tùy dòng hộp số), không chạm vỏ"}]'::jsonb,
    '["Đồng hồ VOM", "Sơ đồ chân giắc TCM"]'::jsonb
),
(
    'C0035', 'C', 'ABS/ESP',
    'Lỗi mạch cảm biến tốc độ bánh xe trước trái',
    'Hộp ABS/ESP không nhận được tín hiệu xung tốc độ hợp lệ từ cảm biến bánh xe trước bên trái.',
    'HIGH',
    '["Đèn cảnh báo ABS và cân bằng điện tử ESP sáng", "Mất tính năng chống bó cứng phanh khi phanh gấp"]'::jsonb,
    '[{"cause": "Đứt dây cảm biến ABS tại khu vực hốc bánh do đánh lái/đá văng", "probability_pct": 45}, {"cause": "Cảm biến tốc độ bánh xe hỏng hoặc đầu từ bám nhiều mạt sắt", "probability_pct": 35}, {"cause": "Vòng từ tính (bi moay-ơ) bị nứt hoặc lắp ngược", "probability_pct": 20}]'::jsonb,
    '[{"step": 1, "action": "Nâng xe kiểm tra dây dẫn và giắc cắm cảm biến ABS bánh trước trái.", "standard_spec": "Dây không đứt ngầm, giắc kín nước"}, {"step": 2, "action": "Tháo vệ sinh đầu cảm biến, đo điện trở/dòng điện cảm biến và so sánh tốc độ 4 bánh khi quay tay.", "standard_spec": "Tốc độ bánh trước trái đồng bộ với 3 bánh còn lại"}]'::jsonb,
    '["Kích nâng / cầu nâng", "Đồng hồ VOM", "Cờ-lê tháo cảm biến"]'::jsonb
),
(
    'C0200', 'C', 'ABS/ESP',
    'Tín hiệu cảm biến tốc độ bánh xe trước phải bất thường',
    'Tín hiệu tốc độ bánh trước phải bị nhiễu, gián đoạn hoặc chênh lệch bất thường so với tốc độ tham chiếu xe.',
    'MEDIUM',
    '["Đèn ABS sáng chập chờn khi đi qua đường xóc", "Hệ thống ABS kích hoạt nhầm ở tốc độ thấp"]'::jsonb,
    '[{"cause": "Khe hở đầu cảm biến và vòng răng ABS quá lớn hoặc rơ bi bánh", "probability_pct": 45}, {"cause": "Cảm biến tốc độ bánh trước phải suy yếu tín hiệu", "probability_pct": 35}, {"cause": "Tiếp xúc giắc nối kém", "probability_pct": 20}]'::jsonb,
    '[{"step": 1, "action": "Lắc kiểm tra độ rơ bi moay-ơ bánh trước phải và vệ sinh vòng răng cảm biến.", "standard_spec": "Không có độ rơ dọc trục, vòng răng nguyên vẹn"}, {"step": 2, "action": "Đo dạng sóng xung cảm biến bằng máy hiện sóng hoặc theo dõi Live Data 4 bánh.", "standard_spec": "Xung đều biên độ, không mất xung"}]'::jsonb,
    '["Máy hiện sóng (Oscilloscope)", "Đồng hồ VOM"]'::jsonb
),
(
    'B0001', 'B', 'SRS',
    'Lỗi mạch ngòi nổ túi khí người lái tầng 1',
    'Hộp điều khiển túi khí (SRS) phát hiện điện trở mạch túi khí vô-lăng tầng 1 vượt ngoài giới hạn an toàn (hở mạch hoặc ngắn mạch).',
    'CRITICAL',
    '["Đèn cảnh báo túi khí (SRS) màu đỏ sáng liên tục", "Túi khí người lái có thể không bung khi va chạm"]'::jsonb,
    '[{"cause": "Đứt cáp còi (Clock Spring) trong trục vô-lăng", "probability_pct": 60}, {"cause": "Lỏng giắc cắm màu vàng dưới vô-lăng", "probability_pct": 25}, {"cause": "Lỗi cụm túi khí vô-lăng hoặc hộp SRS", "probability_pct": 15}]'::jsonb,
    '[{"step": 1, "action": "CẢNH BÁO AN TOÀN: Ngắt cọc âm ắc quy và chờ tối thiểu 3 phút trước khi chạm vào mạch SRS.", "standard_spec": "Tụ dự phòng SRS đã xả hết điện"}, {"step": 2, "action": "Kiểm tra thông mạch dây cáp còi (Clock Spring) khi xoay vô-lăng.", "standard_spec": "Điện trở dây cáp còi < 1 Ω, không gián đoạn khi xoay"}, {"step": 3, "action": "Dùng điện trở giả lập chuyên dụng (2.2 Ω) thay thế thử để xác định lỗi thuộc cáp còi hay túi khí.", "standard_spec": "Đọc Live Data điện trở SRS nằm trong dải 1.8 – 3.0 Ω"}]'::jsonb,
    '["Điện trở giả lập túi khí 2.2 Ω", "Bộ tháo vô-lăng", "Cờ-lê tháo cọc bình 10mm"]'::jsonb
),
(
    'B1342', 'B', 'BCM',
    'Lỗi nội bộ bộ điều khiển thân xe (BCM)',
    'Mô-đun điều khiển thân xe (BCM) ghi nhận lỗi kiểm tra bộ nhớ EEPROM hoặc lỗi nguồn nuôi bên trong.',
    'MEDIUM',
    '["Đèn nội thất, khóa cửa trung tâm hoặc gạt mưa hoạt động chập chờn", "Cảnh báo hệ thống điện thân xe"]'::jsonb,
    '[{"cause": "Sụt áp ắc quy kéo dài gây treo hoặc lỗi dữ liệu BCM", "probability_pct": 45}, {"cause": "Nước mưa thấm vào hộp BCM gây oxy hóa bo mạch", "probability_pct": 35}, {"cause": "Hỏng phần cứng bộ nhớ bên trong BCM", "probability_pct": 20}]'::jsonb,
    '[{"step": 1, "action": "Kiểm tra nguồn 12V và mass cấp cho hộp BCM, kiểm tra dấu hiệu ẩm nước.", "standard_spec": "Nguồn cấp ổn định 12.2–14.2V, chân giắc không mốc xanh"}, {"step": 2, "action": "Xóa lỗi, cập nhật lại cấu hình hoặc thay thế hộp BCM nếu mã lỗi tái xuất hiện ngay lập tức.", "standard_spec": "Không còn mã lỗi nội bộ sau chu trình khóa điện OFF/ON"}]'::jsonb,
    '["Đồng hồ VOM", "Dung dịch vệ sinh mạch điện tử"]'::jsonb
),
(
    'U0100', 'U', 'CAN_BUS',
    'Mất kết nối mạng CAN với hộp điều khiển động cơ (ECM/PCM)',
    'Các mô-đun khác (TCM, ABS, đồng hồ táp-lô) không nhận được gói tin định kỳ từ ECM trên đường truyền CAN tốc độ cao.',
    'CRITICAL',
    '["Xe không khởi động được hoặc đèn táp-lô báo hàng loạt lỗi", "Đồng hồ vòng tua về 0", "Máy chẩn đoán khó truy cập ECM"]'::jsonb,
    '[{"cause": "Mất nguồn cấp chính hoặc mất mass hộp ECM (cháy rơ-le chính EFI)", "probability_pct": 45}, {"cause": "Đứt hoặc chập dây đường truyền CAN-H / CAN-L", "probability_pct": 35}, {"cause": "Lỗi bộ thu phát CAN bên trong hộp ECM", "probability_pct": 20}]'::jsonb,
    '[{"step": 1, "action": "Ngắt ắc quy và đo điện trở đầu cuối giữa chân 6 (CAN-H) và chân 14 (CAN-L) trên giắc OBD-II.", "standard_spec": "Xấp xỉ 60 Ω (hai điện trở 120 Ω mắc song song)"}, {"step": 2, "action": "Bật khóa ON, đo điện áp đường CAN-H và CAN-L so với mass.", "standard_spec": "CAN-H: ~2.6–2.8V; CAN-L: ~2.2–2.4V; Tổng ~5.0V"}, {"step": 3, "action": "Kiểm tra cầu chì chính, rơ-le nguồn ECM và dây mass chân hộp.", "standard_spec": "Đủ nguồn +B/IG và mass < 0.1V tại giắc ECM"}]'::jsonb,
    '["Đồng hồ VOM", "Máy hiện sóng 2 kênh", "Sơ đồ mạng CAN toàn xe"]'::jsonb
),
(
    'U0121', 'U', 'CAN_BUS',
    'Mất kết nối mạng CAN với mô-đun phanh ABS',
    'ECM và bảng đồng hồ bị gián đoạn truyền thông CAN với bộ điều khiển hệ thống chống bó cứng phanh ABS.',
    'HIGH',
    '["Đèn ABS, ESP và phanh tay cùng sáng", "Đồng hồ tốc độ có thể không hoạt động"]'::jsonb,
    '[{"cause": "Cháy cầu chì nguồn hộp ABS hoặc lỏng giắc khoang máy", "probability_pct": 45}, {"cause": "Hở mạch nhánh dây CAN vào hộp ABS", "probability_pct": 35}, {"cause": "Hỏng mạch điện tử bên trong cụm bơm ABS", "probability_pct": 20}]'::jsonb,
    '[{"step": 1, "action": "Kiểm tra các cầu chì nguồn hộp ABS trong hộp cầu chì khoang động cơ.", "standard_spec": "Cầu chì thông mạch, không cháy"}, {"step": 2, "action": "Rút giắc cụm ABS kiểm tra ẩm mốc và đo thông mạch dây CAN-H/CAN-L về giắc nối chung.", "standard_spec": "Điện trở dây dẫn < 1 Ω, không chạm mass"}]'::jsonb,
    '["Đồng hồ VOM", "Sơ đồ mạch mạng CAN"]'::jsonb
)
ON CONFLICT (code) DO NOTHING;

-- 3. Phiên quét chẩn đoán mẫu kèm Freeze-Frame JSONB
INSERT INTO diagnostic_sessions (
    id, vehicle_id, adapter_mode, protocol, active_dtcs, freeze_frames, ai_analysis, scanned_at
) VALUES (
    1,
    1,
    'SIMULATOR',
    'ISO 15765-4 CAN (11/500)',
    '["P0171", "P0300", "P0101"]'::jsonb,
    '{
        "P0171": {"rpm": 780, "coolant_temp_c": 91.0, "maf_gs": 2.05, "stft_pct": 14.8, "ltft_pct": 18.6, "o2_voltage_v": 0.14, "battery_voltage_v": 13.8, "throttle_pos_pct": 3.5, "vehicle_speed_kmh": 0},
        "P0300": {"rpm": 1450, "coolant_temp_c": 92.5, "maf_gs": 4.90, "stft_pct": 15.2, "ltft_pct": 18.9, "o2_voltage_v": 0.18, "battery_voltage_v": 13.7, "throttle_pos_pct": 11.2, "vehicle_speed_kmh": 28},
        "P0101": {"rpm": 1820, "coolant_temp_c": 90.0, "maf_gs": 3.10, "stft_pct": 12.1, "ltft_pct": 17.4, "o2_voltage_v": 0.21, "battery_voltage_v": 13.9, "throttle_pos_pct": 16.0, "vehicle_speed_kmh": 35}
    }'::jsonb,
    '{
        "source": "FALLBACK_MOCK",
        "correlation_summary": "Cụm lỗi P0171 + P0300 + P0101 có liên hệ chặt trên đường khí nạp; nên kiểm tra rò rỉ chân không sau MAF và vệ sinh cảm biến MAF trước khi thay bugi/bô-bin."
    }'::jsonb,
    date_trunc('hour', NOW()) - INTERVAL '15 minutes'
)
ON CONFLICT (id) DO NOTHING;

-- 4. Lịch sử bảo dưỡng định kỳ (8 bản ghi cho 2 xe)
INSERT INTO maintenance_records (
    id, vehicle_id, system_name, service_item, service_km, recommended_interval_km, serviced_at, notes
) VALUES
    (1, 1, 'ENGINE',     'Thay dầu động cơ 5W-30 & lọc dầu',                     60000, 10000, date_trunc('day', NOW()) - INTERVAL '95 days',  'Thay tại cấp bảo dưỡng 60.000 km'),
    (2, 1, 'FUEL',       'Vệ sinh kim phun & thay lọc nhiên liệu',               40000, 40000, date_trunc('day', NOW()) - INTERVAL '320 days', 'Sắp đến kỳ vệ sinh hệ thống nhiên liệu'),
    (3, 1, 'COOLING',    'Thay nước làm mát SLLC & kiểm tra van hằng nhiệt',     40000, 40000, date_trunc('day', NOW()) - INTERVAL '320 days', 'Cần kiểm tra lại áp suất nắp két nước'),
    (4, 1, 'ELECTRICAL', 'Thay bình ắc quy 12V 60Ah',                            32000, 45000, date_trunc('day', NOW()) - INTERVAL '480 days', 'Điện áp khởi động còn ổn định'),
    (5, 2, 'ENGINE',     'Thay dầu động cơ 0W-20 & lọc dầu',                     40000, 10000, date_trunc('day', NOW()) - INTERVAL '45 days',  'Bảo dưỡng định kỳ chính hãng'),
    (6, 2, 'FUEL',       'Vệ sinh cổ hút & thay lọc gió động cơ',                35000, 20000, date_trunc('day', NOW()) - INTERVAL '110 days', 'Bình thường'),
    (7, 2, 'COOLING',    'Kiểm tra hệ thống làm mát Turbo & nước làm mát',       40000, 40000, date_trunc('day', NOW()) - INTERVAL '45 days',  'Nhiệt độ làm việc ổn định'),
    (8, 2, 'ELECTRICAL', 'Kiểm tra bình ắc quy & máy phát điện',                 40000, 40000, date_trunc('day', NOW()) - INTERVAL '45 days',  'Chỉ số CCA đạt 92%')
ON CONFLICT (id) DO NOTHING;

-- 5. Chuỗi thời gian cảm biến lịch sử (45 điểm: 30 điểm cho xe 1, 15 điểm cho xe 2)
-- Dùng mốc date_trunc('hour', NOW()) để đảm bảo khóa (id, recorded_at) idempotent khi chạy lại trong cùng giờ
INSERT INTO telemetry_samples (
    id, recorded_at, vehicle_id, rpm, coolant_temp_c, maf_gs,
    stft_pct, ltft_pct, o2_voltage_v, battery_voltage_v, throttle_pos_pct, vehicle_speed_kmh, alerts
) VALUES
    (1,  date_trunc('hour', NOW()) - INTERVAL '60 minutes', 1, 780.0,  88.5, 2.60,  4.5, 10.2, 0.25, 13.80, 3.8, 0.0, '[]'::jsonb),
    (2,  date_trunc('hour', NOW()) - INTERVAL '58 minutes', 1, 825.0,  88.8, 2.80,  4.8, 10.4, 0.36, 13.78, 4.7, 0.0, '[]'::jsonb),
    (3,  date_trunc('hour', NOW()) - INTERVAL '56 minutes', 1, 870.0,  89.0, 3.00,  5.1, 10.6, 0.47, 13.76, 5.6, 0.0, '[]'::jsonb),
    (4,  date_trunc('hour', NOW()) - INTERVAL '54 minutes', 1, 915.0,  89.3, 3.20,  5.4, 10.8, 0.58, 13.74, 6.5, 0.0, '[]'::jsonb),
    (5,  date_trunc('hour', NOW()) - INTERVAL '52 minutes', 1, 960.0,  89.5, 2.60,  5.7, 11.0, 0.69, 13.72, 7.4, 0.0, '[]'::jsonb),
    (6,  date_trunc('hour', NOW()) - INTERVAL '50 minutes', 1, 780.0,  89.8, 2.80,  6.0, 11.2, 0.80, 13.70, 3.8, 0.0, '[]'::jsonb),
    (7,  date_trunc('hour', NOW()) - INTERVAL '48 minutes', 1, 825.0,  90.0, 3.00,  6.3, 11.4, 0.25, 13.68, 4.7, 0.0, '[]'::jsonb),
    (8,  date_trunc('hour', NOW()) - INTERVAL '46 minutes', 1, 870.0,  90.3, 3.20,  6.6, 11.6, 0.36, 13.66, 5.6, 0.0, '[]'::jsonb),
    (9,  date_trunc('hour', NOW()) - INTERVAL '44 minutes', 1, 915.0,  90.5, 2.60,  6.9, 11.8, 0.47, 13.64, 6.5, 0.0, '[]'::jsonb),
    (10, date_trunc('hour', NOW()) - INTERVAL '42 minutes', 1, 960.0,  90.8, 2.80,  7.2, 12.0, 0.58, 13.62, 7.4, 0.0, '[]'::jsonb),
    (11, date_trunc('hour', NOW()) - INTERVAL '40 minutes', 1, 780.0,  91.0, 3.00,  7.5, 12.2, 0.69, 13.60, 3.8, 0.0, '[{"sensor": "ltft_pct", "severity": "WARNING", "message": "LTFT cao bất thường (> 12%)", "value": 12.2, "threshold": "±12%"}]'::jsonb),
    (12, date_trunc('hour', NOW()) - INTERVAL '38 minutes', 1, 825.0,  91.3, 3.20,  7.8, 12.4, 0.80, 13.58, 4.7, 0.0, '[{"sensor": "ltft_pct", "severity": "WARNING", "message": "LTFT cao bất thường (> 12%)", "value": 12.4, "threshold": "±12%"}]'::jsonb),
    (13, date_trunc('hour', NOW()) - INTERVAL '36 minutes', 1, 870.0,  91.5, 2.60,  8.1, 12.6, 0.25, 13.56, 5.6, 0.0, '[{"sensor": "ltft_pct", "severity": "WARNING", "message": "LTFT cao bất thường (> 12%)", "value": 12.6, "threshold": "±12%"}]'::jsonb),
    (14, date_trunc('hour', NOW()) - INTERVAL '34 minutes', 1, 915.0,  91.8, 2.80,  8.4, 12.8, 0.36, 13.54, 6.5, 0.0, '[{"sensor": "ltft_pct", "severity": "WARNING", "message": "LTFT cao bất thường (> 12%)", "value": 12.8, "threshold": "±12%"}]'::jsonb),
    (15, date_trunc('hour', NOW()) - INTERVAL '32 minutes', 1, 960.0,  92.0, 3.00,  8.7, 13.0, 0.47, 13.52, 7.4, 0.0, '[{"sensor": "ltft_pct", "severity": "WARNING", "message": "LTFT cao bất thường (> 12%)", "value": 13.0, "threshold": "±12%"}]'::jsonb),
    (16, date_trunc('hour', NOW()) - INTERVAL '30 minutes', 1, 780.0,  92.3, 3.20,  9.0, 13.2, 0.58, 13.50, 3.8, 0.0, '[{"sensor": "ltft_pct", "severity": "WARNING", "message": "LTFT cao bất thường (> 12%)", "value": 13.2, "threshold": "±12%"}]'::jsonb),
    (17, date_trunc('hour', NOW()) - INTERVAL '28 minutes', 1, 825.0,  92.5, 2.60,  9.3, 13.4, 0.69, 13.48, 4.7, 0.0, '[{"sensor": "ltft_pct", "severity": "WARNING", "message": "LTFT cao bất thường (> 12%)", "value": 13.4, "threshold": "±12%"}]'::jsonb),
    (18, date_trunc('hour', NOW()) - INTERVAL '26 minutes', 1, 870.0,  92.8, 2.80,  9.6, 13.6, 0.80, 13.46, 5.6, 0.0, '[{"sensor": "ltft_pct", "severity": "WARNING", "message": "LTFT cao bất thường (> 12%)", "value": 13.6, "threshold": "±12%"}]'::jsonb),
    (19, date_trunc('hour', NOW()) - INTERVAL '24 minutes', 1, 915.0,  93.0, 3.00,  9.9, 13.8, 0.25, 13.44, 6.5, 0.0, '[{"sensor": "ltft_pct", "severity": "WARNING", "message": "LTFT cao bất thường (> 12%)", "value": 13.8, "threshold": "±12%"}]'::jsonb),
    (20, date_trunc('hour', NOW()) - INTERVAL '22 minutes', 1, 960.0,  93.3, 3.20, 10.2, 14.0, 0.36, 13.42, 7.4, 0.0, '[{"sensor": "ltft_pct", "severity": "WARNING", "message": "LTFT cao bất thường (> 12%)", "value": 14.0, "threshold": "±12%"}]'::jsonb),
    (21, date_trunc('hour', NOW()) - INTERVAL '20 minutes', 1, 780.0,  93.5, 2.60, 10.5, 14.2, 0.47, 13.40, 3.8, 0.0, '[{"sensor": "ltft_pct", "severity": "WARNING", "message": "LTFT cao bất thường (> 12%)", "value": 14.2, "threshold": "±12%"}]'::jsonb),
    (22, date_trunc('hour', NOW()) - INTERVAL '18 minutes', 1, 825.0,  93.8, 2.80, 10.8, 14.4, 0.58, 13.38, 4.7, 0.0, '[{"sensor": "ltft_pct", "severity": "WARNING", "message": "LTFT cao bất thường (> 12%)", "value": 14.4, "threshold": "±12%"}]'::jsonb),
    (23, date_trunc('hour', NOW()) - INTERVAL '16 minutes', 1, 870.0,  94.0, 3.00, 11.1, 14.6, 0.69, 13.36, 5.6, 0.0, '[{"sensor": "ltft_pct", "severity": "WARNING", "message": "LTFT cao bất thường (> 12%)", "value": 14.6, "threshold": "±12%"}]'::jsonb),
    (24, date_trunc('hour', NOW()) - INTERVAL '14 minutes', 1, 915.0,  94.3, 3.20, 11.4, 14.8, 0.80, 13.34, 6.5, 0.0, '[{"sensor": "ltft_pct", "severity": "WARNING", "message": "LTFT cao bất thường (> 12%)", "value": 14.8, "threshold": "±12%"}]'::jsonb),
    (25, date_trunc('hour', NOW()) - INTERVAL '12 minutes', 1, 960.0,  94.5, 2.60, 11.7, 15.0, 0.25, 13.32, 7.4, 0.0, '[{"sensor": "ltft_pct", "severity": "WARNING", "message": "LTFT cao bất thường (> 12%)", "value": 15.0, "threshold": "±12%"}]'::jsonb),
    (26, date_trunc('hour', NOW()) - INTERVAL '10 minutes', 1, 780.0,  94.8, 2.80, 12.0, 15.2, 0.36, 13.30, 3.8, 0.0, '[{"sensor": "ltft_pct", "severity": "WARNING", "message": "LTFT cao bất thường (> 12%)", "value": 15.2, "threshold": "±12%"}]'::jsonb),
    (27, date_trunc('hour', NOW()) - INTERVAL '8 minutes',  1, 825.0,  95.0, 3.00, 12.3, 15.4, 0.47, 13.28, 4.7, 0.0, '[{"sensor": "ltft_pct", "severity": "WARNING", "message": "LTFT cao bất thường (> 12%)", "value": 15.4, "threshold": "±12%"}]'::jsonb),
    (28, date_trunc('hour', NOW()) - INTERVAL '6 minutes',  1, 870.0,  95.3, 3.20, 12.6, 15.6, 0.58, 13.26, 5.6, 0.0, '[{"sensor": "ltft_pct", "severity": "WARNING", "message": "LTFT cao bất thường (> 12%)", "value": 15.6, "threshold": "±12%"}]'::jsonb),
    (29, date_trunc('hour', NOW()) - INTERVAL '4 minutes',  1, 915.0,  95.5, 2.60, 12.9, 15.8, 0.69, 13.24, 6.5, 0.0, '[{"sensor": "ltft_pct", "severity": "WARNING", "message": "LTFT cao bất thường (> 12%)", "value": 15.8, "threshold": "±12%"}]'::jsonb),
    (30, date_trunc('hour', NOW()) - INTERVAL '2 minutes',  1, 960.0,  95.8, 2.80, 13.2, 16.0, 0.80, 13.22, 7.4, 0.0, '[{"sensor": "ltft_pct", "severity": "WARNING", "message": "LTFT cao bất thường (> 12%)", "value": 16.0, "threshold": "±12%"}]'::jsonb),
    (31, date_trunc('hour', NOW()) - INTERVAL '45 minutes', 2, 740.0,  86.0, 2.30,  1.2,  2.4, 0.35, 14.00, 3.2, 0.0, '[]'::jsonb),
    (32, date_trunc('hour', NOW()) - INTERVAL '42 minutes', 2, 770.0,  87.1, 2.45,  1.7,  2.7, 0.45, 13.95, 3.7, 0.0, '[]'::jsonb),
    (33, date_trunc('hour', NOW()) - INTERVAL '39 minutes', 2, 800.0,  88.2, 2.60,  2.2,  3.0, 0.55, 13.90, 4.2, 0.0, '[]'::jsonb),
    (34, date_trunc('hour', NOW()) - INTERVAL '36 minutes', 2, 830.0,  86.0, 2.30,  2.7,  2.4, 0.65, 14.00, 3.2, 0.0, '[]'::jsonb),
    (35, date_trunc('hour', NOW()) - INTERVAL '33 minutes', 2, 740.0,  87.1, 2.45,  1.2,  2.7, 0.75, 13.95, 3.7, 0.0, '[]'::jsonb),
    (36, date_trunc('hour', NOW()) - INTERVAL '30 minutes', 2, 770.0,  88.2, 2.60,  1.7,  3.0, 0.35, 13.90, 4.2, 0.0, '[]'::jsonb),
    (37, date_trunc('hour', NOW()) - INTERVAL '27 minutes', 2, 800.0,  86.0, 2.30,  2.2,  2.4, 0.45, 14.00, 3.2, 0.0, '[]'::jsonb),
    (38, date_trunc('hour', NOW()) - INTERVAL '24 minutes', 2, 830.0,  87.1, 2.45,  2.7,  2.7, 0.55, 13.95, 3.7, 0.0, '[]'::jsonb),
    (39, date_trunc('hour', NOW()) - INTERVAL '21 minutes', 2, 740.0,  88.2, 2.60,  1.2,  3.0, 0.65, 13.90, 4.2, 0.0, '[]'::jsonb),
    (40, date_trunc('hour', NOW()) - INTERVAL '18 minutes', 2, 770.0,  86.0, 2.30,  1.7,  2.4, 0.75, 14.00, 3.2, 0.0, '[]'::jsonb),
    (41, date_trunc('hour', NOW()) - INTERVAL '15 minutes', 2, 800.0,  87.1, 2.45,  2.2,  2.7, 0.35, 13.95, 3.7, 0.0, '[]'::jsonb),
    (42, date_trunc('hour', NOW()) - INTERVAL '12 minutes', 2, 830.0,  88.2, 2.60,  2.7,  3.0, 0.45, 13.90, 4.2, 0.0, '[]'::jsonb),
    (43, date_trunc('hour', NOW()) - INTERVAL '9 minutes',  2, 740.0,  86.0, 2.30,  1.2,  2.4, 0.55, 14.00, 3.2, 0.0, '[]'::jsonb),
    (44, date_trunc('hour', NOW()) - INTERVAL '6 minutes',  2, 770.0,  87.1, 2.45,  1.7,  2.7, 0.65, 13.95, 3.7, 0.0, '[]'::jsonb),
    (45, date_trunc('hour', NOW()) - INTERVAL '3 minutes',  2, 800.0,  88.2, 2.60,  2.2,  3.0, 0.75, 13.90, 4.2, 0.0, '[]'::jsonb)
ON CONFLICT (id, recorded_at) DO NOTHING;

-- 6. Đồng bộ các bộ đếm sequence để các lệnh INSERT mới từ Backend không bị trùng ID
SELECT setval('vehicles_id_seq', GREATEST((SELECT COALESCE(MAX(id), 1) FROM vehicles), 2));
SELECT setval('diagnostic_sessions_id_seq', GREATEST((SELECT COALESCE(MAX(id), 1) FROM diagnostic_sessions), 1));
SELECT setval('maintenance_records_id_seq', GREATEST((SELECT COALESCE(MAX(id), 1) FROM maintenance_records), 8));
SELECT setval('telemetry_samples_id_seq', GREATEST((SELECT COALESCE(MAX(id), 1) FROM telemetry_samples), 45));