# TAWA - Warehouse Ticket Recognition System

An AI-powered system for recognizing handwritten numbers on warehouse picking tickets (PDF forms). The system uses Google Gemini Vision API and Tesseract OCR to extract handwritten data, stores it in MongoDB, and provides a web-based review interface for manual verification and correction.

## 🏗️ Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────┐
│                        TAWA System Architecture                      │
├─────────────────────────────────────────────────────────────────────┤
│                                                                       │
│  ┌──────────────┐     ┌──────────────┐     ┌──────────────┐        │
│  │ Input PDFs   │────▶│ Form         │────▶│  MongoDB     │        │
│  │ Folder       │     │ Recognizer   │     │  Database    │        │
│  └──────────────┘     └──────────────┘     └──────────────┘        │
│                              │                      │                │
│                              ▼                      ▼                │
│                       ┌──────────────┐     ┌──────────────┐        │
│                       │ Gemini LLM   │     │   Backend    │        │
│                       │ API (Vision) │     │   FastAPI    │        │
│                       └──────────────┘     └──────────────┘        │
│                                                    │                 │
│                                                    ▼                 │
│                                            ┌──────────────┐         │
│                                            │   Frontend   │         │
│                                            │   React UI   │         │
│                                            └──────────────┘         │
│                                                                      │
└──────────────────────────────────────────────────────────────────────┘
```

## 📁 Project Structure

```
TAWA-main/
├── form_recognizer.py          # Main PDF recognition engine (monitors input_pdfs/)
├── run_api.py                  # Backend API server launcher
├── task_creator.py             # Creates database tasks from recognition results
├── requirements.txt            # Python dependencies
├── .env                        # Environment configuration (API keys, DB connection)
│
├── api/
│   ├── main.py                # FastAPI application & routes
│   └── task_review_handler.py # Task management & review logic
│
├── config/
│   └── database.py            # MongoDB configuration
│
├── models/
│   ├── type.py                # Data models (Task, Status, RawData)
│   └── task.py                # Task-specific models
│
├── frontend/                  # React web application
│   ├── package.json           # Frontend dependencies
│   ├── src/
│   │   ├── App.tsx           # Main application component
│   │   ├── components/
│   │   │   ├── TaskListView.tsx    # List of review tasks
│   │   │   └── TaskDetailView.tsx  # Task review interface
│   │   └── services/
│   │       └── api.ts        # API client
│   └── public/
│
├── input_pdfs/                # Monitored folder for new PDFs
│   └── processed/             # Processed PDFs moved here
│
└── gemini_output/             # Recognition results & cropped images
    └── [pdf_name]/
        ├── picked_crop_*.png  # Cropped images of handwritten numbers
        └── *_result.json      # Recognition results
```

## 🚀 Getting Started

### Prerequisites

- Python 3.8+
- Node.js 16+
- MongoDB (local or cloud)
- Google Cloud API Key (for Gemini Vision API)
- Tesseract OCR installed on system

### Installation

1. **Clone the repository**
   ```bash
   cd TAWA-main
   ```

2. **Install Python dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Install frontend dependencies**
   ```bash
   cd frontend
   npm install
   cd ..
   ```

4. **Configure environment variables**

   Create a `.env` file in the root directory:
   ```env
   # Google Gemini API
   GOOGLE_API_KEY=your_google_api_key_here

   # MongoDB Configuration
   MONGO_URL=mongodb://localhost:27017/
   DATABASE_NAME=tawa_workflow_system

   # API Mode (mock or database)
   API_MODE=database
   ```

5. **Create required folders**
   ```bash
   mkdir -p input_pdfs/processed
   mkdir -p gemini_output
   ```

## 🎯 Usage

The system consists of three main components that need to be running:

### 1. PDF Recognition Engine (Form Recognizer)

Monitors the `input_pdfs/` folder and automatically processes new PDF files:

```bash
python form_recognizer.py
```

**What it does:**
- Watches `input_pdfs/` folder for new PDF files
- Uses Google Gemini Vision API to recognize handwritten numbers
- Crops and saves images of handwritten areas to `gemini_output/[pdf_name]/`
- Saves recognition results as JSON
- Moves processed PDFs to `input_pdfs/processed/`
- Creates database tasks for human review

**Options:**
```bash
python form_recognizer.py --help

Options:
  --confidence-threshold FLOAT  Confidence threshold for validation (default: 0.8)
  --output-dir PATH            Output directory for results
  --use-mock-llm               Use mock data instead of calling Gemini API
```

### 2. Backend API Server

Serves the REST API for the frontend:

```bash
python run_api.py
```

**Available at:**
- API: http://localhost:8000
- API Documentation: http://localhost:8000/docs
- Swagger UI: http://localhost:8000/docs

**API Endpoints:**
- `GET /api/tasks/human-review` - List all pending review tasks
- `GET /api/tasks/{task_id}` - Get detailed task data
- `PUT /api/tasks/{task_id}/review` - Submit review corrections
- `GET /api/images/{pdf_name}/{image_prefix}` - Serve cropped images

### 3. Frontend Web Interface

Start the React development server:

```bash
cd frontend
npm start
```

**Available at:** http://localhost:3000

## 🖥️ Web Interface Features

### Task List View
- Shows all PDFs awaiting human review
- Displays file name, creation date, page count, and review reason
- Click any task to open detailed review interface

### Task Detail View
- **PDF Preview**: Side-by-side PDF viewer
- **Data Table**: Editable table with:
  - Marked items (!) for attention
  - Line numbers
  - Item codes
  - UOM (Unit of Measure)
  - **Cropped Images**: Shows the actual handwritten number for each line
  - Selection buttons: Two recognized values from different recognition methods
  - Ordered quantity
  - Picked quantity (editable)
- **Image Column** (NEW): Click thumbnail to view full-size cropped image
- **Actions**: Approve or Reject with comments
- Auto-save tracking for unsaved changes

### Recognition Workflow

1. **PDF Upload**: Place PDF in `input_pdfs/` folder
2. **Auto Recognition**:
   - Gemini Vision API recognizes entire page
   - Crops handwritten number areas
   - Tesseract OCR processes cropped images
   - Stores two potential values for each line
3. **Database Task**: Creates task with PENDING status
4. **Human Review**:
   - Reviewer sees both recognition values
   - Views cropped images for verification
   - Selects correct value or enters manually
5. **Submission**:
   - Saves corrected data to database
   - Exports to Excel file
   - Updates task status to CLOSED

## 🗄️ Database Schema

### Collection: `workflow_tasks`

```javascript
{
  "_id": ObjectId,
  "id": "UUID",
  "task_type": "TICKET_PRE_PROCESSING",
  "status": "PENDING" | "CLOSED",
  "created_at": ISODate,
  "updated_at": ISODate,
  "rawdata": {
    "pdf_path": "/path/to/pdf",
    "extracted_data": [
      {
        "page_number": 1,
        "TO": {"value": "...", "confidence": 0.95},
        "OB": {"value": "...", "confidence": 0.98},
        "Ship To": {"value": "...", "confidence": 0.92},
        "Items": [
          {
            "Line#": {"value": 1, "confidence": 1.0},
            "Item": {"value": "...", "confidence": 0.98},
            "UOM": {"value": "LB", "confidence": 1.0},
            "Qty Order": {"value": 10.5, "confidence": 1.0},
            "Picked": {"value": 10.2, "confidence": 0.85}
          }
        ],
        "handwritten_qty2": [...],  // Alternative recognition values
        "picked_overrides": [...]    // Cropped image recognition
      }
    ]
  },
  "fixed_data": {
    "corrected_pages_data": [...],
    "action": "approve" | "reject",
    "comments": "...",
    "reviewed_at": ISODate
  }
}
```

## 🔧 Configuration

### API Modes

The backend supports two modes:

1. **Database Mode** (default):
   ```bash
   API_MODE=database python run_api.py
   ```
   Uses MongoDB for real data

2. **Mock Mode**:
   ```bash
   API_MODE=mock python run_api.py
   ```
   Uses mock data for testing without database

### Form Recognition Settings

Edit `form_recognizer.py` to configure:
- Gemini model: `gemini_model1 = "models/gemini-2.0-flash"`
- Confidence thresholds
- OCR settings
- Image processing parameters

## 📊 Data Flow

```
1. PDF File → input_pdfs/2819_001.pdf
                    ↓
2. Form Recognizer processes PDF
   - Converts to images
   - Crops handwritten areas
   - Calls Gemini Vision API
   - Runs Tesseract OCR
                    ↓
3. Outputs saved:
   - gemini_output/2819_001/picked_crop_2819_001_page1_row1_*.png
   - gemini_output/2819_001/2819_001_result.json
                    ↓
4. Task Creator → MongoDB
   - Creates TicketPreprocessingTask
   - Status: PENDING
                    ↓
5. Frontend displays task
   - Shows PDF + recognized data
   - Displays cropped images
   - Reviewer corrects errors
                    ↓
6. Review submission
   - Saves corrected data
   - Exports to Excel
   - Status: CLOSED
   - Moves PDF to processed/
```

## 🎨 Image Naming Convention

Cropped images follow this pattern:
```
picked_crop_{pdf_filename}_page{page#}_row{row#}_{timestamp}.png

Example:
picked_crop_2819_001_page1_row5_20250721_100024_044718.png
         └─────┬────┘  └─┬┘ └┬┘ └──────────┬─────────────┘
           PDF name    Page Row    Timestamp (unique version)
```

The system automatically selects the **latest version** when multiple versions exist.

## 🐛 Troubleshooting

### MongoDB Connection Issues
```bash
# Check if MongoDB is running
mongosh

# Update MONGO_URL in .env if needed
MONGO_URL=mongodb://localhost:27017/
```

### Frontend Not Loading Images
- Ensure backend is running on port 8000
- Check CORS settings in `api/main.py`
- Verify cropped images exist in `gemini_output/`

### Gemini API Errors
- Verify `GOOGLE_API_KEY` in `.env`
- Check API quota limits
- Use `--use-mock-llm` flag for testing without API calls

### PDF Not Being Processed
- Check PDF is in `input_pdfs/` (not in `processed/`)
- Verify form_recognizer.py is running
- Check console output for errors

## 📝 Development Notes

### Adding New Fields
1. Update extraction logic in `form_recognizer.py`
2. Modify data models in `models/type.py`
3. Update `task_review_handler.py` to include new fields
4. Add columns to frontend table in `TaskDetailView.tsx`

### Modifying Recognition Logic
- Main recognition code: `FormRecognizer.process_pdf()` in `form_recognizer.py`
- Gemini prompts: Search for `gemini.GenerativeModel` calls
- OCR settings: `extract_text_with_coordinates()` method

## 📄 License

[Add your license here]

## 👥 Contributors

[Add contributors here]

## 📞 Support

For issues or questions, please check the logs:
- Backend: Console output from `run_api.py`
- Frontend: Browser console (F12)
- Recognition: Console output from `form_recognizer.py`
