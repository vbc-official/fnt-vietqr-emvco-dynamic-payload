---
name: fnt-vietqr-emvco-dynamic-payload
description: >-
  Kích hoạt khi: Xây dựng tính năng thanh toán chuyển khoản nhanh qua QR code cho website thương mại điện tử, app bán hàng hoặc hóa đơn điện tử. Thiết kế và triển khai bộ sinh chuỗi payload VietQR động chuẩn EMVCo / NAPAS 247, nhúng số tiền, mã ngân hàng BIN, số tài khoản thụ hưởng, nội dung đối soát duy nhất và tính mã kiểm tra CRC-16/CCITT-FALSE. Đầu ra: Module/hàm sinh VietQR EMVCo payload (kèm unit test đối chiếu vector chuẩn NAPAS).
---

# Tạo mã VietQR chuẩn EMVCo NAPAS 247 động kèm nội dung đối soát đơn

> **Nhóm chuyên môn:** Tích hợp Web/App & Fintech Việt Nam | **Repository:** `vbc-official/fnt-vietqr-emvco-dynamic-payload`

## 1. Khi nào kích hoạt
- Xây dựng tính năng thanh toán chuyển khoản nhanh qua QR code cho website thương mại điện tử, app bán hàng hoặc hóa đơn điện tử.
- Cần tạo mã VietQR động (Dynamic QR) khóa cứng số tiền và mã đơn hàng để khách hàng quét trên app ngân hàng mà không thể sửa nhầm số tiền hoặc nội dung.
- Cần tích hợp tự động sinh mã QR tại backend (Node.js, Python, Go) mà không phụ thuộc hoàn toàn vào API bên thứ ba.

## 2. Căn cứ pháp lý & Chuẩn nghiệp vụ
- Chuẩn kỹ thuật QR Code thanh toán nội địa của NAPAS (Napas247) dựa trên đặc tả EMVCo Merchant-Presented Mode (EMVCo MPM Specification).
- Danh mục mã BIN ngân hàng Việt Nam (6 chữ số theo chuẩn Ngân hàng Nhà nước Việt Nam, ví dụ 970436 Vietcombank, 970422 MB, 970407 Techcombank).
- Quy chuẩn hàm băm kiểm tra toàn vẹn CRC-16/CCITT-FALSE (polynomial 0x1021, initial value 0xFFFF) gắn ở Tag 63.

## 3. Dữ liệu đầu vào cần thu thập
| Thông tin cần có | Mô tả & Yêu cầu cụ thể |
| :--- | :--- |
| **Mã BIN ngân hàng & Số tài khoản** | Mã BIN 6 số của ngân hàng thụ hưởng (acquirerBin) và số tài khoản hoặc số thẻ nhận tiền (consumerId). |
| **Số tiền thanh toán (VND)** | Số nguyên dương VND không có phần thập phân (ví dụ 250000), đưa vào Tag 54 nếu là Dynamic QR. |
| **Mã đối soát đơn hàng (Order Code)** | Chuỗi ký tự không dấu, viết liền hoặc phân tách bằng dấu gạch dưới/số (ví dụ DH20261217001), giới hạn độ dài để không bị app ngân hàng cắt bớt. |
| **Loại QR & Mã dịch vụ** | Point of Initiation Method (Tag 01: '11' cho QR tĩnh, '12' cho QR động) và Service Code ('QRIBFTTA' cho tài khoản hoặc 'QRIBFTTC' cho thẻ). |

## 4. Quy trình thực hiện từng bước
### Bước 1: Chuẩn hóa dữ liệu đầu vào và mã đối soát
  - Làm sạch mã đối soát đơn hàng: loại bỏ dấu tiếng Việt, ký tự đặc biệt, giới hạn độ dài <= 25 ký tự để mọi app ngân hàng giữ nguyên nội dung khi chuyển khoản.
  - Kiểm tra mã BIN ngân hàng thụ hưởng có nằm trong danh sách hỗ trợ NAPAS 247 và xác định đúng Service Code ('QRIBFTTA' cho tài khoản).

### Bước 2: Đóng gói các thẻ dữ liệu TLV (Tag-Length-Value)
  - Xây dựng cấu trúc TLV theo định dạng [2 ký tự Tag][2 ký tự Length padded 0][Value], trong đó Tag 00 = '01' (Payload Format Indicator) và Tag 01 = '12' (Dynamic QR).
  - Đóng gói Tag 38 (Merchant Account Information) chứa GUID 'A000000727', thông tin ngân hàng thụ hưởng (BIN + số tài khoản) và Service Code 'QRIBFTTA'.

### Bước 3: Gắn thông tin tiền tệ, quốc gia và nội dung giao dịch
  - Thiết lập Tag 53 = '704' (VND theo ISO 4217), Tag 54 = chuỗi số tiền (chỉ đưa vào khi tạo QR động), Tag 58 = 'VN' (Country Code).
  - Đưa nội dung đối soát vào Tag 62 (Additional Data Field Template), sub-tag 08 (Purpose of Transaction) với độ dài chính xác theo byte UTF-8/ASCII.

### Bước 4: Tính toán và gắn mã kiểm tra CRC-16 ở Tag 63
  - Nối chuỗi '6304' vào cuối toàn bộ chuỗi TLV đã ghép trước đó trước khi chạy thuật toán CRC.
  - Tính CRC-16/CCITT-FALSE (poly 0x1021, init 0xFFFF) trên chuỗi bytes ASCII, chuyển sang hệ thập lục phân 4 ký tự viết hoa (padStart '0') và nối vào cuối chuỗi.

### Bước 5: Xuất ảnh QR và kiểm thử quét thực tế đa ngân hàng
  - Render chuỗi payload thành ảnh QR (PNG/SVG) với Error Correction Level M hoặc Q, vùng trắng viền (quiet zone) tối thiểu 4 modules.
  - Quét thử bằng ít nhất 3 app ngân hàng phổ biến tại Việt Nam (VCB, MB, Techcombank, BIDV, MoMo) để xác nhận hiển thị đúng tên chủ tài khoản, số tiền và nội dung.

## 5. Công thức & Quy tắc kiểm soát
- Định dạng mỗi node TLV: Length = String(Buffer.byteLength(value, 'utf8')).padStart(2, '0'); không dùng String.length nếu có ký tự đa byte.
- CRC-16/CCITT-FALSE: poly = 0x1021, init = 0xFFFF, xorOut = 0x0000, refIn = false, refOut = false; tính trên chuỗi payload + '6304'.
- Tag 53 (Currency) bắt buộc là '704' và Tag 58 (Country) bắt buộc là 'VN'; Tag 54 (Amount) không được chứa dấu phẩy hay dấu chấm hàng nghìn.

## 6. Lỗi thường gặp & Checklist nghiệm thu
### Lỗi thực tế cần tránh
- [!] Tính CRC-16 trên chuỗi chưa gắn '6304' hoặc dùng nhầm thuật toán CRC-16-MODBUS/XMODEM khiến app ngân hàng báo mã QR không hợp lệ.
- [!] Đặt nội dung chuyển khoản quá dài hoặc chứa ký tự đặc biệt (như '/', '#', '&') làm một số app ngân hàng cắt cụt mã đơn hoặc không cho xác nhận.
- [!] Dùng Tag 01 = '11' (Static) nhưng lại truyền Tag 54 (Amount) gây xung đột hành vi trên một số ví điện tử hoặc app ngân hàng cũ.

### Checklist đầu ra bắt buộc
- [ ] Module/hàm sinh VietQR EMVCo payload (kèm unit test đối chiếu vector chuẩn NAPAS).
- [ ] Hàm tính CRC-16/CCITT-FALSE đã kiểm chứng với ít nhất 5 mẫu payload thực tế.
- [ ] Quy ước đặt mã đối soát đơn hàng (Order Reference Pattern) chống trùng và dễ parse bằng Regex.
- [ ] Biên bản test quét thành công trên tối thiểu 3 ứng dụng ngân hàng khác nhau.
