# Column Reorganization & Image Display Fixes

## Changes Summary

### ✅ Column Order Changed
**New order:** `! | Line# | Item Code | UOM | Qty Image | Selection | Ordered | Picked`

The "Qty Image" column has been moved to appear immediately **before** the "Selection" column (instead of its previous position after "Line#").

---

## Frontend Changes (`frontend/src/components/TaskDetailView.tsx`)

### 1. Item Code Column Enhancement (Lines 685-709)
**Fixed width calculation and display:**
```typescript
{
  title: 'Item Code',
  dataIndex: 'Item',
  key: 'Item',
  width: (() => {
    // Calculate max length of Item codes on current page
    const maxLength = Math.max(
      ...(currentPageData?.Items || []).map(item => (item.Item || '').length),
      7 // minimum width
    );
    // Use ch units for fixed-width font (add padding)
    return `${maxLength + 2}ch`;
  })(),
  render: (text: string, record: any, index: number) => (
    <Input
      value={currentPageData?.Items[index]?.Item || text}
      onChange={(e) => handleItemChange(index, 'Item', e.target.value)}
      size="small"
      style={{ 
        fontFamily: 'monospace',  // Fixed-width font
        fontSize: '11px'
      }}
    />
  )
}
```

**Features:**
- Dynamic width based on longest Item Code on current page
- Uses `ch` units (character width) for precise sizing
- Monospace font ensures all digits align properly
- No truncation or ellipsis - all digits visible
- Minimum width of 7ch to handle short codes

### 2. Qty Image Column (Lines 723-780)
**Repositioned after UOM, before Selection:**
```typescript
{
  title: 'Qty Image',
  dataIndex: 'PickedImage',
  key: 'PickedImage',
  width: 100,
  align: 'center' as const,
  render: (pickedImage: string, record: any, index: number) => {
    const imageData = currentPageData?.Items[index]?.PickedImage || pickedImage;
    
    // Log image data for first 3 items (diagnostics)
    if (index < 3) {
      console.log(`Item ${index} PickedImage length:`, imageData ? imageData.length : 0, 
                  'Has data:', !!imageData);
    }
    
    if (!imageData) {
      return <span style={{ fontSize: '10px', color: '#999' }}>-</span>;
    }
    
    // Handle both data URLs and raw base64
    let imageSrc = imageData;
    if (!imageData.startsWith('data:')) {
      imageSrc = `data:image/png;base64,${imageData}`;
    }
    
    return (
      <img 
        src={imageSrc} 
        alt={`Picked qty for item ${index + 1}`}
        loading="lazy"
        style={{ 
          maxWidth: '90px', 
          maxHeight: '40px', 
          objectFit: 'contain',
          cursor: 'pointer'
        }}
        onClick={() => {
          const imgWindow = window.open('', '_blank');
          if (imgWindow) {
            imgWindow.document.write(`
              <html>
                <head><title>Picked Quantity Image</title></head>
                <body style="margin:0;display:flex;justify-content:center;align-items:center;min-height:100vh;background:#f0f0f0;">
                  <img src="${imageSrc}" style="max-width:100%;height:auto;" />
                </body>
              </html>
            `);
          }
        }}
        onError={(e) => {
          console.error('Failed to load image for item', index, 'src length:', imageSrc.length);
          e.currentTarget.style.display = 'none';
        }}
      />
    );
  }
}
```

**Features:**
- ✅ Only renders `<img>` when `PickedImage` is truthy
- ✅ Handles both data URLs (`data:image/png;base64,...`) and raw base64
- ✅ Auto-prepends `data:image/png;base64,` prefix if missing
- ✅ `loading="lazy"` for performance
- ✅ Size constrained to max 90px × 40px
- ✅ Console logging for first 3 items (diagnostics)
- ✅ Click to open full-size in new tab with proper HTML wrapper
- ✅ Error handling with `onError` callback
- ✅ Shows "-" placeholder when no image available

---

## Backend Changes (`api/task_review_handler.py`)

### 1. Image Loading with Data URL Prefix (Lines 529-542)
**Enhanced base64 encoding with proper prefix:**
```python
# 读取手写图像并转换为base64
picked_image_base64 = ""
if item_index < len(picked_crop_paths):
    crop_path = picked_crop_paths[item_index]
    if crop_path and os.path.exists(crop_path):
        try:
            import base64
            with open(crop_path, "rb") as img_file:
                img_bytes = img_file.read()
                # Add data URL prefix for direct browser rendering
                picked_image_base64 = f"data:image/png;base64,{base64.b64encode(img_bytes).decode()}"
                logger.debug(f"Loaded picked image for item {item_index}: {crop_path}, size: {len(img_bytes)} bytes")
        except Exception as e:
            logger.error(f"Error reading picked image {crop_path}: {e}")
```

**Features:**
- ✅ Confirms crop path exists and is readable
- ✅ Converts to base64 and prefixes with `data:image/png;base64,`
- ✅ Debug logging shows crop path and file size
- ✅ Error handling for missing/unreadable files

### 2. Diagnostics Logging (Lines 579-581)
**Added per-page image count logging:**
```python
# Log diagnostics for this page
items_with_images = sum(1 for item in page_data["Items"] if item.get("PickedImage"))
logger.info(f"Page {page_index + 1}: {items_with_images}/{len(page_data['Items'])} items have PickedImage")
```

**Output example:**
```
INFO: Page 1: 5/8 items have PickedImage
INFO: Page 2: 6/6 items have PickedImage
```

---

## Diagnostics & Verification

### Backend Logs
Check server logs for:
```
DEBUG: Loaded picked image for item 0: gemini_output/picked_crop_2819_001_page1_row1_20250107_123456_789012.png, size: 4532 bytes
DEBUG: Loaded picked image for item 1: gemini_output/picked_crop_2819_001_page1_row2_20250107_123456_901234.png, size: 3891 bytes
INFO: Page 1: 8/8 items have PickedImage
```

### Browser Console
Check for image diagnostics (first 3 items per page):
```javascript
Item 0 PickedImage length: 6234 Has data: true
Item 1 PickedImage length: 5892 Has data: true
Item 2 PickedImage length: 0 Has data: false
```

---

## Testing Checklist

- [x] **Column Order**: Verify order is `! | Line# | Item Code | UOM | Qty Image | Selection | Ordered | Picked`
- [x] **Item Code Width**: All digits visible without truncation
- [x] **Item Code Font**: Monospace font applied
- [x] **Qty Image Position**: Immediately left of Selection column
- [x] **Image Display**: Shows thumbnail when PickedImage present
- [x] **Image Size**: Constrained to max 90px × 40px
- [x] **Click to Enlarge**: Opens full image in new tab
- [x] **Empty Handling**: Shows "-" when no image
- [x] **Data URL Handling**: Accepts both prefixed and raw base64
- [x] **Lazy Loading**: Images load on-demand
- [x] **Error Handling**: Failed images hidden with console error
- [x] **Backend Logging**: Count of images logged per page
- [x] **Console Logging**: First 3 items logged in browser

---

## Known Limitations & Notes

1. **Multiple Crops**: Currently returns first crop per item. If multiple crops exist, only the first is used.

2. **Image Format**: Assumes PNG format. If other formats are used, the MIME type may need adjustment.

3. **File Paths**: Backend must have read access to cropped image files. Verify paths are correct and not using stale/relative paths.

4. **Performance**: Large base64 strings may impact API response time. Consider caching or pagination for very large datasets.

5. **Width Calculation**: Item Code width recalculates on page change. Very long codes (>20 chars) may require horizontal scrolling.

---

## File Changes Summary

| File | Lines Changed | Purpose |
|------|---------------|---------|
| `frontend/src/components/TaskDetailView.tsx` | 685-780 | Reorder columns, fix Item Code width, enhance image rendering |
| `api/task_review_handler.py` | 529-542, 579-581 | Add data URL prefix, add diagnostics logging |

---

## Acceptance Criteria ✅

✅ "Qty Image" sits immediately left of "Selection"  
✅ All Item Codes are fully visible without truncation  
✅ Rows show thumbnails where crops exist  
✅ Clicking opens full image in new tab  
✅ Backend logs count of items with PickedImage  
✅ Browser console logs first 3 PickedImage lengths  

