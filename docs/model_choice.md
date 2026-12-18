# Model Choice: Method & Bit-Width Experiment (`TEAM = 21`)

All experiments were run in [project_models.ipynb](file:///c:/Users/Lalithaditya/Desktop/edge_ai_project/project_models.ipynb) using Team 21's five custom quantiser functions (`quantise_tensor`, `calibrate`, `quantise`, `int_forward`, `fake_quant`).

## 1. Held-Out Accuracy & Predicted Size

### Word Model (`[637, 64, 32, 6]` — 43,008 weights, 102 biases)
| Method | Bits | Held-out Accuracy | As-Built Size (`mlp.h`, bytes) | Packed Weight+Bias Size (bytes) |
|---|---:|---:|---:|---:|
| `float` | 32 | 0.875 | 172,440 | 172,440 |
| `ptq` | 8 | **0.875** | 43,416 | 43,416 |
| `ptq` | 6 | 0.875 | 43,416 | 32,664 |
| `ptq` | 4 | 0.875 | 43,416 | 21,912 |
| `ptq` | 2 | 0.569 | 43,416 | 11,160 |
| `qat` | 8 | 0.861 | 43,416 | 43,416 |
| `qat` | 6 | 0.861 | 43,416 | 32,664 |
| `qat` | 4 | 0.861 | 43,416 | 21,912 |
| `qat` | 2 | 0.847 | 43,416 | 11,160 |

### Gesture Model (`[600, 64, 32, 6]` — 40,640 weights, 102 biases)
| Method | Bits | Held-out Accuracy | As-Built Size (`mlp.h`, bytes) | Packed Weight+Bias Size (bytes) |
|---|---:|---:|---:|---:|
| `float` | 32 | 0.942 | 162,968 | 162,968 |
| `ptq` | 8 | 0.950 | 41,048 | 41,048 |
| `ptq` | 6 | 0.933 | 41,048 | 30,888 |
| `ptq` | 4 | 0.933 | 41,048 | 20,728 |
| `ptq` | 2 | 0.533 | 41,048 | 10,568 |
| `qat` | 8 | **0.958** | 41,048 | 41,048 |
| `qat` | 6 | 0.958 | 41,048 | 30,888 |
| `qat` | 4 | 0.958 | 41,048 | 20,728 |
| `qat` | 2 | 0.858 | 41,048 | 10,568 |

*(Note: `mlp.h` stores all `int8` models at 1 byte per weight regardless of bit-width, so sub-8-bit models have the same as-built size and speed on the board without a custom packed kernel.)*

## 2. Assignment 3 & 4 Results Cited
From `../edge_ai_assignment3_4/results_*.json` (Team 21):
- `results_float.json`: `0.9583` (`c`)
- `results_ptq8.json`: `0.9500` (`c`, `ansi`, `simd`)
- `results_ptq2.json`: `0.5000` (`c`), `0.4500` (`ansi`, `simd`) — severe collapse under 2-bit PTQ
- `results_qat2.json`: `0.8250` (`c`), `0.8333` (`ansi`, `simd`) — QAT recovers >32 percentage points at 2 bits

## 3. Final Choice & 6-Line Explanation
**Chosen settings:** Word = **`ptq`, 8-bit** (`model_word.npz`); Gesture = **`qat`, 8-bit** (`model_gesture.npz`).

1. Both `float` models (~172 KB and ~163 KB) are 4x larger than `int8` (~43 KB and ~41 KB) and cannot use the ESP32-S3 ESP-NN `ansi`/`simd` kernels.
2. Consistent with our Assignment 3/4 results (`ptq2` collapsed to 50% while `ptq8` held 95%), 2-bit PTQ collapses on both models here (56.9% word, 53.3% gesture).
3. Although QAT strongly recovers 2-bit accuracy (84.7% word, 85.8% gesture, matching Assignment 4's `qat2` at 82.5–83.3%), `mlp.h` still stores sub-8-bit weights as 1 byte each, giving no memory or speed gain over 8-bit.
4. For the **word model**, `ptq` 8-bit achieves the highest held-out accuracy (**87.5%**, matching `float` and beating `qat` 8-bit's 86.1%).
5. For the **gesture model**, `qat` 8-bit achieves the highest held-out accuracy (**95.8%**, beating both `float` at 94.2% and `ptq` 8-bit at 95.0%).
6. Choosing 8-bit `int8` for both models keeps full accuracy, cuts weight memory by 4x (~84.5 KB total), and enables ESP-NN SIMD acceleration on the board.
