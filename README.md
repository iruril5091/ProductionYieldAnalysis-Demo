# Production Yield Analysis Demo

Python / Tkinter 生產良率分析工具展示。這個版本保留五個工作分頁的原始工作流程與核心演算法，並以虛構資料與本機設定取代環境專屬資訊。

**此為獨立作品集展示版，不應視為實際工廠的製程規格。** 所有預設站點、缺陷代號、量測界限、門檻、批號及資料均為人工示範值；不含實際伺服器、FTP 登入資料或生產紀錄。原始檔案與公司設定不屬於此公開倉庫。

## 功能

| 分頁 | 保留的工作流程 |
| --- | --- |
| Download FTP Files | 選擇目錄、檔名搜尋、依時間排序、多檔下載；預設為離線模擬 FTP |
| RTP | CSV 匯入、量測篩選、依 chip 分組平均、選定 chip 顯示、CSV 儲存 |
| MT Yield | 選資料夾、合併符合格式的 CSV、排除空白量測欄位、統計 O/X 與良率、顯示批號 |
| ASM Yield | 缺陷 CSV 匯入、缺陷代號分類、逐 chip 計數、不同門檻良率、Pivot Table |
| PN Yield | 選資料夾、多檔 CSV 合併、資料清理、站點驗證、Treeview 預覽、O/X 與良率 |

公開版使用範例參數，保留原本分組、條件比較、計數及良率計算的運算方式。

## 執行（Windows / VS Code）

建議 Python 3.10+，需 Tkinter（Windows Python 一般內建）。

```bash
python -m pip install -r requirements.txt
python demo_config.py
python gui.py
```

`demo_config.py` 會產生本機虛構 CSV 範例；GUI 啟動也會自動建立缺少的範例。依分頁選擇 `demo_data/measurements`、`demo_data/batch-yield`、`demo_data/defect-yield` 或 `demo_data/combined-yield` 中的檔案或資料夾。FTP 分頁可輸入 `_sum` 搜尋，再下載至自己的測試資料夾，預設不會發出網路請求。

初始的簡易命令列良率展示仍保留：

```bash
python main.py sample_batches.csv --output yield_summary.csv
```

## 本機自訂設定

`settings.example.json` 是虛構參數示範。需要自訂時，另存為公開倉庫之外的私人 JSON，使用環境變數 `YIELD_ANALYSIS_CONFIG` 指定路徑。勿提交實際設定。

預設的 `YIELD_FTP_MODE=demo` 不需要帳密。若你自己的環境已允許連線，才自行設定 `YIELD_FTP_MODE=ftps` 及本機環境變數 `YIELD_FTP_HOST`、`YIELD_FTP_USER`、`YIELD_FTP_PASSWORD`（選用 `YIELD_FTP_PORT`）。若必須使用舊式 FTP，`ftp` 模式需自行明確啟用；此協定不加密，請優先選擇 FTPS。永遠不要將真實主機、帳密、目錄或製程資料放入 GitHub。

## 測試

```bash
python -m unittest -v
```

包含初始 CLI 單元測試及五個 GUI 工作流程的功能測試，皆使用虛構資料及本機模擬 FTP，不會連線到實際工廠伺服器。

## 檔案

- `gui.py`：五分頁 Tkinter 應用程式
- `demo_config.py`：可配置參數、生成虛構資料及離線 FTP 模擬
- `settings.example.json`：虛構站點、代號與門檻設定
- `test_gui.py`：分析、匯出及下載流程測試
- `main.py`、`sample_batches.csv`、`test_main.py`：原本的簡易 CLI 展示及測試
