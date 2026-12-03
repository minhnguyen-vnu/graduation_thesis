# Giá trị của A, B, C

T = 1 khi cả A, B, C đều thuộc giá trị có dấu ✓ ở cột T.

## A. Op tác động lên ai

| Mã | Nghĩa | T |
|---|---|---|
| `existing` | Một tài khoản đã tồn tại, được chỉ định trong request (path, query hoặc body) | ✓ |
| `self` | Chính người gọi, ví dụ `/me`, hoặc `/user/...` không có mã người dùng | ✓ |
| `new` | Tài khoản tạo mới hoặc mời mới trong chính request | |
| `group` | Nhóm, team, đơn vị tổ chức, không chỉ định từng người | |
| `nonuser` | Client, app, API key, service, device | |
| `none` | Không tác động lên chủ thể nào ở trên, ví dụ tạo tài liệu, định nghĩa role | |

## B. Op làm gì

| Mã | Nghĩa | T |
|---|---|---|
| `role_set` | Đặt hoặc đổi vai trò của chủ thể | ✓ |
| `role_remove` | Gỡ một vai trò khỏi chủ thể | ✓ |
| `perm` | Cấp hoặc thu quyền, scope, cấp truy cập của chủ thể | ✓ |
| `admin_flag` | Đặt cờ admin, owner, superuser, staff | ✓ |
| `member_role` | Đổi vai trò hoặc cấp truy cập của một thành viên trong tổ chức, dự án, nhóm, repo, workspace | ✓ |
| `member_remove` | Gỡ một thành viên khỏi tổ chức, dự án, nhóm, repo, workspace | ✓ |
| `disable` | Khoá, mở khoá, kích hoạt, vô hiệu hoá tài khoản | |
| `delete_account` | Xoá tài khoản | |
| `role_def` | Định nghĩa hoặc sửa quyền của một role, nhóm quyền, policy | |
| `credential` | Tạo, sửa, thu hồi token, API key, mật khẩu, client, scope của chúng | |
| `resource_acl` | Chia sẻ hoặc ACL trên một tài nguyên cụ thể như file, tài liệu | |
| `other` | Mọi thứ còn lại | |

## C. Chiều tác động

| Mã | Nghĩa | T |
|---|---|---|
| `down` | Op có thể làm quyền giảm: gỡ, thu, tắt cờ, hoặc đặt một giá trị trong nhiều mức vai trò | ✓ |
| `unclear` | Chữ trong spec không đủ để biết chiều, hoặc op không liên quan tới quyền | ✓ |
| `up` | Op chỉ có thể làm quyền tăng: cấp thêm, thăng cấp, thêm vào danh sách | |
