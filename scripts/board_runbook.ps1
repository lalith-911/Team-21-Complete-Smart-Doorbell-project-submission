param(
    [Parameter(Mandatory=$true)]
    [string]$Port,
    [switch]$WithHub
)

$ErrorActionPreference = "Stop"
$Py = ".\.venv\Scripts\python.exe"

Write-Host "=== Ensure Day 1 scene exists (team 21) ==="
if (-not (Test-Path "scene_21.npz")) {
    & $Py door_scene.py --team 21
}

Write-Host "`n=== 1. Board info (expect PONG, both models, espnn=yes) ==="
& $Py board_link.py --port $Port info

Write-Host "`n=== 2. Stress test (--stress 2, 2 x 5 min) ==="
& $Py board_check.py --port $Port --team 21 --stress 2

Write-Host "`n=== 3. Benchmark placements & kernels (writes board_check.json) ==="
& $Py board_check.py --port $Port

Write-Host "`n=== 4. Day 1, final settings, kernel c (no hub) ==="
& $Py board_link.py --port $Port send "KERNEL word c"
& $Py board_link.py --port $Port send "KERNEL gesture c"
& $Py play_scene.py --team 21 --port $Port --tag d1_final_c --note "Day 1 final defaults (wake_sum=1.3), kernel c"

Write-Host "`n=== 5. Day 1, final settings, kernel simd (no hub) ==="
& $Py board_link.py --port $Port send "KERNEL word simd"
& $Py board_link.py --port $Port send "KERNEL gesture simd"
& $Py play_scene.py --team 21 --port $Port --tag d1_final_simd --note "Day 1 final defaults (wake_sum=1.3), kernel simd"

Write-Host "`n=== 6. Day 1, tuned settings without wake_sum (wake_sum=0), kernel c (no hub) ==="
& $Py board_link.py --port $Port send "KERNEL word c"
& $Py board_link.py --port $Port send "KERNEL gesture c"
& $Py play_scene.py --team 21 --port $Port --set wake_sum=0 --tag d1_tuned --note "Day 1 tuned settings without wake_sum improvement, kernel c"

Write-Host "`n=== 7. Day 1, ORIGINAL kit settings, kernel c (no hub) ==="
& $Py board_link.py --port $Port send "KERNEL word c"
& $Py board_link.py --port $Port send "KERNEL gesture c"
& $Py play_scene.py --team 21 --port $Port --set word_hop=10 word_thr=0.8 word_need=2 word_cool=1.0 gest_hop=10 gest_thr=0.8 gest_need=2 gest_cool=2.0 awake=6.0 wake_sum=0 --tag d1_baseline --note "Day 1 original kit defaults via --set, kernel c"

if ($WithHub) {
    Write-Host "`n=== 8. Day 1, final settings + hub (requires A1 on 8001 and hub on 8000) ==="
    & $Py board_link.py --port $Port send "KERNEL word simd"
    & $Py board_link.py --port $Port send "KERNEL gesture simd"
    & $Py play_scene.py --team 21 --port $Port --hub http://localhost:8000 --tag d1_hub --note "Day 1 final with hub and A1 battery model"
}
