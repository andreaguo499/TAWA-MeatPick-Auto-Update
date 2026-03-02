# Changelog: Added Handwritten Quantity Image Column

## Summary
Added a new column to display handwritten quantity images from PDFs in the task review interface. This column appears next to the selection column and shows the cropped handwritten "Qty Picked" images for each item, making it easier for users to verify the data without constantly referencing the PDF.

## Changes Made

### 1. Backend - OCR Extraction (`form_recognizer.py`)
**Lines modified: 1030, 1032**

- **Added image path tracking**: Modified the extraction process to save cropped image file paths to `picked_crop_paths` array
- **Saved to database**: Added `llm_analysis['picked_crop_paths']` to store the paths in the database alongside other extracted data

```python
# Line 1030: Save the crop path after creating the cropped image
picked_crop_paths.append(cropped_fname)

# Line 1032: Save all crop paths to the analysis results
llm_analysis['picked_crop_paths'] = picked_crop_paths
```

### 2. Backend - API Handler (`api/task_review_handler.py`)

#### Mock Data Updates (Lines 308-348)
- Updated all mock item data to include `"PickedImage": ""` field for consistency

#### Database Handler Updates (Lines 503, 529-539, 572)
- **Line 503**: Retrieved `picked_crop_paths` from page data
- **Lines 529-539**: Added image loading logic to convert cropped images to base64:
  ```python
  # Read handwritten image and convert to base64
  picked_image_base64 = ""
  if item_index < len(picked_crop_paths):
      crop_path = picked_crop_paths[item_index]
      if crop_path and os.path.exists(crop_path):
          try:
              import base64
              with open(crop_path, "rb") as img_file:
                  picked_image_base64 = base64.b64encode(img_file.read()).decode()
          except Exception as e:
              logger.error(f"Error reading picked image {crop_path}: {e}")
  ```
- **Line 572**: Added `"PickedImage": picked_image_base64` to item data

### 3. Frontend - API Types (`frontend/src/services/api.ts`)
**Line 23**: Added `PickedImage` field to the Items type definition

```typescript
PickedImage?: string;  // Base64 encoded handwritten quantity image
```

### 4. Frontend - UI Component (`frontend/src/components/TaskDetailView.tsx`)
**Lines 685-716**: Added new table column "Qty Image"

Features:
- Displays handwritten quantity images as base64-encoded PNG images
- Shows "-" placeholder when no image is available
- Image size: max 90px width, 40px height
- Click to open image in new window for enlarged view
- Positioned between "Line#" and "Item Code" columns

```tsx
{
  title: 'Qty Image',
  dataIndex: 'PickedImage',
  key: 'PickedImage',
  width: 100,
  align: 'center' as const,
  render: (pickedImage: string, record: any, index: number) => {
    const imageData = currentPageData?.Items[index]?.PickedImage || pickedImage;
    if (!imageData) {
      return <span style={{ fontSize: '10px', color: '#999' }}>-</span>;
    }
    return (
      <img 
        src={`data:image/png;base64,${imageData}`} 
        alt={`Picked qty for item ${index + 1}`}
        style={{ 
          maxWidth: '90px', 
          maxHeight: '40px', 
          objectFit: 'contain',
          cursor: 'pointer'
        }}
        onClick={() => {
          const imgWindow = window.open('', '_blank');
          if (imgWindow) {
            imgWindow.document.write(`<img src="data:image/png;base64,${imageData}" style="max-width:100%;" />`);
          }
        }}
      />
    );
  }
}
```

## Benefits

1. **Improved User Experience**: Users can now see the handwritten quantity images directly in the table without switching between the PDF and the data table
2. **Faster Verification**: Reduces the need to constantly reference the left-side PDF, making data verification more efficient
3. **Clear Visual Feedback**: Helps users confirm whether the OCR extraction matches the actual handwritten values
4. **Clickable Enlargement**: Users can click on images to view them in full size for better clarity

## Testing Notes

- Mock mode: Images will show as empty ("-") since mock data doesn't have actual image files
- Database mode: Images will be loaded from the cropped PNG files created during OCR extraction
- Image format: PNG files encoded as base64 strings
- Image location: Cropped images are saved in the output folder specified during extraction (e.g., `gemini_output/`)

## Column Order

The new "Qty Image" column appears in the following order:
1. ! (Marked indicator)
2. Line#
3. **Qty Image** (NEW)
4. Item Code
5. UOM
6. Selection
7. Ordered
8. Picked

## Future Enhancements

Possible improvements for future versions:
- Add zoom/pan functionality for images
- Display confidence scores alongside images
- Allow image rotation if needed
- Add image preprocessing options (brightness, contrast adjustment)

