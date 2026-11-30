# Developer Guide | 開發者指南

## English

### Project overview

This Windows command-line project conducts a 10-question, non-clinical student
well-being check-in. After all answers are collected, it retrieves passages from
`reference/`, sends the transcript and selected passages to Google Gemini, prints
the structured assessment, and saves a JSON log.

The local retrieval currently uses simple keyword overlap. It is not a vector
database or a semantic embedding index. The scores are model-generated
self-reflection estimates, not validated clinical measurements or diagnoses.

### Requirements and setup

- Windows
- Python 3.10 or newer
- A Gemini API key for running the interview analysis

From the project root, create a virtual environment if `.venv` does not exist,
then install dependencies into it:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env` and set `GEMINI_API_KEY` to your own key. Do not commit or share the
key. VS Code is configured to use `.venv` as its default interpreter; if needed,
select `.venv\Scripts\python.exe` using **Python: Select Interpreter**.

### Run the application

```powershell
.\.venv\Scripts\python.exe main.py
```

The application reads exactly 10 questions from `question.md`. During the
interview it does not call Gemini or generate analysis between answers. The
transcript is sent for analysis only after the final answer.

### Project layout

```text
main.py                         CLI interview and Gemini integration
question.md                     Ten interview questions
requirements.txt                Python dependencies
.env.example                    Gemini configuration template
reference/                      Local TXT, MD, and PDF reference material
logs/                           Per-assessment JSON transcripts and results
Analysis/analysis_tool.py       Ground-truth comparison and charts
Analysis/bin/                   Ground-truth files, one per subject
Analysis/output/                Evaluator reports and charts
```

### Configuration and implementation notes

- `GEMINI_API_KEY` is required. `GEMINI_MODEL` is optional and defaults to
  `gemini-2.0-flash`.
- Supported reference formats are `.txt`, `.md`, and `.pdf`. PDF extraction
  uses `pikepdf`/qpdf to repair malformed cross-reference tables before
  `pypdf` extracts text. The evaluator uses NumPy, Matplotlib, and Seaborn.
- A subject ID may contain letters, numbers, `_`, and `-`. Each run starts with
  a new in-memory transcript. Logs are timestamped and are not automatically
  deleted or anonymized.
- The full transcript is transmitted to the configured Gemini API after the
  interview. Use test or properly consented data; do not put API keys or
  identifying personal information in source control.
- High-risk resources are printed only when the final model assessment sets
  `high_risk_detected` to `true`. This is not a real-time crisis monitor, and
  automated risk detection may fail.

### Run the evaluator

Create `Analysis/bin/{Subject_ID}.txt` for each ground-truth subject:

```text
Subject_ID: STU_2026_001
Ground_Truth_Anxiety_GAD7: 14
Ground_Truth_Depression_100: 70.0
High_Risk_Ground_Truth: False
```

Anxiety scores use the integer GAD-7 range 0–21. Existing files using the
`Ground_Truth_Anxiety_100` key are still read as raw GAD-7 scores. The matching
AI log must include `ai_evaluation.anxiety_score_gad7` in the same range; the
evaluator does not convert 0–21 scores to 0–100 or use `anxiety_score_100`.

The subject ID should match a corresponding `subject_id` in a JSON file in
`logs/` or `dist/logs/`. The evaluator searches both the project logs folder
and the folder beside the packaged check-in executable. As a convenience,
underscores and hyphens are treated as equivalent when there is no exact match;
if that identifies multiple distinct IDs, the evaluator skips the subject as
ambiguous. The evaluator uses the latest matching log for each subject.

Run the Python evaluator:

```powershell
.\.venv\Scripts\python.exe Analysis\analysis_tool.py
```

Outputs are written to `Analysis/output/`:

- `tucker_congruence_report.txt` — Tucker congruence and high-risk precision /
  sensitivity.
- `cosine_similarity_matrix.png` — pairwise cosine similarities between the
  subjects' AI vectors and ground-truth vectors, with each score normalized to
  its scale maximum before comparing anxiety and depression together.
- `anxiety_confusion_heatmap.png` — anxiety severity counts and percentages.
- `confusion_heatmap.png` — depression severity counts and percentages.

Anxiety severity bands follow GAD-7: Normal (0–4), Mild (5–9), Moderate
(10–14), and Severe (15–21). Depression severity bands are Normal (0–49), Mild
(50–59), Moderate (60–69), and Severe (70–100). These are the evaluator's
configured comparison bands and must not be interpreted as a diagnosis.

### Build the Windows evaluator executable

From the project root:

```powershell
.\.venv\Scripts\python.exe -m PyInstaller --onefile --name Evaluator --distpath Analysis Analysis\analysis_tool.py
```

The executable is written to `Analysis/Evaluator.exe`. Build it on Windows for
Windows; PyInstaller does not cross-compile executables for another operating
system. Keep the matching `Analysis/bin/`, `logs/`, and `Analysis/output/`
folders available when evaluating data.

### Validation

Check application imports and syntax:

```powershell
.\.venv\Scripts\python.exe -c "import main"
.\.venv\Scripts\python.exe -m py_compile main.py Analysis\analysis_tool.py
```

Run the evaluator even when no records are present to confirm it can create the
report and chart files:

```powershell
.\.venv\Scripts\python.exe Analysis\analysis_tool.py
```

## 繁體中文

### 專案概覽

本 Windows 命令列專案會進行 10 題非臨床學生身心狀態訪談。收集全部答案
後，程式會從 `reference/` 擷取相關段落，將完整問答及選取段落傳送至
Google Gemini，顯示結構化分析，並儲存 JSON 日誌。

目前本機檢索採用簡單的關鍵字重疊方式，並非向量資料庫或語意嵌入檢索。
分數是模型產生的自我覺察參考估值，並非經臨床驗證的量表結果或診斷。

### 需求與環境設定

- Windows
- Python 3.10 或更新版本
- 執行訪談分析時需要 Gemini API 金鑰

在專案根目錄執行以下命令；若 `.venv` 尚不存在，先建立虛擬環境，再於
該環境安裝依賴：

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

編輯 `.env`，設定自己的 `GEMINI_API_KEY`。請勿提交或分享金鑰。VS Code
已將 `.venv` 設為預設 Python 解譯器；如有需要，請透過
**Python: Select Interpreter** 選擇 `.venv\Scripts\python.exe`。

### 執行主程式

```powershell
.\.venv\Scripts\python.exe main.py
```

程式會從 `question.md` 讀取 10 條問題。訪談期間不會呼叫 Gemini，也不會
在回答之間產生分析；完整逐字稿只會在最後一題回答後送交分析。

### 專案目錄

```text
main.py                         命令列訪談及 Gemini 串接
question.md                     10 條訪談問題
requirements.txt                Python 依賴套件
.env.example                    Gemini 設定範本
reference/                      本機 TXT、MD、PDF 參考資料
logs/                           每次評估的 JSON 逐字稿及結果
Analysis/analysis_tool.py       Ground Truth 比對及圖表產生工具
Analysis/bin/                   每位受試者一份 Ground Truth 檔案
Analysis/output/                評估報告及圖表
```

### 設定與實作注意事項

- 必須設定 `GEMINI_API_KEY`。`GEMINI_MODEL` 為選填，預設值為
  `gemini-2.0-flash`。
- 參考資料支援 `.txt`、`.md`、`.pdf`；PDF 先由 `pikepdf`/qpdf 修復錯誤的
  cross-reference table，再由 `pypdf` 擷取文字。評估器使用 NumPy、
  Matplotlib 及 Seaborn。
- Subject ID 僅可包含英文字母、數字、底線及連字號。每次執行都會建立
  全新的記憶體逐字稿。日誌以時間戳命名，不會自動刪除或匿名化。
- 訪談完成後，完整逐字稿會傳送至設定的 Gemini API。請使用測試資料或
  已取得適當同意的資料；請勿將 API 金鑰或可識別個人身分的資料提交至
  版本控制。
- 只有當最後模型分析將 `high_risk_detected` 設為 `true` 時，程式才會
  顯示高風險求助資訊。這不是即時危機監測工具；自動風險辨識可能失準。

### 執行評估器

每位 Ground Truth 受試者在 `Analysis/bin/` 中建立一份
`{Subject_ID}.txt`：

```text
Subject_ID: STU_2026_001
Ground_Truth_Anxiety_GAD7: 14
Ground_Truth_Depression_100: 70.0
High_Risk_Ground_Truth: False
```

焦慮分數使用 GAD-7 的整數範圍 0–21。為相容舊資料，評估器仍會讀取
`Ground_Truth_Anxiety_100` 欄位，但欄位值也會直接視為 GAD-7 分數。
相符的 AI 日誌必須包含範圍相同的 `ai_evaluation.anxiety_score_gad7`；
評估器不會將 0–21 換算為 0–100，也不會使用 `anxiety_score_100`。

Subject ID 應與 `logs/` 或 `dist/logs/` 中某個 JSON 檔案的 `subject_id`
相同。評估器會同時搜尋專案日誌資料夾與打包版主程式旁的日誌資料夾。若
沒有完全相符的 ID，底線與連字號會視為相同；若因此找到多個不同 ID，評估器
會略過該受試者以避免配對錯誤。評估器會使用每位受試者最新的相符日誌。

執行 Python 評估器：

```powershell
.\.venv\Scripts\python.exe Analysis\analysis_tool.py
```

輸出會寫入 `Analysis/output/`：

- `tucker_congruence_report.txt`：Tucker 一致性及高風險辨識的精確率／
  敏感度。
- `cosine_similarity_matrix.png`：受試者 AI 向量與 Ground Truth 向量的
  成對餘弦相似度；比較焦慮與抑鬱時，兩種分數會先各自依滿分正規化。
- `anxiety_confusion_heatmap.png`：焦慮嚴重程度數量及百分比熱圖。
- `confusion_heatmap.png`：抑鬱嚴重程度數量及百分比熱圖。

焦慮嚴重程度依 GAD-7 區間判定：Normal（0–4）、Mild（5–9）、Moderate
（10–14）及 Severe（15–21）。抑鬱嚴重程度區間為 Normal（0–49）、
Mild（50–59）、Moderate（60–69）及 Severe（70–100）。這些僅為評估器
設定的比較區間，不代表臨床診斷。

### 建置 Windows 評估器執行檔

在專案根目錄執行：

```powershell
.\.venv\Scripts\python.exe -m PyInstaller --onefile --name Evaluator --distpath Analysis Analysis\analysis_tool.py
```

執行檔會產生於 `Analysis/Evaluator.exe`。請在 Windows 上建置 Windows
執行檔；PyInstaller 不會為其他作業系統進行交叉編譯。評估資料時，請保留
相應的 `Analysis/bin/`、`logs/` 及 `Analysis/output/` 資料夾。

### 驗證

檢查主程式匯入及 Python 語法：

```powershell
.\.venv\Scripts\python.exe -c "import main"
.\.venv\Scripts\python.exe -m py_compile main.py Analysis\analysis_tool.py
```

即使目前沒有評估紀錄，也可執行評估器確認報告及圖表檔能正常產生：

```powershell
.\.venv\Scripts\python.exe Analysis\analysis_tool.py
```
