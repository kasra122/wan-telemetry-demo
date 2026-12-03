<#
.SYNOPSIS
  Floods one WAN link with traffic so it hits 100% on the dashboard.
.EXAMPLE
  .\scripts\saturate.ps1                         # HQ -> Branch 1, 2 minutes
  .\scripts\saturate.ps1 -Link hq-b2 -Direction up -Seconds 60
#>
param(
  [ValidateSet("hq-b1", "hq-b2")] [string] $Link = "hq-b1",
  [ValidateSet("down", "up")]     [string] $Direction = "down",
  [ValidateRange(10, 3600)]       [int]    $Seconds = 120
)

$pc   = @{ "hq-b1" = "b1-pc"; "hq-b2" = "b2-pc" }[$Link]
$port = @{ "hq-b1" = "5205";  "hq-b2" = "5206"  }[$Link]

# 4 parallel TCP streams with no rate limit: TCP will grab everything the link has.
$iperf = @("iperf3", "-c", "10.0.0.10", "-p", $port, "-t", "$Seconds", "-P", "4")
if ($Direction -eq "down") { $iperf += "-R" }   # -R = HQ sends to the branch

# The HQ iperf3 server takes one test at a time, so don't start a second one on the same link.
docker compose exec -T $pc pgrep -f "iperf3 -c .* -p $port " | Out-Null
if ($LASTEXITCODE -eq 0) {
  Write-Host "A saturation test is already running on $Link. Wait for it to finish, then try again."
  exit 1
}

docker compose exec -d $pc @iperf
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
Write-Host "Saturating $Link ($Direction) for $Seconds s. Watch http://localhost:3001"
