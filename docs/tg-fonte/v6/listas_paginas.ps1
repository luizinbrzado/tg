param([string]$Src, [string]$OutDocx, [string]$OutPdf)
$ErrorActionPreference = 'Stop'
$w = New-Object -ComObject Word.Application; $w.Visible = $false; $w.DisplayAlerts = 0
try {
  [object]$s = [string]$Src
  $d = $w.Documents.Open([ref]$s)
  $sec = $d.Sections($d.Sections.Count).PageSetup
  $largura = $sec.PageWidth - $sec.LeftMargin - $sec.RightMargin
  $rx = '^(Quadro|Tabela|Figura) (\d+) –'
  $zona = ''; $legendas = @{}; $itens = @()
  $n = $d.Paragraphs.Count
  for ($i = 1; $i -le $n; $i++) {
    $p = $d.Paragraphs($i); $t = $p.Range.Text.Trim()
    if ($t -match '^LISTA DE (QUADROS|TABELAS|FIGURAS)$') { $zona = 'lista'; continue }
    if ($t -eq 'LISTA DE SIGLAS') { $zona = 'pre'; continue }
    if ($t -eq 'INTRODUÇÃO' -and $zona -ne 'texto' -and $p.Style.NameLocal -match '1') { $zona = 'texto' }
    if ($t -match $rx) {
      $nome = "lst_$($Matches[1])_$($Matches[2])"
      if ($zona -eq 'lista') { $itens += ,@($i, $nome) }
      elseif ($zona -eq 'texto' -and $p.Range.Information(12) -eq $false) {  # 12 = wdWithInTable
        if (-not $legendas.ContainsKey($nome)) { $d.Bookmarks.Add($nome, $p.Range) | Out-Null; $legendas[$nome] = $i }
      }
    }
  }
  "legendas marcadas: $($legendas.Count); itens de lista: $($itens.Count)"
  foreach ($it in $itens) {
    $p = $d.Paragraphs($it[0]); $nome = $it[1]
    if (-not $legendas.ContainsKey($nome)) { "SEM LEGENDA: $nome"; continue }
    $p.TabStops.ClearAll()
    $p.TabStops.Add($largura, 2, 1) | Out-Null   # direita, pontilhado
    $fim = $p.Range.End - 1
    $r = $d.Range($fim, $fim); $r.InsertAfter("`t")
    $r = $d.Range($fim + 1, $fim + 1)
    $d.Fields.Add($r, -1, "PAGEREF $nome \h", $false) | Out-Null
  }
  $d.Repaginate()
  foreach ($toc in $d.TablesOfContents) { $toc.Update() }
  $d.Fields.Update() | Out-Null
  $d.Repaginate()
  foreach ($toc in $d.TablesOfContents) { $toc.UpdatePageNumbers() }
  $d.Fields.Update() | Out-Null
  [object]$o1 = [string]$OutDocx; [object]$f1 = 16
  $d.SaveAs2([ref]$o1, [ref]$f1)
  [object]$o2 = [string]$OutPdf; [object]$f2 = 17
  $d.SaveAs2([ref]$o2, [ref]$f2)
  "paginas: $($d.ComputeStatistics(2))"
  $d.Close([ref]0)
} finally { $w.Quit() }
