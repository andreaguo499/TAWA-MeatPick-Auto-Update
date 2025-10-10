' test_current_screen.vbs - 在当前界面测试数量修改
Option Explicit

' 测试参数
If WScript.Arguments.Count < 1 Then
    WScript.Echo "Usage: test_current_screen.vbs <Qty>"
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

' 检查当前界面
WScript.Echo "Current window: " & session.findById("wnd[0]").text

' 尝试找到数量字段
On Error Resume Next
Dim qtyField
Set qtyField = session.findById("wnd[0]/usr/tabsTAXI_TABSTRIP_ITEM/tabpT\04/ssubSUBSCREEN_BODY:SAPMV50A:3106/txtLIPS-LFIMG")

If Err.Number = 0 Then
    WScript.Echo "Found quantity field"
    
    ' 获取当前值
    Dim currentQty
    currentQty = qtyField.text
    WScript.Echo "Current quantity: " & currentQty
    
    ' 测试数量修改
    Dim msgNo, statusText, targetQty, allowedQty, delta
    targetQty = CDbl(Replace(qty, ",", "."))
    
    ' 填写目标数量并回车
    qtyField.text = CStr(targetQty)
    session.findById("wnd[0]").sendVKey 0
    WScript.Sleep 200
    
    ' 读取状态栏
    msgNo = CStr(session.findById("wnd[0]/sbar").MessageNumber)
    statusText = CStr(session.findById("wnd[0]/sbar").text)
    
    ' 输出结构化日志
    WScript.Echo "MSGNO=" & msgNo
    
    If msgNo = "150" Then
      ' 解析允许数量
      Dim re, matches
      Set re = New RegExp
      re.Pattern = "([0-9]+(?:[.,][0-9]+)?)"
      re.Global = True
      re.IgnoreCase = True
      Set matches = re.Execute(statusText)
      
      If matches.Count > 0 Then
        allowedQty = CDbl(Replace(matches(0).Value, ",", "."))
        
        ' 用允许数量回填并回车
        qtyField.text = CStr(allowedQty)
        session.findById("wnd[0]").sendVKey 0
        WScript.Sleep 150
        
        ' 输出结构化日志
        delta = targetQty - allowedQty
        WScript.Echo "ALLOWED=" & CStr(allowedQty)
        WScript.Echo "DELTA=" & CStr(delta)
      Else
        WScript.Echo "PARSE_ERROR status=" & statusText
      End If
    End If
    
    WScript.Echo "SUCCESS"
Else
    WScript.Echo "ERROR: Cannot find quantity field"
    WScript.Echo "Error: " & Err.Description
    WScript.Quit 1
End If

WScript.Quit 0
