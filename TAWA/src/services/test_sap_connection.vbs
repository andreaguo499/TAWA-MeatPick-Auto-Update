' test_sap_connection.vbs - 测试 SAP 连接
Option Explicit

On Error Resume Next

' 尝试连接 SAP
Dim SapGuiAuto, application, connection, session
Set SapGuiAuto = GetObject("SAPGUI")

If Err.Number <> 0 Then
    WScript.Echo "ERROR: Cannot connect to SAP GUI"
    WScript.Echo "Error: " & Err.Description
    WScript.Echo "Make sure SAP GUI is running and logged in"
    WScript.Quit 1
End If

Set application = SapGuiAuto.GetScriptingEngine
If Err.Number <> 0 Then
    WScript.Echo "ERROR: Cannot get SAP Scripting Engine"
    WScript.Echo "Error: " & Err.Description
    WScript.Echo "Make sure SAP GUI Scripting is enabled"
    WScript.Quit 1
End If

Set connection = application.Children(0)
If Err.Number <> 0 Then
    WScript.Echo "ERROR: Cannot get SAP Connection"
    WScript.Echo "Error: " & Err.Description
    WScript.Echo "Make sure SAP session is active"
    WScript.Quit 1
End If

Set session = connection.Children(0)
If Err.Number <> 0 Then
    WScript.Echo "ERROR: Cannot get SAP Session"
    WScript.Echo "Error: " & Err.Description
    WScript.Echo "Make sure SAP session is active"
    WScript.Quit 1
End If

' 测试基本操作
Dim currentWindow
currentWindow = session.findById("wnd[0]").text
WScript.Echo "SUCCESS: Connected to SAP"
WScript.Echo "Current window: " & currentWindow
WScript.Echo "Connection count: " & application.Children.Count
WScript.Echo "Session count: " & connection.Children.Count

WScript.Quit 0
