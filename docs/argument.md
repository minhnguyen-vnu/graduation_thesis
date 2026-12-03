# Bản đồ lập luận

Mỗi khẳng định của luận văn một mục: con số, đối chứng, trường hợp không do ta viết, giới hạn. Số trích từ file
nguồn ghi bên cạnh; con số nào không có nguồn thì không vào luận văn.

Jar chính: `TR2` (`evomaster-TR2-3beccb00.jar`, mọi số ở `docs/results.md`, chạy 2026-11-21). Hàng nào mang số của jar
khác thì ghi tên jar ở đầu hàng.

## K1. Khi dựng được bộ ba hợp lệ, oracle phán đúng

| | |
|---|---|
| Con số, jar `TR2` | Mọi lượt dựng được bộ ba trên bản lỗi đều ra 970 (12/12, 6/6, 5/5, 5/5); 0 FP trong 50 lượt bản đã vá, trên 49 bộ ba thực hiện trên mã đã vá (`docs/results.md` §1, §1a) |
| Đối chứng | Mỗi target có bản đã vá chỉ khác đúng chỗ lỗi; bộ ba trên bản đã vá đọc `200/200/403` hoặc `201/200/403`. Bản vá của artifact-keeper là của vendor |
| Giới hạn | Bản vá của artifact-keeper trả 401 cho token cũ, nên 5 lượt không dựng được bộ ba: không báo nhầm, cũng không có TN. C4 chỉ chạy khi follow-up 2xx, nên không góp vào số 0 FP. "Phát hiện khi có bộ ba hợp lệ" gần như định nghĩa, không trích làm độ chính xác (`docs/results.md` §2) |

## K2. Oracle bắt được lỗi thật

| | |
|---|---|
| Con số, jar `TR2` | pyLoad CVE-2026-41133: bản lỗi 5/5, bản vá 0/5, Fisher một phía p = 0,004. artifact-keeper, lỗi vendor #1821: bản lỗi 5/5, bản vá của vendor 0/5, p = 0,004 (`docs/results.md` §1) |
| Đối chứng | pyLoad: bản vá do ta viết. artifact-keeper: bản vá của vendor `e64cc5c608` |
| Không do ta viết | pyLoad: lỗi của pyLoad, upstream chưa vá; bản đối chứng, endpoint reseed và spec `/json/*` là của ta (`docs/tier2b-pyload-target.md` §3). artifact-keeper: lỗi, bản vá, mã app và spec là của vendor; ta chỉ bỏ `DELETE /users/{id}` khỏi spec và chỉnh cách dựng container (`docs/artifact-keeper-target.md` §2) |
| Giới hạn | Một CVE và một lỗi vendor; mã và mô hình không chứa chuỗi nào của app (`docs/results.md` §5); số của hai target không nói gì về recall trên app lạ. |

## K3. Tool tự tìm transition, không cần người khai

| | |
|---|---|
| Con số, mô hình bỏ lặp (jar `ND`, `LF`, `TR2`) | Trên nửa thi của corpus gán nhãn lại (237 spec, 8.674 op ghi, 153 op T): 101 op T có điểm dương (66,0%, Clopper–Pearson 57,9–73,5%); 523 trong 624 op điểm dương mang nhãn N (`docs/results.md` §7). Trên target, xếp từ spec tĩnh: op T hạng 1 ở reports-api, vampi-seeded, pyLoad; hạng 3 trong 4 op khả dụng ở artifact-keeper (`infra/gan-nhan/ket-qua/target.txt`) |
| Không do ta viết | pyLoad và artifact-keeper: builder tự chọn transition từ spec, không khai báo. |
| Giới hạn | 47 spec test của M1 đã bị nhìn nhiều lần: số là thăm dò. Điểm dương chỉ chọn ứng viên. Đường dẫn `/role` của vampi-seeded do ta đặt. |

## K4. Recall thấp có nguyên nhân đo được

| | |
|---|---|
| Con số, jar `TR2` | Mọi FN là lượt không dựng được bộ ba; 0 FN có bộ ba. 22 FN: 14 ở vampi-seeded (8 lượt mọi lần thử VOID, 6 lượt không có lần thử), 8 ở reports-api (C4 bỏ mọi lần thử không VOID) (`docs/results.md` §1a). reports-api 12/20, vampi-seeded 6/20 |
| Giới hạn | Search phá điều kiện tiền đề: hạ quyền làm source 403, xoá tài khoản nạn nhân. C4 bỏ bộ ba khi một call trước source đổi nhóm mã (`docs/results.md` §7) |

## Ranh giới phải viết

1. Transition phải gọi được bằng HTTP.
2. Sau transition phải cấp được chứng chỉ mới để so. Lỗi dạng xoá chủ thể không có chứng chỉ mới.
3. Lỗi mà đăng nhập mới cũng không bị từ chối thì C4 loại, đúng thiết kế (`docs/metamorphic-authz-relations.md` §5.6).
4. Từ chối phải là 403. Bản vá trả 401 (artifact-keeper) cho ra bộ ba VOID (`docs/results.md` §1).

## Câu hỏi người chấm dễ hỏi, trả lời ở đâu

| Câu hỏi | Trả lời |
|---|---|
| Chỉ một CVE, có phải may? | K2: thêm một lỗi vendor có bản vá của vendor |
| Sao chỉ bốn app? | Hai lỗi gieo đo trên mã ta kiểm soát; hai lỗi thật có bản vá để đếm FP. Không khẳng định recall trên app lạ (K2 giới hạn) |
| artifact-keeper có phải cài cắm? | Mã app, lỗi, bản vá là của vendor; mã công cụ không chứa chuỗi nào của app; spec của app không thuộc corpus học |
| Mô hình có quá khớp? | Mô hình bỏ lặp đo trên nửa thi chưa dùng để học (K3); số kiểm chéo của M1 là thăm dò |
| Vì sao vampi-seeded thấp? | K4 |
| 0 FP có ý nghĩa không? | 50 lượt bản đã vá, 49 bộ ba thực hiện trên mã đã vá trong 31 lượt; 0/31, Clopper–Pearson [0; 11,2]% (K1) |
