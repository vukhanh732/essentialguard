[CmdletBinding()]
param(
 [Parameter(Mandatory)][ValidatePattern('^[A-Z0-9-]{1,80}$')][string]$AliasName,
 [switch]$Save
)
$items = @(Get-ItemProperty 'HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\*' |
 Where-Object { $_.DisplayName -ceq 'Papertrail Reader' -and $_.DisplayVersion -match '^[0-9.]{1,64}$' } |
 ForEach-Object { @{product_id='papertrail-reader';version=$_.DisplayVersion} })
if ($items.Count -gt 1) { throw 'Ambiguous installation' }
$json = @{schema_version=1;asset_id=$AliasName;source='local-lab';collected_at=[DateTime]::UtcNow.ToString('o');software=$items} | ConvertTo-Json -Depth 4
Write-Output $json
if ($Save) {
 New-Item -ItemType Directory -Path local-data -Force | Out-Null
 Set-Content -LiteralPath 'local-data/inventory.json' -Value $json -Encoding UTF8
}
