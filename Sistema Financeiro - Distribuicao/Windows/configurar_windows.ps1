param(
    [string]$Ip,
    [string]$Domain,
    [int]$Port = 8030
)

# Requer execucao como Administrador. Os valores pertencem ao operador da instalacao.
$hostsPath = "$env:windir\System32\drivers\etc\hosts"
if (-not $Ip) { $Ip = Read-Host "Informe o IP do servidor" }
if (-not $Domain) { $Domain = Read-Host "Informe o dominio do servidor" }
if (-not $Ip -or -not $Domain -or $Port -le 0 -or $Port -gt 65535) {
    Write-Host "Informe IP, dominio e porta validos." -ForegroundColor Red
    exit 1
}

try {
    [System.Net.IPAddress]::Parse($Ip) | Out-Null
} catch {
    Write-Host "O IP informado nao e valido." -ForegroundColor Red
    exit 1
}

$entry = "$Ip`t$Domain"

Write-Host "Configurando o dominio local no Windows..." -ForegroundColor Cyan

$content = Get-Content $hostsPath -ErrorAction Stop
$alreadyConfigured = $content | Where-Object { $_ -match "^\s*$([regex]::Escape($ip))\s+$([regex]::Escape($domain))(\s|$)" }

if (-not $alreadyConfigured) {
    try {
        Add-Content -Path $hostsPath -Value "`n$entry"
        Write-Host "Dominio '$domain' adicionado ao arquivo hosts." -ForegroundColor Green
    } catch {
        Write-Host "Erro: execute o PowerShell como Administrador." -ForegroundColor Red
    }
} else {
    Write-Host "O dominio '$domain' ja esta configurado neste computador." -ForegroundColor Yellow
}

Write-Host "Acesse: https://$Domain`:$Port"
Write-Host "Pressione qualquer tecla para sair..."
$null = $Host.UI.RawUI.ReadKey('NoEcho,IncludeKeyDown')
