If Not IsObject(application) Then
   Set SapGuiAuto  = GetObject("SAPGUI")
   Set application = SapGuiAuto.GetScriptingEngine
End If
If Not IsObject(connection) Then
   Set connection = application.Children(0)
End If
If Not IsObject(session) Then
   Set session    = connection.Children(0)
End If
If IsObject(WScript) Then
   WScript.ConnectObject session,     "on"
   WScript.ConnectObject application, "on"
End If
session.findById("wnd[0]").resizeWorkingPane 113,26,false
session.findById("wnd[0]/tbar[0]/okcd").text = "/nLT12"
session.findById("wnd[0]").sendVKey 0
session.findById("wnd[0]/usr/txtLTAK-TANUM").text = "2611988"
session.findById("wnd[0]/usr/ctxtLTAK-LGNUM").text = "SC1"
session.findById("wnd[0]/usr/ctxtLTAK-LGNUM").setFocus
session.findById("wnd[0]/usr/ctxtLTAK-LGNUM").caretPosition = 3
session.findById("wnd[0]").sendVKey 0
session.findById("wnd[0]/usr/sub:SAPML03T:0113/ctxtLTAP-MATNR[0,5]").setFocus
session.findById("wnd[0]/usr/sub:SAPML03T:0113/ctxtLTAP-MATNR[0,5]").caretPosition = 7
session.findById("wnd[0]").sendVKey 2
session.findById("wnd[0]/usr/txtLTAP-TAPOS").setFocus
session.findById("wnd[0]/usr/txtLTAP-TAPOS").caretPosition = 1
session.findById("wnd[0]/tbar[0]/btn[3]").press
session.findById("wnd[0]/usr/sub:SAPML03T:0113/ctxtLTAP-MATNR[3,5]").setFocus
session.findById("wnd[0]/usr/sub:SAPML03T:0113/ctxtLTAP-MATNR[3,5]").caretPosition = 7
session.findById("wnd[0]").sendVKey 2
session.findById("wnd[0]/usr/txtLTAP-TAPOS").setFocus
session.findById("wnd[0]/usr/txtLTAP-TAPOS").caretPosition = 1
session.findById("wnd[0]/tbar[0]/btn[3]").press
session.findById("wnd[0]/usr/sub:SAPML03T:0113/ctxtLTAP-MATNR[6,5]").setFocus
session.findById("wnd[0]/usr/sub:SAPML03T:0113/ctxtLTAP-MATNR[6,5]").caretPosition = 7
session.findById("wnd[0]").sendVKey 2
session.findById("wnd[0]/usr/txtLTAP-TAPOS").setFocus
session.findById("wnd[0]/usr/txtLTAP-TAPOS").caretPosition = 1
session.findById("wnd[0]/tbar[0]/btn[3]").press
session.findById("wnd[0]/tbar[0]/btn[11]").press
