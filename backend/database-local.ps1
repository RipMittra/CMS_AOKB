param(
    [switch]$Configure,
    [switch]$Serve,
    [int]$ServePort = 8000,
    [switch]$NoReload,
    [switch]$Audit,
    [switch]$PrepareSchema,
    [switch]$InitializeSchema,
    [switch]$TestCms,
    [switch]$QaServer,
    [switch]$CreateCmsAdmin,
    [switch]$ReconcileExports,
    [switch]$ApplyExports,
    [switch]$AcceptImportedPages,
    [switch]$PrepareCentersPilot,
    [switch]$PrepareCentersTerritorial,
    [switch]$PrepareContactsReview,
    [switch]$VerifyCentersStage,
    [switch]$InitializeServices,
    [string]$Database = 'Website_BD',
    [string]$DatabaseHost = '127.0.0.1',
    [int]$DatabasePort = 5432,
    [string]$DatabaseUser = 'postgres'
)
$ErrorActionPreference = 'Stop'
$backendPath = $PSScriptRoot
$credentialPath = Join-Path $backendPath '.local/database.xml'
$pythonPath = Join-Path $backendPath '.venv/Scripts/python.exe'
if (-not (Test-Path -LiteralPath $pythonPath)) { throw 'Project Python environment is missing.' }
if ($Configure) {
    $credential = Get-Credential -UserName $DatabaseUser -Message "PostgreSQL access: $DatabaseHost`:$DatabasePort / $Database. Enter the PostgreSQL username and password locally."
    if ($null -eq $credential) { throw 'Configuration cancelled.' }
    $connection = [pscustomobject]@{ Database=$Database; Host=$DatabaseHost; Port=$DatabasePort; Credential=$credential }
} else {
    if (-not (Test-Path -LiteralPath $credentialPath)) { throw 'Run database-local.ps1 -Configure first.' }
    $connection = Import-Clixml -LiteralPath $credentialPath
}
$variableNames = @('POSTGRES_DB','POSTGRES_HOST','POSTGRES_PORT','POSTGRES_USER','POSTGRES_PASSWORD','DJANGO_DEBUG')
$previousValues = @{}
foreach ($name in $variableNames) { $previousValues[$name] = [Environment]::GetEnvironmentVariable($name, 'Process') }
try {
    # This launcher serves only on loopback. Keep the shared Django settings
    # secure by default, and enable local development only for this process.
    if ([string]::IsNullOrWhiteSpace($env:DJANGO_DEBUG)) { $env:DJANGO_DEBUG = '1' }
    $env:POSTGRES_DB = $connection.Database
    $env:POSTGRES_HOST = $connection.Host
    $env:POSTGRES_PORT = [string]$connection.Port
    $env:POSTGRES_USER = $connection.Credential.UserName
    $env:POSTGRES_PASSWORD = $connection.Credential.GetNetworkCredential().Password
    & $pythonPath -B (Join-Path $backendPath 'scripts/check_local_database.py')
    if ($LASTEXITCODE -ne 0) { throw 'Database access check failed. Credentials were not saved.' }
    if ($Configure) {
        New-Item -ItemType Directory -Path (Split-Path $credentialPath) -Force | Out-Null
        $connection | Export-Clixml -LiteralPath $credentialPath
        Write-Output 'Connection saved. Password is protected by Windows DPAPI for the current Windows user.'
    }
    if ($Audit) {
        & $pythonPath -B (Join-Path $backendPath 'scripts/audit_local_database.py')
        if ($LASTEXITCODE -ne 0) { throw 'Read-only database audit failed.' }
    }
    if ($InitializeServices) {
        & $pythonPath -B (Join-Path $backendPath 'scripts/initialize_services_storage.py')
        if ($LASTEXITCODE -ne 0) { throw 'Service storage initialization failed. Consult the local report.' }
    }
    if ($PrepareCentersPilot) {
        & $pythonPath -B (Join-Path $backendPath 'scripts/prepare_centers_pilot.py')
        if ($LASTEXITCODE -ne 0) { throw 'Centers pilot preparation failed. Consult the local report.' }
    }
    if ($PrepareCentersTerritorial) {
        & $pythonPath -B (Join-Path $backendPath 'scripts/prepare_centers_pilot.py') --batch territorial
        if ($LASTEXITCODE -ne 0) { throw 'Territorial center batch failed. Consult the local report.' }
    }
    if ($PrepareContactsReview) {
        & $pythonPath -B (Join-Path $backendPath 'scripts/prepare_contacts_review.py')
        if ($LASTEXITCODE -ne 0) { throw 'Contacts draft preparation failed. Consult the local report.' }
    }
    if ($VerifyCentersStage) {
        & $pythonPath -B (Join-Path $backendPath 'scripts/verify_centers_stage.py')
        if ($LASTEXITCODE -ne 0) { throw 'Centers stage tests failed.' }
    }
    if ($PrepareSchema) {
        & $pythonPath -B (Join-Path $backendPath 'scripts/prepare_cms_schema.py')
        if ($LASTEXITCODE -ne 0) { throw 'Schema preparation failed. See the preparation report.' }
    }
    if ($InitializeSchema) {
        & $pythonPath -B (Join-Path $backendPath 'scripts/initialize_cms_database.py')
        if ($LASTEXITCODE -ne 0) { throw 'Database initialization failed.' }
    }
    if ($TestCms) {
        Push-Location $backendPath
        try {
            & $pythonPath -B manage.py test pages.test_cms_api pages.test_cms_publication pages.test_cms_home pages.test_section_content --noinput --verbosity 2
            if ($LASTEXITCODE -ne 0) { throw 'CMS API tests failed.' }
        } finally { Pop-Location }
    }
    if ($QaServer) {
        & $pythonPath -B (Join-Path $backendPath 'scripts/serve_cms_qa.py')
        if ($LASTEXITCODE -ne 0) { throw 'QA server stopped with an error.' }
    }
    if ($CreateCmsAdmin) {
        $cmsCredential = Get-Credential -UserName 'cms-admin' -Message 'Create a separate CMS login. This is NOT your PostgreSQL password.'
        if ($null -eq $cmsCredential) { throw 'CMS account creation cancelled.' }
        $oldCmsUsername = $env:CMS_BOOTSTRAP_USERNAME
        $oldCmsPassword = $env:CMS_BOOTSTRAP_PASSWORD
        try {
            $env:CMS_BOOTSTRAP_USERNAME = $cmsCredential.UserName
            $env:CMS_BOOTSTRAP_PASSWORD = $cmsCredential.GetNetworkCredential().Password
            & $pythonPath -B (Join-Path $backendPath 'manage.py') create_cms_admin
            if ($LASTEXITCODE -ne 0) { throw 'CMS account was not created.' }
        } finally {
            $env:CMS_BOOTSTRAP_USERNAME = $oldCmsUsername
            $env:CMS_BOOTSTRAP_PASSWORD = $oldCmsPassword
        }
    }
    if ($ReconcileExports) {
        $importArgs = @('-B', (Join-Path $backendPath 'scripts/import_exported_pages.py'))
        if ($ApplyExports) { $importArgs += '--apply' }
        & $pythonPath @importArgs
        if ($LASTEXITCODE -ne 0) { throw 'Export reconciliation failed.' }
    }
    if ($AcceptImportedPages) {
        & $pythonPath -B (Join-Path $backendPath 'scripts/accept_imported_pages.py')
        if ($LASTEXITCODE -ne 0) { throw 'Imported page acceptance failed.' }
    }
    if ($Serve) {
        Push-Location $backendPath
        try {
            $serverArgs = @('-B','manage.py','runserver',"127.0.0.1:$ServePort")
            if ($NoReload) { $serverArgs += '--noreload' }
            & $pythonPath @serverArgs
        }
        finally { Pop-Location }
    }
} finally {
    foreach ($name in $variableNames) { [Environment]::SetEnvironmentVariable($name, $previousValues[$name], 'Process') }
}
