# TAWA Main.py - Latest Architecture Guide

## 🎯 Core Architecture: Dual CSV Separate Storage and Processing

### 📁 **Key File Paths**

```
D:\File\AI\TAWA\data\inbox\
├── Input/                                    # Original Excel files
│   ├── 20251008_xxx_v1.xlsx
│   └── Complete/                            # Moved here after processing
│
├── Generate/                                # ⭐ Conversion result storage (Read-only)
│   └── OCR_for_Picking_New.csv             # For archiving, does not participate in SAP processing
│
└── OCR_for_Picking_New.csv                 # ⭐ SAP Loop1-3 processing file
```

---

## 🔄 Complete Workflow

```
1️⃣ Excel Conversion
   Input/xxx.xlsx 
   → Generate/OCR_for_Picking_New.csv (Archive, unchanged)
   → OCR_for_Picking_New.csv (Processing, will change)

2️⃣ Loop1: Initial TO Confirmation
   Read/Write: OCR_for_Picking_New.csv
   Unchanged: Generate/OCR_for_Picking_New.csv

3️⃣ Loop2: OB/Item Aggregation
   Read/Write: OCR_for_Picking_New.csv
   Unchanged: Generate/OCR_for_Picking_New.csv

4️⃣ Loop3: Batch TO Processing
   Read/Write: OCR_for_Picking_New.csv
   Unchanged: Generate/OCR_for_Picking_New.csv

5️⃣ File Archiving
   xxx.xlsx → Input/Complete/
```

---

## 📊 Difference Between Two CSV Files

| Feature | Generate Folder | Main Inbox |
|------|----------------|------------|
| **Path** | `data/inbox/Generate/OCR_for_Picking_New.csv` | `data/inbox/OCR_for_Picking_New.csv` |
| **Purpose** | 📦 **Storage/Archive** | 🔄 **SAP Processing** |
| **Modification** | ❌ No modification after conversion | ✅ Modified by Loop1/2/3 |
| **Content** | Original conversion result | Final processing result |

---

## ⚙️ Features

### ✅ **Excel Conversion (Automatic)**
- Remove TO leading zeros
- Generate TO item sequence number
- **Clean OB format** (remove `/`, `-`, spaces)
- **Validate OB format** (9 digits + starting with 8)
- Item → Article mapping
- **Dual output**: Generate (Archive) + Main (Processing)

### ✅ **SAP Processing (Loop1-3)**
- **Loop1**: LT21 query + LT11 confirmation
- **Loop2**: Quantity aggregation + VL02N adjustment
- **Loop3**: LT03 creation + LT23 export + LT11 confirmation
- **Only modifies**: `data/inbox/OCR_for_Picking_New.csv`

### ✅ **File Management (Automatic)**
- Automatically selects oldest Excel file
- Moves to Complete folder after processing
- Generate folder retains original conversion results

---

## 🚀 Usage Commands

```bash
# Automatic processing (selects oldest file)
python main.py

# Test mode
python main.py --dry-run

# Manually specify file
python main.py --input data/inbox/Input/xxx.xlsx
```

---

## 📝 Output Log Example

```
[INFO] Input is Excel file, preprocessing required
[INFO] Source: data/inbox/Input/20251008_xxx_v1.xlsx
[INFO] Storage location: data/inbox/Generate/OCR_for_Picking_New.csv
[INFO] Processing location: data/inbox/OCR_for_Picking_New.csv

============================================================
PREPROCESSING: Excel to CSV Conversion
============================================================
Reading Excel file: data/inbox/Input/20251008_xxx_v1.xlsx
[OK] Excel loaded: 23 rows
[OK] CSV saved to Generate (storage): data\inbox\Generate\OCR_for_Picking_New.csv
[OK] CSV copied for processing: data\inbox\OCR_for_Picking_New.csv
[OK] Output structure: 23 rows, 14 columns
[INFO] OB Validation: 23/23 rows have valid OB format (9 digits starting with 8)

============================================================
LOOP1: Initial TO Confirmation
============================================================
...
```

---

## 💡 Why Use Dual CSV?

| Advantage | Description |
|------|------|
| 🔒 **Data Safety** | Original conversion results permanently saved |
| 🔄 **Easy Recovery** | Can recover from Generate if processing fails |
| 📊 **Easy Comparison** | Can compare changes before and after conversion |
| 🔍 **Troubleshooting** | Retaining original data facilitates debugging |

---

## 🔍 Failure Recovery

If SAP processing fails, you can recover from the Generate folder:

```powershell
# Restore original conversion result
Copy-Item data\inbox\Generate\OCR_for_Picking_New.csv data\inbox\OCR_for_Picking_New.csv

# Then rerun
python main.py
```

---

## 🎯 Key Points Summary

1. ✅ **Generate folder**: Storage only, does not participate in SAP processing
2. ✅ **Main Inbox file**: Input and output for Loop1-3
3. ✅ **Automatic dual output**: Automatically saves to two locations during conversion
4. ✅ **OB format**: Automatically cleaned to 9 digits (starting with 8)
5. ✅ **File archiving**: Automatically moved to Complete after processing

**One command, complete workflow, data safety!** 🚀


