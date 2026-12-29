Attribute VB_Name = "InventorySimulator"
Option Explicit

' Inventory Policy Simulator - Atharva Sunkale
' Replays the test year week by week for every SKU under four policies:
'   1 Min/Max, 2 ROP+EOQ (static), 3 ROP+EOQ (dynamic), 4 Periodic (R,S)
' Each week: receive arriving orders -> serve demand (unmet demand is lost)
'            -> check inventory position (on hand + on order) -> order if policy says so

Public Sub RunSimulation()
    Dim wsP As Worksheet, wsD As Worksheet, wsF As Worksheet, wsR As Worksheet, wsS As Worksheet
    Set wsP = ThisWorkbook.Worksheets("Parameters")
    Set wsD = ThisWorkbook.Worksheets("Demand")
    Set wsF = ThisWorkbook.Worksheets("Forecast")
    Set wsR = ThisWorkbook.Worksheets("Results")
    Set wsS = ThisWorkbook.Worksheets("Summary")

    Application.ScreenUpdating = False
    Application.Calculate   ' refresh Parameters after any input change

    Dim LT As Long, Rv As Long, z As Double, H As Double, K As Double
    LT = CLng(Range("LeadTime").Value)
    Rv = CLng(Range("ReviewWeeks").Value)
    z = Range("Z").Value
    H = Range("HoldPct").Value
    K = Range("OrderCost").Value
    If LT < 1 Or Rv < 1 Then
        MsgBox "LeadTime and ReviewWeeks must be at least 1 week.", vbExclamation
        Exit Sub
    End If

    Dim nS As Long, nW As Long
    nS = wsP.Cells(wsP.Rows.Count, 1).End(xlUp).Row - 1
    nW = wsD.Cells(wsD.Rows.Count, 1).End(xlUp).Row - 1

    Dim dem As Variant, fc As Variant
    dem = wsD.Range(wsD.Cells(2, 2), wsD.Cells(nW + 1, nS + 1)).Value
    fc = wsF.Range(wsF.Cells(2, 2), wsF.Cells(nW + 1, nS + 1)).Value

    Dim pol(1 To 4) As String
    pol(1) = "Min/Max": pol(2) = "ROP+EOQ (static)": pol(3) = "ROP+EOQ (dynamic)": pol(4) = "Periodic (R,S)"

    Dim out() As Variant
    ReDim out(1 To nS * 4, 1 To 15)

    Dim i As Long, p As Long, t As Long, k2 As Long, r As Long
    Dim price As Double, cost As Double, sigma As Double, ss As Double, rop As Double, q As Double
    Dim mn As Double, mx As Double, sPer As Double
    Dim oh As Double, ip As Double, d As Double, s As Double, o As Double, ft As Double, lvl As Double
    Dim totD As Double, totS As Double, totL As Double, ohSum As Double, nOrd As Long
    Dim pipe() As Double, avgOH As Double, hold As Double, ordC As Double, lostC As Double

    For i = 1 To nS
        price = wsP.Cells(i + 1, 5).Value
        cost = wsP.Cells(i + 1, 6).Value
        sigma = wsP.Cells(i + 1, 9).Value
        ss = wsP.Cells(i + 1, 10).Value
        rop = wsP.Cells(i + 1, 11).Value
        q = wsP.Cells(i + 1, 12).Value
        mn = wsP.Cells(i + 1, 13).Value
        mx = wsP.Cells(i + 1, 14).Value
        sPer = wsP.Cells(i + 1, 15).Value
        If q < 1 Then q = 1

        For p = 1 To 4
            Select Case p
                Case 1: oh = mx
                Case 2, 3: oh = rop + q
                Case 4: oh = sPer
            End Select
            ReDim pipe(0 To nW + LT + 1)
            totD = 0: totS = 0: totL = 0: ohSum = 0: nOrd = 0

            For t = 0 To nW - 1
                oh = oh + pipe(t)                          ' receive
                d = dem(t + 1, i)
                If oh < d Then s = oh Else s = d           ' serve
                oh = oh - s
                totD = totD + d: totS = totS + s: totL = totL + (d - s)

                ip = oh                                    ' inventory position
                For k2 = t + 1 To t + LT
                    ip = ip + pipe(k2)
                Next k2
                ft = fc(t + 1, i)
                o = 0

                Select Case p
                    Case 1                                 ' Min/Max
                        If ip <= mn Then o = mx - ip
                    Case 2, 3                              ' ROP + EOQ
                        If p = 2 Then lvl = rop Else lvl = WorksheetFunction.Ceiling_Math(ft * LT + ss)
                        Do While ip + o <= lvl
                            o = o + q
                        Loop
                    Case 4                                 ' Periodic (R,S)
                        If t Mod Rv = 0 Then
                            lvl = WorksheetFunction.Ceiling_Math(ft * (Rv + LT) + z * sigma * Sqr(Rv + LT))
                            If lvl - ip > 0 Then o = lvl - ip
                        End If
                End Select

                If o > 0 Then
                    pipe(t + LT) = pipe(t + LT) + o
                    nOrd = nOrd + 1
                End If
                ohSum = ohSum + oh
            Next t

            avgOH = ohSum / nW
            hold = avgOH * cost * H * nW / 52
            ordC = nOrd * K
            lostC = totL * (price - cost)

            r = (i - 1) * 4 + p
            out(r, 1) = wsP.Cells(i + 1, 1).Value
            out(r, 2) = wsP.Cells(i + 1, 2).Value
            out(r, 3) = wsP.Cells(i + 1, 3).Value
            out(r, 4) = pol(p)
            out(r, 5) = totD
            out(r, 6) = totS
            out(r, 7) = totL
            If totD > 0 Then out(r, 8) = totS / totD Else out(r, 8) = 1
            out(r, 9) = avgOH
            out(r, 10) = avgOH * cost
            out(r, 11) = nOrd
            out(r, 12) = hold
            out(r, 13) = ordC
            out(r, 14) = lostC
            out(r, 15) = hold + ordC + lostC
        Next p
    Next i

    wsR.Range("A2:O" & wsR.Rows.Count).ClearContents
    wsR.Range("A2").Resize(nS * 4, 15).Value = out
    wsS.Range("B2").Value = Format(Now, "yyyy-mm-dd hh:nn") & "   (Z=" & z & ", LT=" & LT & " wks, Hold=" & Format(H, "0%") & ", OrderCost=$" & K & ")"
    Application.Calculate
    Application.ScreenUpdating = True
    wsS.Activate
    MsgBox "Simulation complete: " & nS & " SKUs x 4 policies x " & nW & " weeks.", vbInformation
End Sub
