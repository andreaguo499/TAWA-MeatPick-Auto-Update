' test_quantity_change.vbs - 测试数量修改
Option Explicit

' 测试参数
If WScript.Arguments.Count < 1 Then
    WScript.Echo "Usage: test_quantity_change.vbs <Qty>"
    WScript.Quit 1
End If

Dim qty
qty = CStr(WScript.Arguments(0))

' 连接 SAP
Dim SapGuiAuto, application, connection, session
Set SapGuiAuto  = GetObject("SAPGUI")
Set application = SapGuiAuto.GetScriptingEngine
Set connection  = application.Children(0)
Set session     = connection.Children(0)

WScript.Echo "=== Testing Quantity Change ==="
WScript.Echo "Target Qty: " & qty

' 检查当前状态
WScript.Echo "Current window: " & session.findById("wnd[0]").text

' 尝试进入明细
On Error Resume Next
session.findById("wnd[0]").sendVKey 2
WScript.Sleep 300

If Err.Number = 0 Then
    WScript.Echo "Successfully entered item details"
    WScript.Echo "New window: " & session.findById("wnd[0]").text
    
    ' 尝试查找数量字段
    Dim qtyField, found
    found = False
    
    ' 尝试不同的数量字段路径
    Dim paths, path
    paths = Array( _
        "wnd[0]/usr/txtLIPS-LFIMG", _
        "wnd[0]/usr/tabsTAXI_TABSTRIP_ITEM/tabpT\04/ssubSUBSCREEN_BODY:SAPMV50A:3106/txtLIPS-LFIMG", _
        "wnd[0]/usr/tabsTAXI_TABSTRIP_ITEM/tabpT\05/ssubSUBSCREEN_BODY:SAPMV50A:3106/txtLIPS-LFIMG", _
        "wnd[0]/usr/tabsTAXI_TABSTRIP_ITEM/tabpT\06/ssubSUBSCREEN_BODY:SAPMV50A:3106/txtLIPS-LFIMG" _
    )
    
    For Each path In paths
        Set qtyField = Nothing
        Set qtyField = session.findById(path)
        If Err.Number = 0 And Not qtyField Is Nothing Then
            WScript.Echo "FOUND quantity field: " & path
            WScript.Echo "Current value: " & qtyField.text
            
            ' 测试数量修改
            Dim targetQty, msgNo, statusText
            targetQty = CDbl(Replace(qty, ",", "."))
            
            ' 填写目标数量并回车
            qtyField.text = CStr(targetQty)
            session.findById("wnd[0]").sendVKey 0
            WScript.Sleep 200
            
            ' 读取状态栏
            msgNo = CStr(session.findById("wnd[0]/sbar").MessageNumber)
            statusText = CStr(session.findById("wnd[0]/sbar").text)
            
            WScript.Echo "MSGNO=" & msgNo
            WScript.Echo "Status: " & statusText
            
            If msgNo = "150" Then
                WScript.Echo "Message 150 detected - quantity adjustment needed"
            End If
            
            found = True
            Exit For
        End If
        Err.Clear
    Next
    
    If Not found Then
        WScript.Echo "ERROR: Could not find quantity field"
    End If
    
Else
    WScript.Echo "ERROR: Failed to enter item details - " & Err.Description
End If

WScript.Echo "SUCCESS"
WScript.Quit 0
