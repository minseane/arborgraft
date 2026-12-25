# Hướng dẫn dùng ArborGraft

[Tổng quan](readme.vi.md) · [English](user-guide.md) · [Cập nhật](../UPGRADE.md)

Giả sử bạn nhận bảng hóa đơn từ hai cửa hàng. Cả hai đều có hóa đơn số 001. Nếu chỉ so số hóa đơn, bạn có thể gạch nhầm một giao dịch hợp lệ. Hãy thử vài dòng trước khi nhờ AI làm công cụ dùng hằng ngày.

## 1. Mở đúng thư mục

Bạn cần Python 3.11–3.15. Nếu tải ZIP, kiểm tra mã đối chiếu của gói rồi giải nén vào thư mục mới. Mở cửa sổ dòng lệnh ở nơi có `wb.py` và chạy hai dòng cuối. Nếu dùng Git, chạy từ đầu.

```sh
git clone https://github.com/minseane/arborgraft.git
cd arborgraft
python -B wb.py --json diagnose
python -B wb.py --json verify --portable
```

Trên Windows, nếu lệnh `python` mở nhầm phiên bản, kiểm bằng `python --version`. Có thể dùng `py -3.11` khi máy đã cài bản này. Trên macOS hoặc Linux, thử `python3`.

Lệnh `diagnose` giúp tìm lỗi môi trường. Lệnh cuối kiểm toàn bộ bản vừa cài. Khi dùng hằng ngày, bạn chỉ cần kiểm đúng phần đang làm.

Mở thư mục trong Codex, Claude Code, Cursor, OpenCode hoặc [Antigravity](adapters/antigravity.md). Tùy ứng dụng, bạn có thể cần nhắc AI đọc [hướng dẫn ở thư mục gốc](../AGENTS.md).

## 2. Thử ngay trong chat

> Hai hóa đơn chỉ bị nghi trùng khi cùng cửa hàng và cùng mã. Xem bốn dòng dưới đây rồi chỉ ra dòng cần kiểm. Chưa tạo tệp.

```csv
cua_hang,ma_hoa_don,so_tien
Sen,001,240000
Lan,001,240000
Sen,1,0
Sen,001,290000
```

Dòng dữ liệu đầu và cuối cùng thuộc cửa hàng Sen, cùng mã 001 nhưng lệch 50.000 đồng. Cần giữ cả hai để đối chiếu. Hóa đơn của Lan là giao dịch riêng. Mã 1 khác 001, còn số tiền 0 vẫn là dữ liệu đã nhập.

Nếu chỉ cần xem cách xử lý, bạn dừng ở đây.

## 3. Làm công cụ chạy trên máy

> Tạo dự án mới tên invoice-check. Viết công cụ đọc CSV theo quy tắc vừa thử. Giữ nguyên bản gốc, kèm ví dụ, cách chạy và một ca có dòng trống cuối tệp. Chạy thử rồi cho tôi xem kết quả.

Khi đã đủ quyền tạo và phạm vi rõ ràng, AI có thể làm xong trong cùng lượt. Việc dễ đổi như đặt tên báo cáo có thể tự chọn. Nếu cách hiểu làm thay đổi danh sách hóa đơn trùng, AI nên gom các điểm đó để hỏi một lần, kèm đề xuất và ví dụ.

Bạn có thể dùng `/arborgraft-new` nếu ứng dụng hỗ trợ. Một số ứng dụng dùng `/new` để mở phiên chat trống. Xem [cách bắt đầu hoặc tiếp quản](new-onboarding.md).

### Nếu muốn tự chạy lệnh

Dòng thứ hai tạo dự án. Dòng cuối đọc lại ghi chú hiện tại. Bỏ qua dòng này nếu AI đã tạo rồi.

```sh
python -B wb.py project list
python -B wb.py project create invoice-check --type software-tool
python -B wb.py --json project state invoice-check
```

Lệnh tạo dự án mới chỉ chuẩn bị chỗ làm việc. Sau khi AI viết xong, vào `workspaces/invoice-check/deliverables/` tìm công cụ và cách chạy. Đối chiếu kết quả với bốn dòng trên. Thử thêm lần nữa khi tệp đích đã tồn tại để chắc chắn bản cũ được giữ nguyên.

Khi cần chuyên môn, tra [bản đồ kỹ năng](../skills/SKILLS_MAP.md) rồi mở đúng hướng dẫn, chẳng hạn `data-cleaning` cho bảng dữ liệu hoặc `qa-funnel` để rà thành phẩm. Việc đơn giản không cần chọn kỹ năng. Mở tệp trực tiếp không tự kiểm mã băm. Đặt `--json` trước tên lệnh để đọc dữ liệu bằng mã. [Năm hướng dẫn nghề](../presets/INDEX.md) có ví dụ cho phần mềm, tự động hóa, ứng dụng, nghiên cứu và nghiệp vụ chuyên môn.

## 4. Sắp xếp hóa đơn PDF trên Windows

> Cho tôi xem trước cách xếp hóa đơn PDF theo cửa hàng và tháng. Giữ nguyên bản gốc. Chỉ ra chỗ trùng tên trước khi sao chép.

Thử hai hóa đơn cùng tên nằm ở `A/April.pdf` và `B/April.pdf`. Nếu chỉ giữ tên tệp, lần chép thứ hai có thể làm mất hóa đơn đầu. Xem đường dẫn nguồn, đích dự kiến, số lượng, mục bỏ qua và cách xử lý hóa đơn không đọc được. Khi đã xác nhận phạm vi, nên thử một nhóm nhỏ rồi đối chiếu trước khi áp dụng cho cả đợt.

PDF có lớp chữ có thể đọc trực tiếp. Bản chụp giấy có thể cần nhận dạng chữ. Hãy đối chiếu mã và số tiền với ảnh gốc trước khi dùng để đặt tên tệp. Có hướng dẫn dùng một công cụ chưa chắc máy đã cài công cụ đó.

## 5. Làm tiếp khi đổi phiên

Tệp `STATE.md` ghi ngắn gọn việc đã xong, quyết định còn hiệu lực, giới hạn và chỗ cần làm tiếp. Nếu ghi chú dừng ở dòng 02 mà báo cáo đã có dòng 03, hãy kiểm dòng 03 trước. Khi chắc chắn đã xong thì nối từ 04.

Mỗi kho có thể tính hàng trả khác nhau. Nếu dòng 03 ghi 0 đã kiểm, giữ nguyên. Dòng 04 trống thì chờ đếm. Dòng 05 ghi −3 hàng trả thì hỏi xem đã tính vào tồn hay chưa, tránh trừ hai lần.

Khi gặp lỗi dễ lặp lại, mới cần `SCARS.md`. Ghi rõ lúc nào gặp, dễ nhầm ở đâu, cách xử lý và khi nào không áp dụng. Chẳng hạn giữ mã hóa đơn dưới dạng chữ giúp bảo toàn số 0 đầu mã, nhưng áp dụng cho cột tiền có thể làm hỏng phép cộng.

Dùng thư mục riêng cho từng dự án. Khi tiếp quản, đọc thành phẩm và quy ước hiện tại trước khi sửa. Với thay đổi lớn về lưu trữ hoặc phân quyền, yêu cầu nêu phương án, rủi ro và cách quay lại trong `PLAN.md`. Nhờ người khác phản biện trước khi duyệt. Nếu chia việc, tách vùng ghi và giao một người ghép kết quả.

## 6. Chi phí, ứng dụng bổ sung và quyền riêng tư

Lõi Python chạy bằng thư viện chuẩn. Bộ 44 kỹ năng không bắt buộc cài máy chủ MCP. Tùy việc, bạn có thể cần Git, ripgrep, Pandoc hoặc Playwright. Kiểm tra công cụ có sẵn và quyền cài trước khi bổ sung.

Nhà cung cấp AI có thể tính tiền theo lượt hoặc lượng dữ liệu. Nên dùng mã lệnh cho việc lặp lại, dành phần suy luận cho ngoại lệ khó và phản biện. Chỉ so giá và tốc độ khi chất lượng đầu ra tương đương.

Nếu cần, giữ tùy chọn cá nhân trong `config/user_preferences.local.json`. Đừng để khóa truy cập trong dự án. Nếu đã có thư mục `workspaces/invoice-check/research/`, chạy `python -B wb.py lint --research invoice-check` để dò dấu hiệu lộ dữ liệu ở đúng dự án. Trước khi gửi, vẫn cần xem từng tệp sẽ gửi và xác nhận nơi nhận.

## 7. Gỡ vướng và bàn giao

| Hiện tượng | Cách kiểm |
|---|---|
| Máy không tìm thấy `wb.py` | Mở đúng thư mục và kiểm phiên bản Python |
| Tên dự án đã có | Xem dự án cũ trước khi nối hoặc chọn tên mới |
| Nội dung kỹ năng lệch bản đã ghi nhận | Ngừng dùng bản đó và đối chiếu nguồn tin cậy |
| Báo cáo không có dòng nào | Kiểm bảng mã, dấu phân cách, tiêu đề và số dòng gốc |
| Người khác vừa sửa tệp | Đọc lại hai bản trước khi ghép |
| Dự án có vẻ thiếu dữ liệu | Mở đúng dự án đã chọn, đối chiếu ghi chú với tệp thật và phụ lục |

Đóng gói thành phẩm riêng, để lại ghi chú nội bộ. Kiểm quyền sử dụng tài liệu đầu vào, mã và thư viện đi kèm. Xem [giấy phép MIT](../LICENSE), [giấy phép bên thứ ba](../THIRD_PARTY_LICENSES.md) và [cách chia sẻ dự án](publishing/two-way-exchange-guide.vi.md).

Từ 2.0.0, giải nén v3 cạnh thư mục cũ, kiểm tra và thử trên bản sao một dự án trước. Từ bản ZIP v3, khi được phép tải từ GitHub, dùng `python -B wb.py --json upgrade --latest --check-only` để xem trước. Không tự cập nhật. Với Git, xem lại nhánh, thay đổi cục bộ và bản đích trước khi duyệt thao tác Git riêng. Xem [cách nâng cấp, sao lưu và cứu hộ](../UPGRADE.md) và [hướng dẫn tiếng Việt](publishing/two-way-exchange-guide.vi.md).
