import json
import pandas as pd
from pathlib import Path
from datetime import datetime
from utils.io import load_yaml
# from services.ls26_parser import parse_ls26_csv, parse_ls26_excel  # Module not found

def phase0_snapshot():
    """
    Phase 0: LS26 Snapshot Processing
    Reads LS26 export file if configured and generates snapshot reports
    """
    print("Starting Phase 0: LS26 Snapshot Processing...")
    
    # Load configuration
    cfg = load_yaml("config/config.yml")
    
    # Check if LS26 export path is configured
    ls26_path = cfg.get("excel", {}).get("ls26_export_path")
    
    if not ls26_path:
        print("No LS26 export path configured. Skipping Phase 0.")
        return
    
    ls26_path = Path(ls26_path)
    
    if not ls26_path.exists():
        print(f"LS26 export file not found: {ls26_path}")
        return
    
    print(f"Processing LS26 file: {ls26_path}")
    
    # Determine file type and parse accordingly
    if ls26_path.suffix.lower() == '.csv':
        parsed_data = parse_ls26_csv(str(ls26_path))
    elif ls26_path.suffix.lower() in ['.xlsx', '.xls']:
        parsed_data = parse_ls26_excel(str(ls26_path))
    else:
        print(f"Unsupported file type: {ls26_path.suffix}")
        return
    
    # Check for parsing errors
    if "error" in parsed_data:
        print(f"Error parsing LS26 file: {parsed_data['error']}")
        return
    
    print(f"Successfully parsed {parsed_data['total_records']} records")
    
    # Generate timestamp for filenames
    timestamp = datetime.now().strftime("%Y%m%d")
    
    # Create reports directory if it doesn't exist
    reports_dir = Path("reports")
    reports_dir.mkdir(exist_ok=True)
    
    # Generate JSON report
    json_path = reports_dir / f"ls26_{timestamp}.json"
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(parsed_data, f, ensure_ascii=False, indent=2, default=str)
    
    print(f"JSON report saved: {json_path}")
    
    # Generate Excel report
    excel_path = reports_dir / f"ls26_{timestamp}.xlsx"
    
    # Convert data back to DataFrame for Excel export
    if parsed_data['data']:
        df = pd.DataFrame(parsed_data['data'])
        
        # Create Excel file with multiple sheets
        with pd.ExcelWriter(excel_path, engine='openpyxl') as writer:
            # Main data sheet
            df.to_excel(writer, sheet_name='LS26_Data', index=False)
            
            # Summary sheet
            summary_data = {
                'Metric': ['Total Records', 'Unique Materials', 'File Type', 'Source File'],
                'Value': [
                    parsed_data['total_records'],
                    parsed_data['summary']['unique_materials'],
                    parsed_data['file_type'],
                    parsed_data['source_file']
                ]
            }
            
            if parsed_data['summary']['date_range']:
                summary_data['Metric'].extend(['Earliest Date', 'Latest Date'])
                summary_data['Value'].extend([
                    parsed_data['summary']['date_range']['earliest'],
                    parsed_data['summary']['date_range']['latest']
                ])
            
            summary_df = pd.DataFrame(summary_data)
            summary_df.to_excel(writer, sheet_name='Summary', index=False)
            
            # Material analysis sheet (if material column exists)
            if 'Material' in df.columns:
                material_analysis = df['Material'].value_counts().reset_index()
                material_analysis.columns = ['Material', 'Count']
                material_analysis.to_excel(writer, sheet_name='Material_Analysis', index=False)
        
        print(f"Excel report saved: {excel_path}")
    else:
        print("No data to export to Excel")
    
    print("Phase 0: LS26 Snapshot Processing completed successfully")

if __name__ == "__main__":
    phase0_snapshot()
