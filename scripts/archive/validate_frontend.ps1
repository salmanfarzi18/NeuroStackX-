# validate_frontend.ps1
# Script to validate the Next.js frontend

$ErrorActionPreference = "Stop"

Write-Host "========================================="
Write-Host "  NEUROSTACKX FRONTEND VALIDATION SCRIPT "
Write-Host "========================================="

$FrontendDir = Join-Path -Path $PSScriptRoot -ChildPath "frontend"

if (-Not (Test-Path $FrontendDir)) {
    Write-Error "Frontend directory not found at $FrontendDir"
    exit 1
}

Set-Location $FrontendDir

# Step 1: Install Dependencies (if needed)
if (-Not (Test-Path "node_modules")) {
    Write-Host "Installing dependencies..."
    npm install
}

# Step 2: TypeScript Type Checking
Write-Host "`n[1/3] Running TypeScript Compiler (Type Checking)..."
try {
    # Run tsc without emitting files
    npx tsc --noEmit
    Write-Host "[OK] TypeScript validation passed."
} catch {
    Write-Error "[FAIL] TypeScript validation failed."
    exit 1
}

# Step 3: Linting
Write-Host "`n[2/3] Running ESLint..."
try {
    npm run lint
    Write-Host "[OK] ESLint validation passed."
} catch {
    Write-Error "[FAIL] ESLint validation failed."
    exit 1
}

# Step 4: Production Build
Write-Host "`n[3/3] Running Production Build..."
try {
    npm run build
    Write-Host "`n[OK] Production build completed successfully."
} catch {
    Write-Error "`n[FAIL] Production build failed."
    exit 1
}

Write-Host "========================================="
Write-Host "  FRONTEND VALIDATION COMPLETED SUCCESSFULLY "
Write-Host "========================================="
exit 0
