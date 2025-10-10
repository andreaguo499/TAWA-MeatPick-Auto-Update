' SAP Standalone Script for TO Confirmation and DN Processing
' This script can be called independently without requiring the xlsm file
' Usage: cscript sap_standalone_script.vbs [input_file_path]

Option Explicit

' Global SAP objects
Dim SapGuiAuto, Application, Connection, Session

' Main execution function
Sub Main()
    Dim inputFile, ws, lastrow, i, j
    Dim signal, signal1, signal2, nowdn
    Dim vbeln, posnr, CMsgNo, ref, qty, Position
    Dim filePath
    
    ' Get input file path from command line argument or use default
    If WScript.Arguments.Count > 0 Then
        inputFile = WScript.Arguments(0)
    Else
        inputFile = "D:\File\AI\TAWA\data\input_data.xlsx" ' Default input file
    End If
    
    ' Check if input file exists
    If Not FileExists(inputFile) Then
        WScript.Echo "Error: Input file not found: " & inputFile
        WScript.Quit 1
    End If
    
    ' Initialize Excel and open workbook
    Dim xlApp, xlWorkbook
    Set xlApp = CreateObject("Excel.Application")
    Set xlWorkbook = xlApp.Workbooks.Open(inputFile)
    Set ws = xlWorkbook.Sheets("ReviewData")
    
    ' Get last row with data
    lastrow = ws.Cells(ws.Rows.Count, "B").End(-4162).Row ' xlUp = -4162
    
    WScript.Echo "Processing " & (lastrow - 1) & " rows of data..."
    
    ' Initialize SAP connection
    If Not InitializeSAP() Then
        WScript.Echo "Error: Failed to initialize SAP connection"
        xlWorkbook.Close False
        xlApp.Quit
        WScript.Quit 1
    End If
    
    ' Initialize variables
    signal1 = ""
    signal2 = ""
    nowdn = ""
    
    ' ===== THE 1ST LOOP: Set indicator for all, confirm all TO items =====
    WScript.Echo "Starting 1st loop: Setting indicators and confirming TO items..."
    
    For i = 2 To lastrow
        ' Determine signal based on quantity comparison
        If ws.Cells(i, 8) = ws.Cells(i, 9) Then
            signal = "POST"
        ElseIf ws.Cells(i, 8) > ws.Cells(i, 9) Then
            signal = "POSTWITHDIF"
        ElseIf ws.Cells(i, 8) < ws.Cells(i, 9) Then
            signal = "TORECREATE"
        End If
        
        ws.Cells(i, 10) = signal
        
        ' Process based on signal
        If signal = "POST" Then
            WScript.Echo "Processing POST for row " & i & " (TO: " & ws.Cells(i, 2) & ", Item: " & ws.Cells(i, 3) & ")"
            Call ConfirmTO(ws.Cells(i, 2), ws.Cells(i, 3), ws.Cells(i, 8), "POST")
            
        ElseIf signal = "POSTWITHDIF" Then
            WScript.Echo "Processing POSTWITHDIF for row " & i & " (TO: " & ws.Cells(i, 2) & ", Item: " & ws.Cells(i, 3) & ")"
            Call ConfirmTOWithDifference(ws.Cells(i, 2), ws.Cells(i, 3), ws.Cells(i, 9), "POSTWITHDIF")
            
        ElseIf signal = "TORECREATE" Then
            WScript.Echo "Processing TORECREATE for row " & i & " (TO: " & ws.Cells(i, 2) & ", Item: " & ws.Cells(i, 3) & ")"
            Call ConfirmTOZero(ws.Cells(i, 2), ws.Cells(i, 3), "TORECREATE")
        End If
    Next i
    
    signal = ""
    
    ' ===== THE 2ND LOOP: Change DN quantity =====
    WScript.Echo "Starting 2nd loop: Changing DN quantities..."
    
    For i = 2 To lastrow
        signal = ws.Cells(i, 10)
        
        If signal = "TORECREATE" Then
            WScript.Echo "Changing DN quantity for row " & i & " (DN: " & ws.Cells(i, 4) & ")"
            Call ChangeDNQuantity(ws, i)
        End If
    Next i
    
    ' ===== THE 3RD LOOP: Create and confirm TO =====
    WScript.Echo "Starting 3rd loop: Creating and confirming new TOs..."
    
    For i = 2 To lastrow
        If nowdn = "" Then
            nowdn = ws.Cells(i, 4)
        End If
        
        If ws.Cells(i, 4) = nowdn Then
            If ws.Cells(i, 10) = "TORECREATE" Then
                If signal2 <> "PROCESSED" Then
                    WScript.Echo "Creating new TO for DN: " & nowdn
                    Call CreateAndConfirmNewTO(ws, nowdn, lastrow)
                    signal2 = "PROCESSED"
                End If
            End If
        Else
            nowdn = ws.Cells(i, 4)
            signal2 = ""
            i = i - 1
        End If
    Next i
    
    ' Save workbook
    xlWorkbook.Save
    xlWorkbook.Close
    xlApp.Quit
    
    WScript.Echo "Processing completed successfully!"
End Sub

' Initialize SAP connection
Function InitializeSAP()
    On Error Resume Next
    
    If Not IsObject(Application) Then
        Set SapGuiAuto = GetObject("SAPGUI")
        Set Application = SapGuiAuto.GetScriptingEngine
    End If
    
    If Not IsObject(Connection) Then
        Set Connection = Application.Children(0)
    End If
    
    If Not IsObject(Session) Then
        Set Session = Connection.Children(0)
    End If
    
    If IsObject(WScript) Then
        WScript.ConnectObject Session, "on"
        WScript.ConnectObject Application, "on"
    End If
    
    If Err.Number <> 0 Then
        InitializeSAP = False
        WScript.Echo "SAP initialization error: " & Err.Description
    Else
        InitializeSAP = True
        WScript.Echo "SAP connection initialized successfully"
    End If
    
    On Error GoTo 0
End Function

' Confirm TO with actual quantity (POST)
Sub ConfirmTO(toNumber, toItem, actualQty, signalType)
    On Error Resume Next
    
    Session.findById("wnd[0]").maximize
    Session.findById("wnd[0]/tbar[0]/okcd").Text = "/nlt11"
    Session.findById("wnd[0]").sendVKey 0
    Session.findById("wnd[0]/usr/txtLTAK-TANUM").Text = toNumber
    Session.findById("wnd[0]/usr/txtRL03T-TAPOS").Text = toItem
    Session.findById("wnd[0]/usr/ctxtLTAK-LGNUM").Text = "SC1"
    Session.findById("wnd[0]/usr/cmbRL03T-DUNKL").Key = "H"
    Session.findById("wnd[0]/usr/ctxtRL03T-EINLM").Text = "1"
    Session.findById("wnd[0]/usr/radRL03T-QENTR").SetFocus
    Session.findById("wnd[0]/tbar[0]/btn[0]").press
    Session.findById("wnd[0]").sendVKey 0
    Session.findById("wnd[0]/usr/txtLTAP-NISTA").Text = actualQty
    Session.findById("wnd[0]/usr/txtLTAP-NISTA").SetFocus
    Session.findById("wnd[0]/usr/txtLTAP-NISTA").caretPosition = 1
    Session.findById("wnd[0]").sendVKey 0
    Session.findById("wnd[0]").sendVKey 0
    Session.findById("wnd[0]").sendVKey 0
    Session.findById("wnd[0]").sendVKey 0
    Session.findById("wnd[0]/tbar[0]/btn[3]").press
    
    If Err.Number <> 0 Then
        WScript.Echo "Error in ConfirmTO: " & Err.Description
    End If
    
    On Error GoTo 0
End Sub

' Confirm TO with difference (POSTWITHDIF)
Sub ConfirmTOWithDifference(toNumber, toItem, pickedQty, signalType)
    On Error Resume Next
    
    Session.findById("wnd[0]").maximize
    Session.findById("wnd[0]/tbar[0]/okcd").Text = "/nlt11"
    Session.findById("wnd[0]").sendVKey 0
    Session.findById("wnd[0]/usr/txtLTAK-TANUM").Text = toNumber
    Session.findById("wnd[0]/usr/txtRL03T-TAPOS").Text = toItem
    Session.findById("wnd[0]/usr/ctxtLTAK-LGNUM").Text = "SC1"
    Session.findById("wnd[0]/usr/cmbRL03T-DUNKL").Key = "H"
    Session.findById("wnd[0]/usr/ctxtRL03T-EINLM").Text = "1"
    Session.findById("wnd[0]/usr/radRL03T-QENTR").SetFocus
    Session.findById("wnd[0]/tbar[0]/btn[0]").press
    Session.findById("wnd[0]/usr/ctxtLTAP-KZDIF").Text = "2"
    Session.findById("wnd[0]/usr/ctxtRL03T-NQUIT").Text = "S"
    Session.findById("wnd[0]/usr/txtLTAP-NISTA").Text = pickedQty
    Session.findById("wnd[0]/usr/txtLTAP-NISTA").SetFocus
    Session.findById("wnd[0]/usr/txtLTAP-NISTA").caretPosition = 3
    Session.findById("wnd[0]").sendVKey 0
    Session.findById("wnd[1]/tbar[0]/btn[5]").press
    Session.findById("wnd[0]").sendVKey 0
    Session.findById("wnd[0]").sendVKey 0
    
    If Err.Number <> 0 Then
        WScript.Echo "Error in ConfirmTOWithDifference: " & Err.Description
    End If
    
    On Error GoTo 0
End Sub

' Confirm TO with zero quantity (TORECREATE)
Sub ConfirmTOZero(toNumber, toItem, signalType)
    On Error Resume Next
    
    Session.findById("wnd[0]").maximize
    Session.findById("wnd[0]/tbar[0]/okcd").Text = "/nlt11"
    Session.findById("wnd[0]").sendVKey 0
    Session.findById("wnd[0]/usr/txtLTAK-TANUM").Text = toNumber
    Session.findById("wnd[0]/usr/txtRL03T-TAPOS").Text = toItem
    Session.findById("wnd[0]/usr/ctxtLTAK-LGNUM").Text = "SC1"
    Session.findById("wnd[0]/usr/cmbRL03T-DUNKL").Key = "H"
    Session.findById("wnd[0]/usr/ctxtRL03T-EINLM").Text = "1"
    Session.findById("wnd[0]/usr/radRL03T-QENTR").SetFocus
    Session.findById("wnd[0]/tbar[0]/btn[0]").press
    Session.findById("wnd[0]/usr/ctxtLTAP-KZDIF").Text = "2"
    Session.findById("wnd[0]/usr/ctxtRL03T-NQUIT").Text = "S"
    Session.findById("wnd[0]/usr/txtLTAP-NISTA").Text = 0
    Session.findById("wnd[0]/usr/txtLTAP-NISTA").SetFocus
    Session.findById("wnd[0]/usr/txtLTAP-NISTA").caretPosition = 3
    Session.findById("wnd[0]").sendVKey 0
    Session.findById("wnd[1]/tbar[0]/btn[5]").press
    Session.findById("wnd[0]").sendVKey 0
    Session.findById("wnd[0]").sendVKey 0
    
    If Err.Number <> 0 Then
        WScript.Echo "Error in ConfirmTOZero: " & Err.Description
    End If
    
    On Error GoTo 0
End Sub

' Change DN quantity using LT21 and VL02N
Sub ChangeDNQuantity(ws, rowIndex)
    On Error Resume Next
    
    Dim vbeln, posnr, CMsgNo, ref, qty, Position
    
    ' LT21 to find OB item number and switch to VL02N
    Session.findById("wnd[0]").maximize
    Session.findById("wnd[0]/tbar[0]/okcd").Text = "/nlt21"
    Session.findById("wnd[0]").sendVKey 0
    Session.findById("wnd[0]/usr/txtLTAK-TANUM").Text = ws.Cells(rowIndex, 2)
    Session.findById("wnd[0]/usr/txtRL03T-TAPOS").Text = ws.Cells(rowIndex, 3)
    Session.findById("wnd[0]/usr/ctxtLTAK-LGNUM").Text = "SC1"
    Session.findById("wnd[0]/usr/ctxtLTAK-LGNUM").SetFocus
    Session.findById("wnd[0]/usr/ctxtLTAK-LGNUM").caretPosition = 3
    Session.findById("wnd[0]").sendVKey 0
    Session.findById("wnd[0]/usr/txtLTAP-VBELN").SetFocus
    
    vbeln = Session.findById("wnd[0]/usr/txtLTAP-VBELN").Text
    posnr = Session.findById("wnd[0]/usr/txtLTAP-POSNR").Text
    
    Session.findById("wnd[0]/usr/txtLTAP-VBELN").caretPosition = 4
    Session.findById("wnd[0]").sendVKey 2
    Session.findById("wnd[0]/tbar[0]/btn[71]").press
    Session.findById("wnd[1]/usr/ctxtRV50A-POSNR").Text = posnr
    Session.findById("wnd[1]/usr/ctxtRV50A-POSNR").caretPosition = 2
    Session.findById("wnd[1]").sendVKey 0
    Session.findById("wnd[0]/mbar/menu[2]/menu[2]/menu[4]").Select
    Session.findById("wnd[0]/tbar[1]/btn[25]").press
    
    ' Change quantity
    CMsgNo = ""
    ref = ""
    qty = ""
    
    Session.findById("wnd[0]/usr/tabsTAXI_TABSTRIP_ITEM/tabpT\04/ssubSUBSCREEN_BODY:SAPMV50A:3106/txtLIPS-LFIMG").Text = ws.Cells(rowIndex, 9)
    Session.findById("wnd[0]").sendVKey 0
    
    CMsgNo = Session.findById("wnd[0]/sbar").MessageNumber
    
    If CMsgNo = "150" Then
        ref = Session.findById("wnd[0]/sbar").Text
        ref = Right(ref, Len(ref) - 5)
        Position = InStr(1, ref, " ", vbTextCompare)
        qty = Left(ref, Position - 1)
        
        Session.findById("wnd[0]/usr/tabsTAXI_TABSTRIP_ITEM/tabpT\04/ssubSUBSCREEN_BODY:SAPMV50A:3106/txtLIPS-LFIMG").Text = qty
        Session.findById("wnd[0]").sendVKey 0
        ws.Cells(rowIndex, 11) = ws.Cells(rowIndex, 9) - qty
    End If
    
    Session.findById("wnd[0]/tbar[0]/btn[11]").press
    Session.findById("wnd[0]/tbar[0]/btn[3]").press
    Session.findById("wnd[0]/tbar[0]/btn[3]").press
    Session.findById("wnd[0]/tbar[0]/btn[3]").press
    
    If Err.Number <> 0 Then
        WScript.Echo "Error in ChangeDNQuantity: " & Err.Description
    End If
    
    On Error GoTo 0
End Sub

' Create and confirm new TO
Sub CreateAndConfirmNewTO(ws, dnNumber, lastrow)
    On Error Resume Next
    
    Dim j, filePath
    Dim xlApp, xlWorkbook
    
    ' Create transfer order
    Session.findById("wnd[0]").maximize
    Session.findById("wnd[0]/tbar[0]/okcd").Text = "/nlt03"
    Session.findById("wnd[0]").sendVKey 0
    Session.findById("wnd[0]/usr/ctxtLTAK-LGNUM").Text = "SC1"
    Session.findById("wnd[0]/usr/ctxtVBLKK-VBELN").Text = dnNumber
    Session.findById("wnd[0]").sendVKey 0
    Session.findById("wnd[0]/tbar[0]/btn[11]").press
    
    ' Use LT23 to find TO numbers
    Session.findById("wnd[0]/tbar[0]/okcd").Text = "/nlt23"
    Session.findById("wnd[0]").sendVKey 0
    Session.findById("wnd[0]/tbar[1]/btn[17]").press
    Session.findById("wnd[1]/usr/txtV-LOW").Text = "test"
    Session.findById("wnd[1]/usr/txtENAME-LOW").Text = ""
    Session.findById("wnd[1]/usr/txtV-LOW").caretPosition = 4
    Session.findById("wnd[1]/tbar[0]/btn[8]").press
    Session.findById("wnd[0]").sendVKey 0
    Session.findById("wnd[0]/tbar[1]/btn[16]").press
    Session.findById("wnd[0]/usr/ssub%_SUBSCREEN_%_SUB%_CONTAINER:SAPLSSEL:2001/ssubSUBSCREEN_CONTAINER2:SAPLSSEL:2000/ssubSUBSCREEN_CONTAINER:SAPLSSEL:1106/txt%%DYN001-LOW").Text = dnNumber
    Session.findById("wnd[0]/usr/ctxtLISTV").Text = "test"
    Session.findById("wnd[0]/usr/ctxtLISTV").SetFocus
    Session.findById("wnd[0]/usr/ctxtLISTV").caretPosition = 4
    Session.findById("wnd[0]").sendVKey 0
    Session.findById("wnd[0]/tbar[1]/btn[8]").press
    Session.findById("wnd[0]/usr/lbl[1,3]").SetFocus
    Session.findById("wnd[0]/usr/lbl[1,3]").caretPosition = 5
    Session.findById("wnd[0]").sendVKey 2
    
    ' Delete existing file
    filePath = "C:\Temp\TONUMBERXXYY.XLSX"
    If FileExists(filePath) Then
        DeleteFile filePath
    End If
    
    ' Download TO and item numbers
    Session.findById("wnd[0]").maximize
    Session.findById("wnd[0]").sendVKey 16
    Session.findById("wnd[1]/tbar[0]/btn[0]").press
    Session.findById("wnd[1]/usr/ctxtDY_PATH").Text = "C:\TEMP"
    Session.findById("wnd[1]/usr/ctxtDY_FILENAME").Text = "TONUMBERXXYY.XLSX"
    Session.findById("wnd[1]/usr/ctxtDY_PATH").SetFocus
    Session.findById("wnd[1]/usr/ctxtDY_PATH").caretPosition = 3
    Session.findById("wnd[1]/tbar[0]/btn[0]").press
    
    ' Open downloaded file and copy numbers
    Set xlApp = CreateObject("Excel.Application")
    Set xlWorkbook = xlApp.Workbooks.Open("C:\TEMP\TONUMBERXXYY.XLSX")
    xlWorkbook.Sheets(1).Columns("A:B").Copy
    ws.Range("M1").PasteSpecial
    xlWorkbook.Close False
    xlApp.Quit
    
    ' LT11 to confirm all new TOs
    For j = 2 To ws.Cells(ws.Rows.Count, "M").End(-4162).Row
        Session.findById("wnd[0]").maximize
        Session.findById("wnd[0]/tbar[0]/okcd").Text = "/nlt11"
        Session.findById("wnd[0]").sendVKey 0
        Session.findById("wnd[0]/usr/txtLTAK-TANUM").Text = ws.Cells(j, 13)
        Session.findById("wnd[0]/usr/txtRL03T-TAPOS").Text = ws.Cells(j, 14)
        Session.findById("wnd[0]/usr/ctxtLTAK-LGNUM").Text = "SC1"
        Session.findById("wnd[0]/usr/cmbRL03T-DUNKL").Key = "H"
        Session.findById("wnd[0]/usr/ctxtRL03T-EINLM").Text = "1"
        Session.findById("wnd[0]/usr/radRL03T-QENTR").SetFocus
        Session.findById("wnd[0]/tbar[0]/btn[0]").press
        Session.findById("wnd[0]").sendVKey 0
        Session.findById("wnd[0]/usr/txtLTAP-NISTA").SetFocus
        Session.findById("wnd[0]/usr/txtLTAP-NISTA").Text = Session.findById("wnd[0]/usr/txtLTAP-NSOLA").Text
        Session.findById("wnd[0]/usr/txtLTAP-NISTA").caretPosition = 1
        Session.findById("wnd[0]").sendVKey 0
        Session.findById("wnd[0]").sendVKey 0
        Session.findById("wnd[0]").sendVKey 0
        Session.findById("wnd[0]").sendVKey 0
        Session.findById("wnd[0]/tbar[0]/btn[3]").press
    Next j
    
    ' Clean up copied data
    ws.Columns("M:N").Delete -4161 ' xlShiftToLeft = -4161
    ws.Range("M1").Select
    
    If Err.Number <> 0 Then
        WScript.Echo "Error in CreateAndConfirmNewTO: " & Err.Description
    End If
    
    On Error GoTo 0
End Sub

' Utility function to check if file exists
Function FileExists(filePath)
    Dim fso
    Set fso = CreateObject("Scripting.FileSystemObject")
    FileExists = fso.FileExists(filePath)
End Function

' Utility function to delete file
Sub DeleteFile(filePath)
    Dim fso
    Set fso = CreateObject("Scripting.FileSystemObject")
    If fso.FileExists(filePath) Then
        fso.DeleteFile filePath
    End If
End Sub

' Execute main function
Call Main()
