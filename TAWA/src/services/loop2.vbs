' loop2.vbs
Option Explicit

' Expect 3 args: OB, Item, Qty
If WScript.Arguments.Count < 3 Then
    WScript.Echo "Usage: loop2.vbs <OB> <Item> <Qty>"
    WScript.Quit 1
End If

' Read arguments (strings/numbers)
Dim obNum, itemNo, qty
obNum  = CStr(WScript.Arguments(0))  ' e.g. 801312839
itemNo = CStr(WScript.Arguments(1))  ' e.g. 70
qty    = CStr(WScript.Arguments(2))  ' e.g. 1.1

' （可选）很多场景需把 POSNR 补成6位
itemNo = Right("000000" & itemNo, 6)

' Get SAP objects
Dim SapGuiAuto, application, connection, session
Set SapGuiAuto  = GetObject("SAPGUI")
Set application = SapGuiAuto.GetScriptingEngine
Set connection  = application.Children(0)
Set session     = connection.Children(0)

' --- Steps ---
session.findById("wnd[0]").resizeWorkingPane 113,26,False
session.findById("wnd[0]/tbar[0]/okcd").text = "/nVL02N"
session.findById("wnd[0]").sendVKey 0
WScript.Sleep 500

session.findById("wnd[0]/usr/ctxtLIKP-VBELN").text = obNum
session.findById("wnd[0]").sendVKey 0
WScript.Sleep 400

' 选择项目弹窗
session.findById("wnd[0]").sendVKey 71
WScript.Sleep 300
session.findById("wnd[1]/usr/ctxtRV50A-POSNR").text = itemNo
session.findById("wnd[1]").sendVKey 0
WScript.Sleep 400

' 进入明细
session.findById("wnd[0]").sendVKey 2
WScript.Sleep 300

' === Change quantity in VL02N and emit structured logs ===
Dim msgNo, statusText, targetQty, allowedQty, delta
targetQty = CDbl(Replace(qty, ",", "."))  ' 传入的 Picked_sum

' 1) 选择正确的标签页并填写目标数量 (使用 LFIMG - 实际交货数量)
session.findById("wnd[0]/usr/tabsTAXI_TABSTRIP_ITEM/tabpT\04").select
session.findById("wnd[0]/usr/tabsTAXI_TABSTRIP_ITEM/tabpT\04/ssubSUBSCREEN_BODY:SAPMV50A:3106/txtLIPS-LFIMG").text = CStr(targetQty)
session.findById("wnd[0]/usr/tabsTAXI_TABSTRIP_ITEM/tabpT\04/ssubSUBSCREEN_BODY:SAPMV50A:3106/txtLIPS-LFIMG").caretPosition = Len(CStr(targetQty))
session.findById("wnd[0]").sendVKey 0
WScript.Sleep 200

' 2) 读取状态栏
msgNo = CStr(session.findById("wnd[0]/sbar").MessageNumber)
statusText = CStr(session.findById("wnd[0]/sbar").text)

' 打印消息号，便于 Python 解析
WScript.Echo "MSGNO=" & msgNo

If msgNo = "150" Then
  ' 3) 从状态栏解析允许数量（取文本中的第一个数字）
  Dim re, matches
  Set re = New RegExp
  re.Pattern = "([0-9]+(?:[.,][0-9]+)?)"
  re.Global = True
  re.IgnoreCase = True
  Set matches = re.Execute(statusText)

  If matches.Count > 0 Then
    allowedQty = CDbl(Replace(matches(0).Value, ",", "."))

    ' 4) 用允许数量回填并回车 (使用 LFIMG - 实际交货数量)
    session.findById("wnd[0]/usr/tabsTAXI_TABSTRIP_ITEM/tabpT\04/ssubSUBSCREEN_BODY:SAPMV50A:3106/txtLIPS-LFIMG").text = CStr(allowedQty)
    session.findById("wnd[0]/usr/tabsTAXI_TABSTRIP_ITEM/tabpT\04/ssubSUBSCREEN_BODY:SAPMV50A:3106/txtLIPS-LFIMG").caretPosition = Len(CStr(allowedQty))
    session.findById("wnd[0]").sendVKey 0
    WScript.Sleep 150

    ' 5) 输出结构化日志
    delta = targetQty - allowedQty
    WScript.Echo "ALLOWED=" & CStr(allowedQty)
    WScript.Echo "DELTA=" & CStr(delta)
  Else
    WScript.Echo "PARSE_ERROR status=" & statusText
  End If
End If

' 6) 保存交货
session.findById("wnd[0]/tbar[0]/btn[11]").press
WScript.Sleep 150
WScript.Echo "SUCCESS"
WScript.Quit 0

