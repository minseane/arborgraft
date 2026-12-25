<div align="center">

<p align="center">
  <img alt="ArborGraft — Biến trợ lý AI thành xưởng làm dự án bài bản ngay trên máy" src="assets/arborgraft-cover-banner-vi.png" width="100%" />
</p>

# ArborGraft

**Biến trợ lý AI thành xưởng làm dự án bài bản ngay trên máy — nói chuyện tự nhiên, kiểm trên tệp thật, không khóa chân.**

*Mã nguồn mở · Lưu trên máy · Python thuần chuẩn (không cần cài thêm thư viện) · Dùng với Antigravity, Codex, Claude Code, Cursor & OpenCode.*

[![CI](https://img.shields.io/github/actions/workflow/status/minseane/arborgraft/ci.yml?style=flat-square&label=CI)](https://github.com/minseane/arborgraft/actions/workflows/ci.yml)
![Python 3.11–3.15](https://img.shields.io/badge/Python-3.11%E2%80%933.15%20stdlib-0F7652?style=flat-square&logo=python&logoColor=white)
![0 Thư Viện Ngoài](https://img.shields.io/badge/Dependencies-Zero-15803D?style=flat-square)
![44 Kỹ Năng OSS](https://img.shields.io/badge/Verified%20Skills-44%20OSS-0F766E?style=flat-square)
![Giấy phép: MIT](https://img.shields.io/badge/License-MIT-blue?style=flat-square)

[Vì sao dùng?](#-vì-sao-cần-arborgraft) · [Trước & Sau](#-khác-biệt-nhìn-thấy-ngay-trên-kết-quả) · [Chạy nhanh 60s](#-chạy-nhanh-trong-60-giây) · [Tính năng](#-tính-năng-nổi-bật) · [Cách vận hành](#-cách-arborgraft-vận-hành) · [Lưu ý quan trọng](#-lưu-ý-quan-trọng-khi-dùng) · [FAQ](#-câu-hỏi-thường-gặp) · [Hướng dẫn (PDF VI)](QUICK_START_VI.pdf) · [PDF EN](QUICK_START_EN.pdf) · [English](../README.md)

> 📘 **Hướng dẫn nhanh (PDF):** [Tiếng Việt (`docs/QUICK_START_VI.pdf`)](QUICK_START_VI.pdf) · [English (`docs/QUICK_START_EN.pdf`)](QUICK_START_EN.pdf) — đọc ngay trên GitHub hoặc tải về thả thẳng vào khung chat AI để trợ lý dẫn từng bước.

</div>

---

## 💡 Vì sao cần ArborGraft?

Nhờ AI trả lời một câu hỏi ngắn thì rất dễ. Nhưng giao nó làm một công cụ chạy trên máy — hoặc theo dự án dài nhiều phiên chat — hầu hết mọi người đều vấp đúng bốn chuyện này:

- **Tự bịa quy tắc với dữ liệu lộn xộn:** Mã hàng `001` bị gộp thành `1`, số `0` đã kiểm bị coi là ô trống, hàng trả bị trừ tồn hai lần.
- **Đẻ ra tệp rác dù bạn chỉ muốn hỏi ý:** Chỉ xin xem thử một ví dụ trong chat nhưng AI lại tự tạo cả thư mục dự án dở dang.
- **Mở chat mới là quên sạch việc hôm qua:** Điều vừa chốt ở phiên trước biến mất, tệp gốc có nguy cơ bị ghi đè không báo trước.
- **Việc nhỏ mà bắt thủ tục rườm rà:** Một công cụ vài chục dòng không nên phải qua nhiều vòng duyệt cứng nhắc hay tệp theo dõi phức tạp.

**ArborGraft** giữ mọi thứ gọn gàng và thực tế: nói bằng tiếng Việt tự nhiên, tự chọn đúng cỡ công việc, kiểm chứng trên dữ liệu thật và chỉ ghi lại ngắn gọn những quyết định quan trọng.

---

## ⚡ Khác biệt nhìn thấy ngay trên kết quả

| ❌ Khi chưa dùng ArborGraft | ✅ Khi dùng ArborGraft |
| :--- | :--- |
| **Sai số âm thầm:** Gộp mã `001` với `1`, tự điền `0` vào ô trống, máy báo “Xong!” nhưng báo cáo sai. | **Kiểm tra thực tế trước:** Tách riêng mã có số 0 đầu, số `0` đã kiểm, ô trống và hàng trả để bạn đối chiếu ngay với bản gốc. |
| **Ghi đè bản gốc hoặc đẻ tệp thừa:** Chưa cần vẫn tạo thư mục, sửa thẳng lên tệp nguồn không hỏi. | **Ranh giới rõ ràng:** Hỏi đáp nằm gọn trong chat. Thành phẩm ở thư mục riêng. Ghi đè, xóa hay gửi ra ngoài luôn dừng chờ bạn duyệt. |
| **Đứt mạch giữa hai phiên chat:** Phiên sau quên điều đã chốt hoặc bám vào kế hoạch cũ đã lỗi thời. | **Nối phiên trung thực:** Xem tệp thật trên máy trước, đọc trí nhớ ngắn của dự án rồi tiếp đúng chỗ còn thiếu. |
| **Thủ tục nặng cho việc cỏn con:** Phải duyệt đi duyệt lại trước khi nhận được một công cụ nhỏ. | **Đúng cỡ công việc:** Việc nhỏ rõ phạm vi được làm, chạy thử và giao ngay **trong 1 lượt**. Đổi lớn mới phản biện độc lập trước. |

---

## 🚀 Chạy nhanh trong 60 giây

### 1. Nhờ AI kiểm tra Python và tải ArborGraft giúp bạn

Mở **Antigravity, Codex, Claude Code, Cursor hoặc OpenCode** rồi gửi nguyên câu này:

> Kiểm tra giúp mình máy đã có Python 3.11–3.15 chưa. Tải gói ZIP và SHA256SUMS.txt từ <https://github.com/minseane/arborgraft/releases/latest>, đối chiếu SHA-256, giải nén vào thư mục mới rồi kiểm tra giúp mình.

<details>
<summary><strong>Muốn tự tải bằng ZIP hoặc Git?</strong></summary>

Tải tệp `arborgraft-v*-source.zip` mới nhất tại [GitHub Releases](https://github.com/minseane/arborgraft/releases/latest) cùng `SHA256SUMS.txt`. Hãy đối chiếu SHA-256 trước khi giải nén ra thư mục gọn như `arborgraft`, rồi mở thư mục đó trong trợ lý AI. Hoặc dùng Git:

```sh
git clone https://github.com/minseane/arborgraft.git
cd arborgraft
python -B wb.py --json diagnose
```

</details>

Mở thư mục có `wb.py` trong trợ lý AI rồi mô tả việc bạn muốn làm bằng tiếng Việt tự nhiên. Nếu ứng dụng chưa đọc hướng dẫn, nhờ AI mở [AGENTS.md](../AGENTS.md). Lệnh tắt tùy ứng dụng.

### 2. Mở mới hoặc tiếp nhận dự án với `NEW` (`/arborgraft-new` hoặc nói tự nhiên)

Bạn không cần nhớ tên phân loại dự án — **AI chọn hướng dẫn nghề phù hợp** dựa trên sản phẩm bạn muốn làm. Chỉ cần nêu những ý bạn biết; các chi tiết dễ đổi AI tự chọn mặc định an toàn:

- **Tạo dự án mới:** nêu mục tiêu/thành phẩm, mẫu dữ liệu (nếu có), giới hạn máy/định dạng và quy tắc cấm sai. Việc nhỏ rõ quyền được làm, chạy thử và giao ngay **trong 1 lượt** (không duyệt lặp 2 lần).
- **Tiếp nhận dự án đang làm dở:** trỏ đúng thư mục, nêu quy ước/ghi chú cũ cần giữ và phần đang chạy ổn cấm phá. AI khảo sát chỉ đọc trước rồi gửi **1 khung tóm tắt ngắn dễ hiểu** chờ bạn duyệt trước khi sửa.

**Thử ví dụ trong chat trước (không tạo tệp):**

> Cho mình xem thử bảng kiểm kho: mã 001 và 1 là hai mặt hàng khác nhau, số 0 là đã kiểm hết hàng, ô trống là chưa đếm, −3 là hàng trả. Chỉ đưa mẫu trong chat.

**Tạo công cụ thật chạy trên máy trong một lượt:**

> `/arborgraft-new` stock-check: công cụ đọc CSV offline. Giữ nguyên mã hàng dạng chữ, đánh dấu ô trống và hàng trả, không sửa tệp gốc, tự chạy thử trên dữ liệu mẫu giúp mình.

**Hoặc tiếp nhận dự án cũ an toàn:**

> Khảo sát thư mục `invoice-check` cũ trước. Giữ nguyên quy tắc mã nhà cung cấp và mẫu báo cáo, rồi tóm tắt phương án thêm kiểm tra dòng trống cuối tệp trước khi sửa.

*Mẹo: Nói tiếng Việt tự nhiên là đủ — `/arborgraft-new` chỉ là lệnh tắt tùy chọn.*

### Đọc kết quả thế nào cho chuẩn?

| Mã hàng | Số lượng | Diễn giải đúng ngoài đời |
| :--- | ---: | :--- |
| `001` | `12` | Còn 12 cuốn sổ mã `001` |
| `1` | `0` | Một mã **khác**, đã kiểm và hết hàng |
| `012` | *(trống)* | Chưa có số đếm — cần kiểm lại |
| `013` | `−3` | Hàng khách trả — cần biết đã tính vào tồn chưa trước khi cộng |

Thử tìm riêng hai mã đầu trong báo cáo. Công cụ vẫn có thể báo “chạy thành công” dù đã gộp nhầm mã nếu đọc cột mã thành số.

---

## ✨ Tính năng nổi bật

- **Lõi Python thuần — 0 thư viện ngoài:** Mọi kiểm tra cục bộ chạy offline, không cần Docker, không cần khóa API trả phí.
- **Dùng trợ lý quen thuộc:** Có thể mở thư mục bằng Antigravity, Codex, Claude Code, Cursor và OpenCode.
- **44 kỹ năng mã nguồn mở đã kiểm:** Giấy phép thoáng (`MIT` / `Apache-2.0`), không bắt buộc cài tiện ích ngoài hay máy chủ riêng. Việc đơn giản có thể làm ngay. Khi cần chuyên môn, trợ lý tra [bản đồ kỹ năng](../skills/SKILLS_MAP.md) rồi mở đúng hướng dẫn. Việc mở trực tiếp không tự kiểm mã băm. Một số công cụ đi kèm cần phần mềm riêng.
- **Giao tiếp dễ hiểu:** Báo kết quả thật, nói thẳng giới hạn và gom gọn câu hỏi — không ném thuật ngữ kỹ thuật khó hiểu vào chat.
- **Nối phiên không quên việc:** Quay lại sau vài ngày và mở chat mới, trợ lý tự xem tệp thành phẩm thật trước để không làm lại phần đã xong.
- **Sở hữu 100% thành phẩm:** Mọi thứ làm ra đều chạy độc lập, dùng riêng hay thương mại đều thoải mái, không khóa chân.

### 5 hướng dẫn nghề có sẵn

| Hướng dẫn | Phù hợp với | Lỗi điển hình giúp tránh |
| :--- | :--- | :--- |
| [Công cụ phần mềm](../presets/software-tool.md) | Công cụ dòng lệnh, lọc CSV/bảng | Mất số 0 đầu mã, ghi đè tệp gốc |
| [Tự động hóa](../presets/automation.md) | Xử lý tệp hàng loạt theo lô | Chạy lại giữa chừng tạo bản trùng |
| [Ứng dụng máy tính hoặc web](../presets/desktop-web-app.md) | Ứng dụng có giao diện | Mất dữ liệu đang nhập khi lỗi mạng |
| [Nghiên cứu](../presets/research.md) | So sánh phương án, đo thử | So hai cách làm trên hai bộ mẫu khác nhau |
| [Quy trình chuyên môn](../presets/domain-workflow.md) | Biên tập, nghiệp vụ đặc thù | Áp quy ước khách cũ sang khách mới |

---

## 🔄 Cách ArborGraft vận hành

Mở rõ ràng bằng **`NEW`** (`/arborgraft-new` hoặc nói tự nhiên). Câu hỏi nằm gọn trong chat, việc nhỏ rõ phạm vi xong ngay **trong 1 lượt**, còn dự án thật hoặc thay đổi lớn đi qua **5 bước tinh giản**:

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/workflow-hero-vi-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="assets/workflow-hero-vi.svg" />
    <img alt="Cách vận hành ArborGraft: nền dùng chung, dải khởi đầu NEW (chat, việc nhỏ 1 lượt, dự án lớn 5 bước tinh giản) và 3 cam kết đầu ra" src="assets/workflow-hero-vi.svg" width="100%" />
  </picture>
</p>

| Bước | Việc làm thực tế | Khi nào dừng hỏi |
| :--- | :--- | :--- |
| **1. Khảo sát & thử mẫu nhỏ** | Đọc tệp thật, mục tiêu và giới hạn; thử một ca nhỏ đại diện trước khi chốt thiết kế. | Chỉ khi thiếu dữ kiện làm đổi kết quả. |
| **2. Kế hoạch & phản biện** | Với việc lớn: nêu rõ phương án, ca lỗi, đường quay lui và phản biện độc lập. | Bỏ qua ở việc nhỏ. Việc lớn chờ bạn duyệt 1 lần. |
| **3. Xây dựng gọn gàng** | Làm từng phần rõ ranh giới. Nếu làm song song, tách vùng sửa riêng và giao một đầu mối ghép. | Không bao giờ tự ghi đè tệp gốc. |
| **4. Kiểm chứng thật** | Thử trên dữ liệu thật, ca phản ví dụ và phần liên quan chịu ảnh hưởng — soi báo cáo cạnh bản gốc. | Báo thẳng giới hạn nếu thiếu công cụ. |
| **5. Bàn giao & đúc kết** | Trình bày dễ hiểu. Lưu quyết định chính trong trí nhớ ngắn và chỉ giữ những lỗi hay lặp lại. | Gửi ra ngoài / phát hành luôn chờ bạn duyệt. |

---

## ⚠️ Lưu ý quan trọng khi dùng

- **Riêng tư — lõi chạy tại máy khác ứng dụng AI:** Kiểm tra cục bộ chạy offline. Chỉ tra bản cập nhật qua mạng khi được phép. Ứng dụng AI bạn dùng có thể gửi ngữ cảnh chat lên máy chủ của nhà cung cấp. Hãy kiểm tra cài đặt riêng tư trước khi mở dữ liệu nhạy cảm.
- **Rủi ro thật luôn hỏi trước:** Ghi đè bản gốc, xóa dữ liệu, cài gói mới, phát sinh chi phí, đổi kiến trúc lớn hay gửi dữ liệu ra ngoài đều phải dừng chờ bạn đồng ý rõ ràng.
- **Mỗi dự án 1 phiên sửa cùng lúc:** Tránh mở hai khung chat cùng chỉnh sửa một thư mục dự án. Làm song song nhiều dự án khác nhau thì hoàn toàn thoải mái.
- **Nâng cấp an toàn:** Từ 2.0.0, giải nén v3 cạnh bản cũ và thử một bản sao dự án. Từ bản ZIP v3, bạn có thể xem trước thay đổi rồi mới duyệt nâng tại chỗ. Nếu dùng Git, cập nhật riêng qua Git. Hãy sao lưu trước và xem [hướng dẫn nâng cấp](../UPGRADE.md).
- **Sở hữu 100% thành phẩm:** Công cụ và tệp làm ra thuộc hoàn toàn về bạn, dùng riêng hay thương mại đều không cần đính kèm ArborGraft.

---

## ❓ Câu hỏi thường gặp

<details>
<summary><strong>Chạy trên máy thì trợ lý AI có gửi dữ liệu ra ngoài không?</strong></summary>

Kiểm tra cục bộ chạy offline. Chỉ tra bản cập nhật qua mạng khi được phép. Tuy nhiên, ứng dụng AI bạn dùng có thể gửi ngữ cảnh chat lên máy chủ của nhà cung cấp. Hãy kiểm tra cài đặt riêng tư của ứng dụng trước khi mở dữ liệu nhạy cảm.
</details>

<details>
<summary><strong>Tôi không biết lập trình có dùng được không?</strong></summary>

Được. Bạn chỉ cần mô tả việc muốn làm bằng tiếng Việt tự nhiên; trợ lý AI sẽ tự tạo thư mục, chạy kiểm tra và báo lại kết quả dễ hiểu.
</details>

<details>
<summary><strong>Có tiếp tục dự án cũ được không mà không cần làm lại từ đầu?</strong></summary>

Có. Trỏ đúng thư mục và nhờ AI khảo sát chỉ đọc trước. Dự án cũ giữ nguyên trên đĩa và không bị tự động viết lại.
</details>

<details>
<summary><strong>Có bắt buộc dùng mô hình AI cụ thể, cài tiện ích ngoài hay trả phí API không?</strong></summary>

Không. Lõi ArborGraft không yêu cầu bất kỳ thứ nào trong số đó. Một số kỹ năng hoặc tích hợp tùy chọn có điều kiện riêng — hãy kiểm tra trước khi dùng.
</details>

<details>
<summary><strong>Tôi có thể giữ kín hoặc thương mại hóa sản phẩm làm ra không?</strong></summary>

Được. Thành phẩm làm ra thuộc 100% về bạn. Khi phân phối, chỉ cần kiểm tra quyền sử dụng dữ liệu đầu vào và các thư viện ngoài bạn tự chọn thêm vào.
</details>

---

<details>
<summary><strong>🛠️ Tài liệu chuyên sâu &amp; Dành cho Nhà phát triển (Lệnh CLI &amp; Kiểm tra)</strong></summary>

### Lệnh CLI

Mở cửa sổ dòng lệnh tại thư mục chứa `wb.py`. Thêm `--json` trước tên lệnh nếu cần dữ liệu cho script.

| Lệnh sau `python -B wb.py` | Công dụng |
| :--- | :--- |
| `diagnose` | Xem phiên bản, thư mục cài và dấu hiệu nâng cấp dở dang |
| `project list` | Tìm dự án đang làm, kể cả thư mục 1.x hợp lệ |
| `project create stock-check --type software-tool` | Chuẩn bị dự án mới với tên chưa dùng |
| `project state stock-check` | Đọc ghi chú hiện tại và mã băm trước khi [cập nhật](architecture.md#update-state-safely) |
| `upgrade --zip goi.zip --check-only` | Xem trước trên bản ZIP v3. Thay `goi.zip` bằng tên gói chính thức, đặt `SHA256SUMS.txt` cạnh gói |
| `lint --research stock-check` | Dò dấu hiệu lộ dữ liệu trong `workspaces/stock-check/research/` nếu đã có |
| `verify --portable` | Kiểm bản phân phối trước khi chia sẻ |

- **Tài liệu kỹ thuật:** [AGENTS.md](../AGENTS.md) · [Hướng dẫn sử dụng](user-guide.vi.md) · [Nhịp làm việc](execution-rhythm.md) · [Chuẩn khởi tạo NEW](new-onboarding.md) · [Triết lý thiết kế](project-profile.md) · [Antigravity Adapter](adapters/antigravity.md)
- **Bảo trì & đóng góp:** [UPGRADE.md](../UPGRADE.md) · [CHANGELOG.md](../CHANGELOG.md) · [Hướng dẫn đóng góp](publishing/two-way-exchange-guide.vi.md) · [SECURITY.md](../SECURITY.md)

</details>

---

## 📄 Giấy phép & Quyền sở hữu thành phẩm

ArborGraft dùng [giấy phép MIT](../LICENSE). Bộ 44 kỹ năng gồm 2 kỹ năng của xưởng và 42 kỹ năng mã nguồn mở từ 14 gói. Xem [nguồn và giấy phép từng phần](../THIRD_PARTY_LICENSES.md).

Thành phẩm tạo bằng ArborGraft thuộc hoàn toàn về bạn — không bị ràng buộc hay cần đính kèm lõi ArborGraft khi sử dụng.
