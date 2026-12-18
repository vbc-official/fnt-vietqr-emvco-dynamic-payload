#!/usr/bin/env python3
"""Python runner and input validator for fnt-vietqr-emvco-dynamic-payload."""

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

SKILL_SPEC: Dict[str, Any] = json.loads(r"""{
  "id": "401",
  "slug": "fnt-vietqr-emvco-dynamic-payload",
  "title": "Tạo mã VietQR chuẩn EMVCo NAPAS 247 động kèm nội dung đối soát đơn",
  "description": "Thiết kế và triển khai bộ sinh chuỗi payload VietQR động chuẩn EMVCo / NAPAS 247, nhúng số tiền, mã ngân hàng BIN, số tài khoản thụ hưởng, nội dung đối soát duy nhất và tính mã kiểm tra CRC-16/CCITT-FALSE.",
  "category": "Tích hợp Web/App & Fintech Việt Nam",
  "language": "vi",
  "nd30Compliant": false,
  "inputsRequired": [
    {
      "field": "Mã BIN ngân hàng & Số tài khoản",
      "detail": "Mã BIN 6 số của ngân hàng thụ hưởng (acquirerBin) và số tài khoản hoặc số thẻ nhận tiền (consumerId)."
    },
    {
      "field": "Số tiền thanh toán (VND)",
      "detail": "Số nguyên dương VND không có phần thập phân (ví dụ 250000), đưa vào Tag 54 nếu là Dynamic QR."
    },
    {
      "field": "Mã đối soát đơn hàng (Order Code)",
      "detail": "Chuỗi ký tự không dấu, viết liền hoặc phân tách bằng dấu gạch dưới/số (ví dụ DH20261217001), giới hạn độ dài để không bị app ngân hàng cắt bớt."
    },
    {
      "field": "Loại QR & Mã dịch vụ",
      "detail": "Point of Initiation Method (Tag 01: '11' cho QR tĩnh, '12' cho QR động) và Service Code ('QRIBFTTA' cho tài khoản hoặc 'QRIBFTTC' cho thẻ)."
    }
  ],
  "workflowSteps": [
    {
      "stepTitle": "Chuẩn hóa dữ liệu đầu vào và mã đối soát",
      "actions": [
        "Làm sạch mã đối soát đơn hàng: loại bỏ dấu tiếng Việt, ký tự đặc biệt, giới hạn độ dài <= 25 ký tự để mọi app ngân hàng giữ nguyên nội dung khi chuyển khoản.",
        "Kiểm tra mã BIN ngân hàng thụ hưởng có nằm trong danh sách hỗ trợ NAPAS 247 và xác định đúng Service Code ('QRIBFTTA' cho tài khoản)."
      ]
    },
    {
      "stepTitle": "Đóng gói các thẻ dữ liệu TLV (Tag-Length-Value)",
      "actions": [
        "Xây dựng cấu trúc TLV theo định dạng [2 ký tự Tag][2 ký tự Length padded 0][Value], trong đó Tag 00 = '01' (Payload Format Indicator) và Tag 01 = '12' (Dynamic QR).",
        "Đóng gói Tag 38 (Merchant Account Information) chứa GUID 'A000000727', thông tin ngân hàng thụ hưởng (BIN + số tài khoản) và Service Code 'QRIBFTTA'."
      ]
    },
    {
      "stepTitle": "Gắn thông tin tiền tệ, quốc gia và nội dung giao dịch",
      "actions": [
        "Thiết lập Tag 53 = '704' (VND theo ISO 4217), Tag 54 = chuỗi số tiền (chỉ đưa vào khi tạo QR động), Tag 58 = 'VN' (Country Code).",
        "Đưa nội dung đối soát vào Tag 62 (Additional Data Field Template), sub-tag 08 (Purpose of Transaction) với độ dài chính xác theo byte UTF-8/ASCII."
      ]
    },
    {
      "stepTitle": "Tính toán và gắn mã kiểm tra CRC-16 ở Tag 63",
      "actions": [
        "Nối chuỗi '6304' vào cuối toàn bộ chuỗi TLV đã ghép trước đó trước khi chạy thuật toán CRC.",
        "Tính CRC-16/CCITT-FALSE (poly 0x1021, init 0xFFFF) trên chuỗi bytes ASCII, chuyển sang hệ thập lục phân 4 ký tự viết hoa (padStart '0') và nối vào cuối chuỗi."
      ]
    },
    {
      "stepTitle": "Xuất ảnh QR và kiểm thử quét thực tế đa ngân hàng",
      "actions": [
        "Render chuỗi payload thành ảnh QR (PNG/SVG) với Error Correction Level M hoặc Q, vùng trắng viền (quiet zone) tối thiểu 4 modules.",
        "Quét thử bằng ít nhất 3 app ngân hàng phổ biến tại Việt Nam (VCB, MB, Techcombank, BIDV, MoMo) để xác nhận hiển thị đúng tên chủ tài khoản, số tiền và nội dung."
      ]
    }
  ],
  "rules": [
    "Định dạng mỗi node TLV: Length = String(Buffer.byteLength(value, 'utf8')).padStart(2, '0'); không dùng String.length nếu có ký tự đa byte.",
    "CRC-16/CCITT-FALSE: poly = 0x1021, init = 0xFFFF, xorOut = 0x0000, refIn = false, refOut = false; tính trên chuỗi payload + '6304'.",
    "Tag 53 (Currency) bắt buộc là '704' và Tag 58 (Country) bắt buộc là 'VN'; Tag 54 (Amount) không được chứa dấu phẩy hay dấu chấm hàng nghìn."
  ],
  "pitfalls": [
    "Tính CRC-16 trên chuỗi chưa gắn '6304' hoặc dùng nhầm thuật toán CRC-16-MODBUS/XMODEM khiến app ngân hàng báo mã QR không hợp lệ.",
    "Đặt nội dung chuyển khoản quá dài hoặc chứa ký tự đặc biệt (như '/', '#', '&') làm một số app ngân hàng cắt cụt mã đơn hoặc không cho xác nhận.",
    "Dùng Tag 01 = '11' (Static) nhưng lại truyền Tag 54 (Amount) gây xung đột hành vi trên một số ví điện tử hoặc app ngân hàng cũ."
  ],
  "checklist": [
    "Module/hàm sinh VietQR EMVCo payload (kèm unit test đối chiếu vector chuẩn NAPAS).",
    "Hàm tính CRC-16/CCITT-FALSE đã kiểm chứng với ít nhất 5 mẫu payload thực tế.",
    "Quy ước đặt mã đối soát đơn hàng (Order Reference Pattern) chống trùng và dễ parse bằng Regex.",
    "Biên bản test quét thành công trên tối thiểu 3 ứng dụng ngân hàng khác nhau."
  ]
}""")


def build_template() -> Dict[str, str]:
    """Create starter JSON keyed by every required field."""
    return {item["field"]: "" for item in SKILL_SPEC["inputsRequired"]}


def validate_payload(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Validate input JSON against required fields."""
    missing: List[str] = []
    present: List[str] = []
    for item in SKILL_SPEC["inputsRequired"]:
        field = item["field"]
        val = payload.get(field)
        if val is None or (isinstance(val, str) and not val.strip()):
            missing.append(field)
        else:
            present.append(field)
    total = len(SKILL_SPEC["inputsRequired"])
    score = round((len(present) / total) * 100, 1) if total else 100.0
    return {
        "skill": SKILL_SPEC["slug"],
        "ready": len(missing) == 0,
        "readinessPercent": score,
        "presentFields": present,
        "missingFields": missing,
    }


def render_runbook(payload: Dict[str, Any]) -> str:
    """Render structured Markdown runbook from supplied inputs."""
    lines = [
        f"# Runbook: [{SKILL_SPEC['id']}] {SKILL_SPEC['title']}",
        f"- Category: {SKILL_SPEC['category']}",
        "",
        "## Provided Inputs",
    ]
    for item in SKILL_SPEC["inputsRequired"]:
        field = item["field"]
        lines.append(f"- **{field}**: {payload.get(field, '<missing>')}")
    lines.append("")
    lines.append("## Workflow Steps")
    for idx, step in enumerate(SKILL_SPEC["workflowSteps"], start=1):
        lines.append(f"{idx}. **{step['stepTitle']}**")
        for act in step["actions"]:
            lines.append(f"   - {act}")
    lines.append("")
    lines.append("## Checklist")
    for chk in SKILL_SPEC["checklist"]:
        lines.append(f"- [ ] {chk}")
    return "\n".join(lines)


def export_markdown_report(payload: Dict[str, Any], out_path: Path) -> None:
    """Write a complete Markdown audit and checklist report to disk."""
    validation = validate_payload(payload)
    sections = [
        render_runbook(payload),
        "",
        "## Readiness Assessment",
        f"- Ready: {validation['ready']}",
        f"- Readiness Score: {validation['readinessPercent']}%",
        f"- Missing Fields: {', '.join(validation['missingFields']) or 'None'}",
        "",
        "## Key Rules & Guardrails",
    ]
    for rule in SKILL_SPEC["rules"]:
        sections.append(f"- {rule}")
    sections.append("")
    sections.append("## Common Pitfalls")
    for pitfall in SKILL_SPEC["pitfalls"]:
        sections.append(f"- {pitfall}")
    out_path.write_text("\n".join(sections) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=f"Runner for {SKILL_SPEC['slug']}")
    parser.add_argument("--info", action="store_true")
    parser.add_argument("--checklist", action="store_true")
    parser.add_argument("--template", metavar="FILE")
    parser.add_argument("--validate", metavar="FILE")
    parser.add_argument("--runbook", metavar="FILE")
    args = parser.parse_args()

    if args.template:
        out_path = Path(args.template)
        out_path.write_text(json.dumps(build_template(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Wrote starter input template to {out_path}")
        return 0
    if args.validate:
        data = json.loads(Path(args.validate).read_text(encoding="utf-8"))
        report = validate_payload(data)
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0 if report["ready"] else 2
    if args.runbook:
        data = json.loads(Path(args.runbook).read_text(encoding="utf-8"))
        print(render_runbook(data))
        return 0
    if args.checklist:
        for idx, chk in enumerate(SKILL_SPEC["checklist"], start=1):
            print(f"{idx}. [ ] {chk}")
        return 0

    print(json.dumps({
        "id": SKILL_SPEC["id"],
        "slug": SKILL_SPEC["slug"],
        "title": SKILL_SPEC["title"],
        "category": SKILL_SPEC["category"],
        "requiredInputCount": len(SKILL_SPEC["inputsRequired"]),
        "workflowStepCount": len(SKILL_SPEC["workflowSteps"]),
    }, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
