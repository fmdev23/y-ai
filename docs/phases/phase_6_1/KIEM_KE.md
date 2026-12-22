# Phase 6.1 · Bản phát hành và kiểm kê nội bộ

> **Lưu trữ Phase 6.1.** Các lệnh đóng gói và chạy ngoài workspace bên dưới chỉ mô tả thí nghiệm trước đây. Phase 6.2 chỉ dùng `python app.py` tại `D:\NCTU\AI\medical_expert_system` theo [README hiện hành](../../../README.md).

**Đạt cổng kỹ thuật cho demo 6.1.2.** Dùng [gói ZIP](../../../dist/YAI-demo/Y-AI-6.1.2.zip) và [kịch bản 7 phiên](DEMO.md). Bản trình diễn chạy cục bộ, tắt cloud và mô hình bệnh, không yêu cầu dữ liệu nghiên cứu. Kết quả ML dùng để thuyết trình nằm trong [bảng thực nghiệm riêng](THUC_NGHIEM.md). Không dùng bản demo để chẩn đoán lâm sàng.

## Phạm vi và bảo toàn

Mốc main d4c91a4331aeb4d3cd1726e99d69354fb352d1dc. [Nghiệm thu 6.0](../phase_6_0/NGHIEM_THU.md) tách các vòng trước và sau sửa. 5 mô-đun xử lý có thay đổi ở 6.0. Phase 6.1 giữ vị trí entry point, SQLite, tài nguyên web và kiểm thử do có phụ thuộc đường dẫn. Đã cập nhật [sơ đồ và ranh giới trách nhiệm](../../architecture/PROJECT_STRUCTURE.md), tập trung tài liệu, fixture và công cụ đóng gói theo cấu trúc hiện có. Không di chuyển hàng loạt vào src. Diff tracked cho hai giai đoạn gồm 6 tệp, 107 dòng thêm, 5 dòng bỏ. Tệp mới gồm hai thư mục báo cáo, tests/fixtures/phase_6_0, tests/check_release.py, tests/test_release_readiness.py, tests/test_package_demo.py và scripts/package_demo.py. Không stage, commit, push, xóa lịch sử hoặc huấn luyện.

- [21 tài sản](bao_toan.csv) khớp SHA-256 đầu và cuối. [Kiểm kê từng tệp](../../../artifacts/phase6/20261221-0010/evidence/inventory612.csv) và [thống kê byte](../../../artifacts/phase6/20261221-0010/evidence/inventory-summary612.json) là ảnh chụp thư mục làm việc tại lần chạy. Loại Git internals và chính các tệp đầu ra tổng hợp. Git tracked, untracked và ignored được phân biệt bằng git ls-files. Owner là nhóm chịu trách nhiệm chức năng. Đích trùng nguồn nghĩa là giữ nguyên. Đích thuộc dist là bản phân phối, không di chuyển bản gốc.
- Băm thêm tệp kiểm thử, runtime, dữ liệu, checkpoint, manifest, giấy phép, holdout, tài liệu và bằng chứng chọn lọc. Không băm toàn bộ workspace. Với tệp bí mật, DB, log và cache không cần thiết, chỉ lưu metadata. Không đọc nội dung .env. Chưa tạo gói phân phối nghiên cứu. Giữ dữ liệu nội bộ tại chỗ và xác minh quyền sử dụng từng nguồn trước khi chia sẻ.
- [Đồ thị tham chiếu theo dòng](../../../artifacts/phase6/20261221-0010/evidence/dependencies612.csv) lấy import bằng AST và tìm dấu hiệu nạp động, subprocess, SQLite, joblib, template, static, manifest và script. Đây là phân tích tĩnh có thể thiếu đường dẫn tính lúc chạy. Không dùng ô trống để kết luận tệp thừa. Giữ mọi mục unresolved.
- [Danh sách đề xuất](../../../artifacts/phase6/20261221-0010/evidence/cleanup612.csv) chỉ chọn bytecode có mã nguồn tạo lại và không tìm thấy tham chiếu trực tiếp. Chưa xóa. Giữ log, kết quả thử trung gian và cả hai bản ứng viên trước vì có giá trị truy lỗi. Không dùng 6.1.0 hay 6.1.1 để bảo vệ.

## Tái lập

Windows x64, Python 3.14.3. Trong thư mục gốc chạy các lệnh sau bằng PowerShell. Đường dẫn đầu ra kiểm thử phải mới. Máy QA có Chrome và Playwright hiện hữu. Thư viện trình duyệt không phải phụ thuộc của gói trình diễn.

```powershell
$p = ".\.venv\Scripts\python.exe"
$env:PYTHONUTF8 = "1"
$env:YAI_BROWSER_HEADLESS = "1"
$env:YAI_PLAYWRIGHT_PATH = (Resolve-Path "artifacts/phase5_2/browser-driver/node_modules/playwright").Path
& $p -B -m unittest discover -v
& $p -B -m tests.test_release_readiness -v
& $p -B -m tests.check_release ("artifacts/phase6/recheck-" + (Get-Date -Format yyyyMMdd-HHmmss))
& $p -B -m scripts.package_demo 6.1.2 --verify
Get-FileHash dist/YAI-demo/Y-AI-6.1.2.zip -Algorithm SHA256
```

Để tạo thư mục demo mới, dùng phiên bản chưa tồn tại thay cho 6.1.3 nếu cần. Lệnh build tạo thư mục. ZIP chỉ lấy nội dung đã kiểm tra trong thư mục đó, kể cả manifest. Không nén lại thư mục đã chạy ứng dụng và có DB hoặc môi trường ảo.

```powershell
& $p -B -m scripts.package_demo 6.1.3 --dry-run
& $p -B -m scripts.package_demo 6.1.3 --build
& $p -B -m scripts.package_demo 6.1.3 --verify
```

[Manifest](../../../dist/YAI-demo/6.1.2/manifest.json) liệt kê 37 tệp kèm SHA-256. Tính cả manifest là 38 tệp, ZIP 199.233 byte, SHA-256 `5050a92890c79f0aa0e3638c2f375e39a854e96926dc4b1ab3bf64206a7f1039`. Gói không có DB, .git, .env, venv, log, dữ liệu thô hay checkpoint. Bản 6.1.0 thiếu metadata DDXPlus nên hai test kiểm tra nguồn model lỗi. Bản 6.1.1 thêm manifest công khai nhưng còn thiếu chỉ mục bốn URL MedlinePlus. Legacy giảm hai lượt ở d07 và e09. Bản 6.1.2 đóng gói đúng chỉ mục đã khóa hash, giữ nguyên nhãn chấm và [kiểm tra liên kết hiển thị](../../../artifacts/phase6/20261221-0010/browser/links612/links.json).

### Chạy ngoài workspace

Giải nén vào thư mục sạch. Có thể chạy start.cmd để tạo venv tại chỗ nếu có py launcher và mạng cài thư viện lần đầu. Để chủ động chuẩn bị venv riêng, chạy từ thư mục chứa app.py đã giải nén, dùng đường dẫn venv mới. Sau cài đặt không cần mạng cho hội thoại. Muốn mở tài liệu nguồn bên ngoài cần kết nối.

```powershell
py -3.14 -m venv ..\yai-demo-env
$env:YAI_DEMO_PYTHON = (Resolve-Path "..\yai-demo-env\Scripts\python.exe").Path
& $env:YAI_DEMO_PYTHON -m pip install -r requirements.txt
& $env:YAI_DEMO_PYTHON -m pip check
.\start.cmd
```

Đã chạy thực tế trong dist bằng venv riêng đã cài requirements, xóa PYTHONPATH khỏi môi trường ứng dụng, tắt cloud và đặt DIAGNOSIS_MODEL=disabled. Đợt 1 dùng python -B app.py, đợt 2 dùng start.cmd với YAI_DEMO_PYTHON. Cả hai dùng loopback, port và DB kiểm thử riêng. Chưa đo nhánh tự tải dependency của start.cmd trên máy trắng.

## Đối chiếu trên dist

| Nhóm | Kết quả |
|---|---|
| Discovery | 289 bài trong 116,520 giây, 288 đạt, 0 lỗi, 1 bỏ qua vì thiếu checkpoint DDXPlus cục bộ. Tại workspace 289 đạt trong 71,587 giây |
| Kiểm thử phát hành | 9/9. API và Chrome đủ 68 lượt, 30 phiên. Đối chiếu nội dung, facts, profile, pending, chủ thể cảnh báo, ứng viên, tải và SQLite. 61 SSE và 7 JSON |
| Chrome bổ sung | 207/207 của 5.3.7 và 269/269 lịch sử. Tách khỏi 68 lượt mới |
| 29 nhóm lịch sử | Khớp baseline theo bộ và ID lỗi. Legacy, Legacy Adult và Hardening gốc vẫn trả mã 1 |
| 5.3.6 | 535/558 gốc, 558/558 sau phân xử. Không phát sinh ID lỗi mới |
| 5.3.5, 5.3.4, 5.3.3 | 296/296, 160/160, 57/57 offline và 57/57 mock |
| Khởi động | 25 module ứng dụng nạp từ dist. Hai đợt máy chủ sẵn sàng sau 1,08 và 1,02 giây, 13 và 17 phiên SQLite |

[Đối chiếu máy đọc](../../../artifacts/phase6/20261221-0010/evidence/final-check.json), [Chrome đợt 1](../../../artifacts/phase6/20261221-0010/evidence/demo612/web0/result.json), [đợt 2](../../../artifacts/phase6/20261221-0010/evidence/demo612/web1/result.json), [lệnh kiểm thử](../../../artifacts/phase6/20261221-0010/evidence/verify612/runs.json), [lệnh lịch sử](../../../artifacts/phase6/20261221-0010/evidence/verify612/history/runs.json) và [manifest tái lập QA](../../../artifacts/phase6/20261221-0010/evidence/verification-manifest612.json). Runner và fixture QA nằm ngoài demo. Các lệnh trong log có đường dẫn của lần chạy, cần chọn đầu ra mới khi chạy lại. Kết quả cục bộ không thay cho CI của thay đổi chưa commit.

## Hiệu năng

Thời gian tính bằng ms. Mỗi cặp là p50/p95 sau làm nóng, ba lượt chạy 68 yêu cầu mỗi lượt. Chrome đo từ gửi tới hiển thị, mỗi đợt loại riêng lần đầu và còn 33 lượt. Không suy ra cải thiện tốc độ từ các phép đo có tải nền khác nhau.

| Môi trường | API 1 | API 2 | API 3 | Chrome lần đầu mỗi đợt | Chrome 1 | Chrome 2 |
|---|---|---|---|---|---|---|
| Workspace | 21,03/31,11 | 26,25/42,76 | 17,78/26,17 | 316,3 và 254,9 | 140,8/327,4 | 117,4/226,1 |
| Demo | 32,87/57,48 | 22,94/43,95 | 15,68/26,93 | 2.387,2 và 296,2 | 150,9/663,4 | 131,1/208,3 |

Khởi động Flask chưa bao gồm toàn bộ chi phí lần suy luận đầu tiên. Ở workspace, lần đầu chạm bộ assertion cục bộ có đỉnh gần 8,8 giây sau sửa và 2,42 giây sau tổ chức. cProfile chỉ ra _read_assertion nạp trễ, thời gian có profiler không so trực tiếp với API thường. Không suy diễn đây là nguyên nhân duy nhất của độ trễ Chrome. Nên mở thử một phiên giả lập trước giờ bảo vệ, đo lại trên máy đích khi không chạy nhiều suite song song, sau đó tạo phiên mới.

## Việc còn lại

Ưu tiên người thứ hai phân xử các ID cũ, đặc biệt khác biệt về chủ thể, tuổi và bằng chứng. Đo lại khởi động lạnh trên máy trình chiếu. Chỉ tách thêm module khi đã có kiểm thử import và đường dẫn tương ứng. Không dùng số liệu replay làm kết quả live, không coi điểm kiểm thử là bằng chứng y khoa.
