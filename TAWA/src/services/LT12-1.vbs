' ==== LT12_click_3items_fixed.vbs ====
Option Explicit

Dim SapGuiAuto, application, connection, session
' --- attach SAP GUI ---
Set SapGuiAuto  = GetObject("SAPGUI")
Set application = SapGuiAuto.GetScriptingEngine
Set connection  = application.Children(0)
Set session     = connection.Children(0)

If IsObject(WScript) Then
  WScript.ConnectObject session,     "on"
  WScript.ConnectObject application, "on"
End If

' 让工作区尺寸稳定（可选）
session.findById("wnd[0]").resizeWorkingPane 113, 26, False

' ---------- 第 1 行：/ctxtLTAP-MATNR[0,5] ----------
session.findById("wnd[0]/usr/sub:SAPML03T:0113/ctxtLTAP-MATNR[0,5]").setFocus
session.findById("wnd[0]/usr/sub:SAPML03T:0113/ctxtLTAP-MATNR[0,5]").caretPosition = 7
session.findById("wnd[0]").sendVKey 2   ' F2 进入明细

' 到明细页后：光标在 TO 字段，F2（或你的录制动作）
session.findById("wnd[0]/usr/txtLTAP-TANUM").caretPosition = 7
session.findById("wnd[0]").sendVKey 2
session.findById("wnd[0]/usr/txtLTAP-TAPOS").setFocus
session.findById("wnd[0]/usr/txtLTAP-TAPOS").caretPosition = 1
session.findById("wnd[0]").sendVKey 2
WScript.Sleep 100
session.findById("wnd[0]/tbar[0]/btn[3]").press   ' 返回列表

' ---------- 第 2 行：/ctxtLTAP-MATNR[3,5] ----------
session.findById("wnd[0]/usr/sub:SAPML03T:0113/ctxtLTAP-MATNR[3,5]").setFocus
session.findById("wnd[0]/usr/sub:SAPML03T:0113/ctxtLTAP-MATNR[3,5]").caretPosition = 7
session.findById("wnd[0]").sendVKey 2

session.findById("wnd[0]/usr/txtLTAP-TANUM").caretPosition = 7
session.findById("wnd[0]").sendVKey 2
session.findById("wnd[0]/usr/txtLTAP-TAPOS").setFocus
session.findById("wnd[0]/usr/txtLTAP-TAPOS").caretPosition = 1
session.findById("wnd[0]").sendVKey 2
WScript.Sleep 100
session.findById("wnd[0]/tbar[0]/btn[3]").press

' ---------- 第 3 行：/ctxtLTAP-MATNR[6,5] ----------
session.findById("wnd[0]/usr/sub:SAPML03T:0113/ctxtLTAP-MATNR[6,5]").setFocus
session.findById("wnd[0]/usr/sub:SAPML03T:0113/ctxtLTAP-MATNR[6,5]").caretPosition = 7
session.findById("wnd[0]").sendVKey 2

session.findById("wnd[0]/usr/txtLTAP-TANUM").caretPosition = 7
session.findById("wnd[0]").sendVKey 2
session.findById("wnd[0]/usr/txtLTAP-TAPOS").setFocus
session.findById("wnd[0]/usr/txtLTAP-TAPOS").caretPosition = 1
session.findById("wnd[0]").sendVKey 2
WScript.Sleep 100
session.findById("wnd[0]/tbar[0]/btn[3]").press
