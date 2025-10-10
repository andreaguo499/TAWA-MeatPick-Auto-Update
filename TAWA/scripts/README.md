# SAP Standalone Script

This directory contains standalone SAP automation scripts that can be run independently without requiring the original xlsm file.

## Files

- `sap_standalone_script.vbs` - Main VBS script containing all SAP automation logic
- `run_sap_standalone.bat` - Windows batch file to easily run the script
- `sap_standalone_wrapper.py` - Python wrapper for integration with TAWA orchestrator
- `README.md` - This documentation file

## Features

The standalone script maintains all the original functionality from the VBA script (`D:\File\AI\TAWA\data\inbox\Module1.bas`):

1. **Three Processing Loops:**
   - Loop 1: Set indicators and confirm TO items based on quantity comparison
   - Loop 2: Change DN quantities for TORECREATE items
   - Loop 3: Create and confirm new TOs for TORECREATE items

2. **SAP Transaction Support:**
   - LT11: TO confirmation
   - LT21: Find OB item numbers
   - LT23: Find TO numbers
   - LT03: Create transfer orders
   - VL02N: Change delivery note quantities

3. **Error Handling:**
   - Comprehensive error handling for SAP operations
   - File existence checks
   - SAP connection validation

## Usage

### Method 1: Direct VBS Script Execution

```cmd
cscript //nologo sap_standalone_script.vbs [input_file_path]
```

### Method 2: Batch File (Recommended for Windows)

```cmd
run_sap_standalone.bat [input_file_path]
```

### Method 3: Python Wrapper

```cmd
python sap_standalone_wrapper.py [input_file_path]
```

## Input File Requirements

The input Excel file must contain a worksheet named "ReviewData" with the following columns:

- Column B: TO Number (Transfer Order Number)
- Column C: TO Item (Transfer Order Item)
- Column D: DN Number (Delivery Note Number)
- Column H: Order Quantity
- Column I: Picked Quantity
- Column J: Signal (will be populated by script)
- Column K: Difference Quantity (will be populated by script)

## Prerequisites

1. **SAP GUI**: SAP GUI must be installed and running
2. **Excel**: Microsoft Excel must be installed
3. **Windows Script Host**: Required for VBS execution
4. **Python**: Required only if using the Python wrapper

## Configuration

### Default Paths

- **Input File**: `D:\File\AI\TAWA\data\input_data.xlsx`
- **Temp Directory**: `C:\TEMP\`
- **Warehouse**: `SC1` (hardcoded in script)

### SAP Settings

- **Warehouse Number**: SC1
- **Difference Indicator**: 2
- **Quit Indicator**: S

## Error Handling

The script includes comprehensive error handling for:

- SAP connection failures
- File not found errors
- SAP transaction errors
- Excel automation errors

## Integration with TAWA

The standalone script can be integrated with the TAWA orchestrator by:

1. Using the Python wrapper (`sap_standalone_wrapper.py`)
2. Calling the VBS script directly from Python using `subprocess`
3. Modifying the orchestrator to use this script instead of the original VBA script (`D:\File\AI\TAWA\data\inbox\Module1.bas`)

## Troubleshooting

### Common Issues

1. **SAP Connection Failed**
   - Ensure SAP GUI is running
   - Check SAP connection settings
   - Verify user has necessary permissions

2. **File Not Found**
   - Check input file path
   - Ensure Excel file exists and is accessible
   - Verify temp directory permissions

3. **Excel Automation Errors**
   - Ensure Excel is installed
   - Check if Excel file is already open
   - Verify macro security settings

### Debug Mode

To enable debug output, modify the VBS script to include more detailed logging:

```vbs
' Add at the beginning of the script
Option Explicit
Dim DebugMode
DebugMode = True

' Add debug output throughout the script
If DebugMode Then
    WScript.Echo "Debug: " & "Current operation description"
End If
```

## Security Considerations

- The script contains hardcoded SAP transaction codes and paths
- Ensure proper access controls on input files
- Consider encrypting sensitive data in Excel files
- Regular backup of processed files

## Maintenance

- Update SAP transaction codes if system changes
- Modify warehouse settings as needed
- Adjust file paths for different environments
- Update error handling for new SAP versions

## Support

For issues or questions regarding the standalone script:

1. Check the error messages in the console output
2. Verify all prerequisites are met
3. Test with a small sample dataset first
4. Contact the TAWA development team for assistance
