#!/usr/bin/env python3
"""
State file clearing utility for Loop2 VL02N processing
Clears historical state files to prevent processing old records
"""

import os
import shutil
from pathlib import Path
from datetime import datetime

def clear_state_files():
    """
    Clear state files to prevent processing historical records
    """
    print("Clearing state files to prevent processing historical records...")
    print()
    
    # Create backup directories
    backup_dirs = ["state/backup", "reports/backup"]
    for backup_dir in backup_dirs:
        Path(backup_dir).mkdir(parents=True, exist_ok=True)
    
    # Files to clear
    files_to_clear = [
        ("state/checkpoints.json", "state/backup"),
        ("reports/sap_status.json", "reports/backup"),
        ("reports/ecq_sap_status.json", "reports/backup")
    ]
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    for file_path, backup_dir in files_to_clear:
        if os.path.exists(file_path):
            # Create backup filename
            filename = Path(file_path).name
            backup_filename = f"{filename.replace('.json', '')}_{timestamp}.json"
            backup_path = os.path.join(backup_dir, backup_filename)
            
            print(f"Backing up {filename}...")
            shutil.copy2(file_path, backup_path)
            print(f"Backed up to: {backup_path}")
            
            # Remove original file
            os.remove(file_path)
            print(f"{filename} cleared.")
        else:
            print(f"{file_path} not found.")
        print()
    
    print("State files cleared successfully!")
    print("You can now run loop2 with a clean state.")

if __name__ == "__main__":
    clear_state_files()
