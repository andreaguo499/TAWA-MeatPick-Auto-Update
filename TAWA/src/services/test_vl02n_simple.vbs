' test_vl02n_simple.vbs - 简化版 VL02N 测试
Option Explicit

' 测试参数
If WScript.Arguments.Count < 3 Then
    WScript.Echo "Usage: test_vl02n_simple.vbs <OB> <Item> <Qty>"
    WScript.Quit 1
End If

Dim obNum, itemNo, qty
obNum  = CStr(WScript.Arguments(0))
itemNo = CStr(WScript.Arguments(1))
qty    = CStr(WScript.Arguments(2))

' 补齐6位
itemNo = Right("000000" & itemNo, 6)

' 连接 SAP
Dim SapGuiAuto, application, connection, session
Set SapGuiAuto  = GetObject("SAPGUI")
Set application = SapGuiAuto.GetScriptingEngine
Set connection  = application.Children(0)
Set session     = connection.Children(0)

WScript.Echo "=== Starting VL02N Test ==="
WScript.Echo "OB: " & obNum
WScript.Echo "Item: " & itemNo
WScript.Echo "Qty: " & qty

' 检查当前状态
WScript.Echo "Current window: " & session.findById("wnd[0]").text

' 尝试进入 VL02N
On Error Resume Next
session.findById("wnd[0]/tbar[0]/okcd").text = "/nVL02N"
session.findById("wnd[0]").sendVKey 0
WScript.Sleep 500

If Err.Number = 0 Then
    WScript.Echo "Successfully entered VL02N"
    WScript.Echo "New window: " & session.findById("wnd[0]").text
    
    ' 尝试输入 OB
    session.findById("wnd[0]/usr/ctxtLIKP-VBELN").text = obNum
    session.findById("wnd[0]").sendVKey 0
    WScript.Sleep 400
    
    If Err.Number = 0 Then
        WScript.Echo "Successfully entered OB: " & obNum
        WScript.Echo "Window after OB entry: " & session.findById("wnd[0]").text
        
        ' 尝试选择项目
        session.findById("wnd[0]").sendVKey 71
        WScript.Sleep 300
        
        If Err.Number = 0 Then
            WScript.Echo "Successfully opened item selection"
            session.findById("wnd[1]/usr/ctxtRV50A-POSNR").text = itemNo
            session.findById("wnd[1]").sendVKey 0
            WScript.Sleep 400
            
            If Err.Number = 0 Then
                WScript.Echo "Successfully selected item: " & itemNo
                WScript.Echo "SUCCESS: All navigation steps completed"
            Else
                WScript.Echo "ERROR: Failed to select item - " & Err.Description
            End If
        Else
            WScript.Echo "ERROR: Failed to open item selection - " & Err.Description
        End If
    Else
        WScript.Echo "ERROR: Failed to enter OB - " & Err.Description
    End If
Else
    WScript.Echo "ERROR: Failed to enter VL02N - " & Err.Description
End If

WScript.Quit 0
