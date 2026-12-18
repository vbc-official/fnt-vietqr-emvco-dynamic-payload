import fs from "node:fs";
import path from "node:path";

export interface SkillInputSpec {
  field: string;
  detail: string;
}

export interface WorkflowStepSpec {
  stepTitle: string;
  actions: string[];
}

export interface SkillSpecification {
  id: string;
  slug: string;
  title: string;
  description: string;
  category: string;
  language: string;
  inputsRequired: SkillInputSpec[];
  workflowSteps: WorkflowStepSpec[];
  rules: string[];
  pitfalls: string[];
  checklist: string[];
}

export interface ValidationSummary {
  slug: string;
  ready: boolean;
  readinessPercent: number;
  presentFields: string[];
  missingFields: string[];
}

export const SKILL_SPEC: SkillSpecification = {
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
};

export function createInputTemplate(): Record<string, string> {
  const template: Record<string, string> = {};
  for (const item of SKILL_SPEC.inputsRequired) {
    template[item.field] = "";
  }
  return template;
}

export function validateSkillInput(payload: Record<string, unknown>): ValidationSummary {
  const presentFields: string[] = [];
  const missingFields: string[] = [];
  for (const item of SKILL_SPEC.inputsRequired) {
    const raw = payload[item.field];
    const hasValue = raw !== undefined && raw !== null && String(raw).trim().length > 0;
    if (hasValue) presentFields.push(item.field);
    else missingFields.push(item.field);
  }
  const total = SKILL_SPEC.inputsRequired.length;
  const readinessPercent = total > 0 ? Math.round((presentFields.length / total) * 1000) / 10 : 100;
  return { slug: SKILL_SPEC.slug, ready: missingFields.length === 0, readinessPercent, presentFields, missingFields };
}

function runCli(): void {
  const args = process.argv.slice(2);
  if (args.includes("--checklist")) {
    console.log(SKILL_SPEC.checklist.map((item, idx) => `${idx + 1}. [ ] ${item}`).join("\n"));
    return;
  }
  const tplIdx = args.indexOf("--template");
  if (tplIdx !== -1 && args[tplIdx + 1]) {
    const outPath = path.resolve(args[tplIdx + 1]);
    fs.writeFileSync(outPath, JSON.stringify(createInputTemplate(), null, 2) + "\n", "utf8");
    console.log("Wrote template:", outPath);
    return;
  }
  const valIdx = args.indexOf("--validate");
  if (valIdx !== -1 && args[valIdx + 1]) {
    const parsed = JSON.parse(fs.readFileSync(path.resolve(args[valIdx + 1]), "utf8")) as Record<string, unknown>;
    const result = validateSkillInput(parsed);
    console.log(JSON.stringify(result, null, 2));
    if (!result.ready) process.exitCode = 2;
    return;
  }
  console.log(JSON.stringify({
    id: SKILL_SPEC.id,
    slug: SKILL_SPEC.slug,
    title: SKILL_SPEC.title,
    category: SKILL_SPEC.category,
    inputs: SKILL_SPEC.inputsRequired.map((x) => x.field),
  }, null, 2));
}

if (process.argv[1] && process.argv[1].endsWith("skill_runner.ts")) {
  runCli();
}
