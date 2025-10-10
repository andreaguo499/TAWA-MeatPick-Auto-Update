' test_loop2.vbs - 测试脚本语法和参数解析
Option Explicit

' 测试参数解析
If WScript.Arguments.Count < 5 Then
    WScript.Echo "Usage: test_loop2.vbs <TO> <ToItem> <OB> <Item> <Qty>"
    WScript.Echo "Received " & WScript.Arguments.Count & " arguments"
    WScript.Quit 1
End If

' 读取参数
Dim toNum, toItemNo, obNum, itemNo, qty
toNum    = CStr(WScript.Arguments(0))
toItemNo = CStr(WScript.Arguments(1))
obNum    = CStr(WScript.Arguments(2))
itemNo   = CStr(WScript.Arguments(3))
qty      = CStr(WScript.Arguments(4))

' 测试数量处理
Dim targetQty
targetQty = CDbl(Replace(qty, ",", "."))

' 测试正则表达式
Dim re, matches, testText
Set re = New RegExp
re.Pattern = "([0-9]+(?:[.,][0-9]+)?)"
re.Global = True
re.IgnoreCase = True

testText = "Only 1.5 available for delivery"
Set matches = re.Execute(testText)

' 输出测试结果
WScript.Echo "=== Test Results ==="
WScript.Echo "TO: " & toNum
WScript.Echo "TO Item: " & toItemNo
WScript.Echo "OB: " & obNum
WScript.Echo "Item: " & itemNo
WScript.Echo "Qty: " & qty
WScript.Echo "Target Qty: " & targetQty
WScript.Echo "Regex Test: " & testText
If matches.Count > 0 Then
    WScript.Echo "Extracted: " & matches(0).Value
Else
    WScript.Echo "No match found"
End If

WScript.Echo "SUCCESS"
WScript.Quit 0
