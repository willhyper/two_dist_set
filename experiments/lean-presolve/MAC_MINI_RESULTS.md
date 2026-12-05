# Mac mini 實測：Lean presolve 原型

在 Mac mini 上重現 `(21,10,4,5)` 的搜尋節點 **221 → 0**，兩條路徑均為零解。正向對照 `(13,6,2,3)` 兩條路徑均完整找到唯一解，且與資料庫的完整 canonical matrix 逐位元組一致。

附件八個原始檔案保持不變；原求解器 `src/srg/` 沒有修改。此原型僅透過獨立 driver 呼叫，不是預設求解流程的一部分。

## 環境與量測方式

- Mac mini Mac16,11，Apple M4 Pro，14 核心，64 GiB RAM；macOS 27.0.1 (26A434)。
- Python 3.9.6、NumPy 2.0.2；Lean 4.27.0、Lake 5.0.0-src+db93fe1。
- 原求解器基準 commit：`183610845eb3b85172304e39820cf2114d232eff`。
- 固定 Python canonical backend，BLAS 單執行緒；串列、無解數上限的完整搜尋。
- 每個案例、模式各五次，在新的 Python 子程序中執行；交替兩模式的先後順序。下表時間為中位數。
- solve 時間從模組載入後開始，包含 Lean 子程序的啟動與執行，排除搜尋後的解驗證。CPU 為 Python 加上已回收 Lean 子程序的 user/system CPU。
- 測量期間原有 14-worker `(36,14,4,6)` 長跑持續執行，未停止或重啟。因此 wall time 受背景負載影響，不能當作獨占機器的速度。
- `advance` 呼叫數是此處的「搜尋節點」定義，不等於所有內部候選列或 canonicalization 次數。

## 結果

| Quest | 模式 | 解數 | seed 次數 | advance 次數 | spectral.feasible 次數 | CPU 秒 | Wall 秒 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| (21, 10, 4, 5) | baseline | 0 | 1 | 221 | 567 | 1.695175 | 1.900878 |
| (21, 10, 4, 5) | lean | 0 | 0 | 0 | 0 | 0.056522 | 0.064069 |
| (13, 6, 2, 3) | baseline | 1 | 1 | 12 | 13 | 0.009675 | 0.009679 |
| (13, 6, 2, 3) | lean | 1 | 1 | 12 | 13 | 0.061406 | 0.066545 |

負例的 solve CPU 約改善 **30.0 倍**，wall 約改善 **29.7 倍**。0 個搜尋節點仍需執行 Lean 前置判定，並非零 CPU 成本。

正向對照沒有節點縮減；CPU 從約 0.009675 秒增至 0.061406 秒。此極小案例的 Lean 啟動／判定成本超過原本搜尋時間，因此不是所有輸入都會加速。

所有 20 次執行均驗證完整解集合；每個非空解另通過 `PartialSRG.solved()` 的精確 SRG 方程檢查，無重複圖類別。負例使用 baseline 的完整窮舉與 Lean 的已證明拒絕條件互相對照，沒有時間截斷。

`mac-mini.json` 另保留每次原始時間、計數、完整 canonical matrix 編碼，以及 worker 全程序 wall time。全程序時間包含 interpreter、匯入、計數包裝及驗證，故不是未修改 driver CLI 的啟動時間。

## 建置與形式證明

依附件 README 使用鎖定依賴建置，`LEAN_NUM_THREADS=2`。一次性建置成本與上方執行時間分開：

| 階段 | Wall 秒 | CPU 秒 |
| --- | ---: | ---: |
| lake_update | 52.526 | 65.982 |
| mathlib_cache | 24.003 | 27.102 |
| lake_build | 390.812 | 668.123 |

以上不包含 Elan／Lean toolchain 的安裝時間。`lake build` 成功完成 4,307 項工作，同時建置 executable 與證明庫。Lean 核心接受 `SRG.reject_sound`，列出的公理為 `[propext, Classical.choice, Quot.sound]`，沒有 `sorryAx`。

編譯後 executable 對 `21 10 4 5` 回傳 `infeasible`，對 `13 6 2 3` 回傳 `search`。未修改的 Python driver CLI 亦分別在 baseline／Lean 模式得到 0／1 個解。

規則只涵蓋 conference 參數 `(4t+1,2t,t−1,t)` 的必要條件：頂點數必須是兩整數平方和。21 不符合，13 符合。`search` 代表仍需原求解器判定，並不是 Lean 證明存在。

## 重跑

先依 [原始 README](README.md) 完成建置，再於專案根目錄、具備專案依賴的 Python 環境執行：

```sh
python experiments/lean-presolve/measure_mac_mini.py \
  --repeats 5 --output experiments/lean-presolve/results/mac-mini.json
```

量測程式自行固定 `PYTHONPATH`、Python canonical backend 與 BLAS 設定。未覆寫資料庫或其歷史效能數字。

- [原始量測 JSON](results/mac-mini.json)、[摘要 CSV](results/mac-mini.csv)
- [環境、附件校驗碼與依賴版本](results/provenance.json)
- [建置與證明檢查](results/build.json)、[原始 driver CLI 檢查](results/cli-checks.json)
