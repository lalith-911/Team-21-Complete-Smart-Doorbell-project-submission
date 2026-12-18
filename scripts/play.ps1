param(
    [Parameter(Mandatory=$true)]
    [string]$Port,
    [Parameter(ValueFromRemainingArguments=$true)]
    [string[]]$PlayArgs
)

$ErrorActionPreference = "Stop"
$Py = ".\.venv\Scripts\python.exe"

& $Py board_link.py --port $Port send "PLACE word sram"
& $Py board_link.py --port $Port send "PLACE gesture sram"
& $Py board_link.py --port $Port send "KERNEL word simd"
& $Py board_link.py --port $Port send "KERNEL gesture simd"
& $Py board_link.py --port $Port send "SET word_hop=5 word_thr=0.8 word_need=3 word_cool=1.0 gest_hop=15 gest_thr=0.8 gest_need=2 gest_cool=3.0 awake=6.0 wake_sum=1.3"
& $Py board_link.py --port $Port send "GET"

& $Py play_scene.py --team 21 --port $Port @PlayArgs
