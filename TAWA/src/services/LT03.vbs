' LT03.vbs — Create TO from an Outbound Delivery (OB)
Option Explicit

' Expect 1 arg: OB
If WScript.Arguments.Count < 1 Then
    WScript.Echo "Usage: LT03.vbs <OB>"
    WScript.Quit 1
End If

Dim obNum : obNum = CStr(WScript.Arguments(0))

Dim SapGuiAuto, application, connection, session
Set SapGuiAuto  = GetObject("SAPGUI")
Set application = SapGuiAuto.GetScriptingEngine
Set connection  = application.Children(0)
Set session     = connection.Children(0)

session.findById("wnd[0]").resizeWorkingPane 113, 26, False

' Go to LT03
session.findById("wnd[0]/tbar[0]/okcd").text = "/nLT03"
session.findById("wnd[0]").sendVKey 0
WScript.Sleep 300

' (Optional but common) Set warehouse
session.findById("wnd[0]/usr/ctxtLTAK-LGNUM").text = "SC1"

' Set the Outbound Delivery
session.findById("wnd[0]/usr/ctxtVBLKK-VBELN").text = obNum
session.findById("wnd[0]").sendVKey 0
WScript.Sleep 200

' Save / create TO(s)
session.findById("wnd[0]/tbar[0]/btn[11]").press

WScript.Echo "OK: LT03 create-from-OB submitted, OB=" & obNum



