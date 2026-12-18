<div align="center">

# ArborGraft — Xưởng Dự Án AI Có Quản Trị & Tự Tiến Hóa (Tiếng Việt)

**ArborGraft — The Governed Self-Evolving Universal Agentic Project Workbench** *(tiền thân là `APWU`)*
*"Mượn cái tốt nhất. Xây phần còn thiếu. Cắt bỏ cái dư thừa. Tiến hóa bằng bằng chứng."*

*Giao việc bằng lời, kiểm tra thành phẩm ngay trên máy và nối đúng chỗ khi đổi phiên. Lõi dùng Python thuần, kèm 5 hướng dẫn nghề và 89 kỹ năng mã nguồn mở.*

[![CI](https://img.shields.io/github/actions/workflow/status/minseane/arborgraft/ci.yml?style=flat-square&label=CI)](https://github.com/minseane/arborgraft/actions/workflows/ci.yml)
![Python 3.11–3.15](https://img.shields.io/badge/Python-3.11%E2%80%933.15%20stdlib-3776AB?style=flat-square&logo=python&logoColor=white)
![0 Thư Viện Ngoài](https://img.shields.io/badge/Dependencies-Zero-2EA44F?style=flat-square)
![89 Skill OSS](https://img.shields.io/badge/Verified%20Skills-89%20OSS-6F42C1?style=flat-square)
![Giấy phép: MIT](https://img.shields.io/badge/License-MIT-blue?style=flat-square)

[Vì sao](#vì-sao-dùng-arborgraft) · [Chạy nhanh](#chạy-nhanh) · [Tính năng](#tính-năng) · [CLI](#lệnh-cli) · [FAQ](#câu-hỏi-thường-gặp) · [Hướng dẫn](user-guide.vi.md) · [English](../README.md)

</div>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/workflow-hero-vi-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="assets/workflow-hero-vi.svg" />
    <img alt="Lõi dùng chung, dự án riêng và thành phẩm có thể bàn giao độc lập" src="assets/workflow-hero-vi.svg" width="100%" />
  </picture>
</p>

## Vì sao dùng ArborGraft

Bạn nhờ AI kiểm một bảng hàng tồn. Phiên trước đã xác nhận một mặt hàng hết sạch, phiên sau lại coi số 0 là ô chưa kiểm. Nếu cộng luôn hàng trả nhầm quy ước, báo cáo trông gọn nhưng số liệu sai.

ArborGraft giúp AI giữ lại quyết định cần nhớ, đối chiếu thành phẩm thật trước khi làm tiếp và biết lúc nào nên hỏi bạn.

| Bạn muốn | AI nên làm gì |
|---|---|
| Hỏi cách xử lý | Giải thích ngay |
| Xem ví dụ | Đưa mẫu trong chat, không tạo dự án |
| Làm công cụ nhỏ chạy trên máy, đã rõ quyền | Tạo, chạy thử và giao trong cùng lượt |
| Tiếp quản ứng dụng cũ | Đọc hiện trạng trước, gom các điểm cần quyết định để hỏi một lần |

## Chạy nhanh

Cài Python 3.11–3.15. Nếu đã tải bản ZIP, giải nén ra thư mục mới rồi mở thư mục chứa `wb.py`. Nếu dùng Git, chạy các lệnh sau.

```sh
git clone https://github.com/minseane/arborgraft.git
cd arborgraft
python -B wb.py doctor
```

Mở thư mục này trong trợ lý lập trình bạn đang dùng. Nếu trợ lý chưa tự đọc hướng dẫn, chỉ cho nó [tệp bắt đầu](../AGENTS.md).

> Cho tôi xem thử một bảng kiểm kho. Chỉ đưa mẫu ngay trong chat.

Khi muốn làm thật, bạn có thể nói thẳng.

> Tạo công cụ mới tên stock-check, chạy trên máy, đọc CSV. Giữ nguyên mã hàng, đánh dấu ô chưa đếm, không sửa bản gốc. Tự tạo dữ liệu mẫu và chạy thử giúp tôi.

Có thể dùng `/arborgraft-new` nếu ứng dụng hỗ trợ. Bạn không cần nhớ lệnh này để giao việc.

### Đọc kết quả thế nào?

| Mã | Số lượng | Diễn giải |
|---|---:|---|
| 001 | 12 | Còn 12 cuốn sổ |
| 1 | 0 | Mã khác, đã kiểm và hết hàng |
| 012 | | Chưa có số đếm |
| 013 | −3 | Cần biết ba món hàng trả đã được tính vào tồn chưa |

Thử mở báo cáo và tìm riêng hai mã đầu. Công cụ có thể chạy xong mà vẫn gộp nhầm chúng nếu đọc cột mã thành số.

## Tính năng

- **Chạy ngay trên máy.** Lõi dùng thư viện chuẩn Python. Không cần Docker hay khóa API riêng để chạy lệnh cục bộ.
- **Dùng trợ lý quen thuộc.** Nếu dùng Antigravity, xem [cách mở đúng thư mục](adapters/antigravity.md).
- **Tìm kỹ năng.** Mô tả việc cần làm và đối chiếu nội dung kỹ năng trước khi dùng.
- **Nối phiên.** Ghi ngắn gọn những điều còn hiệu lực. Khi quay lại, xem thành phẩm trên đĩa trước.
- **Kiểm theo rủi ro.** Việc nhỏ có thể thử ngay. Đổi kiến trúc lớn cần người độc lập phản biện và chủ dự án duyệt.
- **Giữ riêng dữ liệu.** Trước khi gửi ra ngoài, kiểm đúng nội dung, nơi nhận và quyền gửi.

### Năm hướng dẫn theo loại việc

| Hướng dẫn | Lỗi cần tránh |
|---|---|
| [Công cụ phần mềm](../presets/software-tool.md) | Đánh mất số 0 đầu mã đơn |
| [Tự động hóa](../presets/automation.md) | Chạy lại giữa chừng, tạo hai bản giống nhau |
| [Ứng dụng máy tính hoặc web](../presets/desktop-web-app.md) | Mất dữ liệu đang nhập khi rớt mạng |
| [Nghiên cứu](../presets/research.md) | So hai phương án trên hai bộ mẫu khác nhau |
| [Quy trình chuyên môn](../presets/domain-workflow.md) | Áp quy ước của kho cũ cho kho mới |

### Thư mục mới có gì?

```text
workspaces/
└── stock-check/
    ├── STATE.md
    └── deliverables/
```

Lệnh tạo dự án chỉ chuẩn bị chỗ làm. AI viết và chạy thử công cụ rồi đặt thành phẩm trong `deliverables/`. Tệp `STATE.md` giữ những quyết định cần cho lần sau. Chỉ thêm `SCARS.md` khi gặp bài học có thể dùng lại.

Khi nhiều người cùng sửa, nên chia thư mục làm việc và giao một người ghép kết quả. Xem thêm [cách tổ chức công việc](execution-rhythm.md) và [triết lý thiết kế](project-profile.md).

## Lệnh CLI

Mở cửa sổ dòng lệnh tại thư mục chứa `wb.py`. Với mỗi dòng dưới đây, đặt `python -B wb.py` trước phần lệnh.

| Lệnh | Dùng để |
|---|---|
| `doctor` | Kiểm tra môi trường |
| `doctor --check-workspaces` | Kiểm tình trạng các thư mục dự án khi cần |
| `project list` | Tìm dự án đang làm |
| `project create stock-check --type software-tool` | Tạo thư mục mới nếu tên chưa dùng |
| `route "validate tabular data"` | Chọn `data-cleaning` để kiểm bảng tồn kho |
| `search "review"` | So sánh kỹ năng có sẵn |
| `load qa-funnel` | Kiểm mã băm và trả đường dẫn để mở tệp. Bản JSON có thêm nội dung mã hóa Base64 |
| `lint --research stock-check` | Chỉ chạy khi đã có `workspaces/stock-check/research/` để dò dấu hiệu lộ dữ liệu |
| `verify-core --portable` | Kiểm bộ công cụ trước khi phân phối |

Muốn kết quả dạng JSON, đặt `--json` sau `wb.py` và trước tên lệnh. [Hướng dẫn sử dụng](user-guide.vi.md) có ví dụ từng bước.

## Cập nhật và đóng góp

Đọc [những thay đổi](../CHANGELOG.md) và [cách nâng cấp an toàn](../UPGRADE.md) trước khi thay bản đang dùng.

Khi báo lỗi, gửi ví dụ nhỏ nhất tái hiện được sau khi bỏ tên riêng và dữ liệu thật. Xem [hướng dẫn đóng góp](publishing/two-way-exchange-guide.vi.md) và [cách báo lỗi bảo mật](../SECURITY.md).

## Câu hỏi thường gặp

<details>
<summary><strong>Chạy trên máy thì dữ liệu có ra ngoài không?</strong></summary>

Trợ lý AI của bạn có thể gửi ngữ cảnh lên dịch vụ riêng. Kiểm tra cài đặt của ứng dụng trước khi mở dữ liệu nhạy cảm.
</details>

<details>
<summary><strong>Có tiếp tục dự án cũ được không?</strong></summary>

Có. Chỉ đúng thư mục và yêu cầu AI khảo sát trước. Kiểm tra tệp đã xong và những quyết định còn hiệu lực trước khi giao sửa. Xem [cách tiếp quản](new-onboarding.md).
</details>

<details>
<summary><strong>Có phải thuê thêm dịch vụ hoặc cài MCP không?</strong></summary>

Lõi chạy được riêng. Một số kỹ năng cần ứng dụng khác. Nên kiểm tra quyền và chi phí của từng dịch vụ trước khi dùng.
</details>

<details>
<summary><strong>Tôi có thể giữ kín sản phẩm để kinh doanh không?</strong></summary>

Bạn có thể đóng gói sản phẩm riêng. Khi phân phối, kiểm tra quyền với dữ liệu gốc, nội dung tạo ra, các thư viện và phần mã bạn đưa kèm.
</details>

## Giấy phép và ghi nhận

ArborGraft dùng [giấy phép MIT](../LICENSE). Bộ 89 kỹ năng gồm 3 kỹ năng của xưởng và 86 kỹ năng từ 16 kho mã nguồn mở. Xem [nguồn và giấy phép từng phần](../THIRD_PARTY_LICENSES.md).
