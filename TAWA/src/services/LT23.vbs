' D:\File\AI\TAWA\src\services\LT23.vbs
Option Explicit

' Usage: LT23.vbs <OB> [outDir] [outFileName]
If WScript.Arguments.Count < 1 Then
  WScript.Echo "Usage: LT23.vbs <OB> [outDir] [outFileName]"
  WScript.Quit 1
End If

Dim obNum, outDir, outFile, fullPath
obNum = CStr(WScript.Arguments(0))
If WScript.Arguments.Count >= 2 Then
  outDir = CStr(WScript.Arguments(1))
Else
  outDir = "D:\File\AI\TAWA\temp"
End If
If WScript.Arguments.Count >= 3 Then
  outFile = CStr(WScript.Arguments(2))
Else
  outFile = "TONUMBER_" & obNum & ".xlsx"
End If
fullPath = outDir & "\" & outFile

Dim fso: Set fso = CreateObject("Scripting.FileSystemObject")

Dim SapGuiAuto, application, connection, session
Set SapGuiAuto  = GetObject("SAPGUI")
Set application = SapGuiAuto.GetScriptingEngine
Set connection  = application.Children(0)
Set session     = connection.Children(0)

' ---------- Helpers ----------
Function NormPath(p)
  If Right(p,1) = "\" Then NormPath = Left(p, Len(p)-1) Else NormPath = p
End Function

Sub WaitNotBusy()
  Do While session.Busy
    WScript.Sleep 200
  Loop
End Sub

Function WinExists(idx)
  On Error Resume Next
  Dim tmp: Set tmp = session.findById("wnd[" & idx & "]")
  If Err.Number <> 0 Then
    WinExists = False
    Err.Clear
  Else
    WinExists = True
  End If
  On Error GoTo 0
End Function

Sub SetIfExists(id, val)
  On Error Resume Next
  session.findById(id).text = val
  On Error GoTo 0
End Sub

Sub PressIfExists(id)
  On Error Resume Next
  session.findById(id).press
  On Error GoTo 0
End Sub

Sub SendEnterIfExists(idx)
  On Error Resume Next
  session.findById("wnd[" & idx & "]").sendVKey 0
  On Error GoTo 0
End Sub
' ---------- /Helpers ----------

' --- Go to LT23 and set warehouse ---
session.findById("wnd[0]").resizeWorkingPane 113,26,False
session.findById("wnd[0]/tbar[0]/okcd").text = "/nlt23"
session.findById("wnd[0]").sendVKey 0
WScript.Sleep 250

On Error Resume Next
session.findById("wnd[0]/usr/ctxtT1_LGNUM").text = "SC1"
On Error GoTo 0
WScript.Sleep 150

' --- Open Dynamic Selections ---
session.findById("wnd[0]/tbar[1]/btn[16]").press
WScript.Sleep 250

Dim treeId: treeId = _
"wnd[0]/usr/ssub%_SUBSCREEN_%_SUB%_CONTAINER:SAPLSSEL:2001/" & _
"ssubSUBSCREEN_CONTAINER2:SAPLSSEL:2000/cntlSUB_CONTAINER/" & _
"shellcont/shellcont/shell/shellcont[1]/shell"
session.findById(treeId).expandNode "          1"
session.findById(treeId).selectNode "         14"
session.findById(treeId).topNode = "          9"
session.findById(treeId).doubleClickNode "         14"
WScript.Sleep 200

' --- Set OB into LOW field ---
Dim dynLowId
dynLowId = _
"wnd[0]/usr/ssub%_SUBSCREEN_%_SUB%_CONTAINER:SAPLSSEL:2001/" & _
"ssubSUBSCREEN_CONTAINER2:SAPLSSEL:2000/ssubSUBSCREEN_CONTAINER:SAPLSSEL:1106/" & _
"txt%%DYN001-LOW"
session.findById(dynLowId).text = obNum
session.findById(dynLowId).setFocus
WScript.Sleep 150

' Execute (F8)
session.findById("wnd[0]/tbar[1]/btn[8]").press
WaitNotBusy
WScript.Sleep 300

' ======================== EXPORT SECTION (fixed) ========================
' 1) Open the export dialog (Ctrl+Shift+F7)
session.findById("wnd[0]").sendVKey 16
WScript.Sleep 250

' 2) If a format list appears (wnd[1]) → Enter
If WinExists(1) Then
  On Error Resume Next
  session.findById("wnd[1]/usr/cmbG_LISTBOX").setFocus
  session.findById("wnd[1]").sendVKey 0
  On Error GoTo 0
  WScript.Sleep 150
End If

' 3) Fill directory & filename in the save dialog (wnd[1])
If Not WinExists(1) Then
  WScript.Echo "ERR: Save dialog not found."
  WScript.Quit 2
End If

' normalize path widgets
SetIfExists "wnd[1]/usr/ctxtDY_PATH",     NormPath(outDir)
SetIfExists "wnd[1]/usr/ctxtDY_FILENAME", outFile
' some systems require full path in these fields:
SetIfExists "wnd[1]/usr/ctxtRLGRAP-FILENAME", fullPath
SetIfExists "wnd[1]/usr/ctxtGD_FILENAME",     fullPath

' force XLSX when listbox exists
On Error Resume Next
session.findById("wnd[1]/usr/radRB_OTHERS").select
session.findById("wnd[1]/usr/cmbG_LISTBOX").key = "XLSX"
On Error GoTo 0
WScript.Sleep 100

' 4) Click Generate / Save (try several common IDs; fallback Enter)
'   常见：tbar按钮、或对话上的“Generate”按钮
PressIfExists "wnd[1]/tbar[0]/btn[11]"     ' Save
PressIfExists "wnd[1]/usr/btnBUTTON_1"     ' Generate (variant)
PressIfExists "wnd[1]/usr/btnBT_GENERATE"  ' Generate (variant)
SendEnterIfExists 1

WaitNotBusy
WScript.Sleep 200

' 5) Overwrite confirmation (wnd[2]) → Yes/Replace
If WinExists(2) Then
  PressIfExists "wnd[2]/usr/btnSPOP-OPTION1" ' Yes
  PressIfExists "wnd[2]/tbar[0]/btn[0]"      ' Continue
  SendEnterIfExists 2
End If

WaitNotBusy

' 6) Wait until file exists (max ~10s)
Dim i
For i = 1 To 50
  If fso.FileExists(fullPath) Then Exit For
  WScript.Sleep 200
Next

If fso.FileExists(fullPath) Then
  WScript.Echo "OK: LT23 exported OB=" & obNum & " → " & fullPath
  WScript.Quit 0
Else
  WScript.Echo "ERR: Export failed, file not found → " & fullPath
  WScript.Quit 3
End If
' ====================== /EXPORT SECTION (fixed) ========================
