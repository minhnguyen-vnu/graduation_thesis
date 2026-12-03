# Sổ jar — oracle 970

Tên file jar mang 8 chữ số hex đầu của sha256 của jar. Một jar mới chỉ trích lại số sau một lượt đo lại đầy đủ.

## Jar của luận văn

`EvoMaster/evomaster-TR2-3beccb00.jar` (sha16 `3beccb0086b6983a`, `.sha256` cạnh jar) = `9e779c15dd` +
`wip/trim-restore-20261121-tree.patch`. Cây đó gồm ba lớp trên `9e779c15dd`:

| Lớp | Mô tả |
|---|---|
| Sửa logic builder và oracle, thay đổi ND | `wip/logic-fix-20261118.md` |
| Thay đổi C4: probe đăng nhập lại kết luận trên mã của source | `wip/c4-source-status-20261121.md` |
| Gỡ mã thừa; mỗi trường vai trò một giá trị nâng; bỏ ứng viên transition không có `victimField` | `wip/audit-970-54-20261121.md` |

Mô hình sha256 `dcc77b59ed0f…`, trùng `infra/gan-nhan/ket-qua/stateful-authz-model.csv`.

Số của luận văn: `infra/em-results/tr2-final-20261126/`, 100 lượt. Harness: `tr2dbg-wave1-20261126/` (reports-api,
vampi-seeded, pyLoad), `tr2-wave2-20261121/` (artifact-keeper). Harness từ chối jar có sha16 khác `3beccb0086b6983a`.

## Jar baseline

`EvoMaster-upstream/evomaster-upstream-master-b6307c2d.jar` (sha16 `b6307c2dd247caaf`): `WebFuzzing/EvoMaster`
master, commit `dd063b4f9f`, `6.2.1-SNAPSHOT`, không có oracle 970. Số: `infra/em-results/upstream-wave1-20261122/`.

## Jar dự phòng

`EvoMaster/evomaster-LF-d559dc73.jar`: cây TR2 trước thay đổi C4 và đợt gỡ mã, cùng mô hình. Dữ liệu đo của jar này
đã xoá khỏi repo.

## Dòng mã hiện tại

`a44d91f478` (HEAD nhánh `stateful-authz-oracle`, đã push), `fix: correct stateful-authz triple construction and C4
verdict`: 3 file (`RestSecurityBuilder.kt`, `RestSecurityOracle.kt`, `stateful-authz-model.csv`), +525/−596 trên
`9e779c15dd`. Cây của commit = `9e779c15dd` + `wip/trim-restore-20261121-tree.patch` bỏ đúng 550 dòng comment
`THESIS`, 0 dòng thêm. Mã là mã jar TR2; số dòng khác cây TR2 (vd vị từ guard trong `RestSecurityOracle.kt`: `:614`,
`:619` ở cây TR2, `:580`, `:583` ở HEAD). Chưa dựng jar từ HEAD.
