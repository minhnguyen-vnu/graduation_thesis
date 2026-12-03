# Gán nhãn và mô hình Naive Bayes

Mọi thứ của phần gán nhãn nằm trong thư mục này. Chạy script từ chính thư mục này bằng `python3`; `so_target.py`
cần `ruby` để đọc spec YAML của vampi-seeded.

## Dữ liệu gốc — `du-lieu/`

| File | Nội dung |
|---|---|
| `spec-hoc/` | 230 spec OpenAPI của phần học, lấy từ danh sách apis.guru (`list.json` tải ngày 2026-09-16), mỗi nhà cung cấp một spec |
| `op-hoc.jsonl` | 10.381 op ghi trích từ `spec-hoc/`: method, path và các trường path, query, body |
| `spec-provider.csv` | Nhà cung cấp của từng spec học |
| `spec-thi/` | 237 spec của phần thi: mỗi công ty apis.guru chưa có trong phần học lấy một spec (seed `20261101`), bỏ 128 spec không có op ghi |
| `op-thi.jsonl` | 8.674 op ghi trích từ `spec-thi/` |
| `spec-target/` | Spec của bốn target |

Trích op: tối đa 80 trường mỗi op, 12 giá trị enum mỗi trường, sâu 3 tầng. Hai file op là bản trích sẵn; script
trích không giữ lại.

## Nhãn — `nhan/`

| File | Nội dung |
|---|---|
| `nhan-hoc.csv` | Nhãn cuối của 10.381 op học, 209 op T |
| `nhan-thi.csv` | Nhãn cuối của 8.674 op thi, 153 op T |
| `nhan-ABC.md` | Nghĩa của A, B, C và luật ra T |

Cột dùng để học: `T` (op là transition), `role` (trường vai trò), `victim` (trường chỉ tài khoản bị hạ quyền), `order`
(thứ tự quyền của giá trị enum, vd `read<write<admin`).

## Script

| # | Script | Đọc | Ghi |
|---|---|---|---|
| 1 | `hoc_mo_hinh.py` | `op-hoc.jsonl`, `spec-provider.csv`, `nhan-hoc.csv` | `ket-qua/stateful-authz-model.csv` |
| 2 | `cham_nua_thi.py` | `op-thi.jsonl`, `nhan-thi.csv`, mô hình | `ket-qua/nua-thi.txt` |
| 3 | `so_target.py` | `spec-target/`, mô hình | in ra màn hình; bản lưu `ket-qua/target.txt` |

`thu_vien.py` giữ các hàm dùng chung: tách token, đặc trưng của op và của trường, Naive Bayes, xếp hạng giá trị quyền,
đọc spec. Script 1 và 2 không ghi đè file đã có; muốn chạy lại thì truyền đường dẫn ra khác:
`python3 hoc_mo_hinh.py /tmp/model.csv`.

Mô hình có bảy bảng: `op` (op nào là transition), `role`, `victim` (trường nào), `low`, `high`, `lowstr`, `highstr`
(giá trị nào là quyền thấp hoặc cao). Một token chỉ vào bảng khi xuất hiện ở mẫu dương của ít nhất 2 nhà cung cấp.
`ket-qua/stateful-authz-model.csv` được chép vào `EvoMaster/core/src/main/resources/`.

## Kết quả

- Mô hình: sha256 `dcc77b59ed0f…`, trùng mô hình trong jar TR2.
- Nửa thi: 101/153 op T có điểm dương (66,0%, Clopper–Pearson 57,9–73,5%); 523 trong 624 op điểm dương mang nhãn N.
- Bốn target: transition thật hạng 1 ở reports-api, vampi-seeded, pyLoad; hạng 3 ở artifact-keeper. Hạng 3 là hạng
  offline: `so_target.py` không loại ứng viên thiếu trường nạn nhân, jar TR2 thì loại, nên trong jar transition này
  hạng 2 trong 3.
- Đặc trưng trong Python khác đặc trưng trong Kotlin trên một phần corpus (base path trong `servers`, giá trị enum
  `EVOMASTER`, kiểu `any`). Trên bốn target thì giống nhau: 292/292 op.
