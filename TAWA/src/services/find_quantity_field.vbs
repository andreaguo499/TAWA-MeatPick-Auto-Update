' find_quantity_field.vbs - 查找数量字段
Option Explicit

' 连接 SAP
Dim SapGuiAuto, application, connection, session
Set SapGuiAuto  = GetObject("SAPGUI")
Set application = SapGuiAuto.GetScriptingEngine
Set connection  = application.Children(0)
Set session     = connection.Children(0)

WScript.Echo "=== Finding Quantity Field ==="
WScript.Echo "Current window: " & session.findById("wnd[0]").text

' 递归查找所有控件
Sub FindControls(parent, prefix)
    On Error Resume Next
    Dim i, control
    For i = 0 To 100
        Set control = Nothing
        Set control = parent.findById(prefix & "[" & i & "]")
        If Err.Number = 0 And Not control Is Nothing Then
            ' 检查控件名称是否包含数量相关关键词
            If InStr(LCase(control.name), "lfimg") > 0 Or _
               InStr(LCase(control.name), "qty") > 0 Or _
               InStr(LCase(control.name), "quantity") > 0 Or _
               InStr(LCase(control.name), "amount") > 0 Then
                WScript.Echo "FOUND: " & prefix & "[" & i & "] = " & control.name & " (" & control.type & ") = " & control.text
            End If
            
            ' 递归查找子控件
            FindControls control, prefix & "[" & i & "]"
        End If
        Err.Clear
    Next
End Sub

' 从根窗口开始查找
FindControls session.findById("wnd[0]"), "wnd[0]"

' 也尝试查找常见的数量字段路径
WScript.Echo "=== Trying Common Paths ==="
Dim paths, path
paths = Array( _
    "wnd[0]/usr/txtLIPS-LFIMG", _
    "wnd[0]/usr/tabsTAXI_TABSTRIP_ITEM/tabpT\04/ssubSUBSCREEN_BODY:SAPMV50A:3106/txtLIPS-LFIMG", _
    "wnd[0]/usr/tabsTAXI_TABSTRIP_ITEM/tabpT\05/ssubSUBSCREEN_BODY:SAPMV50A:3106/txtLIPS-LFIMG", _
    "wnd[0]/usr/tabsTAXI_TABSTRIP_ITEM/tabpT\06/ssubSUBSCREEN_BODY:SAPMV50A:3106/txtLIPS-LFIMG", _
    "wnd[0]/usr/tabsTAXI_TABSTRIP_ITEM/tabpT\07/ssubSUBSCREEN_BODY:SAPMV50A:3106/txtLIPS-LFIMG" _
)

For Each path In paths
    Dim control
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
