' check_sap_status.vbs - 检查 SAP 当前状态
Option Explicit

' 连接 SAP
Dim SapGuiAuto, application, connection, session
Set SapGuiAuto  = GetObject("SAPGUI")
Set application = SapGuiAuto.GetScriptingEngine
Set connection  = application.Children(0)
Set session     = connection.Children(0)

' 检查当前状态
WScript.Echo "=== SAP Status ==="
WScript.Echo "Current window title: " & session.findById("wnd[0]").text
WScript.Echo "Current transaction: " & session.findById("wnd[0]/tbar[0]/okcd").text

' 检查是否有状态栏
On Error Resume Next
Dim statusText
statusText = session.findById("wnd[0]/sbar").text
If Err.Number = 0 Then
    WScript.Echo "Status bar: " & statusText
Else
    WScript.Echo "Status bar: Not available"
End If
Err.Clear

' 检查当前窗口的控件
WScript.Echo "Window info:"
WScript.Echo "  - Name: " & session.findById("wnd[0]").name
WScript.Echo "  - Type: " & session.findById("wnd[0]").type

WScript.Echo "SUCCESS"
WScript.Quit 0
