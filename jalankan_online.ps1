# =====================================================================
#  jalankan_online.ps1
#  Menyalakan backend + tunnel, lalu build & deploy frontend ke
#  Cloudflare Pages dengan alamat tunnel yang BARU secara otomatis.
#
#  Simpan file ini di:  C:\zakanel-frontend\jalankan_online.ps1
#  Jalankan dari CMD:   cd /d C:\zakanel-frontend
#                       powershell -ExecutionPolicy Bypass -File .\jalankan_online.ps1
#
#  Selama jendela ini terbuka, siapa pun bisa memakai aplikasi di
#  https://zakanel-frontend.pages.dev  (laptop harus tetap menyala).
# =====================================================================
$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$projectPages = 'zakanel-frontend'
$branchProduksi = 'portofolio-grayesi-backend'   # cabang PRODUKSI Cloudflare Pages (alamat utama zakanel-frontend.pages.dev)

function Langkah($teks) { Write-Host "`n=== $teks ===" -ForegroundColor Cyan }

# ---------- 1. Backend ----------
Langkah '1/5 Menyalakan backend (Docker)'
Set-Location $root
docker compose up -d backend
if ($LASTEXITCODE -ne 0) { throw 'docker compose gagal. Pastikan Docker Desktop sudah berjalan.' }

$backendHidup = $false
for ($i = 0; $i -lt 30 -and -not $backendHidup; $i++) {
    try {
        Invoke-WebRequest 'http://127.0.0.1:5000/api/sertifikat/draft-batch' -UseBasicParsing -TimeoutSec 3 | Out-Null
        $backendHidup = $true
    } catch {
        if ($_.Exception.Response) { $backendHidup = $true }   # 401 = backend menjawab
        else { Start-Sleep -Seconds 2 }
    }
}
if (-not $backendHidup) { throw 'Backend tidak menjawab di http://127.0.0.1:5000. Cek: docker compose logs backend' }
Write-Host 'Backend hidup.' -ForegroundColor Green

# ---------- 2. Tunnel ----------
Langkah '2/5 Menyalakan Cloudflare Tunnel'
$logErr = Join-Path $env:TEMP 'cloudflared_zakanel_err.log'
$logOut = Join-Path $env:TEMP 'cloudflared_zakanel_out.log'
Remove-Item $logErr, $logOut -ErrorAction SilentlyContinue
$tunnel = Start-Process cloudflared -ArgumentList 'tunnel', '--url', 'http://127.0.0.1:5000' `
    -RedirectStandardError $logErr -RedirectStandardOutput $logOut -WindowStyle Hidden -PassThru

$url = $null
for ($i = 0; $i -lt 60 -and -not $url; $i++) {
    Start-Sleep -Seconds 1
    foreach ($f in @($logErr, $logOut)) {
        if (-not $url -and (Test-Path $f)) {
            $m = Select-String -Path $f -Pattern 'https://[a-z0-9-]+\.trycloudflare\.com' | Select-Object -First 1
            if ($m) { $url = $m.Matches[0].Value }
        }
    }
}
if (-not $url) { Stop-Process $tunnel -ErrorAction SilentlyContinue; throw "Alamat tunnel tidak muncul. Lihat $logErr" }
Write-Host "Alamat tunnel: $url" -ForegroundColor Green

# tunggu sampai alamat tunnel bisa diakses dari internet
$tunnelHidup = $false
for ($i = 0; $i -lt 30 -and -not $tunnelHidup; $i++) {
    try {
        Invoke-WebRequest "$url/api/sertifikat/draft-batch" -UseBasicParsing -TimeoutSec 5 | Out-Null
        $tunnelHidup = $true
    } catch {
        if ($_.Exception.Response -and [int]$_.Exception.Response.StatusCode -eq 401) { $tunnelHidup = $true }
        else { Start-Sleep -Seconds 2 }
    }
}
if (-not $tunnelHidup) { Write-Warning 'Tunnel belum bisa diakses, build tetap dilanjutkan. Coba buka alamatnya di browser.' }
else { Write-Host 'Tunnel bisa diakses dari internet.' -ForegroundColor Green }

# ---------- 3. Build frontend ----------
Langkah '3/5 Build frontend dengan alamat tunnel'
Set-Location (Join-Path $root 'frontend')
$env:VITE_API_BASE_URL = $url          # mengalahkan isi .env / .env.local
npm.cmd run build
if ($LASTEXITCODE -ne 0) { throw 'npm run build gagal.' }

# ---------- 4. Verifikasi build ----------
Langkah '4/5 Memastikan alamat tunnel tertanam di build'
$ada = Select-String -Path 'dist\assets\*.js' -Pattern ([regex]::Escape($url)) -Quiet
if (-not $ada) { throw "Build TIDAK memuat $url. Deploy dibatalkan." }
$lokal = Select-String -Path 'dist\assets\*.js' -Pattern '127\.0\.0\.1:5000' -Quiet
if ($lokal) { Write-Warning 'Build masih memuat 127.0.0.1:5000 (cek file .env.local).' }
Write-Host 'Build berisi alamat tunnel yang benar.' -ForegroundColor Green

# ---------- 5. Deploy ----------
Langkah '5/5 Deploy ke Cloudflare Pages (produksi)'
npx.cmd wrangler pages deploy dist --project-name=$projectPages --branch=$branchProduksi --commit-dirty=true
if ($LASTEXITCODE -ne 0) { throw 'Deploy gagal.' }

Write-Host "`n==============================================================" -ForegroundColor Green
Write-Host " APLIKASI ONLINE:  https://$projectPages.pages.dev" -ForegroundColor Green
Write-Host " Backend lewat  :  $url" -ForegroundColor Green
Write-Host " Buka alamat di atas lalu tekan Ctrl+Shift+R." -ForegroundColor Green
Write-Host " JANGAN tutup jendela ini selama aplikasi dipakai." -ForegroundColor Yellow
Write-Host "==============================================================" -ForegroundColor Green

Read-Host "`nTekan Enter untuk MEMATIKAN tunnel (aplikasi jadi offline)"
Stop-Process $tunnel -ErrorAction SilentlyContinue
Write-Host 'Tunnel dimatikan.'
