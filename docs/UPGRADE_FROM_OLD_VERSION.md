# 📦 Upgrade Guide from Old Version to New Version

> Upgrading from Desktop Version (C:\Users\13522\Desktop\TAWA-main) to Enhanced Version

---

## 🔄 Version Differences Overview

| Module | Old Version | New Version | Changes |
|--------|-------------|-------------|---------|
| **Frontend Components** | 2 components | 5 components | +3 new components |
| **API Endpoints** | 4 endpoints | 8 endpoints | +4 new endpoints |
| **Frontend Dependencies** | Basic packages | +dayjs, +xlsx | +2 new libraries |
| **Lines of Code** | ~900 lines | ~1200 lines | +33% functionality |
| **Features** | Basic review | Draft+History+Images | +3 major features |

---

## 📂 File Replacement Checklist

### ⚠️ Must-Replace Core Files

```
✅ api/main.py                        [77 lines → 202 lines]
   - Added 3 API endpoints
   - Added serialization functions
   - Added error handling

✅ api/task_review_handler.py         [681 lines → 1003 lines]
   - Added draft save functionality
   - Added reviewed query
   - Added safe type conversion
   - Excel version management

✅ frontend/ (entire directory)
   ├── package.json                   [Added 2 dependencies]
   ├── src/App.tsx                    [25 lines → 105 lines]
   ├── src/components/
   │   ├── TaskListView.tsx           [Enhanced]
   │   ├── TaskDetailView.tsx         [Enhanced]
   │   ├── DraftTasks.tsx             [🆕 New]
   │   ├── ReviewedDocuments.tsx      [🆕 New]
   │   └── PdfCanvasViewer.tsx        [🆕 New]
   └── src/services/api.ts            [Added API calls]

⚙️ form_recognizer.py                [Lines 24-33 modified]
   - compile=False parameter
   - Gemini model configuration
   - Commented out BracketColumnEraser
```

### ✅ Files That Can Be Kept (Unchanged)

```
✅ config/database.py                 [Identical]
✅ models/type.py                     [Identical]
✅ models/task.py                     [Identical]
✅ run_api.py                         [Identical]
✅ task_creator.py                    [Identical]
✅ requirements.txt                   [Identical]
✅ digit_model.h5                     [Identical]
```

---

## 🚀 Upgrade Steps (Detailed)

### Step 1: Backup Old Version

```bash
# Create complete backup
xcopy "C:\Users\13522\Desktop\TAWA-main" "C:\Users\13522\Desktop\TAWA-main-backup" /E /I /H

# Or just backup key configuration
copy "C:\Users\13522\Desktop\TAWA-main\.env" "C:\Users\13522\Desktop\backup_.env"
```

---

### Step 2: Replace Backend Files

#### Method A: Complete Replacement (Recommended)
```bash
# 1. Backup .env file
copy ".env" "env_backup.txt"

# 2. Delete old api folder
rmdir /S /Q "api"

# 3. Copy new api folder
xcopy "[new_version_path]\api" "api" /E /I /H

# 4. Restore .env file
copy "env_backup.txt" ".env"
```

#### Method B: Manually Replace Individual Files
```bash
# Replace api/main.py
copy "[new_version_path]\api\main.py" "api\main.py"

# Replace api/task_review_handler.py  
copy "[new_version_path]\api\task_review_handler.py" "api\task_review_handler.py"

# Replace form_recognizer.py
copy "[new_version_path]\form_recognizer.py" "form_recognizer.py"
```

---

### Step 3: Upgrade Frontend

```bash
# 1. Backup old frontend (optional)
rename frontend frontend_old

# 2. Copy new frontend
xcopy "[new_version_path]\frontend" "frontend" /E /I /H

# 3. Enter frontend directory
cd frontend

# 4. Install new dependencies (including dayjs and xlsx)
npm install

# 5. Return to project root
cd ..
```

---

### Step 4: Create Required Directories

```bash
# Create Excel output directory
mkdir "D:\File\AI\TAWA\data\inbox\Input"
```

**⚠️ Important**: If the path is different, modify line 842 in `api/task_review_handler.py`:
```python
output_dir = Path(r"D:\File\AI\TAWA\data\inbox\Input")
```

---

### Step 5: Verify Upgrade

#### Check File Integrity
```bash
# Check backend files
dir api\main.py
dir api\task_review_handler.py

# Check frontend components
dir frontend\src\components\DraftTasks.tsx
dir frontend\src\components\ReviewedDocuments.tsx
dir frontend\src\components\PdfCanvasViewer.tsx

# Check dependencies
type frontend\package.json | findstr "dayjs"
type frontend\package.json | findstr "xlsx"
```

#### Startup Testing
```bash
# 1. Start backend
python run_api.py

# Should see:
# ✅ Successfully connected to MongoDB
# ✅ Application startup complete

# 2. Start frontend (new window)
cd frontend
npm start

# Should see:
# ✅ Compiled successfully
# ✅ Browser automatically opens http://localhost:3000
```

---

## 🧪 Feature Verification

### Verification 1: Check API Endpoints

Visit http://localhost:8000/docs (FastAPI auto-documentation)

**Should see 8 endpoints:**
- ✅ GET `/api/tasks/human-review`
- ✅ GET `/api/tasks/reviewed` 🆕
- ✅ GET `/api/tasks/drafts` 🆕
- ✅ GET `/api/tasks/{task_id}`
- ✅ PUT `/api/tasks/{task_id}/review`
- ✅ PUT `/api/tasks/{task_id}/draft` 🆕
- ✅ GET `/api/images/{pdf_name}/{image_prefix}` 🆕
- ✅ GET `/api/files/{task_id}/preview`

### Verification 2: Check Frontend Interface

Open http://localhost:3000

**Should see:**
- ✅ 3 tab navigation at the top
  - 📋 Pending Review
  - ✏️ Draft Tasks
  - ✅ Reviewed Documents
- ✅ Modern card-based layout
- ✅ Task list loads normally

### Verification 3: Test New Features

Follow `NEW_FEATURES_TEST_GUIDE.md` for complete testing

---

## 🔧 Configuration Adjustments

### Modify Excel Output Path (If Needed)

Edit `api/task_review_handler.py`, find line 842:

```python
# Before
output_dir = Path(r"D:\File\AI\TAWA\data\inbox\Input")

# After (change to your path)
output_dir = Path(r"C:\Users\YourName\Desktop\TAWA_Output")
```

### Adjust Image API Path (If Needed)

Edit `api/main.py`, find line 140:

```python
current_dir = Path(os.getcwd())
gemini_output_dir = current_dir / "gemini_output"
```

---

## 📊 Before and After Upgrade Comparison

### Database Structure Changes

#### New Fields Added to Task Documents
```javascript
// Old Version
{
  "_id": ObjectId,
  "status": "PENDING",
  "rawdata": {...},
  "fixed_data": {...}  // Only exists after review
}

// New Version
{
  "_id": ObjectId,
  "status": "PENDING" / "CLOSED",
  "rawdata": {...},
  "draft": {              // 🆕 Draft data
    "corrected_pages_data": [...],
    "comments": "...",
    "saved_at": "2025-01-15T10:30:00"
  },
  "fixed_data": {
    "corrected_pages_data": [...],
    "action": "approve",
    "comments": "...",
    "reviewed_at": "2025-01-15T11:00:00",
    "excel_file": "D:/File/.../YYYYMMDD_TaskID_v1.xlsx"  // 🆕
  }
}
```

### Frontend Route Changes

```javascript
// Old Version
<Routes>
  <Route path="/" element={<TaskListView />} />
  <Route path="/task/:taskId" element={<TaskDetailView />} />
</Routes>

// New Version
<Routes>
  <Route path="/" element={<TaskListView />} />
  <Route path="/task/:taskId" element={<TaskDetailView />} />
  <Route path="/drafts" element={<DraftTasks />} />        🆕
  <Route path="/reviewed" element={<ReviewedDocuments />} /> 🆕
</Routes>
```

---

## ⚠️ Important Notes

### 1. Data Compatibility
- ✅ **Backward Compatible**: New version can read old version data
- ⚠️ **Draft Feature**: Old data doesn't have draft field, displays normally
- ⚠️ **Excel Files**: Old review records don't have excel_file field, displays as empty

### 2. API Mode
Ensure `.env` file has:
```env
API_MODE=database
```
**Do not** use mock mode

### 3. Port Conflicts
If old version is still running:
```bash
# Find processes using ports
netstat -ano | findstr :8000
netstat -ano | findstr :3000

# Stop old version processes
taskkill /PID [process_ID] /F
```

### 4. Node.js Dependencies
New version uses new dependencies, must run:
```bash
cd frontend
npm install
```

### 5. Virtual Environment
If using virtual environment, operate in the same virtual environment before and after upgrade

---

## 🔙 Rollback to Old Version

If you encounter issues after upgrade, quick rollback:

```bash
# 1. Stop all services

# 2. Restore backup
rmdir /S /Q "C:\Users\13522\Desktop\TAWA-main"
xcopy "C:\Users\13522\Desktop\TAWA-main-backup" "C:\Users\13522\Desktop\TAWA-main" /E /I /H

# 3. Restart old version
python run_api.py
cd frontend && npm start
```

---

## 📞 Troubleshooting

### Issue 1: Frontend Dependency Installation Failed
```bash
# Clear cache and retry
cd frontend
rm -rf node_modules
rm package-lock.json
npm cache clean --force
npm install
```

### Issue 2: Backend Import Error
```bash
# Check if there are new Python dependencies
pip install -r requirements.txt --upgrade
```

### Issue 3: API Endpoint 404
- Confirm backend started correctly
- Check if `api/main.py` is the new version
- Review backend startup logs

### Issue 4: Frontend Blank Page
- Open browser console (F12) to check errors
- Confirm frontend dependencies are installed
- Check if `src/App.tsx` is the new version

---

## ✅ Upgrade Success Indicators

After successful upgrade, you should be able to:

1. ✅ See 3 tab navigation
2. ✅ Save drafts and view in "Draft Tasks"
3. ✅ View history in "Reviewed Documents"
4. ✅ See cropped images of handwritten digits
5. ✅ Excel files auto-generated to specified directory
6. ✅ Version numbers auto-increment (v1, v2, v3...)

---

**Upgrade Successful! Enjoy the New Features!** 🎉


