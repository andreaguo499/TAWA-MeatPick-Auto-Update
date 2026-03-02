# UI Refresh Fix - Task List Not Updating After Approval

## Problem Description

When a user approved a task:
1. ✅ Excel file was saved correctly in the output directory
2. ✅ Backend updated the task status to `CLOSED` in the database
3. ❌ **Frontend did not refresh** - the approved task still appeared in the "Pending Review" list

The UI appeared "frozen" with outdated data, making it seem like the approval didn't work, even though it was successful on the backend.

## Root Cause

The issue was in the list components (`TaskListView`, `ReviewedDocuments`, and `DraftTasks`). They were using a `useEffect` hook with an empty dependency array `[]`, which meant:

```typescript
useEffect(() => {
  fetchTasks();
}, []); // ❌ Only runs ONCE when component first mounts
```

When navigating from task detail back to the list:
- The component was already mounted (React Router keeps components in memory)
- The `useEffect` didn't re-run because the dependency array was empty
- The task list showed stale/cached data
- User couldn't see the task had been approved/moved to "Reviewed Documents"

## Solution

Updated all three list components to listen to route changes using `useLocation()` from React Router:

```typescript
import { useLocation } from 'react-router-dom';

const location = useLocation();

useEffect(() => {
  fetchTasks();
}, [location.pathname]); // ✅ Runs whenever the route pathname changes
```

Now when you:
1. Approve a task in the detail view
2. Navigate back to the list (path changes from `/task/123` to `/`)
3. The `useEffect` detects the pathname change
4. Automatically re-fetches the task list
5. UI shows updated data (approved task is removed from pending list)

## Files Modified

1. **frontend/src/components/TaskListView.tsx**
   - Added `useLocation` import
   - Changed dependency from `[]` to `[location.pathname]`

2. **frontend/src/components/ReviewedDocuments.tsx**
   - Added `useLocation` import
   - Changed dependency from `[]` to `[location.pathname]`

3. **frontend/src/components/DraftTasks.tsx**
   - Added `useLocation` import
   - Changed dependency from `[]` to `[location.pathname]`

## Testing the Fix

To verify the fix is working:

1. Start the backend: `python run_api.py`
2. Start the frontend: `cd frontend && npm start`
3. Open a task from the "Pending Review" list
4. Make any edits and click "Approve"
5. Wait for the success message
6. **Expected behavior**: You should be redirected to the Pending Review list, and:
   - The approved task should NO LONGER appear in the list
   - The task count should decrease by 1
   - No manual "Refresh" button click should be needed

7. Navigate to "Reviewed Documents" tab
8. **Expected behavior**: The approved task should appear there with the Excel file path

## Additional Benefits

This fix also ensures:
- Switching between tabs (Pending/Drafts/Reviewed) always shows fresh data
- Manual "Refresh" button still works
- No performance impact (only fetches when navigating)
- Consistent behavior across all three list views

## Technical Notes

- The fix uses React Router's `useLocation()` hook to detect route changes
- The `location.pathname` dependency triggers the effect when the URL path changes
- This is a standard React pattern for keeping data in sync with navigation
- No backend changes were required - the backend was working correctly
- The issue was purely a frontend state management problem

