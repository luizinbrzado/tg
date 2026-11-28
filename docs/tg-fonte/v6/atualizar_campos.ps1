param([string]$Src, [string]$OutDocx, [string]$OutPdf)
# Abre o docx no Word, atualiza sumario e campos, salva docx e exporta PDF.
$ErrorActionPreference = 'Stop'
$w = New-Object -ComObject Word.Application; $w.Visible = $false; $w.DisplayAlerts = 0
try {
  [object]$s = [string]$Src
  $d = $w.Documents.Open([ref]$s)
  $d.Repaginate()
  foreach ($toc in $d.TablesOfContents) { $toc.Update() }
  $d.Fields.Update() | Out-Null
  $d.Repaginate()
  [object]$o1 = [string]$OutDocx; [object]$f1 = 16
  $d.SaveAs2([ref]$o1, [ref]$f1)
  [object]$o2 = [string]$OutPdf; [object]$f2 = 17
  $d.SaveAs2([ref]$o2, [ref]$f2)
  "paginas: $($d.ComputeStatistics(2))"
  $d.Close([ref]0)
} finally { $w.Quit() }
