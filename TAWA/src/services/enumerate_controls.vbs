' enumerate_controls.vbs - 枚举当前窗口的所有控件
Option Explicit

' 连接 SAP
Dim SapGuiAuto, application, connection, session
Set SapGuiAuto  = GetObject("SAPGUI")
Set application = SapGuiAuto.GetScriptingEngine
Set connection  = application.Children(0)
Set session     = connection.Children(0)

' 获取当前窗口
Dim currentWindow
Set currentWindow = session.findById("wnd[0]")

WScript.Echo "=== Current Window Info ==="
WScript.Echo "Title: " & currentWindow.text
WScript.Echo "Name: " & currentWindow.name
WScript.Echo "Type: " & currentWindow.type

' 尝试枚举控件
On Error Resume Next
Dim i, control
For i = 0 To 100
    Set control = Nothing
    Set control = currentWindow.findById("usr[" & i & "]")
    If Err.Number = 0 And Not control Is Nothing Then
        WScript.Echo "Control " & i & ": " & control.name & " (" & control.type & ")"
        If InStr(control.name, "LFIMG") > 0 Or InStr(control.name, "qty") > 0 Or InStr(control.name, "quantity") > 0 Then
            WScript.Echo "  *** POTENTIAL QUANTITY FIELD ***"
        End If
    End If
    Err.Clear
Next

' 尝试查找常见的数量字段路径
WScript.Echo "=== Trying Common Quantity Field Paths ==="
Dim paths, path
paths = Array( _
    "wnd[0]/usr/txtLIPS-LFIMG", _
    "wnd[0]/usr/tabsTAXI_TABSTRIP_ITEM/tabpT\04/ssubSUBSCREEN_BODY:SAPMV50A:3106/txtLIPS-LFIMG", _
    "wnd[0]/usr/tabsTAXI_TABSTRIP_ITEM/tabpT\05/ssubSUBSCREEN_BODY:SAPMV50A:3106/txtLIPS-LFIMG", _
    "wnd[0]/usr/tabsTAXI_TABSTRIP_ITEM/tabpT\06/ssubSUBSCREEN_BODY:SAPMV50A:3106/txtLIPS-LFIMG" _
)

For Each path In paths
    Set control = Nothing
    Set control = session.findById(path)
    If Err.Number = 0 And Not control Is Nothing Then
        WScript.Echo "FOUND: " & path & " = " & control.text
    Else
        WScript.Echo "NOT FOUND: " & path
    End If
    Err.Clear
Next

WScript.Echo "SUCCESS"
WScript.Quit 0
