# Time Display Fix - Consistent Local Time Formatting

## Problem Description

The time display was confusing and inconsistent across the application:

- **Backend**: Using UTC time (`datetime.utcnow()`)
- **Frontend**: Mixing different formats:
  - `dayjs().format('YYYY-MM-DD HH:mm')` (consistent)
  - `new Date().toLocaleString()` (different format: "10/15/2025, 4:34:33 PM")

This caused confusion when users saw:
- Banner: "This task was approved on 2025-10-21 05:33"
- Table: "10/15/2025, 4:34:33 PM"

## Solution

### 1. Backend Changes (`api/task_review_handler.py`)

**Changed from UTC to Local Time:**
```python
# Before: UTC time
"reviewed_at": datetime.utcnow().isoformat(),
"updated_at": datetime.utcnow()

# After: Local time
"reviewed_at": datetime.now().isoformat(),
"updated_at": datetime.now()
```

**Files Updated:**
- `submit_review()` method - uses local time for `reviewed_at`
- All `updated_at` fields - use local time
- All `created_at` fallbacks - use local time

### 2. Frontend Changes

**Standardized Time Formatting:**

**TaskListView.tsx:**
```typescript
// Before: Mixed format
render: (text: string) => new Date(text).toLocaleString()

// After: Consistent format
render: (text: string) => dayjs(text).format('YYYY-MM-DD HH:mm')
```

**DraftTasks.tsx:**
```typescript
// Before: Short format
<span>{dayjs(date).format('MM/DD HH:mm')}</span>

// After: Consistent format
<span>{dayjs(date).format('YYYY-MM-DD HH:mm')}</span>
```

**TaskDetailView.tsx:**
- Already using correct format: `dayjs().format('YYYY-MM-DD HH:mm')`

**ReviewedDocuments.tsx:**
- Already using correct format: `dayjs().format('YYYY-MM-DD HH:mm')`

## Result

**Consistent Time Display Across All Components:**

✅ **Banner**: "This task was approved on 2025-10-21 14:33"
✅ **Table**: "2025-10-21 14:33"
✅ **Tooltips**: "2025-10-21 14:33:45"

**All times now show in:**
- **Format**: `YYYY-MM-DD HH:mm` (24-hour format)
- **Timezone**: Device's local timezone
- **Consistency**: Same format everywhere

## Benefits

1. **No More Confusion**: All times use the same format
2. **Local Time**: Times match what users see on their device
3. **Consistent UX**: Same format across all components
4. **Better Readability**: 24-hour format is clearer than AM/PM

## Testing

After the changes:

1. **Approve a task** → Check the banner time
2. **View task lists** → Check the "Created At" column
3. **View reviewed documents** → Check the "Reviewed At" column
4. **View draft tasks** → Check the "Draft Saved At" column

All should now show the same format: `YYYY-MM-DD HH:mm` in your local timezone.

