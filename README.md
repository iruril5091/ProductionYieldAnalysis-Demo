# Production Yield Analysis Demo

獨立製作的 Python 生產良率分析展示專案，著重 CSV 驗證、分組彙總、加權良率與報表匯出。

This standalone portfolio example uses **fictional sample data** only. It is not production software and does not contain or connect to any employer's systems, credentials, manufacturing process rules, or internal data.

## 操作方式 / Usage

Python 3.10+，無須額外套件。

```bash
python main.py sample_batches.csv --output yield_summary.csv
python -m unittest -v
```

輸入欄位：batch_id、product、inspected、rejected。

良率 = (檢驗數量 - 不合格數量) / 檢驗數量 × 100%；依產品彙總時以實際數量加權。
資料驗證包含重複批號、空白必要欄位、非整數及不合理數量。
輸出為 CSV，可由試算表軟體開啟。

## 檔案

- main.py：CSV 驗證、彙總、匯出與命令列介面
- sample_batches.csv：人工建立的虛構示範資料
- test_main.py：單元測試

請勿將真實工廠資料、帳密、網路資訊或機密檔案提交到任何公開倉庫。
