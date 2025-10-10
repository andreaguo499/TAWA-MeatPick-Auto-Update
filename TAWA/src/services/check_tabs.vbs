' check_tabs.vbs - 检查所有标签页
Option Explicit

' 连接 SAP
Dim SapGuiAuto, application, connection, session
Set SapGuiAuto  = GetObject("SAPGUI")
Set application = SapGuiAuto.GetScriptingEngine
Set connection  = application.Children(0)
Set session     = connection.Children(0)

' 检查是否有标签页控件
On Error Resume Next
Dim tabStrip
Set tabStrip = session.findById("wnd[0]/usr/tabsTAXI_TABSTRIP_ITEM")

If Err.Number = 0 And Not tabStrip Is Nothing Then
    WScript.Echo "=== Tab Strip Found ==="
    WScript.Echo "Tab count: " & tabStrip.tabCount
    
    ' 枚举所有标签页
    Dim i
    For i = 0 To tabStrip.tabCount - 1
        WScript.Echo "Tab " & i & ": " & tabStrip.getTabText(i)
    Next
    
    ' 尝试切换到不同的标签页
    For i = 0 To tabStrip.tabCount - 1
        WScript.Echo "=== Switching to Tab " & i & " ==="
        tabStrip.selectTab(i)
        WScript.Sleep 500
        
        ' 在每个标签页中查找数量字段
        Dim paths, path
        paths = Array( _
            "wnd[0]/usr/txtLIPS-LFIMG", _
            "wnd[0]/usr/tabsTAXI_TABSTRIP_ITEM/tabpT\" & Right("00" & i, 2) & "/ssubSUBSCREEN_BODY:SAPMV50A:3106/txtLIPS-LFIMG" _
        )
        
        For Each path In paths
            Dim control
            Set control = Nothing
            Set control = session.findById(path)
            If Err.Number = 0 And Not control Is Nothing Then
                WScript.Echo "FOUND in tab " & i & ": " & path & " = " & control.text
            End If
            Err.Clear
        Next
    Next
Else
    WScript.Echo "No tab strip found"
    WScript.Echo "Error: " & Err.Description
End If

WScript.Echo "SUCCESS"
WScript.Quit 0
