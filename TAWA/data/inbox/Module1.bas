Attribute VB_Name = "Module1"

Public SapGuiAuto, Application, Connection, Session

Sub Button1_Click()

Set ws = ThisWorkbook.Sheets("ReviewData")
lastrow = ws.Cells(ws.Rows.Count, "B").End(xlUp).Row

'sort the records by OB, TO, TO item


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

Dim signal1, signal2, nowdn As String
signal1 = ""
signal2 = ""
nowdn = ""

'the 1st loop to set indicator for all, confirm all TO item where actual qty is <= ordered
For i = 2 To lastrow

    If ws.Cells(i, 8) = ws.Cells(i, 9) Then
        signal = "POST"
    End If
    
    If ws.Cells(i, 8) > ws.Cells(i, 9) Then
        signal = "POSTWITHDIF"
    End If
    
    If ws.Cells(i, 8) < ws.Cells(i, 9) Then
        signal = "TORECREATE"
    End If
    
    ws.Cells(i, 10) = signal
            
    If signal = "POST" Then
    
        'lt11 to confirm
        Session.findById("wnd[0]").maximize
        Session.findById("wnd[0]/tbar[0]/okcd").Text = "/nlt11"
        Session.findById("wnd[0]").sendVKey 0
        Session.findById("wnd[0]/usr/txtLTAK-TANUM").Text = ws.Cells(i, 2)
        Session.findById("wnd[0]/usr/txtRL03T-TAPOS").Text = ws.Cells(i, 3)
        Session.findById("wnd[0]/usr/ctxtLTAK-LGNUM").Text = "SC1"
        Session.findById("wnd[0]/usr/cmbRL03T-DUNKL").Key = "H"
        Session.findById("wnd[0]/usr/ctxtRL03T-EINLM").Text = "1"
        Session.findById("wnd[0]/usr/radRL03T-QENTR").SetFocus
        Session.findById("wnd[0]/tbar[0]/btn[0]").press
        Session.findById("wnd[0]").sendVKey 0
        Session.findById("wnd[0]/usr/txtLTAP-NISTA").Text = ws.Cells(i, 8) 'actual quantity is order quantity
        Session.findById("wnd[0]/usr/txtLTAP-NISTA").SetFocus
        Session.findById("wnd[0]/usr/txtLTAP-NISTA").caretPosition = 1
        Session.findById("wnd[0]").sendVKey 0
        Session.findById("wnd[0]").sendVKey 0
        Session.findById("wnd[0]").sendVKey 0
        Session.findById("wnd[0]").sendVKey 0
        Session.findById("wnd[0]/tbar[0]/btn[3]").press
    End If
    
    If signal = "POSTWITHDIF" Then
    
        'lt11 to confirm with difference
        Session.findById("wnd[0]").maximize
        Session.findById("wnd[0]/tbar[0]/okcd").Text = "/nlt11"
        Session.findById("wnd[0]").sendVKey 0
        Session.findById("wnd[0]/usr/txtLTAK-TANUM").Text = ws.Cells(i, 2)
        Session.findById("wnd[0]/usr/txtRL03T-TAPOS").Text = ws.Cells(i, 3)
        Session.findById("wnd[0]/usr/ctxtLTAK-LGNUM").Text = "SC1"
        Session.findById("wnd[0]/usr/cmbRL03T-DUNKL").Key = "H"
        Session.findById("wnd[0]/usr/ctxtRL03T-EINLM").Text = "1"
        Session.findById("wnd[0]/usr/radRL03T-QENTR").SetFocus
        Session.findById("wnd[0]/tbar[0]/btn[0]").press
        Session.findById("wnd[0]/usr/ctxtLTAP-KZDIF").Text = "2"
        Session.findById("wnd[0]/usr/ctxtRL03T-NQUIT").Text = "S"
        Session.findById("wnd[0]/usr/txtLTAP-NISTA").Text = ws.Cells(i, 9) 'actual quantity is picked quantity
        Session.findById("wnd[0]/usr/txtLTAP-NISTA").SetFocus
        Session.findById("wnd[0]/usr/txtLTAP-NISTA").caretPosition = 3
        Session.findById("wnd[0]").sendVKey 0
        Session.findById("wnd[1]/tbar[0]/btn[5]").press
        Session.findById("wnd[0]").sendVKey 0
        Session.findById("wnd[0]").sendVKey 0
                
    End If
    
    If signal = "TORECREATE" Then

        'lt11 to confirm with quantity 0
        Session.findById("wnd[0]").maximize
        Session.findById("wnd[0]/tbar[0]/okcd").Text = "/nlt11"
        Session.findById("wnd[0]").sendVKey 0
        Session.findById("wnd[0]/usr/txtLTAK-TANUM").Text = ws.Cells(i, 2)
        Session.findById("wnd[0]/usr/txtRL03T-TAPOS").Text = ws.Cells(i, 3)
        Session.findById("wnd[0]/usr/ctxtLTAK-LGNUM").Text = "SC1"
        Session.findById("wnd[0]/usr/cmbRL03T-DUNKL").Key = "H"
        Session.findById("wnd[0]/usr/ctxtRL03T-EINLM").Text = "1"
        Session.findById("wnd[0]/usr/radRL03T-QENTR").SetFocus
        Session.findById("wnd[0]/tbar[0]/btn[0]").press
        Session.findById("wnd[0]/usr/ctxtLTAP-KZDIF").Text = "2"
        Session.findById("wnd[0]/usr/ctxtRL03T-NQUIT").Text = "S"
        Session.findById("wnd[0]/usr/txtLTAP-NISTA").Text = 0 'actual quantity is 0
        Session.findById("wnd[0]/usr/txtLTAP-NISTA").SetFocus
        Session.findById("wnd[0]/usr/txtLTAP-NISTA").caretPosition = 3
        Session.findById("wnd[0]").sendVKey 0
        Session.findById("wnd[1]/tbar[0]/btn[5]").press
        Session.findById("wnd[0]").sendVKey 0
        Session.findById("wnd[0]").sendVKey 0
    End If

Next i

signal = ""

'the 2nd loop to change the DN quantity

For i = 2 To lastrow
    
    signal = ws.Cells(i, 10)
    
    If signal = "TORECREATE" Then
        'change DN quantity
        
        'lt21 to find the OB item number and switch to VL02N
        
        Session.findById("wnd[0]").maximize
        Session.findById("wnd[0]/tbar[0]/okcd").Text = "/nlt21"
        Session.findById("wnd[0]").sendVKey 0
        Session.findById("wnd[0]/usr/txtLTAK-TANUM").Text = ws.Cells(i, 2)
        Session.findById("wnd[0]/usr/txtRL03T-TAPOS").Text = ws.Cells(i, 3)
        Session.findById("wnd[0]/usr/ctxtLTAK-LGNUM").Text = "SC1"
        Session.findById("wnd[0]/usr/ctxtLTAK-LGNUM").SetFocus
        Session.findById("wnd[0]/usr/ctxtLTAK-LGNUM").caretPosition = 3
        Session.findById("wnd[0]").sendVKey 0
        Session.findById("wnd[0]/usr/txtLTAP-VBELN").SetFocus
        
        Dim vbeln, posnr As String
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
        
        'change quantity
        Dim CMsgNo, ref, qty
        CMsgNo = ""
        ref = ""
        qty = ""
        
        Session.findById("wnd[0]/usr/tabsTAXI_TABSTRIP_ITEM/tabpT\04/ssubSUBSCREEN_BODY:SAPMV50A:3106/txtLIPS-LFIMG").Text = ws.Cells(i, 9)
        Session.findById("wnd[0]").sendVKey 0
        
        'if quantity > available then
        
        CMsgNo = Session.findById("wnd[0]/sbar").MessageNumber
        
        If CMsgNo = "150" Then
            ref = Session.findById("wnd[0]/sbar").Text
            ref = Right(ref, Len(ref) - 5)
            Position = InStr(1, ref, " ", vbTextCompare)
            qty = Left(ref, Position - 1)
            
            'replace with quantity in text
            Session.findById("wnd[0]/usr/tabsTAXI_TABSTRIP_ITEM/tabpT\04/ssubSUBSCREEN_BODY:SAPMV50A:3106/txtLIPS-LFIMG").Text = qty

            'calculate the difference and enter into ws
            Session.findById("wnd[0]").sendVKey 0
            ws.Cells(i, 11) = ws.Cells(i, 9) - qty
        'End If
        'save DN            ws.Cells(i, 10).Value = 2
        End If
        
        Session.findById("wnd[0]/tbar[0]/btn[11]").press
        Session.findById("wnd[0]/tbar[0]/btn[3]").press
        Session.findById("wnd[0]/tbar[0]/btn[3]").press
        Session.findById("wnd[0]/tbar[0]/btn[3]").press
        
    End If
Next i

'the 3rd loop to crete and confirm TO

For i = 2 To lastrow
    If nowdn = "" Then
        nowdn = ws.Cells(i, 4)
    End If
    
    If ws.Cells(i, 4) = nowdn Then
    
        If ws.Cells(i, 10) = "TORECREATE" Then
    
        'loop for each OB
        
            If signal2 <> "PROCESSED" Then
            
                'create the transfer order
            
                Session.findById("wnd[0]").maximize
                Session.findById("wnd[0]/tbar[0]/okcd").Text = "/nlt03"
                Session.findById("wnd[0]").sendVKey 0
                Session.findById("wnd[0]/usr/ctxtLTAK-LGNUM").Text = "SC1"
                Session.findById("wnd[0]/usr/ctxtVBLKK-VBELN").Text = nowdn
                Session.findById("wnd[0]").sendVKey 0
                Session.findById("wnd[0]/tbar[0]/btn[11]").press
           
            
                'use LT23 to find out the TO numbers
                
                Session.findById("wnd[0]/tbar[0]/okcd").Text = "/nlt23"
                Session.findById("wnd[0]").sendVKey 0
                Session.findById("wnd[0]/tbar[1]/btn[17]").press
                Session.findById("wnd[1]/usr/txtV-LOW").Text = "test" 'may need to create a variant for it
                Session.findById("wnd[1]/usr/txtENAME-LOW").Text = ""
                Session.findById("wnd[1]/usr/txtV-LOW").caretPosition = 4
                Session.findById("wnd[1]/tbar[0]/btn[8]").press
                Session.findById("wnd[0]").sendVKey 0
                Session.findById("wnd[0]/tbar[1]/btn[16]").press
                Session.findById("wnd[0]/usr/ssub%_SUBSCREEN_%_SUB%_CONTAINER:SAPLSSEL:2001/ssubSUBSCREEN_CONTAINER2:SAPLSSEL:2000/ssubSUBSCREEN_CONTAINER:SAPLSSEL:1106/txt%%DYN001-LOW").Text = nowdn
                Session.findById("wnd[0]/usr/ctxtLISTV").Text = "test" 'may need to create a variant for it
                Session.findById("wnd[0]/usr/ctxtLISTV").SetFocus
                Session.findById("wnd[0]/usr/ctxtLISTV").caretPosition = 4
                Session.findById("wnd[0]").sendVKey 0
                Session.findById("wnd[0]/tbar[1]/btn[8]").press
                Session.findById("wnd[0]/usr/lbl[1,3]").SetFocus
                Session.findById("wnd[0]/usr/lbl[1,3]").caretPosition = 5
                Session.findById("wnd[0]").sendVKey 2
                
                ' Delete the the file from C:\Temp
                Dim filePath As String
                filePath = "C:\Temp\TONUMBERXXYY.XLSX"
                If Dir(filePath) <> "" Then
                    Kill filePath
                End If
                
                'Download the TO and item numbers
                Session.findById("wnd[0]").maximize
                Session.findById("wnd[0]").sendVKey 16
                Session.findById("wnd[1]/tbar[0]/btn[0]").press
                Session.findById("wnd[1]/usr/ctxtDY_PATH").Text = "C:\TEMP" 'may need to create a variant for it
                Session.findById("wnd[1]/usr/ctxtDY_FILENAME").Text = "TONUMBERXXYY.XLSX" 'may need to create a variant for it
                Session.findById("wnd[1]/usr/ctxtDY_PATH").SetFocus
                Session.findById("wnd[1]/usr/ctxtDY_PATH").caretPosition = 3
                Session.findById("wnd[1]/tbar[0]/btn[0]").press
                'Session.findById("wnd[1]/tbar[0]/btn[11]").press

                'Open the file and copy numbers
                'Windows("OCR for Picking New.xlsm").Activate
                'DoEvents
                'Workbooks("TONUMBERXXYY.XLSX").Close
                'Windows("TONUMBERXXYY.XLSX").Activate
                'Close_SAP_Excel ("TONUMBERXXYY.XLSX")
                Workbooks.Open "C:\TEMP\TONUMBERXXYY.XLSX"
                Columns("A:B").Select
                Selection.Copy
                
                Windows("OCR for Picking New.xlsm").Activate
                Range("M1").Select
                ActiveSheet.Paste
                Range("M1").Select
                Selection.Copy

                Workbooks("TONUMBERXXYY.XLSX").Close
                
               'lt11 to confirm all
                For j = 2 To ws.Cells(ws.Rows.Count, "M").End(xlUp).Row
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
                
                'delete the numbers
                Columns("M:N").Select
                Selection.Delete Shift:=xlToLeft
                Range("M1").Select
            
                signal2 = "PROCESSED"
                
            End If
            
        End If

    Else
        nowdn = ws.Cells(i, 4)
        signal2 = ""
        i = i - 1
    End If

Next i

ActiveWorkbook.Save

End Sub


