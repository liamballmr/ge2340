# User Guide | 使用者指南

## English

### What this program does

This command-line program asks 10 open-ended questions about mood, worry,
physical tension, sleep, energy, stress, focus, interests, appetite, and outlook.
After the final answer, it sends the interview to Google Gemini for informal
self-reflection feedback and practical suggestions informed by local reference
files.

**This is not a medical service. It does not diagnose or replace a qualified
health professional. AI-generated scores and risk assessments may be inaccurate.**

### Before your first session

To use the prebuilt Windows application, no Python installation is required.
Copy `.env.example` to `.env` beside `StudentMentalHealthCheckin.exe`, add your
Gemini API key to `.env`, then double-click the executable. Keep the executable
in a folder where you can write files; assessment logs are saved beside it.

1. Install Python 3.10 or newer.
2. Open PowerShell in the project folder.
3. Create the virtual environment and install the project dependencies:

   ```powershell
   py -3 -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

4. Copy `.env.example` to `.env`:

   ```powershell
   Copy-Item .env.example .env
   ```

5. Open `.env` in a text editor, replace `your_api_key_here` with your Gemini
   API key, and save the file. Do not share the key.

### Start a check-in

Run this command from the project folder:

```powershell
.\.venv\Scripts\python.exe main.py
```

Enter a unique Subject ID using letters, numbers, underscores, or hyphens, for
example `STU_2026_001`. Answer each question and press Enter. Empty answers are
not accepted. The program proceeds through all 10 questions before showing the
analysis.

After the interview, the program displays estimated anxiety and depression
scores, a status summary, sleep/stress/emotional notes, and self-regulation
suggestions. The GAD-7-like anxiety estimate is reported on a 0–21 scale; the
depression estimate remains on a 0–100 scale. Neither score is equivalent to a
completed clinical questionnaire.

### Your data and privacy

- Your answers are saved in a JSON file under `logs/`. The file includes the
  Subject ID, timestamp, full question-and-answer transcript, and AI assessment.
- After you finish all questions, the full transcript is sent to Google Gemini
  using the API key configured in `.env`.
- Do not enter your name, student number, contact details, or other identifying
  or highly sensitive information. Use a random study ID, not an ID that
  identifies you.
- Anyone with access to the project folder may be able to read the logs. Store
  the folder securely and follow your institution's consent and data-retention
  rules. This program does not automatically delete logs.

### If you may be in immediate danger

Do not wait for or rely on the AI assessment. Contact emergency services or a
trusted person now. In Hong Kong, call **999** for immediate emergencies. The
Samaritans Hong Kong 24-hour hotline is **+852 2896 0000**. CityU students can
contact Student Development Services (SDS) at **(852) 3442 8478** or visit the
[CityU SDS counselling service page](https://www.cityu.edu.hk/sds/web/active_scholarship_student_counselling.shtml).

## 繁體中文

### 程式用途

本命令列程式會就情緒、擔憂、身體緊繃、睡眠、精力、壓力、專注力、興趣、
食慾及未來展望提出 10 條開放式問題。完成最後一題後，程式會將訪談內容
傳送至 Google Gemini，產生供自我覺察參考的回饋及實用建議，並參考本機
參考資料。

**本程式並非醫療服務，不會提供診斷，也不能取代合資格醫護或心理健康
專業人士。AI 分數及風險判斷可能不準確。**

### 首次使用前

如使用預先建立的 Windows 程式，無須安裝 Python。將 `.env.example` 複製為
`StudentMentalHealthCheckin.exe` 同一資料夾中的 `.env`，填入 Gemini API
金鑰後即可雙擊執行。請將程式放在可寫入的資料夾；評估日誌會儲存在程式
旁的 `logs` 資料夾。

1. 安裝 Python 3.10 或更新版本。
2. 在專案資料夾開啟 PowerShell。
3. 建立虛擬環境並安裝專案依賴套件：

   ```powershell
   py -3 -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

4. 將 `.env.example` 複製為 `.env`：

   ```powershell
   Copy-Item .env.example .env
   ```

5. 使用文字編輯器開啟 `.env`，將 `your_api_key_here` 替換為自己的
   Gemini API 金鑰，然後儲存。請勿分享金鑰。

### 開始評估

在專案資料夾執行：

```powershell
.\.venv\Scripts\python.exe main.py
```

輸入唯一的 Subject ID，只可使用英文字母、數字、底線或連字號，例如
`STU_2026_001`。逐題回答並按 Enter。答案不能留空。程式會先完成全部
10 題，才顯示分析。

訪談完成後，程式會顯示焦慮及抑鬱估計分數、狀態摘要、睡眠／壓力／情緒
分析，以及自我調節建議。GAD-7 類焦慮估計使用 0–21 分；抑鬱估計仍使用
0–100 分。兩者均不等同完成正式臨床量表。

### 個人資料與私隱

- 答案會以 JSON 檔案儲存在 `logs/`，內容包括 Subject ID、時間、完整
  問答逐字稿及 AI 評估結果。
- 完成全部問題後，完整逐字稿會透過 `.env` 設定的 API 金鑰傳送至
  Google Gemini。
- 請勿輸入姓名、學生編號、聯絡資料或其他可識別個人身分／高度敏感的
  資料。請使用隨機研究代碼，不要使用可識別自己的 ID。
- 能存取專案資料夾的人可能可以讀取日誌。請妥善保管資料夾，並遵守所屬
  機構的同意及資料保存規定。本程式不會自動刪除日誌。

### 如你正面對即時危險

請勿等待或依賴 AI 評估。請立即聯絡緊急服務或可信任的人。在香港遇到
即時緊急情況請致電 **999**。Samaritans 香港 24 小時熱線為
**+852 2896 0000**。CityU 學生可聯絡學生發展處（SDS），電話
**(852) 3442 8478**，或瀏覽
[CityU SDS 心理輔導服務網頁](https://www.cityu.edu.hk/sds/web/active_scholarship_student_counselling.shtml)。
