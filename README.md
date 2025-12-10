# OmniConvert - Professional File Converter

**OmniConvert** is a powerful, multi-threaded desktop application designed for efficient batch file conversion and compression. Built with Python and CustomTkinter, it offers a modern, dark-mode friendly interface to handle your document and image processing needs.

## Features | 功能特色

- **Batch Conversion**: Convert entire folders of Documents (Word, Excel, PPT) and Images.
- **Dual Modes**: Specialized tabs for "Convert" and "Compress".
- **Advanced PDF Handling**: 
    - Convert PDF pages to Images (PNG, JPG, etc.).
    - Convert PDF to Word (.docx).
    - Chain conversions (e.g., Office Doc -> PDF -> Images).
- **Smart Compression**: 
    - Compress Images with visual quality control (slider).
    - Iterative compression ensures output is strictly smaller than input.
    - PDF compression (deflate & garbage collection).
- **User-Friendly**: 
    - **Persistence**: Remembers your last used output folder.
    - **Undo**: "Delete Last Output" button to quickly cleanup generated files from the last run.
    - **Logging**: Detailed log window showing success/failure and skipped files.
    - **Copy Unsupported**: Option to copy files that don't match the conversion criteria to the output folder instead of skipping them.

---

## Installation | 安裝說明

1. **Install Python**: Ensure you have Python 3.10 or newer installed.
2. **Setup Virtual Environment** (Recommended):
   ```bash
   python -m venv venv
   # Windows
   .\venv\Scripts\activate
   # Mac/Linux
   source venv/bin/activate
   ```
3. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```
4. **Run the App**:
   ```bash
   python src/main.py
   ```

---

## User Guide (English)

### 1. Convert Tab
This tab is for transforming files from one format to another.
- **Input**: Click `+ Add Folder` or `+ Add File(s)`. You can check "Recursive" for folders to search subdirectories.
- **Output Folder**: Select where you want the converted files to go. The app remembers this for next time.
- **Mode**: Choose your operation:
    - *All to PDF*: Converts Docs and Images to PDF.
    - *Docs to Images*: Converts Office docs to PDF, then extracts images.
    - *PDF to Images*: Extracts all pages as images.
    - ...and more.
- **Target Image Format**: If converting to images, select PNG, JPG, WEBP, etc.
- **Copy Unsupported**: If checked, files that can't be converted in the selected mode will be copied to the output folder as-is.
- **Delete Last Output**: Made a mistake? Click this to delete all files created in the last run.

### 2. Compress Tab
This tab is solely for reducing file size.
- **Input**: Select images or PDFs.
- **Quality Slider**: Adjust from 10 (Low Quality / High Compression) to 95 (High Quality).
- **Process**: Click Start. The app will try to reduce the file size. If the compressed version isn't smaller, it will discard it or try harder.

---

## 使用說明 (繁體中文)

### 1. 轉檔 (Convert)
用於將檔案從一種格式轉換為另一種格式。
- **輸入 (Input)**：點擊 `+ Add Folder` (新增資料夾) 或 `+ Add File(s)` (新增檔案)。若勾選 "Recursive" (遞迴)，則會搜尋子資料夾中的檔案。
- **輸出資料夾 (Output Folder)**：選擇轉檔後的檔案存放位置。程式會自動記住您上次的選擇。
- **模式 (Mode)**：選擇您要執行的操作：
    - *All to PDF*：將文件與圖片轉為 PDF。
    - *Docs to Images*：將 Office 文件轉為 PDF 後，再轉存為圖片。
    - *PDF to Images*：將 PDF 的每一頁轉存為圖片。
    - ...等其他模式。
- **目標圖片格式 (Target Image Format)**：若轉換目標為圖片，可選擇 PNG, JPG, WEBP 等格式。
- **複製不支援的檔案 (Copy unsupported)**：若勾選此項，無法被當前模式轉換的檔案將會直接複製到輸出資料夾，而不會被略過。
- **刪除上次輸出 (Delete Last Output)**：操作錯誤？點擊此按鈕可一鍵刪除上一次執行所產生的所有檔案。

### 2. 壓縮 (Compress)
專用於縮小檔案大小。
- **輸入**：選擇圖片或 PDF 檔案。
- **品質滑桿 (Quality Slider)**：調整範圍從 10 (低畫質/高壓縮) 到 95 (高畫質)。
- **開始**：點擊 Start。程式會嘗試縮小檔案。如果壓縮後的檔案沒有變小，程式會自動捨棄或嘗試更強的壓縮參數。
