Describe 'Synthetic export' {
 It 'allows only selected inventory fields' {
  Mock Get-ItemProperty { @([pscustomobject]@{DisplayName='Papertrail Reader';DisplayVersion='4.9.1';User='hidden'},[pscustomobject]@{DisplayName='Other';DisplayVersion='1'}) }
  $doc = & "$PSScriptRoot/Export-Lab.ps1" -AliasName FIN-LT-014 | ConvertFrom-Json
  ($doc.psobject.Properties.Name | Sort-Object) -join ',' | Should -Be 'asset_id,collected_at,schema_version,software,source'
  $doc.software.Count | Should -Be 1
  ($doc.software[0].psobject.Properties.Name | Sort-Object) -join ',' | Should -Be 'product_id,version'
 }
}
