# capture_shots.ps1 — ekran görüntülərini real terminal pəncərəsindən avtomatik çəkir.
#
#   powershell -NoProfile -ExecutionPolicy Bypass -File scripts\capture_shots.ps1
#   powershell -NoProfile -ExecutionPolicy Bypass -File scripts\capture_shots.ps1 -Filter git_log
#
# Hər görüntünün başlığında whoami, tarix və ID M2026201206 var.
# Pəncərə açılır, əmr icra olunur, pəncərə şəklə çəkilir və bağlanır.

param(
    [string]$Root = (Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)),
    [string]$Filter = ""
)

$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Drawing
Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
using System.Text;
public class Win32Cap {
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
  [DllImport("user32.dll")] public static extern bool MoveWindow(IntPtr h, int x, int y, int w, int hh, bool repaint);
  [DllImport("user32.dll")] public static extern int GetSystemMetrics(int n);
  [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
  [DllImport("user32.dll")] public static extern bool EnumWindows(EnumProc cb, IntPtr l);
  [DllImport("user32.dll")] public static extern int GetWindowText(IntPtr h, StringBuilder s, int n);
  public delegate bool EnumProc(IntPtr h, IntPtr l);
  public static IntPtr ByTitle(string part) {
    IntPtr found = IntPtr.Zero;
    EnumWindows(delegate(IntPtr h, IntPtr l) {
      StringBuilder sb = new StringBuilder(512);
      GetWindowText(h, sb, 512);
      if (sb.ToString().Contains(part)) { found = h; return false; }
      return true;
    }, IntPtr.Zero);
    return found;
  }
}
'@
[Win32Cap]::SetProcessDPIAware() | Out-Null

$shots = @(
    @{ name = "01_whoami_date_id";  wait = 5;  desc = "Sübut: whoami + tarix + tələbə ID";
       body = "Write-Host ('Qovluq : ' + (Get-Location)); Write-Host ''; Write-Host ('Fayllar: ' + ((Get-ChildItem -Name) -join '  ')); Write-Host ('Data   : ' + ((Get-ChildItem data -Name) -join '  '))" }

    @{ name = "02_generator";       wait = 8;  desc = "1. Generator: domen, filiallar və CSV başlıqları";
       body = "python scripts\gen_w3.py 2026201206; Write-Host ''; Write-Host 'people / events / changes (ilk 3 setir):'; Get-Content data\fitnes_people_2026201206.csv -TotalCount 3 -Encoding UTF8; Get-Content data\fitnes_events_2026201206.csv -TotalCount 3 -Encoding UTF8; Get-Content data\fitnes_changes_2026201206.csv -TotalCount 3 -Encoding UTF8" }

    @{ name = "03_ddl_yoxlama";     wait = 10; desc = "2. DDL: cedveLLer, FK / NOT NULL / CHECK";
       body = "python scripts\show_schema.py" }

    @{ name = "04_load_dims";       wait = 9;  desc = "3. Ölçülərin yüklənməsi — 01_load_dims.py";
       body = "python scripts\01_load_dims.py | Select-Object -Last 18" }

    @{ name = "05_scd2";            wait = 10; desc = "4. SCD tip 2 — 32 tetbiq, 14 no-op atlandi";
       body = "python scripts\02_scd2.py | Select-Object -Last 18" }

    @{ name = "06_scd2_versiyalar"; wait = 9;  desc = "4. Ən çox dəyişən üzvün bütün versiyaları (442)";
       body = "python scripts\show_query.py scd2_versiyalar person_id=442" }

    @{ name = "07_load_fact";       wait = 12; desc = "3. Faktın yüklənməsi — 25 000 ziyarət";
       body = "python scripts\03_load_fact.py | Select-Object -Last 20" }

    @{ name = "08_sorgu_a";         wait = 9;  desc = "5(a) Filial uzre aylıq gelir — CTE";
       body = "python scripts\show_query.py a_filial_aylik ay_from=202601 ay_to=202612" }

    @{ name = "09_sorgu_b";         wait = 9;  desc = "5(b) Her ayin top-3 mesqi — DENSE_RANK";
       body = "python scripts\show_query.py b_top3_aylik top_n=3" }

    @{ name = "10_sorgu_c";         wait = 9;  desc = "5(c) Aylıq artim faizi — LAG";
       body = "python scripts\show_query.py c_ayliq_artim filial=" }

    @{ name = "11_sorgu_d";         wait = 9;  desc = "5(d) Anti-join: heç vaxt istifade olunmayan";
       body = "python scripts\show_query.py d_istifade_olunmayan" }

    @{ name = "12_sorgu_d2";        wait = 9;  desc = "5(d) Dar pencere: son 10 günde istifadesiz";
       body = "python scripts\show_query.py d2_son_gunler_istifadesiz tarixden=2026-11-19" }

    @{ name = "13_sorgu_e";         wait = 10; desc = "5(e) SCD 2 vs SCD 1 — ferq reqemle";
       body = "python scripts\show_query.py e_scd1_vs_scd2 plan=" }

    @{ name = "14_explain";         wait = 55; desc = "5(f) EXPLAIN ANALYZE — indeksden evvel / sonra";
       body = "python scripts\05_explain.py" }

    @{ name = "15_injection";       wait = 10; desc = "6. SQL injection — tehlikeLi vs parametrli";
       body = "python scripts\06_injection.py | Select-Object -First 24" }

    @{ name = "16_sqlfluff";        wait = 10; desc = "SQL üslubu — sqlfluff lint queries";
       body = "Write-Host ('SQL fayllari: ' + ((Get-ChildItem queries -Name) -join ', ')); Write-Host ''; python -m sqlfluff lint queries; Write-Host ''; python -m sqlfluff --version" }

    @{ name = "17_git_log";         wait = 7;  desc = "Git prosesi — commit tarixçesi";
       body = "git log --oneline; Write-Host ''; git status --short; Write-Host '(boş = her şey commit olunub)'" }
)

$outDir = Join-Path $Root "screenshots"
New-Item -ItemType Directory -Force -Path $outDir | Out-Null
$tmpDir = Join-Path $env:TEMP "de-w3-shots"
New-Item -ItemType Directory -Force -Path $tmpDir | Out-Null

$utf8Bom = New-Object System.Text.UTF8Encoding($true)
$results = @()

foreach ($shot in $shots) {
    if ($Filter -and -not $shot.name.Contains($Filter)) { continue }
    $title = "de-w3-M2026201206 :: $($shot.name)"
    $script = @"
`$Host.UI.RawUI.WindowTitle = '$title'
chcp 65001 > `$null
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
Clear-Host
Write-Host ('whoami : ' + (whoami) + '   |   ' + (Get-Date -Format 'dd.MM.yyyy HH:mm:ss') + '   |   ID: M2026201206 · qrup: M656a2')
Write-Host ('mövzu  : $($shot.desc)')
Write-Host ('-' * 110)
$($shot.body)
Write-Host ''
Write-Host ('[ ' + (whoami) + '  |  ' + (Get-Date -Format 'dd.MM.yyyy HH:mm') + '  |  M2026201206 ]')
"@
    $tmp = Join-Path $tmpDir "$($shot.name).ps1"
    [System.IO.File]::WriteAllText($tmp, $script, $utf8Bom)

    $p = Start-Process powershell -ArgumentList @('-NoExit', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $tmp) `
        -WorkingDirectory $Root -PassThru
    Start-Sleep -Seconds $shot.wait

    $h = [IntPtr]::Zero
    for ($i = 0; $i -lt 24; $i++) {
        $h = [Win32Cap]::ByTitle($shot.name)
        if ($h -ne [IntPtr]::Zero) { break }
        Start-Sleep -Milliseconds 400
    }
    if ($h -eq [IntPtr]::Zero) { $p.Refresh(); $h = $p.MainWindowHandle }
    if ($h -eq [IntPtr]::Zero) {
        Write-Host "  XƏTA: pəncərə tapılmadı ($($shot.name))"
        Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue
        continue
    }
    [Win32Cap]::ShowWindow($h, 9) | Out-Null
    [Win32Cap]::SetForegroundWindow($h) | Out-Null

    # Təsadüfi açılmış kontekst menyusunu bağla
    Add-Type -AssemblyName System.Windows.Forms -ErrorAction SilentlyContinue
    Start-Sleep -Milliseconds 300
    [System.Windows.Forms.SendKeys]::SendWait("{ESC}")
    Start-Sleep -Milliseconds 200

    # Pəncərəni şaquli olaraq böyüt ki, başlıq + nəticə bir ekrana sığsın
    $r0 = New-Object Win32Cap+RECT
    [Win32Cap]::GetWindowRect($h, [ref]$r0) | Out-Null
    $screenH = [Win32Cap]::GetSystemMetrics(1)
    $screenW = [Win32Cap]::GetSystemMetrics(0)
    $targetH = [Math]::Min(1010, $screenH - 60)
    $targetW = [Math]::Min($screenW - 16, 1880)
    $top = $r0.Top
    if ($top + $targetH -gt $screenH - 40) { $top = [Math]::Max(0, $screenH - 40 - $targetH) }
    [Win32Cap]::MoveWindow($h, 4, $top, $targetW, $targetH, $true) | Out-Null
    Start-Sleep -Milliseconds 1300

    $r = New-Object Win32Cap+RECT
    [Win32Cap]::GetWindowRect($h, [ref]$r) | Out-Null
    $inset = 10
    $x = $r.Left + $inset; $y = $r.Top + $inset
    $w = ($r.Right - $r.Left) - 2 * $inset; $hh = ($r.Bottom - $r.Top) - 2 * $inset
    $file = Join-Path $outDir "$($shot.name).png"

    # İki dəfə çəkirik: birinci kadr resize/repaint yarımçıq ola bilər
    foreach ($pass in 1..2) {
        $bmp = New-Object System.Drawing.Bitmap($w, $hh)
        $g = [System.Drawing.Graphics]::FromImage($bmp)
        $g.CopyFromScreen($x, $y, 0, 0, $bmp.Size)
        $bmp.Save($file, [System.Drawing.Imaging.ImageFormat]::Png)
        $g.Dispose(); $bmp.Dispose()
        Start-Sleep -Milliseconds 450
    }
    Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue

    $kb = [math]::Round((Get-Item $file).Length / 1kb)
    Write-Host ("  OK  {0,-26} {1,4} KB  {2}x{3}" -f $shot.name, $kb, $w, $hh)
    $results += [pscustomobject]@{ fayl = "$($shot.name).png"; olcu = "${w}x${hh}"; kb = $kb }
}

Write-Host ""
Write-Host "Hazır: $($results.Count) görüntü -> $outDir"
