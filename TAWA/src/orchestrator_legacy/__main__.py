"""
Main entry point for orchestrator module
Supports running as: python -m orchestrator.phase2_4
"""

import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from orchestrator.phase2_4 import main

if __name__ == "__main__":
    main()
