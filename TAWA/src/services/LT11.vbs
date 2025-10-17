' D:\File\AI\TAWA\src\services\LT11.vbs
Option Explicit

' Usage: LT11.vbs <TANUM> <TAPOS>
If WScript.Arguments.Count < 2 Then
  WScript.Echo "Usage: LT11.vbs <TANUM> <TAPOS>"
  WScript.Quit 1
End If

Dim tanum, tapos
tanum = CStr(WScript.Arguments(0))   ' TO number, e.g. 2611985
tapos = CStr(WScript.Arguments(1))   ' Item no,   e.g. 1

' --- SAP handles ---
Dim SapGuiAuto, application, connection, session
Set SapGuiAuto  = GetObject("SAPGUI")
Set application = SapGuiAuto.GetScriptingEngine
Set connection  = application.Children(0)
Set session     = connection.Children(0)

' --- Go LT11 and bring up the item screen ---
session.findById("wnd[0]").resizeWorkingPane 113,18,False
session.findById("wnd[0]/tbar[0]/okcd").text = "/nLT11"
session.findById("wnd[0]").sendVKey 0
WScript.Sleep 200

session.findById("wnd[0]/usr/txtLTAK-TANUM").text = tanum
session.findById("wnd[0]/usr/txtRL03T-TAPOS").text = tapos
session.findById("wnd[0]/usr/ctxtLTAK-LGNUM").text = "SC1"
session.findById("wnd[0]").sendVKey 0
WScript.Sleep 200

' --- Read from screen: Target quantity & AUn (unit) ---
' 目标数量一般是 LTAP-NSOLA（Target/Proposed qty）
' 单位字段用 RL03T-NAMEI（界面上与 AUn 对应）
Dim targetQty, unitAUn
targetQty = session.findById("wnd[0]/usr/txtLTAP-NSOLA").Text
unitAUn   = session.findById("wnd[0]/usr/txtRL03T-NAMEI").Text

' 规范化数量小数点
targetQty = Trim(CStr(targetQty))
targetQty = Replace(targetQty, ",", ".")

' --- Paste to: NISTA (Actual quantity) & NAMEI ---
session.findById("wnd[0]/usr/txtLTAP-NISTA").Text  = targetQty   ' Actual quantity = Target quantity
session.findById("wnd[0]/usr/txtRL03T-NAMEI").Text = unitAUn     ' NAMEI = AUn
session.findById("wnd[0]/usr/txtLTAP-NISTA").setFocus
session.findById("wnd[0]").sendVKey 0
WScript.Sleep 150

' --- Confirm (same as你平时连按回车) ---
session.findById("wnd[0]").sendVKey 0
session.findById("wnd[0]").sendVKey 0
session.findById("wnd[0]").sendVKey 0
session.findById("wnd[0]").sendVKey 0
session.findById("wnd[0]").sendVKey 0
session.findById("wnd[0]").sendVKey 0
' --- Echo status for caller ---
Dim msgNo, msgTxt
On Error Resume Next
msgNo  = CStr(session.findById("wnd[0]/sbar").MessageNumber)
msgTxt = CStr(session.findById("wnd[0]/sbar").Text)
On Error GoTo 0

WScript.Echo "OK: LT11 tanum=" & tanum & " tapos=" & tapos & _
             " | copied TargetQty=" & targetQty & " → NISTA; AUn=" & unitAUn & " → NAMEI" & _
             " | msgNo=" & msgNo & " msg=" & msgTxt