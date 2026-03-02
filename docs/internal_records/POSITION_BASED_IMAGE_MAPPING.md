# Position-Based Image Mapping Implementation

## Problem Statement

**Issue**: When the first crop is missing, the UI previously zipped `Items[i]` with `crops[i]`, causing every following image to shift up by one row.

**Example**:
- If Row 1 crop is missing
- Row 1 would display crop for Row 2
- Row 2 would display crop for Row 3
- ... (global shift)

## Solution

Implemented **y-coordinate based mapping** instead of index-based zipping.

### Key Changes

#### 1. Backend: `_build_row_image_mapping()` Method

**Location**: `api/task_review_handler.py` (lines 435-525)

**Algorithm**:
1. **Compute crop centers**: Calculate center y-coordinate for each crop using `(bbox_y + bbox_y_end) / 2`
2. **Estimate row centers**: Based on crop positions and uniform spacing
3. **Greedy assignment**: For each row, find the closest unassigned crop within threshold
4. **Gap-aware**: If no crop is within threshold distance, assign `None` (no shift)

**Parameters**:
- `max_distance_threshold`: Default 50 pixels - maximum vertical distance to consider a match

**Returns**: List of bbox dictionaries (or None) mapped to each row by position

**Example Output**:
```python
[
    None,           # Row 0: No crop within threshold (missing)
    {bbox_crop_1},  # Row 1: Matched to crop 1
    {bbox_crop_2},  # Row 2: Matched to crop 2
    ...
]
```

#### 2. Manual Rebinding Override: `_apply_manual_bindings()` Method

**Location**: `api/task_review_handler.py` (lines 395-433)

**Purpose**: Apply user's manual Up/Down rebindings to override automatic mapping

**Process**:
1. Load manual bindings from database (`image_bindings.page_{page_num}`)
2. Apply manual assignments first (highest priority)
3. Fill remaining rows with automatic mapping (if not conflicting)

**Persistence**: Manual bindings stored in MongoDB under `image_bindings` field

#### 3. Updated Image Loading Logic

**Location**: `api/task_review_handler.py` (lines 626-655)

**Changes**:
```python
# OLD: Index-based (causes shift)
crop_path = picked_crop_paths[item_index]

# NEW: Mapping-based (no shift)
bbox_info = row_to_crop_mapping[item_index]
if bbox_info is not None:
    original_crop_idx = bbox_info.get('row_index')
    crop_path = picked_crop_paths[original_crop_idx]
else:
    # No crop assigned - display "-"
```

### Frontend Integration

**No frontend changes required** - the frontend already supports:
- Displaying "-" for null images
- Move Up/Down buttons for manual rebinding
- Persistence via PATCH `/api/tasks/{task_id}/image-bindings`

## Acceptance Criteria ✅

### Before Fix
```
Crops: [crop_2, crop_3, crop_4]  (crop_1 missing)
Rows:  [crop_2, crop_3, crop_4]  (all shifted up!)
       ^Row 1  ^Row 2  ^Row 3
```

### After Fix
```
Crops: [crop_2, crop_3, crop_4]  (crop_1 missing)
Rows:  [  "-" , crop_2, crop_3]  (correct positions!)
       ^Row 1  ^Row 2  ^Row 3
```

✅ If the first crop is missing, row 1 shows "-", rows 2..n show the correct images  
✅ No more global shift  
✅ Manual Up/Down rebind still works as override  
✅ Manual bindings persist across sessions  
✅ Logs when assignments are made for debugging  

## Logging

The implementation includes detailed logging:

```
DEBUG: Row 0: No crop within threshold (closest distance=85.3px). Image will be null.
DEBUG: Row 1: Assigned crop at y=125.5 (distance=12.3px)
DEBUG: Row 2: Assigned crop at y=158.2 (distance=8.7px)
WARNING: 1 crops were not assigned to any row: ['page1_row1']
INFO: 📌 Applying manual image bindings for page 1
DEBUG: Manual binding: Assigned crop page1_row2 to row 0
```

## Configuration

**Threshold Parameter**: The `max_distance_threshold` parameter (default: 50 pixels) controls how close a crop must be to be assigned to a row.

- **Higher threshold**: More lenient matching (may assign distant crops)
- **Lower threshold**: Stricter matching (more rows will show "-")

Can be adjusted based on PDF layout variations.

## Edge Cases Handled

1. **First crop missing**: Row 1 shows "-", no shift occurs
2. **Middle crop missing**: Gap is preserved, surrounding rows unaffected
3. **Multiple crops missing**: Each gap is preserved independently
4. **All crops missing**: All rows show "-"
5. **More crops than rows**: Unassigned crops are logged
6. **Manual rebinding after auto-mapping**: Manual bindings take precedence
7. **Varying row heights**: Algorithm estimates spacing dynamically

## Future Enhancements

### Optional: Hungarian Algorithm (Optimal Assignment)

Current implementation uses **greedy assignment** (fast, good enough for most cases).

For optimal global assignment minimizing total distance:
```python
from scipy.optimize import linear_sum_assignment

def _optimal_assignment(rows_y, crops_y):
    # Build cost matrix
    cost_matrix = [[abs(row_y - crop_y) for crop_y in crops_y] for row_y in rows_y]
    # Hungarian algorithm
    row_indices, crop_indices = linear_sum_assignment(cost_matrix)
    # Apply threshold filter
    ...
```

**Trade-off**: Adds dependency on scipy, more complex, marginal improvement for typical cases.

## Testing Recommendations

1. **Missing first crop**: Verify row 1 shows "-", row 2 shows correct image
2. **Missing middle crop**: Verify gap is preserved
3. **Manual rebinding**: Verify Up/Down buttons still work and persist
4. **Multiple pages**: Verify each page uses its own mapping
5. **Reload after manual rebind**: Verify manual bindings are restored from database

