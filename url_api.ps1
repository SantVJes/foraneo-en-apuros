# Escribe la URL publica actual del tunel en api_url.txt
$linea = docker logs foraneo-tunel 2>&1 | Select-String -Pattern 'https://[a-z0-9-]+\.trycloudflare\.com' | Select-Object -Last 1
if ($linea) {
    $url = $linea.Matches[0].Value
    $url | Set-Content -Path (Join-Path $PSScriptRoot 'api_url.txt') -Encoding utf8
    Write-Host $url
} else {
    Write-Warning 'Todavia no hay URL. Espera unos segundos y vuelve a correr.'
}
