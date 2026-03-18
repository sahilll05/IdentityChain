#!/usr/bin/env pwsh
# Docker Startup Script for IdentityChain Project
# Run from project root: .\docker-start.ps1
{
param(
    [switch]$Clean = $false,
    [switch]$Build = $false,
    [switch]$Logs = $false
)

Write-Host "`n" -NoNewline
Write-Host "╔════════════════════════════════════════════════════════╗" -ForegroundColor Cyan
Write-Host "║     IdentityChain - Docker Startup Script              ║" -ForegroundColor Cyan
Write-Host "╚════════════════════════════════════════════════════════╝`n" -ForegroundColor Cyan

$projectRoot = Get-Location
$dockerComposePath = "$projectRoot\infra\docker"

# Clean up old containers if requested
if ($Clean) {
    Write-Host "🧹 Cleaning up old Docker containers..." -ForegroundColor Yellow
    docker-compose -f "$dockerComposePath\docker-compose.yml" down -v
    Write-Host "✅ Cleanup complete`n" -ForegroundColor Green
}

# Build images if requested
if ($Build) {
    Write-Host "🔨 Building Docker images..." -ForegroundColor Yellow
    docker-compose -f "$dockerComposePath\docker-compose.yml" build --no-cache
    Write-Host "✅ Build complete`n" -ForegroundColor Green
}

# Start services
Write-Host "🚀 Starting IdentityChain services..." -ForegroundColor Yellow
Write-Host "   (This may take 30-60 seconds on first run)`n" -ForegroundColor Gray

docker-compose -f "$dockerComposePath\docker-compose.yml" up -d

# Wait for services to start
Write-Host "`n⏳ Waiting for services to be healthy..." -ForegroundColor Yellow
Start-Sleep -Seconds 15

# Show logs if requested
if ($Logs) {
    Write-Host "`n📋 Service Logs:" -ForegroundColor Cyan
    docker-compose -f "$dockerComposePath\docker-compose.yml" logs --tail=50
}


# Check service status
Write-Host "`n" -NoNewline
Write-Host "📊 Service Status:" -ForegroundColor Cyan
docker-compose -f "$dockerComposePath\docker-compose.yml" ps

# Display access information
Write-Host "`n" -NoNewline
Write-Host "╔════════════════════════════════════════════════════════╗" -ForegroundColor Green
Write-Host "║              🎉 All Services Started! 🎉               ║" -ForegroundColor Green
Write-Host "╠════════════════════════════════════════════════════════╣" -ForegroundColor Green
Write-Host "║                                                        ║" -ForegroundColor Green
Write-Host "║  Frontend (Wallet):      http://localhost:5173        ║" -ForegroundColor Green
Write-Host "║  Identity API:           http://localhost:8000        ║" -ForegroundColor Green
Write-Host "║  Issuer API:             http://localhost:7000        ║" -ForegroundColor Green
Write-Host "║  ZKP Worker:             http://localhost:3000        ║" -ForegroundColor Green
Write-Host "║  Keycloak (IdP):         http://localhost:8080        ║" -ForegroundColor Green
Write-Host "║  PostgreSQL:             localhost:5432               ║" -ForegroundColor Green
Write-Host "║  Redis:                  localhost:6379               ║" -ForegroundColor Green
Write-Host "║                                                        ║" -ForegroundColor Green
Write-Host "║  API Docs:               http://localhost:8000/docs   ║" -ForegroundColor Green
Write-Host "║  Keycloak Admin:         http://localhost:8080        ║" -ForegroundColor Green
Write-Host "║                                                        ║" -ForegroundColor Green
Write-Host "║  Credentials:                                         ║" -ForegroundColor Green
Write-Host "║    Database: identity / identity                      ║" -ForegroundColor Green
Write-Host "║    Keycloak: admin / admin                            ║" -ForegroundColor Green
Write-Host "║                                                        ║" -ForegroundColor Green
Write-Host "╚════════════════════════════════════════════════════════╝" -ForegroundColor Green

Write-Host "`n" -NoNewline
Write-Host "📌 Useful Commands:" -ForegroundColor Cyan
Write-Host "   View logs:          docker-compose -f infra\docker\docker-compose.yml logs -f" -ForegroundColor Gray
Write-Host "   Stop services:      docker-compose -f infra\docker\docker-compose.yml down" -ForegroundColor Gray
Write-Host "   Clean up:           docker-compose -f infra\docker\docker-compose.yml down -v" -ForegroundColor Gray
Write-Host "   View one service:   docker logs <container-name>" -ForegroundColor Gray
Write-Host "`n"
}