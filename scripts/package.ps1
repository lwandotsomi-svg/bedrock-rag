<#
.SYNOPSIS
    Builds the Lambda deployment zip using Docker (Amazon Linux 2).
    Run this script from the project root before running terraform apply.

.EXAMPLE
    .\scripts\package.ps1
#>

param (
    [string]$OutputZip = "lambda_package.zip"
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot

Write-Host "Building Lambda package using Docker (amazon/aws-lambda-python:3.11)..." -ForegroundColor Cyan

docker run --rm `
    -v "${ProjectRoot}:/var/task" `
    -w /var/task `
    amazon/aws-lambda-python:3.11 `
    bash -c "pip install -r requirements-lambda.txt -t /tmp/pkg --quiet && cp lambda_function.py /tmp/pkg/ && cd /tmp/pkg && zip -r /var/task/$OutputZip . -x '*.pyc' '__pycache__/*'"

if ($LASTEXITCODE -eq 0) {
    Write-Host "Package created: $OutputZip" -ForegroundColor Green
} else {
    Write-Error "Docker build failed. Ensure Docker Desktop is running."
}
