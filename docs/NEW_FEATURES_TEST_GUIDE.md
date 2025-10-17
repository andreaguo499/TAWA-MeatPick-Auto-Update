# 🆕 TAWA New Features Test Guide

> **Target Audience**: Users who have the old version of TAWA system and want to test new features

---

## 📋 New Features Overview

Compared to the Desktop version (C:\Users\13522\Desktop\TAWA-main), this version adds the following core features:

### 🎯 Major New Features

1. **Draft Save System** ⭐⭐⭐
   - Auto-save drafts during review process
   - Support multiple edits
   - Independent draft task list view

2. **Reviewed Document Management** ⭐⭐⭐
   - View historical review records
   - Excel file version management
   - Review time and status tracking

3. **Three-Tab Navigation Interface** ⭐⭐⭐
   - Pending Review
   - Draft Tasks  
   - Reviewed Documents

4. **Image Viewing Feature** ⭐⭐
   - Display cropped handwritten digit images
   - Click to view enlarged images
   - Auto version management

5. **Excel Export Optimization** ⭐⭐
   - Auto-increment versions (v1, v2, v3...)
   - Fixed output directory
   - File path recorded in database

6. **Enhanced Data Processing** ⭐⭐
   - Safe type conversion
   - Better error handling
   - MongoDB serialization optimization

---

## 🚀 Quick Upgrade Steps

### Step 1: Backup Old Version
```bash
# Backup desktop version
copy "C:\Users\13522\Desktop\TAWA-main" "C:\Users\13522\Desktop\TAWA-main-backup"
```

### Step 2: Copy New Version
Copy new version folder to target location

### Step 3: Install New Dependencies
```bash
cd [new_version_path]\frontend
npm install
# New dependencies: dayjs, xlsx
```

### Step 4: Update Backend Files
Core files to replace:
- ✅ `api/main.py` (Added 3 API endpoints)
- ✅ `api/task_review_handler.py` (Added draft and reviewed features)
- ✅ `frontend/` (Entire frontend directory, including new components)
- ✅ `form_recognizer.py` (Gemini model configuration)

### Step 5: Configure Environment
Ensure `.env` file has:
```env
API_MODE=database
```

---

## 🧪 Feature Testing Checklist

### ✅ Test 1: Draft Save Feature

**Operation Steps:**
1. Start system (backend + frontend)
2. Enter any pending review task
3. Modify some data (e.g., Picked quantity)
4. **Click "Save Draft" button** (don't submit)
5. Return to home page

**Expected Results:**
- ✅ Top shows "Draft saved successfully"
- ✅ Navigate to "Draft Tasks" tab, see the task
- ✅ Task card shows draft save time

**Retest:**
1. Click draft task to reopen
2. **Verify**: Previously modified data is saved
3. Continue modifying, save draft again
4. **Verify**: Draft time updated

---

### ✅ Test 2: Three-Tab Navigation

**Operation Steps:**
1. Open frontend interface http://localhost:3000
2. Observe top navigation bar

**Expected Results:**
- ✅ See 3 tabs:
  - 📋 Pending Review (with icon)
  - ✏️ Draft Tasks (with icon)
  - ✅ Reviewed Documents (with icon)

**Switch Testing:**
1. Click "Draft Tasks" → Shows tasks with drafts
2. Click "Reviewed Documents" → Shows reviewed tasks
3. Click "Pending Review" → Return to pending list

---

### ✅ Test 3: Reviewed Document Management

**Operation Steps:**
1. Review and submit a task (Approve or Reject)
2. Switch to "Reviewed Documents" tab

**Expected Results:**
- ✅ See just-submitted task
- ✅ Shows: TO number, OB number, review time
- ✅ Shows review action (Approve/Reject)
- ✅ Shows comment content (if any)
- ✅ Shows Excel filename

**Excel File Testing:**
1. Check output directory: `D:\File\AI\TAWA\data\inbox\Input`
2. **Verify**: File exists `YYYYMMDD_TaskID_v1.xlsx`
3. Review the same task again (need to reopen)
4. **Verify**: Generates `YYYYMMDD_TaskID_v2.xlsx` (version incremented)

---

### ✅ Test 4: Image Viewing Feature

**Operation Steps:**
1. Open a task with cropped images
2. Find "Qty Image" column in data table

**Expected Results:**
- ✅ Shows thumbnail of handwritten digit (small image)
- ✅ Cursor changes to pointer on hover
- ✅ After clicking image, opens in new tab with large image
- ✅ Large image centered and clear

**Backend Log Verification:**
```
🔍 Looking for image:
   PDF name: 2820_001
   Image prefix: picked_crop_2820_001_page1_row1
   ✅ Serving file: picked_crop_2820_001_page1_row1_20250115.png
```

---

### ✅ Test 5: Draft Reopening of Reviewed Tasks

**Operation Steps:**
1. Complete and submit a task (status becomes CLOSED)
2. Click the task from "Reviewed Documents" to view
3. Modify some data
4. **Click "Save Draft"**

**Expected Results:**
- ✅ Draft saved successfully
- ✅ Task status changes from CLOSED back to PENDING
- ✅ Task reappears in "Pending Review" list
- ✅ Also appears in "Draft Tasks" list
- ✅ Original fixed_data is cleared

---

### ✅ Test 6: Data Type Fault Tolerance

**Operation Steps:**
1. View task data in database
2. Intentionally modify some fields in MongoDB to abnormal values:
   ```javascript
   // Execute in MongoDB
   db.workflow_tasks.updateOne(
     {_id: ObjectId("...")},
     {$set: {"rawdata.extracted_data.0.Items.0.Qty Order.value": "12,345.67"}}
   )
   ```
3. Refresh frontend task details

**Expected Results:**
- ✅ No errors or crashes
- ✅ "12,345.67" correctly parsed as 12345.67
- ✅ Backend log shows safe conversion hints

---

## 📊 API Endpoint Comparison

### Old Version API Endpoints (Desktop Version)
```
GET  /api/tasks/human-review     # Get pending review tasks
GET  /api/tasks/{task_id}        # Get task details
PUT  /api/tasks/{task_id}/review # Submit review
```

### New Version Added API Endpoints
```
GET  /api/tasks/reviewed              # 🆕 Get reviewed tasks
GET  /api/tasks/drafts                # 🆕 Get draft tasks
PUT  /api/tasks/{task_id}/draft       # 🆕 Save draft
GET  /api/images/{pdf_name}/{prefix}  # 🆕 Get cropped images
```

---

## 🐛 Common Issue Troubleshooting

### Issue 1: Draft Tasks Page is Empty
**Reason**: No drafts saved yet
**Solution**: Open any task, modify data and click "Save Draft"

### Issue 2: Images Not Displaying
**Check Items**:
1. Does `gemini_output/[pdf_name]/` folder exist
2. Are there `picked_crop_*.png` files
3. Are there file path errors in backend console

**Manual Verification**:
Visit: http://localhost:8000/api/images/2820_001/picked_crop_2820_001_page1_row1

### Issue 3: Excel File Not Generated
**Check Items**:
1. Does directory exist: `D:\File\AI\TAWA\data\inbox\Input`
2. Does backend have write permissions
3. Are there errors in backend log

**Manually Create Directory**:
```bash
mkdir "D:\File\AI\TAWA\data\inbox\Input"
```

### Issue 4: API Returns "ObjectId not serializable"
**Reason**: MongoDB ObjectId serialization issue
**Solution**: Ensure using new version of `api/main.py`, includes `_safe_serialize()` function

---

## 📝 Test Report Template

After completing testing, please fill in:

```markdown
## Testing Environment
- Operating System: Windows 10 / 11
- Python Version:
- Node.js Version:
- MongoDB Version:

## Feature Test Results

| Feature | Status | Notes |
|---------|--------|-------|
| Draft Save | ✅ / ❌ | |
| Three-Tab Navigation | ✅ / ❌ | |
| Reviewed Documents | ✅ / ❌ | |
| Image Display | ✅ / ❌ | |
| Excel Version Management | ✅ / ❌ | |
| Draft Reopening | ✅ / ❌ | |

## Issues Encountered
1. 
2. 

## Suggestions and Feedback
1. 
2. 
```

---

## 📞 Need Help?

- **View detailed API documentation**: `START_REAL_API_GUIDE.md`
- **Deployment issues**: `DEPLOYMENT_GUIDE.md`
- **Verification checklist**: `VERIFICATION_CHECKLIST.md`

---

**Happy Testing!** 🚀


