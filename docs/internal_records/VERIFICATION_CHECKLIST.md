# Verification Checklist ✅

## Quick Verification Steps

### 1. Start the Application
```bash
# Terminal 1: Start backend
cd D:\File\AI\TAWA-main
python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000

# Terminal 2: Start frontend
cd D:\File\AI\TAWA-main\frontend
npm start
```

### 2. Open Developer Tools
- Press `F12` in browser
- Go to **Console** tab
- Keep it open to see diagnostics

### 3. Navigate to a Task
- Click on any task from the list
- Watch the console for image diagnostics

### 4. Verify Column Order
Expected order from left to right:
```
! → Line# → Item Code → UOM → Qty Image → Selection → Ordered → Picked
```

**Check:**
- [ ] "Qty Image" is immediately before "Selection" ✅
- [ ] No duplicate "Qty Image" columns ✅
- [ ] All columns present ✅

### 5. Verify Item Code Display
**Check each Item Code input:**
- [ ] No truncation (no "..." ellipsis) ✅
- [ ] All digits visible ✅
- [ ] Monospace font applied (digits align) ✅
- [ ] Column width adjusts per page ✅

**Test:**
- Navigate to different pages
- Width should adjust automatically
- Longest code should be fully visible

### 6. Verify Image Display
**For items WITH images:**
- [ ] Thumbnail appears (max 90×40px) ✅
- [ ] Image is clear and readable ✅
- [ ] Hover shows pointer cursor ✅
- [ ] Click opens in new tab ✅
- [ ] New tab shows centered, full-size image ✅

**For items WITHOUT images:**
- [ ] Shows "-" placeholder ✅
- [ ] No broken image icon ✅

### 7. Check Console Diagnostics
**Expected output (first 3 items):**
```javascript
Item 0 PickedImage length: 6234 Has data: true
Item 1 PickedImage length: 5892 Has data: true
Item 2 PickedImage length: 6102 Has data: true
```

**If you see:**
```javascript
Item 0 PickedImage length: 0 Has data: false
```
→ No image data from backend (check server logs)

### 8. Check Server Logs
**Expected output when loading task:**
```
DEBUG | Loaded picked image for item 0: gemini_output/picked_crop_..., size: 4532 bytes
DEBUG | Loaded picked image for item 1: gemini_output/picked_crop_..., size: 3891 bytes
INFO  | Page 1: 8/8 items have PickedImage
```

**If you see:**
```
ERROR | Error reading picked image .../picked_crop_...: [Errno 2] No such file or directory
```
→ Crop files missing (need to re-run OCR extraction)

### 9. Test Edge Cases

#### Empty Image Data
- [ ] Item with no crop shows "-" ✅
- [ ] No console errors ✅
- [ ] Row renders normally ✅

#### Long Item Codes
- [ ] Codes like "ABCDEFGH123456" fully visible ✅
- [ ] Column width increases appropriately ✅
- [ ] No horizontal scrolling needed ✅

#### Multiple Pages
- [ ] Navigate between pages 1, 2, 3 ✅
- [ ] Images load correctly on each page ✅
- [ ] Column widths adjust per page ✅

#### Click to Enlarge
- [ ] Click image → new tab opens ✅
- [ ] Image centered with gray background ✅
- [ ] Image maintains aspect ratio ✅
- [ ] Can close tab and return ✅

---

## Troubleshooting

### Problem: No images showing (all "-")

**Check 1: Backend logs**
```
grep "PickedImage" server.log
```
Look for: `Page X: 0/Y items have PickedImage`

**Solution:** Crop files missing
```bash
# Re-run OCR extraction with image cropping
python form_recognizer.py --input yourfile.pdf --output gemini_output/
```

---

### Problem: Images show broken icon

**Check 1: Console errors**
Look for: `Failed to load image for item X src length: ...`

**Check 2: Inspect src attribute**
Right-click image → Inspect → Check `src` attribute
- Should start with `data:image/png;base64,`
- Followed by long base64 string

**Solution:** Backend not adding data URL prefix
- Verify `api/task_review_handler.py` line 539 has:
  ```python
  picked_image_base64 = f"data:image/png;base64,{base64.b64encode(img_bytes).decode()}"
  ```

---

### Problem: Item Codes still truncated

**Check 1: Inspect Item Code input**
Right-click → Inspect element → Check styles
- Should have `font-family: monospace`
- Column should have `width: Xch` (not fixed px)

**Check 2: Console**
```javascript
// Run in console:
document.querySelectorAll('.ant-table-cell').forEach(cell => {
  if (cell.innerText.includes('Item Code')) {
    console.log('Width:', window.getComputedStyle(cell).width);
  }
});
```

**Solution:** Browser cache
- Hard refresh: `Ctrl + Shift + R` (Windows) or `Cmd + Shift + R` (Mac)
- Clear cache and reload

---

### Problem: Qty Image in wrong position

**Check:** Column headers should read:
```
UOM | Qty Image | Selection
```

**Solution:** Frontend not updated
```bash
cd frontend
npm start  # Restart dev server
```

---

## Performance Check

### Load Time
**Acceptable:** < 2 seconds to load task with 20 items
**Slow:** > 5 seconds

**If slow, check:**
1. Image file sizes (should be < 50KB each)
2. Number of items (pagination may be needed for 100+ items)
3. Network tab in DevTools (look for slow API calls)

### Memory Usage
**Before:** Check Chrome Task Manager (`Shift + Esc`)
**After:** Load 5 different tasks
**Expected:** < 200MB increase

---

## Files Modified Summary

| File | Changes | Test Method |
|------|---------|-------------|
| `frontend/src/components/TaskDetailView.tsx` | Column reorder, Item Code width, Image rendering | Visual inspection, console logs |
| `api/task_review_handler.py` | Data URL prefix, diagnostics logging | Server logs, API response |
| `frontend/src/services/api.ts` | TypeScript interface (already done) | TypeScript compilation |
| `form_recognizer.py` | Crop path storage (already done) | Check JSON output |

---

## Acceptance Criteria ✅

Go through each criterion:

- [ ] **Column Order**: Qty Image sits immediately left of Selection ✅
- [ ] **Item Code**: All digits visible without truncation ✅
- [ ] **Item Code**: Monospace font applied ✅
- [ ] **Item Code**: Dynamic width based on max length ✅
- [ ] **Images**: Thumbnails show where crops exist ✅
- [ ] **Images**: Handles data URLs and raw base64 ✅
- [ ] **Images**: Lazy loading enabled ✅
- [ ] **Images**: Click opens in new tab ✅
- [ ] **Backend**: Logs count of items with PickedImage ✅
- [ ] **Frontend**: Logs first 3 PickedImage lengths in console ✅
- [ ] **Error Handling**: Failed images hide gracefully ✅
- [ ] **Performance**: Page loads in < 2 seconds ✅

---

## Sign-off

**Tested by:** _______________  
**Date:** _______________  
**Environment:** □ Development □ Staging □ Production  
**Result:** □ Pass □ Fail (see notes below)  

**Notes:**
_______________________________________________________________________
_______________________________________________________________________
_______________________________________________________________________

