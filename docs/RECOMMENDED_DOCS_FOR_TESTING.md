# 📚 Recommended Testing Documentation Checklist

> **Target Users**: Users with the old version of TAWA-main who want to experience the new version features

---

## 🎯 Must-Read Documents (Sorted by Priority)

### ⭐⭐⭐ Core Testing Documents (Must Read)

#### 1. **NEW_FEATURES_TEST_GUIDE.md**
- **Purpose**: Understand all new features and conduct complete testing
- **Includes**:
  - ✅ Complete list of new features
  - ✅ Detailed steps for 6 testing scenarios
  - ✅ Expected result verification
  - ✅ Common troubleshooting
  - ✅ Test report template
- **Reading Time**: 15 minutes
- **Testing Time**: 30-45 minutes

#### 2. **UPGRADE_FROM_OLD_VERSION.md**
- **Purpose**: Smoothly upgrade from old version to new version
- **Includes**:
  - ✅ Version comparison table
  - ✅ File replacement checklist
  - ✅ Detailed upgrade steps
  - ✅ Configuration adjustment guide
  - ✅ Rollback plan
- **Reading Time**: 10 minutes
- **Operation Time**: 20-30 minutes

---

### ⭐⭐ Reference Documents (Recommended Reading)

#### 3. **START_REAL_API_GUIDE.md**
- **Purpose**: Ensure API runs in real database mode
- **Applicable Scenarios**:
  - First time starting the system
  - API mode configuration issues
  - Mock mode switching
- **Reading Time**: 5 minutes

#### 4. **快速部署步骤.md** (Quick Deployment Steps)
- **Purpose**: Quickly understand system architecture and deployment key points
- **Includes**:
  - Software installation checklist
  - Quick start commands
  - Verification checklist
- **Reading Time**: 5 minutes

---

### ⭐ In-Depth Documents (Consult When Issues Arise)

#### 5. **README.md**
- **Purpose**: Complete system documentation
- **Includes**:
  - System architecture diagram
  - Complete feature list
  - API usage instructions
  - Workflow diagrams
- **Reading Time**: 20 minutes

#### 6. **VERIFICATION_CHECKLIST.md**
- **Purpose**: Detailed feature verification checklist
- **Applicable Scenarios**:
  - Image display issues
  - Column width issues
  - Data display anomalies
- **Reading Time**: 10 minutes

#### 7. **DEPLOYMENT_GUIDE.md**
- **Purpose**: Complete deployment guide (fresh environment deployment)
- **Applicable Scenarios**: First-time deployment on a new computer
- **Reading Time**: 15 minutes
- **Operation Time**: 1-2 hours

---

## 📦 Recommended File Packages

### Option A: Minimal Testing Package (Quick Experience)

**Send only these 4 files:**
```
📄 NEW_FEATURES_TEST_GUIDE.md          ← New features test guide
📄 UPGRADE_FROM_OLD_VERSION.md         ← Upgrade steps
📄 START_REAL_API_GUIDE.md             ← API configuration
📄 快速部署步骤.md                      ← Quick reference
```

**Applicable Scenarios**:
- ✅ Recipient already has TAWA running environment
- ✅ Only wants to quickly test new features
- ✅ Already fairly familiar with the system

---

### Option B: Complete Documentation Package (In-Depth Testing)

**Send all relevant documents:**
```
📁 docs/
├── 📄 NEW_FEATURES_TEST_GUIDE.md      ← New features testing
├── 📄 UPGRADE_FROM_OLD_VERSION.md     ← Upgrade guide
├── 📄 START_REAL_API_GUIDE.md         ← API configuration
├── 📄 快速部署步骤.md                  ← Quick deployment
├── 📄 README.md                       ← System documentation
├── 📄 VERIFICATION_CHECKLIST.md       ← Verification checklist
├── 📄 DEPLOYMENT_GUIDE.md             ← Complete deployment
└── 📄 API_VERIFICATION_COMPLETE.md    ← API verification
```

**Applicable Scenarios**:
- ✅ Want complete understanding of the system
- ✅ May encounter various configuration issues
- ✅ Need to deploy to a new environment

---

## 🚀 Recommended Testing Process

### Phase 1: Preparation (10 minutes)
1. Read `UPGRADE_FROM_OLD_VERSION.md` (first half)
2. Backup old version
3. Understand new features overview

### Phase 2: Upgrade (30 minutes)
1. Follow `UPGRADE_FROM_OLD_VERSION.md` instructions
2. Replace necessary files
3. Install new dependencies
4. Startup verification

### Phase 3: Testing (45 minutes)
1. Open `NEW_FEATURES_TEST_GUIDE.md`
2. Complete 6 testing scenarios one by one
3. Record test results
4. Fill in test report

### Phase 4: Feedback (10 minutes)
1. Organize encountered issues
2. Provide improvement suggestions
3. Submit test report

**Total Time**: Approximately 1.5-2 hours

---

## 📧 Email Template

### Email Subject
```
TAWA New Version Feature Testing - Includes Draft Save, History Records and More
```

### Email Body
```
Hi [Name],

I noticed you're using the TAWA system. I have a feature-enhanced version with the following practical new features:

🎯 Main New Features:
1. ⭐ Auto-save drafts - Save anytime during review to avoid data loss
2. ⭐ Reviewed document management - View historical review records and Excel files
3. ⭐ Three-tab navigation - Clearly categorized: Pending/Drafts/Reviewed
4. 🔍 Image viewing - Directly view cropped handwritten digit images
5. 📊 Excel version management - Auto-increment version numbers to avoid overwriting

📚 Attached Documentation:
- NEW_FEATURES_TEST_GUIDE.md - New features test guide (Must read⭐⭐⭐)
- UPGRADE_FROM_OLD_VERSION.md - Upgrade step-by-step (Must read⭐⭐⭐)
- START_REAL_API_GUIDE.md - API configuration reference
- 快速部署步骤.md - Quick reference manual

⏱️ Expected Testing Time: 1.5-2 hours
📝 Expected Feedback: Test report (template at the end of NEW_FEATURES_TEST_GUIDE.md)

Feel free to contact me if you have any questions!

Happy testing!
[Your Name]
```

---

## 💡 Testing Tips

### Recommendations for Testers

1. **Read Documentation First, Then Start**
   - Spend 15 minutes quickly browsing the two core documents
   - Understand the full picture of new features before starting

2. **Prepare Testing Environment**
   - Ensure old version of TAWA can run normally
   - Have some test data in MongoDB database
   - Have a few PDF files available for testing

3. **Record While Testing**
   - Use the test report template in NEW_FEATURES_TEST_GUIDE.md
   - Take screenshots immediately when issues arise
   - Note improvement suggestions

4. **Don't Rush to Completely Replace**
   - Test on a copy first
   - Replace production environment only after confirming all features work
   - Keep old version backup

---

## ❓ Common Questions & Answers

### Q1: Will data be lost?
**A**: No. The new version is fully compatible with old data, just adds new features.

### Q2: Must all files be replaced?
**A**: Core files must be replaced (api/ and frontend/), others can be kept. See upgrade documentation for details.

### Q3: Can I continue using the old version during testing?
**A**: Yes. Install the test version in a different directory, they won't interfere.

### Q4: Can the Excel output path be customized?
**A**: Yes. Modify line 842 in `api/task_review_handler.py`.

### Q5: Do new features require additional database configuration?
**A**: No. Use the same MongoDB database.

---

## ✅ Success Indicators

After successful testing, testers should be able to:

- ✅ See three tab navigation
- ✅ Save drafts and restore them
- ✅ View reviewed historical records
- ✅ See cropped images of handwritten digits
- ✅ Excel files auto-generated with version numbers
- ✅ Reopen reviewed tasks and save drafts

---

**Happy Testing!** 🎉

Feel free to provide feedback anytime!


