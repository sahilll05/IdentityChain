#!/usr/bin/env pwsh
# Health Check Script - Verifies all services are running
# Run: .\docker-health-check.ps1

Write-Host "`n" -NoNewline
Write-Host "╔════════════════════════════════════════════════════════╗" -ForegroundColor Cyan
Write-Host "║     IdentityChain - Service Health Check               ║" -ForegroundColor Cyan
Write-Host "╚════════════════════════════════════════════════════════╝`n" -ForegroundColor Cyan

$healthyCount = 0
$totalServices = 0

# Helper function for health checks
function Test-Service {
    param([string]$Name, [string]$Url, [string]$Port = "")
    
    $totalServices++
    $portText = if ($Port) { " (Port $Port)" } else { "" }
    
    Write-Host "Checking $Name$portText..." -ForegroundColor Yellow -NoNewline
    
    try {
        if ($Url) {
            $response = Invoke-WebRequest -Uri $Url -TimeoutSec 5 -ErrorAction Stop
            if ($response.StatusCode -eq 200 -or $response.StatusCode -eq 301 -or $response.StatusCode -eq 302) {
                Write-Host " ✅ Healthy" -ForegroundColor Green
                $script:healthyCount++
                return $true
            }
        } else {
            # Check if port is open
            $tcpClient = New-Object System.Net.Sockets.TcpClient
            $result = $tcpClient.BeginConnect("localhost", [int]$Port, $null, $null)
            $result.AsyncWaitHandle.WaitOne(1000) | Out-Null
            
            if ($tcpClient.Connected) {
                Write-Host " ✅ Healthy" -ForegroundColor Green
                $script:healthyCount++
                $tcpClient.Close()
                return $true
            }
        }
        Write-Host " ❌ Not responding" -ForegroundColor Red
        return $false
    } catch {
        Write-Host " ❌ Error: $($_.Exception.Message)" -ForegroundColor Red
        return $false
    }
}

# Check container status
Write-Host "`n📦 Docker Containers:" -ForegroundColor Cyan
Write-Host "──────────────────────────────────────────────────────`n" -ForegroundColor Gray

$dockerPath = "infra\docker"
$containers = @(
    "frontend",
    "postgres",
    "redis",
    "keycloak",
    "identity-api",
    "issuer-api",
    "zkp-worker",
    "batching-service",
    "celery-beat"
)

$runningContainers = 0
foreach ($container in $containers) {
    $status = docker ps --filter "name=$container" --format "{{.Status}}" 2>$null
    
    if ($null -eq $status -or $status -eq "") {
        Write-Host "  $container" -ForegroundColor Gray -NoNewline
        Write-Host " - ❌ Not running" -ForegroundColor Red
    } else {
        Write-Host "  $container" -ForegroundColor Gray -NoNewline
        Write-Host " - ✅ $status" -ForegroundColor Green
        $runningContainers++
    }
}

Write-Host "`n  Running: $runningContainers / $($containers.Count) containers`n" -ForegroundColor Cyan

# Check service endpoints
Write-Host "🌐 Service Endpoints:" -ForegroundColor Cyan
Write-Host "──────────────────────────────────────────────────────`n" -ForegroundColor Gray

Test-Service "Frontend" "http://localhost:5173" "5173"
Test-Service "Identity API" "http://localhost:8000/health" "8000"
Test-Service "Identity API Docs" "http://localhost:8000/docs" "8000"
Test-Service "Issuer API" "http://localhost:7000/health" "7000"
Test-Service "ZKP Worker" "http://localhost:3000/health" "3000"
Test-Service "Keycloak" "http://localhost:8080/health/ready" "8080"

# Check databases
Write-Host "`n💾 Databases:" -ForegroundColor Cyan
Write-Host "──────────────────────────────────────────────────────`n" -ForegroundColor Gray

Test-Service "PostgreSQL" "" "5432"
Test-Service "Redis" "" "6379"

# Summary
Write-Host "`n" -NoNewline
Write-Host "════════════════════════════════════════════════════════" -ForegroundColor Gray
Write-Host "`n📊 Health Summary: $healthyCount / " -ForegroundColor Cyan -NoNewline
Write-Host "$totalServices services responding" -ForegroundColor Cyan

if ($healthyCount -eq $totalServices) {
    Write-Host "`n✅ All services are healthy!" -ForegroundColor Green
} elseif ($healthyCount -gt 0) {
    Write-Host "`n⚠️  Some services are not responding. Wait 30 seconds and try again." -ForegroundColor Yellow
} else {
    Write-Host "`n❌ Services not running. Start with: docker-compose up -d" -ForegroundColor Red
}

Write-Host "`n" -NoNewline
Write-Host "════════════════════════════════════════════════════════`n" -ForegroundColor Gray

# Detailed information
Write-Host "📋 Access Points:" -ForegroundColor Cyan
Write-Host "  • Frontend:        http://localhost:5173" -ForegroundColor Gray
Write-Host "  • API Docs:        http://localhost:8000/docs" -ForegroundColor Gray
Write-Host "  • Keycloak:        http://localhost:8080" -ForegroundColor Gray
Write-Host "  • Database:        localhost:5432 (identity / identity)" -ForegroundColor Gray
Write-Host "`n"

# Check logs if issues detected
if ($healthyCount -lt $totalServices) {
    Write-Host "🔍 Tip: View logs with:" -ForegroundColor Yellow
    Write-Host "   docker-compose -f infra\docker\docker-compose.yml logs -f`n" -ForegroundColor Gray
}
