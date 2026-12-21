# Ba bài toán và 21 cấu hình đã lưu

Các hàng dưới đây được đối chiếu giữa [CSV](../../../artifacts/experiments.csv) và [JSON](../../../artifacts/experiments.json) theo cặp dataset và model. In đậm cấu hình được chọn theo Macro-F1 validation. Hạt giống 42. Dùng tên thuật toán trong artifact, không cộng điểm giữa các bài toán. Đã đối chiếu SHA-256 đầu vào và [manifest DDXPlus](../../../data/ddxplus_model_manifest.json) với run và checkpoint. Không huấn luyện lại.

| Bài toán | Thuật toán | Accuracy (%) | Macro-F1 (%) |
|---|---|---:|---:|
| early_diabetes | logistic_regression | 85,77 | 84,97 |
| early_diabetes | bernoulli_nb | 79,42 | 78,40 |
| early_diabetes | linear_svm | 84,23 | 83,25 |
| early_diabetes | random_forest | 90,58 | 90,02 |
| early_diabetes | mlp | 86,73 | 85,86 |
| early_diabetes | **extra_trees** | 90,19 | 89,51 |
| early_diabetes | decision_tree | 88,08 | 87,67 |
| acute_inflammations | **logistic_regression** | 100,00 | 100,00 |
| acute_inflammations | bernoulli_nb | 60,83 | 77,09 |
| acute_inflammations | linear_svm | 100,00 | 100,00 |
| acute_inflammations | random_forest | 98,33 | 98,98 |
| acute_inflammations | mlp | 99,17 | 99,57 |
| acute_inflammations | extra_trees | 100,00 | 100,00 |
| acute_inflammations | decision_tree | 100,00 | 100,00 |
| ddxplus | logistic_regression | 99,51 | 99,51 |
| ddxplus | **bernoulli_nb** | 99,53 | 99,53 |
| ddxplus | linear_svm | 99,44 | 99,44 |
| ddxplus | random_forest | 99,31 | 99,31 |
| ddxplus | mlp | 99,44 | 99,44 |
| ddxplus | extra_trees | 99,27 | 99,27 |
| ddxplus | decision_tree | 92,91 | 93,59 |

## Đọc kết quả

- [Early Stage Diabetes](https://archive.ics.uci.edu/dataset/529/early+stage+diabetes+risk+prediction) dự đoán nhãn nhị phân từ tuổi mã hóa theo ngưỡng, giới tính và 14 chỉ dấu. 520 dòng, 251 nhóm đặc trưng. Mỗi vòng chọn tham số dùng 312/104 dòng train/validation và 104 dòng test ngoài. Tổng hợp dự đoán ngoài fold trên 520 dòng.
- [Acute Inflammations](https://archive.ics.uci.edu/dataset/184/acute+inflammations) dùng nhiệt độ theo phần mười độ và 5 chỉ dấu nhị phân. 120 dòng, 99 nhóm đặc trưng. Bốn vòng 72/24/24 và một vòng 71/25/24. Accuracy yêu cầu khớp đồng thời hai nhãn. Tập nhỏ và số tổ hợp hạn chế nên điểm cao không chứng minh hiệu lực lâm sàng.
- Hai bộ UCI chia 5 fold ngoài bằng StratifiedGroupKFold. Các bản ghi trùng vector đi cùng nhóm, cả hai báo cáo 0 nhóm nhãn xung đột. Chọn theo trung bình Macro-F1 validation bên trong. Không có tập người bệnh độc lập tại Việt Nam.
- [DDXPlus](https://github.com/mila-iqia/ddxplus) là dữ liệu mô phỏng. Mẫu người lớn theo split nguồn, giới hạn 400/100/100 dòng mỗi nhãn, giữ 18.770/4.661/4.656 dòng train/validation/test sau loại 30/12/15 nhóm lặp theo audit. Nhãn PATHOLOGY, 47 lớp, 453 đặc trưng từ evidence dương tính và phép chiếu triệu chứng. Chọn theo validation đầy đủ. Điểm của BernoulliNB trên đầu vào rút gọn chỉ đạt 31,99% Macro-F1 trong phép thử partial đã lưu. Không diễn giải điểm toàn bộ feature thành hiệu quả hội thoại. Test lịch sử đã được xem khi phát triển, không gọi là chưa từng sử dụng.

Ba nguồn ghi CC-BY-4.0 trong audit. Dữ liệu gốc và checkpoint chỉ giữ ở workspace. Manifest DDXPlus có runtime_policy rỗng. Bản đầy đủ báo research_only, bản demo tắt model. Hai bộ UCI dùng trong nghiên cứu riêng. KB và Safety vẫn quyết định nội dung được phép hiển thị.
