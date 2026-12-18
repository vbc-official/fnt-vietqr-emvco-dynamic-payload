<#
.SYNOPSIS
PowerShell runner for standalone skill repository fnt-vietqr-emvco-dynamic-payload.
#>
[CmdletBinding()]
param(
    [ValidateSet('Info', 'Checklist', 'Template', 'Validate', 'InstallLocal')]
    [string]$Mode = 'Info',
    [string]$Path = '',
    [string]$TargetDir = '.agents/skills/fnt-vietqr-emvco-dynamic-payload'
)

$ErrorActionPreference = 'Stop'
$SkillId = '401'
$SkillSlug = 'fnt-vietqr-emvco-dynamic-payload'
$RepoUrl = 'https://github.com/vbc-official/fnt-vietqr-emvco-dynamic-payload.git'

$RequiredInputs = @(
    @{ Field = 'Mã BIN ngân hàng & Số tài khoản'; Detail = 'Mã BIN 6 số của ngân hàng thụ hưởng (acquirerBin) và số tài khoản hoặc số thẻ nhận tiền (consumerId).' },
    @{ Field = 'Số tiền thanh toán (VND)'; Detail = 'Số nguyên dương VND không có phần thập phân (ví dụ 250000), đưa vào Tag 54 nếu là Dynamic QR.' },
    @{ Field = 'Mã đối soát đơn hàng (Order Code)'; Detail = 'Chuỗi ký tự không dấu, viết liền hoặc phân tách bằng dấu gạch dưới/số (ví dụ DH20261217001), giới hạn độ dài để không bị app ngân hàng cắt bớt.' },
    @{ Field = 'Loại QR & Mã dịch vụ'; Detail = 'Point of Initiation Method (Tag 01: ''11'' cho QR tĩnh, ''12'' cho QR động) và Service Code (''QRIBFTTA'' cho tài khoản hoặc ''QRIBFTTC'' cho thẻ).' }
)
$Checklist = @(
    'Module/hàm sinh VietQR EMVCo payload (kèm unit test đối chiếu vector chuẩn NAPAS).',
    'Hàm tính CRC-16/CCITT-FALSE đã kiểm chứng với ít nhất 5 mẫu payload thực tế.',
    'Quy ước đặt mã đối soát đơn hàng (Order Reference Pattern) chống trùng và dễ parse bằng Regex.',
    'Biên bản test quét thành công trên tối thiểu 3 ứng dụng ngân hàng khác nhau.'
)

switch ($Mode) {
    'Info' {
        [PSCustomObject]@{
            Id = $SkillId
            Slug = $SkillSlug
            Title = 'Tạo mã VietQR chuẩn EMVCo NAPAS 247 động kèm nội dung đối soát đơn'
            Category = 'Tích hợp Web/App & Fintech Việt Nam'
            RequiredInputs = $RequiredInputs.Count
            ChecklistItems = $Checklist.Count
            CloneCommand = "git clone $RepoUrl $TargetDir"
        } | Format-List
    }
    'Checklist' {
        for ($i = 0; $i -lt $Checklist.Count; $i++) {
            Write-Output ("{0}. [ ] {1}" -f ($i + 1), $Checklist[$i])
        }
    }
    'Template' {
        $outPath = if ($Path) { $Path } else { "$SkillSlug-input.json" }
        $tpl = [ordered]@{}
        foreach ($item in $RequiredInputs) { $tpl[$item.Field] = '' }
        $tpl | ConvertTo-Json -Depth 4 | Set-Content -Path $outPath -Encoding UTF8
        Write-Output "Created template at $outPath"
    }
    'Validate' {
        if (-not $Path -or -not (Test-Path $Path)) { throw "Provide an existing JSON file via -Path." }
        $payload = Get-Content -Path $Path -Raw -Encoding UTF8 | ConvertFrom-Json
        $missing = @()
        $present = @()
        foreach ($item in $RequiredInputs) {
            $f = $item.Field
            $val = $payload.$f
            if ($null -eq $val -or [string]::IsNullOrWhiteSpace([string]$val)) { $missing += $f } else { $present += $f }
        }
        [PSCustomObject]@{ Skill = $SkillSlug; Ready = ($missing.Count -eq 0); Present = $present; Missing = $missing } | ConvertTo-Json -Depth 4
        if ($missing.Count -gt 0) { exit 2 }
    }
    'InstallLocal' {
        git clone $RepoUrl $TargetDir
    }
}
