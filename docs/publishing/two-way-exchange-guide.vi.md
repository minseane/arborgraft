# Hướng Dẫn Đăng GitHub, Cập Nhật 2 Chiều & Chuẩn Bị Nền Tảng Đích

> Tài liệu tiếng Việt đi kèm [INDEX.md](INDEX.md) và [github-publishing-and-community.md](github-publishing-and-community.md) giúp tác giả xuất bản repo gọn đẹp trên GitHub và vận hành trao đổi 2 chiều an toàn với cộng đồng.

---

## 1. Chuẩn Bị Nền Tảng Đích Từ Đầu

Đừng đợi code xong mới nghĩ tới chuyện phát hành. Kiểm sớm những yêu cầu thực tế của nơi sử dụng thành phẩm.
- **GitHub OSS / CLI / Package:** Giấy phép (`MIT`/`Apache-2.0`/`BSD` + tuyên bố Output Ownership), README hướng người dùng (không dính ghi chú dev nội bộ), hướng dẫn cài đặt & nâng cấp, tag SemVer và tệp `.zip` + `SHA256SUMS.txt`.
- **Web App / SaaS:** Tên miền, HTTPS, CORS/CSP, phân tách staging/prod, quyền dữ liệu riêng tư, khả năng truy cập (`WCAG`) và tốc độ tải (`LCP`).
- **Mobile (`Google Play` / `App Store`):** Định dạng gói (`AAB`/`IPA`), khóa ký ứng dụng ngoài Git, khai báo quyền riêng tư, kênh thử nghiệm nội bộ trước khi mở toàn bộ người dùng.
- **Báo cáo khoa học / Nội bộ doanh nghiệp:** Chuẩn trích dẫn, kiểm chứng nguồn gốc (`claim_audit.csv`), khả năng chạy offline và quy trình vá lỗi hậu phát hành.

---

## 2. Đăng & Quản Lý Repo Chuẩn Trên GitHub

1. **Thiết lập thông tin repo (`Settings / About`):**
   - Mô tả ngắn gọn bằng giá trị thật cho người dùng (< 200 ký tự).
   - Gắn **8–15 Topics (Tags)** chữ thường chính xác theo công nghệ & công cụ hỗ trợ (`ai-agents`, `agentic-workflow`, `python`, `zero-dependencies`, `code-review`, `qa-automation`, `claude-code`, `codex`, `cursor`, `mit`).
   - Đảm bảo đủ `LICENSE`, `THIRD_PARTY_LICENSES.md`, `SECURITY.md`, `CONTRIBUTING.md`, `UPGRADE.md`, và `.github/ISSUE_TEMPLATE/`.
2. **Bảo vệ README cho người đọc GitHub:**
   - `README.md` và `docs/readme.vi.md` viết mạch lạc về nỗi đau giải quyết, quy trình 5 chặng, Quick Start dưới 60 giây, 5 preset sâu, bảng CLI và trao đổi 2 chiều. Tuyệt đối **không** nhồi mã theo dõi nội bộ hay đường dẫn QA/handoff cá nhân vào README.
3. **Phát hành từ bản đã duyệt**
   - Đối chiếu phiên bản ở `pyproject.toml`, `CHANGELOG.md` và `RELEASE_MANIFEST.json`. Kiểm tra cả hai bản hướng dẫn, chạy `python -B wb.py --json verify --portable` và xem kỹ những phần còn bỏ qua.
   - Chỉ khi được phép phát hành đúng bản đã kiểm, mới đẩy bản đó và một thẻ `vX.Y.Z`. Tệp `release.yml` là nơi duy nhất tạo bản phát hành. Nếu chủ dự án duyệt phát hành ngay, các bài kiểm tra nền tảng có thể tiếp tục chạy nền.
   - Đối chiếu `arborgraft-vX.Y.Z-source.zip` với `SHA256SUMS.txt`, xem kết quả quét gói và thử mở bản giải nén sạch. Nếu bản phát hành đã có, đối chiếu rồi dừng. Không ghi đè. Chỉ dùng phương án thủ công khi hệ thống tự động ngừng hoạt động và có ủy quyền riêng.

## 3. Nhận bản mới và góp lại cải tiến

### Nâng cấp mà vẫn giữ nguyên công việc

Sao lưu dự án, tùy chọn và kỹ năng tự thêm ở ngoài thư mục cài. Kiểm lại số tệp, mã SHA-256 và thử phục hồi. Đóng các phiên đang ghi.

- **Từ 2.0.0 lên 3.0.0**. Tải gói ZIP chính thức, kiểm SHA-256 rồi giải nén cạnh thư mục cũ. Giữ nguyên bản cũ. Chạy `python -B wb.py --json diagnose` tại bản mới, thử một bản sao dự án rồi mới chép chọn lọc dự án và tùy chọn. Nếu có lỗi, quay lại bản cũ.
- **Từ bản ZIP v3**. Đặt `SHA256SUMS.txt` cạnh gói chính thức, chạy `python -B wb.py --json upgrade --zip TEN_GOI --check-only` với tên tệp thật. Khi được phép tải từ GitHub, có thể thay `--zip TEN_GOI` bằng `--latest`. Xem phiên bản và từng tệp thay đổi. Sau khi duyệt mới thay `--check-only` bằng `--pin MA_BAM` với đúng giá trị `pin` vừa xem. Chỉ thêm `--allow-retire` khi đã đồng ý gỡ những tệp được liệt kê. Nếu cập nhật gián đoạn, giữ nguyên bản sao lưu và nhật ký, dùng `python -B wb.py --json upgrade --recover DUONG_DAN` từ một bản cài sạch riêng, thay `DUONG_DAN` bằng đường dẫn tới thư mục bị gián đoạn.
- **Bản Git**. Xem nhánh, bản hiện tại, thay đổi riêng và đích muốn chuyển tới. Chỉ cập nhật qua Git khi đã được phép riêng. Không chép đè gói ZIP.

Tính năng nhắc sau bảy ngày mặc định tắt. Cách bật và giới hạn có trong [hướng dẫn nâng cấp](../../UPGRADE.md). Khi mở lại, so sánh hướng dẫn mới với quyết định riêng còn hiệu lực.

### Chiều Ngược: Người Dùng -> Chủ Repo (Báo Lỗi & Đóng Góp `CSE -> PR`)
- Khi gửi báo lỗi, mô tả cách tái hiện bằng dữ liệu mẫu đã loại bỏ thông tin cá nhân.
- Khi gửi Pull Request: giữ lõi thuần Python chuẩn (`dependencies = []`), kèm ít nhất 1 test tái hiện, giấy phép skill permissive tương thích (`MIT`/`Apache-2.0`/`BSD`, `0` phụ thuộc `mcp:*` bắt buộc), và gửi kết quả thử trên phần đã sửa. Người bảo trì chạy `python -B wb.py --json verify --portable` trên bản xuất lại có manifest mới.
- Ranh giới giữa repo riêng của tác giả và repo Public luôn đi một chiều qua exporter sạch, còn bài học từ cộng đồng chỉ được chọn lọc đưa lên lõi khi dùng chung cho `>= 2` loại dự án và không làm phình hệ thống.
