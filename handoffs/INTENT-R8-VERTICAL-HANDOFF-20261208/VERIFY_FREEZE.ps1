param([switch]$Start)

$ErrorActionPreference = 'Stop'
$repository = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../..')).Path
$freeze = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'FREEZE.json') -Raw -Encoding UTF8 | ConvertFrom-Json

function Test-FrozenFile($RelativePath, $ExpectedHash) {
    $file = Join-Path $repository $RelativePath
    return (Test-Path -LiteralPath $file -PathType Leaf) -and
        ((Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash -ieq $ExpectedHash)
}

$failed = @($freeze.frozen_files | Where-Object {
    -not (Test-FrozenFile $_.path $_.sha256)
})
if ($failed.Count) {
    throw "冻结文件缺失或有差异：$($failed.path -join ', ')"
}
Write-Output "冻结文件 $($freeze.frozen_files.Count)/$($freeze.frozen_files.Count) 匹配。"

foreach ($group in $freeze.references) {
    $missing = @($group.files | Where-Object {
        -not (Test-FrozenFile $_.path $_.sha256)
    })
    if ($missing.Count) {
        Write-Warning "$($group.name) 参考文件缺失或变更：$($missing.path -join ', ')"
    } else {
        Write-Output "$($group.name) 参考文件 $($group.files.Count)/$($group.files.Count) 匹配。"
    }
}

if ($Start) {
    $head = git -C $repository rev-parse HEAD
    if ($LASTEXITCODE -ne 0 -or $head -cne $freeze.baseline.intent_head) {
        throw "意图仓 HEAD 与冻结基线不符：$head"
    }
    $manifest = Get-Content -LiteralPath (Join-Path $repository $freeze.baseline.r7_manifest) -Encoding UTF8
    $mismatches = @(foreach ($row in $manifest) {
        if ($row -notmatch '^([0-9a-f]{64})  (.+)$') {
            "无效清单行 $row"
        } else {
            $expectedHash = $Matches[1]
            $relativePath = $Matches[2]
            if (-not (Test-FrozenFile $relativePath $expectedHash)) {
                $relativePath
            }
        }
    })
    if ($mismatches.Count) {
        throw "R7 基线有差异：$($mismatches -join ', ')"
    }
    Write-Output "R7 基线 $($manifest.Count)/$($manifest.Count) 匹配。"
}
