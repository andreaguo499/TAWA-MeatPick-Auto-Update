Here’s the full English translation of your documentation for `TAWA Main.py`, formatted for clarity and usability:

---

# TAWA Main.py – Full Feature Overview

## ✅ Implemented Features

### 1. **Excel Auto Preprocessing** (New)
- ✅ Automatically detects input file type (Excel or CSV)  
- ✅ Converts Excel to standard CSV format if needed  
- ✅ Fully replicates the functionality of Jupyter Notebook Cell 1

### 2. **Complete Implementation of Three Loops**
- ✅ Loop1: Initial TO confirmation  
- ✅ Loop2: OB/Item aggregation and VL02N adjustment  
- ✅ Loop3: OB batch processing

---

## 📁 Input & Output Workflow

### **Input Option 1: Excel File** (Recommended)
```bash
python main.py --input data/inbox/Input/review_task_xxx.xlsx
```

**Processing Flow**:
```
Excel file
  ↓ [Auto Preprocessing]
  1. Remove leading zeros from TO
  2. Generate TO item sequence
  3. Convert Item column → Article column
  4. Create empty Item column
  5. Add new columns (Operation, Dif, Transfer Order Number, Transfer Order Item)
  ↓
CSV file (data/inbox/OCR_for_Picking_New.csv)
  ↓ [Loop1: Query Item, calculate Operation]
  ↓ [Loop2: Aggregate quantity, adjust DN]
  ↓ [Loop3: Create new TO, confirm TO]
  ↓
Final CSV (updated in place)
```

### **Input Option 2: CSV File**
```bash
python main.py --input data/inbox/OCR_for_Picking_New.csv
```

**Note**: If the CSV is already in standard format, preprocessing is skipped and Loop1 begins directly.

---

## 📊 Detailed Input & Output

### **Input**

#### Excel Format Requirements:
**Required Columns**:
- `Page Number`: Page reference  
- `TO`: Transfer Order number (leading zeros allowed, will be removed)  
- `OB`: Outbound Delivery number  
- `Ship To`: Receiving location  
- `Item`: Material number  
- `UOM`: Unit of measure  
- `Ordered`: Ordered quantity  
- `Picked`: Picked quantity

**Example**:
```
Page Number | TO         | OB        | Ship To | Item    | UOM | Ordered | Picked
1           | 0002686523 | 801498310 | 10      | 1318120 | LB  | 1       | 13.2
```

#### CSV Format (Post-Preprocessing):
**14-column structure**:
```
Page Number, TO, TO item, OB, Ship To, Item, Article, UOM, Ordered, Picked,
Operation, Dif, Transfer Order Number, Transfer Order Item
```

### **Output**

#### Main Result File:
```
data/inbox/OCR_for_Picking_New.csv
```

**Updates Include**:
- Loop1: `Item` (from SAP query), `Operation` (POST/POSTWITHDIF/TORECREATE)  
- Loop2: `Picked` (aggregated), `Operation` (merged)  
- Loop3: `Transfer Order Number`, `Transfer Order Item`

#### Temporary Files:
```
temp/TONUMBER_<OB>.xlsx
```
- LT23 export file generated in Loop3  
- Used to write back newly created TO numbers

---

## 🚀 How to Use

### **Quick Start**
```bash
# 1. Prepare your Excel file
#    Place it in: data/inbox/Input/

# 2. Run a test (recommended for first-time use)
python main.py --input data/inbox/Input/your_file.xlsx --dry-run

# 3. Run in production (SAP GUI must be logged in)
python main.py --input data/inbox/Input/your_file.xlsx
```

### **Full Command Examples**
```bash
# Example 1: Test mode (no real SAP operations)
python main.py --input data/inbox/Input/20251008_68e6939a160ece14cb776d7a_v1.xlsx --dry-run

# Example 2: Production mode (real SAP operations)
python main.py --input data/inbox/Input/20251008_68e6939a160ece14cb776d7a_v1.xlsx

# Example 3: Production environment
python main.py --input data/inbox/Input/20251008_68e6939a160ece14cb776d7a_v1.xlsx --env PRD

# Example 4: Use default config file path
python main.py
```

---

## 🆚 Comparison: Jupyter Notebook vs Main.py

| Feature             | Jupyter Notebook     | Main.py           |
|---------------------|----------------------|-------------------|
| Excel to CSV        | ✅ Manual (Cell 1)    | ✅ Automatic       |
| Loop1 Execution     | ✅ Manual (Cell 8)    | ✅ Automatic       |
| Loop2 Execution     | ✅ Manual (Cell 9)    | ✅ Automatic       |
| Loop3 Execution     | ✅ Manual (Cell 10)   | ✅ Automatic       |
| One-click Execution | ❌ Manual per Cell    | ✅ Single command  |
| Debugging           | ✅ Strong (step-by-step) | ⚠️ Limited (use `--dry-run`) |
| Production Use      | ❌ Not recommended    | ✅ Recommended     |

---

## 📝 Data Conversion Details

### **Excel → CSV Conversion Rules**

1. **TO Column Handling**:
   - Input: `0002686523`  
   - Output: `2686523` (removes leading zeros)

2. **TO Item Generation**:
   ```
   TO       → TO item
   2686523  → 1 (first row)
   2686523  → 2 (second row)
   2686523  → 3 (third row)
   2686524  → 1 (new TO, reset count)
   ```

3. **Item/Article Mapping**:
   ```
   Original Excel:     Converted CSV:
   Item: 1318120   →   Item: (empty)
                      Article: 1318120
   ```

4. **New Columns Added**:
   - `Operation`: Filled in Loop1 (POST/POSTWITHDIF/TORECREATE)  
   - `Dif`: Filled in Loop2 (quantity difference)  
   - `Transfer Order Number`: Filled in Loop3 (new TO number)  
   - `Transfer Order Item`: Filled in Loop3 (new TO item number)

---

## ⚙️ Config File Overview

### **config/config.yml**
```yaml
# Input file configuration
excel:
  input_path: "data/inbox/OCR for Picking New.xlsm"  # Default input path

# Execution mode
guards:
  dry_run: false  # false = real SAP operations, true = test mode
```

**Notes**:
- Command-line arguments override config file settings  
- `--dry-run` forces test mode  
- `--input` overrides the input path in config

---

## ✅ Advantages

### **Compared to Jupyter Notebook**:
1. ✅ One-click execution, no manual cell running  
2. ✅ Better suited for production use  
3. ✅ Higher automation  
4. ✅ Improved error handling  
5. ✅ Flexible command-line support

### **Compared to the original main.py**:
1. ✅ Added Excel auto preprocessing  
2. ✅ Direct Excel input support  
3. ✅ Preserves all logic from Notebook Cell 1  
4. ✅ More complete data workflow

---

## 🎯 Key Summary

### **Input**:
- ✅ **Excel file**: Automatically converted to CSV (recommended)  
- ✅ **CSV file**: Used directly (preprocessing skipped)

### **Output**:
- ✅ **CSV file**: `data/inbox/OCR_for_Picking_New.csv` (updated in place)  
- ✅ **Temporary file**: `temp/TONUMBER_<OB>.xlsx` (generated in Loop3)

### **Preprocessing Features**:
- ✅ Fully integrated (same as Notebook Cell 1)  
- ✅ Automatically triggered for Excel input  
- ✅ No manual conversion script needed

---

## 🚨 Important Notes

1. **Excel File Requirements**:
   - Must include all required columns (see above)  
   - Recommended format: `.xlsx`  
   - Ensure correct data formatting

2. **SAP Connection**:
   - SAP GUI must be logged in for non-dry-run mode  
   - Ensure sufficient permissions for LT11, LT21, LT23, LT03, VL02N

3. **File Overwrite**:
   - CSV output will be updated in place  
   - Back up original Excel file before running

4. **First-Time Use**:
   - Strongly recommended to run with `--dry-run` first  
   - Confirm workflow before executing in production

---

## 📞 Support

### **Dependencies Installation**:
```bash
pip install pandas openpyxl pyyaml pywin32
```

### **Common Issues**:
1. **Excel file not found**: Check the file path  
2. **Missing required columns**: Ensure all required fields are present  
3. **SAP session failed**: Make sure SAP GUI is logged in, or use `--dry-run`

---

## 🎉 All Set!

You can now:
- ✅ Use Excel files directly as input  
- ✅ Complete all processing with a single command  
- ✅ Skip manual execution of Jupyter Notebook Cell 1  
- ✅ Enjoy a fully automated TAWA workflow

**Enjoy the power of automation!** 🚀
