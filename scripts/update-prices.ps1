param(
    [switch]$SkipFetch,
    [switch]$SkipHtmlSync
)

$ErrorActionPreference = 'Stop'
$utf8NoBom = New-Object System.Text.UTF8Encoding($false)
$viCulture = [System.Globalization.CultureInfo]::GetCultureInfo('vi-VN')

$RepoRoot = Split-Path -Parent $PSScriptRoot
$ScratchRoot = Split-Path -Parent $RepoRoot
$DataDir = Join-Path $RepoRoot 'data'
$PricesJsonPath = Join-Path $DataDir 'prices.json'
$HubHtmlPath = Join-Path $RepoRoot 'index.html'

if (-not (Test-Path $DataDir)) {
    New-Item -ItemType Directory -Path $DataDir -Force | Out-Null
}

$cetTz = [System.TimeZoneInfo]::FindSystemTimeZoneById('Central European Standard Time')
$estTz = [System.TimeZoneInfo]::FindSystemTimeZoneById('Eastern Standard Time')

$StockRegistry = @(
    @{ key = 'oscr';  slug = 'oscr'; dir = 'oscar-q3-fy26-web';         symbol = 'OSCR';      displayTicker = 'OSCR';   exchangeLabel = 'NYSE';             currency = 'USD'; basePrice = 27.20;  baseDate = '01/12/2026'; baseLabel = '01/12' }
    @{ key = 'nvda';  slug = 'nvda'; dir = 'nvidia-q3-fy27-web';        symbol = 'NVDA';      displayTicker = 'NVDA';   exchangeLabel = 'NASDAQ';           currency = 'USD'; basePrice = 150.49; baseDate = '29/11/2026'; baseLabel = '29/11' }
    @{ key = 'goog';  slug = 'goog'; dir = 'alphabet-q3-fy26-web';      symbol = 'GOOG';      displayTicker = 'GOOG';   exchangeLabel = 'NASDAQ';           currency = 'USD'; basePrice = 272.44; baseDate = '27/11/2026'; baseLabel = '27/11' }
    @{ key = 'googl'; slug = $null;  dir = $null;                       symbol = 'GOOGL';     displayTicker = 'GOOGL';  exchangeLabel = 'NASDAQ';           currency = 'USD'; basePrice = 274.88; baseDate = '27/11/2026'; baseLabel = '27/11' }
    @{ key = 'amzn';  slug = 'amzn'; dir = 'amazon-q3-fy26-web';        symbol = 'AMZN';      displayTicker = 'AMZN';   exchangeLabel = 'NASDAQ';           currency = 'USD'; basePrice = 254.12; baseDate = '27/11/2026'; baseLabel = '27/11' }
    @{ key = 'mu';    slug = 'mu';   dir = 'micron-q4-fy26-web';        symbol = 'MU';        displayTicker = 'MU';     exchangeLabel = 'NASDAQ';           currency = 'USD'; basePrice = 645.00; baseDate = '28/11/2026'; baseLabel = '28/11' }
    @{ key = 'saab';  slug = 'saab'; dir = 'saab-q3-fy26-web';          symbol = 'SAAB-B.ST'; displayTicker = 'SAAB B'; exchangeLabel = 'Nasdaq Stockholm'; currency = 'SEK'; basePrice = 643.10; baseDate = '28/11/2026'; baseLabel = '28/11' }
    @{ key = 'lug';   slug = 'lug';  dir = 'lundin-gold-q3-fy26-web';   symbol = 'LUG.ST';    displayTicker = 'LUG';    exchangeLabel = 'Nasdaq Stockholm'; currency = 'SEK'; basePrice = 604.00; baseDate = '28/11/2026'; baseLabel = '28/11' }
    @{ key = 'mtrs';  slug = 'mtrs'; dir = 'munters-q3-fy26-web';       symbol = 'MTRS.ST';   displayTicker = 'MTRS';   exchangeLabel = 'Nasdaq Stockholm'; currency = 'SEK'; basePrice = 133.60; baseDate = '29/11/2026'; baseLabel = '29/11' }
    @{ key = 'lumi';  slug = 'lumi'; dir = 'lundin-mining-q3-fy26-web'; symbol = 'LUMI.ST';   displayTicker = 'LUMI';   exchangeLabel = 'Nasdaq Stockholm'; currency = 'SEK'; basePrice = 172.55; baseDate = '29/11/2026'; baseLabel = '29/11' }
    @{ key = 'unh';   slug = 'unh';  dir = 'unh-q3-fy26-web';           symbol = 'UNH';       displayTicker = 'UNH';    exchangeLabel = 'NYSE';             currency = 'USD'; basePrice = 359.25; baseDate = '03/12/2026'; baseLabel = '03/12' }
    @{ key = 'jpm';   slug = 'jpm';  dir = 'jpm-q3-fy26-web';           symbol = 'JPM';       displayTicker = 'JPM';    exchangeLabel = 'NYSE';             currency = 'USD'; basePrice = 325.10; baseDate = '03/12/2026'; baseLabel = '03/12' }
    @{ key = 'sand';  slug = 'sand'; dir = 'sandvik-q3-fy26-web';       symbol = 'SAND.ST';   displayTicker = 'SAND';   exchangeLabel = 'Nasdaq Stockholm'; currency = 'SEK'; basePrice = 343.30; baseDate = '03/12/2026'; baseLabel = '03/12' }
    @{ key = 'abb';   slug = 'abb';  dir = 'abb-q3-fy26-web';           symbol = 'ABB.ST';    displayTicker = 'ABB';    exchangeLabel = 'Nasdaq Stockholm'; currency = 'SEK'; basePrice = 869.40; baseDate = '03/12/2026'; baseLabel = '03/12' }
    @{ key = 'abbn';  slug = $null;  dir = $null;                       symbol = 'ABBN.SW';   displayTicker = 'ABBN';   exchangeLabel = 'SIX Swiss';        currency = 'CHF'; basePrice = 71.00;  baseDate = '03/12/2026'; baseLabel = '03/12' }
)

function Format-ViNumber {
    param([double]$Value, [int]$Decimals = 2)
    return $Value.ToString("N$Decimals", $viCulture)
}

function Format-Money {
    param([double]$Value, [string]$Currency, [switch]$Signed)
    $absNum = Format-ViNumber -Value ([Math]::Abs($Value)) -Decimals 2
    $prefix = ''
    if ($Signed) {
        if ($Value -gt 0) { $prefix = '+' }
        elseif ($Value -lt 0) { $prefix = '-' }
    } elseif ($Value -lt 0) {
        $prefix = '-'
    }
    if ($Currency -eq 'USD') {
        return "$prefix`$$absNum"
    }
    return "$prefix$absNum $Currency"
}

function Format-SignedPct {
    param([double]$Value, [int]$Decimals = 2)
    $absNum = Format-ViNumber -Value ([Math]::Abs($Value)) -Decimals $Decimals
    if ($Value -gt 0) { return "+$absNum%" }
    if ($Value -lt 0) { return "-$absNum%" }
    return "0,$(('0' * $Decimals))%"
}

function Replace-MarkedBlock {
    param(
        [string]$Content,
        [string]$StartMarker,
        [string]$EndMarker,
        [string]$NewBlock
    )
    $pattern = [regex]::Escape($StartMarker) + '[\s\S]*?' + [regex]::Escape($EndMarker)
    if ([regex]::IsMatch($Content, $pattern)) {
        return [regex]::Replace($Content, $pattern, [System.Text.RegularExpressions.MatchEvaluator]{ param($m) $NewBlock })
    }
    return $null
}

function Escape-Html {
    param([string]$Text)
    if ($null -eq $Text) { return '' }
    return $Text.Replace('&', '&amp;').Replace('<', '&lt;').Replace('>', '&gt;')
}

if (-not $SkipFetch) {
    $headers = @{ 'User-Agent' = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36' }
    $nowDto = [DateTimeOffset]::UtcNow
    $nowEpoch = $nowDto.ToUnixTimeSeconds()
    $nowCetDt = [System.TimeZoneInfo]::ConvertTimeFromUtc($nowDto.UtcDateTime, $cetTz)
    $nowCetLabel = if ($cetTz.IsDaylightSavingTime($nowCetDt)) { 'CEST' } else { 'CET' }
    $fetchedAtCET = $nowCetDt.ToString('dd/MM/yyyy HH:mm', [System.Globalization.CultureInfo]::InvariantCulture) + " $nowCetLabel"

    $quotesOrdered = [ordered]@{}
    foreach ($item in $StockRegistry) {
        $sym = $item.symbol
        $url = "https://query1.finance.yahoo.com/v8/finance/chart/$sym`?interval=5m&range=1d"
        $resp = Invoke-RestMethod -Uri $url -Headers $headers -TimeoutSec 15
        $meta = $resp.chart.result[0].meta

        $price = [Math]::Round([double]$meta.regularMarketPrice, 4)
        $prevClose = [Math]::Round([double]$meta.chartPreviousClose, 4)
        $changeAbs = [Math]::Round(($price - $prevClose), 4)
        $changePct = if ($prevClose -ne 0) { [Math]::Round((($price - $prevClose) / $prevClose) * 100.0, 2) } else { 0.0 }
        $vsBasePct = if ($item.basePrice -ne 0) { [Math]::Round((($price - $item.basePrice) / $item.basePrice) * 100.0, 2) } else { 0.0 }

        $quoteEpoch = [long]$meta.regularMarketTime
        $quoteUtc = [DateTimeOffset]::FromUnixTimeSeconds($quoteEpoch).UtcDateTime
        $quoteCetDt = [System.TimeZoneInfo]::ConvertTimeFromUtc($quoteUtc, $cetTz)
        $cetAbbr = if ($cetTz.IsDaylightSavingTime($quoteCetDt)) { 'CEST' } else { 'CET' }
        $quoteTimeCET = $quoteCetDt.ToString('dd/MM/yyyy HH:mm', [System.Globalization.CultureInfo]::InvariantCulture) + " $cetAbbr"

        $exchTzName = [string]$meta.exchangeTimezoneName
        if ($exchTzName -eq 'America/New_York') {
            $localDt = [System.TimeZoneInfo]::ConvertTimeFromUtc($quoteUtc, $estTz)
            $localAbbr = if ($estTz.IsDaylightSavingTime($localDt)) { 'EDT' } else { 'EST' }
        } else {
            $localDt = $quoteCetDt
            $localAbbr = $cetAbbr
        }
        $quoteTimeLocal = $localDt.ToString('dd/MM/yyyy HH:mm', [System.Globalization.CultureInfo]::InvariantCulture) + " $localAbbr"
        $quoteHourLocal = $localDt.ToString('HH:mm', [System.Globalization.CultureInfo]::InvariantCulture) + " $localAbbr"

        $regPeriod = $meta.currentTradingPeriod.regular
        $isRegular = $false
        if ($null -ne $regPeriod) {
            $regStart = [long]$regPeriod.start
            $regEnd = [long]$regPeriod.end
            if ($quoteEpoch -ge $regStart -and $quoteEpoch -lt $regEnd -and $nowEpoch -lt $regEnd) {
                $isRegular = $true
            }
        }
        $sessionCode = if ($isRegular) { 'REGULAR' } else { 'CLOSED' }
        $sessionStatus = if ($isRegular) { 'Trong phiên' } else { 'Đóng cửa phiên' }

        $w52Low = [Math]::Round([double]$meta.fiftyTwoWeekLow, 2)
        $w52High = [Math]::Round([double]$meta.fiftyTwoWeekHigh, 2)

        $quotesOrdered[$item.key] = [ordered]@{
            key            = $item.key
            ticker         = $item.displayTicker
            symbol         = $sym
            exchange       = $item.exchangeLabel
            currency       = [string]$meta.currency
            price          = $price
            prevClose      = $prevClose
            changeAbs      = $changeAbs
            changePct      = $changePct
            quoteEpoch     = $quoteEpoch
            quoteTimeCET   = $quoteTimeCET
            quoteTimeLocal = $quoteTimeLocal
            quoteHourLocal = $quoteHourLocal
            sessionCode    = $sessionCode
            sessionStatus  = $sessionStatus
            week52Low      = $w52Low
            week52High     = $w52High
            basePrice      = $item.basePrice
            baseDate       = $item.baseDate
            baseLabel      = $item.baseLabel
            vsBasePct      = $vsBasePct
        }
        Write-Output ("FETCHED {0,-9} | {1,10} | {2} | {3} | {4}" -f $sym, (Format-Money -Value $price -Currency $item.currency), (Format-SignedPct -Value $changePct), $quoteTimeCET, $sessionStatus)
    }

    $payload = [ordered]@{
        fetchedAtEpoch = $nowEpoch
        fetchedAtCET   = $fetchedAtCET
        source         = 'Yahoo Finance (v8/finance/chart)'
        quotes         = $quotesOrdered
    }
    $jsonText = $payload | ConvertTo-Json -Depth 6
    [System.IO.File]::WriteAllText($PricesJsonPath, $jsonText, $utf8NoBom)
    Write-Output "WROTE $PricesJsonPath ($fetchedAtCET)"
}

if ($SkipHtmlSync) {
    exit 0
}

if (-not (Test-Path $PricesJsonPath)) {
    throw "Missing $PricesJsonPath"
}

$priceData = ([System.IO.File]::ReadAllText($PricesJsonPath, $utf8NoBom)) | ConvertFrom-Json
$fetchedAtCET = [string]$priceData.fetchedAtCET

# 1. Update Hub page embedded snapshot + synced timestamp + static card fallbacks
if (Test-Path $HubHtmlPath) {
    $hubHtml = [System.IO.File]::ReadAllText($HubHtmlPath, $utf8NoBom)
    $compactJson = ($priceData | ConvertTo-Json -Depth 6 -Compress).Replace('</', '<\/')

    $snapshotBlock = "<script id=`"price-snapshot-data`" type=`"application/json`">$compactJson</script>"
    $updatedSnap = Replace-MarkedBlock -Content $hubHtml -StartMarker '<script id="price-snapshot-data" type="application/json">' -EndMarker '</script>' -NewBlock $snapshotBlock
    if ($null -ne $updatedSnap) {
        $hubHtml = $updatedSnap
    }

    $hubSyncBlock = "<!-- HUB_SYNC_TIME_START --><span id=`"hub-price-synced-at`">Cập nhật giá gần nhất: $(Escape-Html $fetchedAtCET)</span><!-- HUB_SYNC_TIME_END -->"
    $updatedHubSync = Replace-MarkedBlock -Content $hubHtml -StartMarker '<!-- HUB_SYNC_TIME_START -->' -EndMarker '<!-- HUB_SYNC_TIME_END -->' -NewBlock $hubSyncBlock
    if ($null -ne $updatedHubSync) {
        $hubHtml = $updatedHubSync
    }

    $hubTopChipBlock = "<!-- HUB_TOP_CHIP_START --><span class=`"chip`" id=`"hub-top-date-chip`">Cập nhật giá: $(Escape-Html $fetchedAtCET)</span><!-- HUB_TOP_CHIP_END -->"
    $updatedTopChip = Replace-MarkedBlock -Content $hubHtml -StartMarker '<!-- HUB_TOP_CHIP_START -->' -EndMarker '<!-- HUB_TOP_CHIP_END -->' -NewBlock $hubTopChipBlock
    if ($null -ne $updatedTopChip) {
        $hubHtml = $updatedTopChip
    }

    foreach ($item in $StockRegistry) {
        if ($null -eq $item.slug) { continue }
        $k = $item.key
        $q = $priceData.quotes.$k
        if ($null -eq $q) { continue }

        $pxStr = Format-Money -Value ([double]$q.price) -Currency $q.currency
        $chgAbsStr = Format-Money -Value ([double]$q.changeAbs) -Currency $q.currency -Signed
        $chgPctStr = Format-SignedPct -Value ([double]$q.changePct)
        $chgCls = if ([double]$q.changePct -ge 0) { 'pos' } else { 'neg' }
        $dotCls = if ($q.sessionCode -eq 'REGULAR') { 'live' } else { 'closed' }

        $w52LowStr = Format-Money -Value ([double]$q.week52Low) -Currency $q.currency
        $w52HighStr = Format-Money -Value ([double]$q.week52High) -Currency $q.currency
        $basePxStr = Format-Money -Value ([double]$q.basePrice) -Currency $q.currency
        $vsBaseStr = Format-SignedPct -Value ([double]$q.vsBasePct) -Decimals 1

        if ($q.exchange -eq 'Nasdaq Stockholm') {
            $timeDetail = "$($q.quoteTimeCET) · $($q.sessionStatus) Stockholm"
        } else {
            $timeDetail = "$($q.quoteTimeCET) ($($q.quoteHourLocal) · $($q.sessionStatus) $($q.exchange))"
        }

        $priceBoxInner = @(
            "<!-- PRICE_BOX_${k}_START -->"
            "<div class=`"price-box`">"
            "  <div class=`"price-main-row`"><span class=`"price-val`">$pxStr</span><span class=`"price-chg $chgCls`">$chgPctStr ($chgAbsStr)</span></div>"
            "  <div class=`"price-time`"><span class=`"status-dot $dotCls`"></span><span>$(Escape-Html $timeDetail)</span></div>"
            "  <div class=`"price-sub`">52W: $w52LowStr - $w52HighStr · Nền $($q.baseLabel): $basePxStr ($vsBaseStr)</div>"
            "</div>"
            "<!-- PRICE_BOX_${k}_END -->"
        ) -join "`n"

        $updatedBox = Replace-MarkedBlock -Content $hubHtml -StartMarker "<!-- PRICE_BOX_${k}_START -->" -EndMarker "<!-- PRICE_BOX_${k}_END -->" -NewBlock $priceBoxInner
        if ($null -ne $updatedBox) {
            $hubHtml = $updatedBox
        }

        if ($k -eq 'goog' -and $null -ne $priceData.quotes.googl) {
            $qg = $priceData.quotes.googl
            $glPx = Format-Money -Value ([double]$qg.price) -Currency $qg.currency
            $glChg = Format-SignedPct -Value ([double]$qg.changePct)
            $glBlock = "<!-- GOOGL_CELL_START --><div class=`"metric-v`" data-googl-val>$glPx ($glChg)</div><!-- GOOGL_CELL_END -->"
            $updatedGl = Replace-MarkedBlock -Content $hubHtml -StartMarker '<!-- GOOGL_CELL_START -->' -EndMarker '<!-- GOOGL_CELL_END -->' -NewBlock $glBlock
            if ($null -ne $updatedGl) {
                $hubHtml = $updatedGl
            }
        }

        if ($k -eq 'abb' -and $null -ne $priceData.quotes.abbn) {
            $qa = $priceData.quotes.abbn
            $abPx = Format-Money -Value ([double]$qa.price) -Currency $qa.currency
            $abChg = Format-SignedPct -Value ([double]$qa.changePct)
            $abBlock = "<!-- ABBN_CELL_START --><div class=`"metric-v`" data-abbn-val>$abPx ($abChg)</div><!-- ABBN_CELL_END -->"
            $updatedAb = Replace-MarkedBlock -Content $hubHtml -StartMarker '<!-- ABBN_CELL_START -->' -EndMarker '<!-- ABBN_CELL_END -->' -NewBlock $abBlock
            if ($null -ne $updatedAb) {
                $hubHtml = $updatedAb
            }
        }
    }

    [System.IO.File]::WriteAllText($HubHtmlPath, $hubHtml, $utf8NoBom)
    Write-Output "SYNCED HUB $HubHtmlPath"
}

# 2. Inject / update MARKET_PRICE_CSS, MARKET_PRICE_BAR, and MARKET_PRICE_JS across all 9 standalone *-web reports and repo copies
$mpbCss = @'
<!-- MARKET_PRICE_CSS_START -->
    .market-price-bar {
      margin: 14px 0 12px;
      padding: 12px 14px;
      background: var(--bg-subtle);
      border: 1px solid var(--border);
      border-radius: 12px;
    }
    .mpb-grid {
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      gap: 10px;
    }
    @media (max-width: 900px) {
      .mpb-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    }
    @media (max-width: 560px) {
      .mpb-grid { grid-template-columns: 1fr; }
    }
    .mpb-cell {
      background: var(--bg-card);
      border: 1px solid var(--border);
      border-radius: 9px;
      padding: 10px 12px;
    }
    .mpb-k {
      font-size: 11px;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.03em;
      color: var(--muted);
    }
    .mpb-v {
      font-size: 16.5px;
      font-weight: 800;
      color: var(--fg);
      margin: 4px 0 2px;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 6px;
      font-variant-numeric: tabular-nums;
    }
    .mpb-sub {
      font-size: 12px;
      color: var(--muted);
      line-height: 1.45;
    }
    .mpb-pill {
      display: inline-flex;
      align-items: center;
      gap: 4px;
      padding: 2px 7px;
      border-radius: 999px;
      font-size: 11.5px;
      font-weight: 700;
      font-variant-numeric: tabular-nums;
    }
    .mpb-pill.pos {
      background: var(--success-soft, rgba(5, 150, 105, 0.12));
      color: var(--success, #059669);
    }
    .mpb-pill.neg {
      background: var(--error-soft, rgba(220, 38, 38, 0.12));
      color: var(--error, #dc2626);
    }
    .mpb-dot {
      display: inline-block;
      width: 7px;
      height: 7px;
      border-radius: 999px;
      background: var(--muted);
      flex-shrink: 0;
    }
    .mpb-dot.live {
      background: var(--success, #10b981);
      box-shadow: 0 0 0 3px var(--success-soft, rgba(16, 185, 129, 0.18));
    }
<!-- MARKET_PRICE_CSS_END -->
'@

foreach ($item in $StockRegistry) {
    if ($null -eq $item.slug) { continue }
    $k = $item.key
    $slug = $item.slug
    $q = $priceData.quotes.$k
    if ($null -eq $q) { continue }

    $standalonePath = Join-Path (Join-Path $ScratchRoot $item.dir) 'index.html'
    $repoSlugPath = Join-Path (Join-Path $RepoRoot $slug) 'index.html'
    if (-not (Test-Path $standalonePath)) {
        throw "Missing standalone file: $standalonePath"
    }

    $html = [System.IO.File]::ReadAllText($standalonePath, $utf8NoBom)

    # Ensure CSS block
    $updatedCss = Replace-MarkedBlock -Content $html -StartMarker '<!-- MARKET_PRICE_CSS_START -->' -EndMarker '<!-- MARKET_PRICE_CSS_END -->' -NewBlock $mpbCss
    if ($null -ne $updatedCss) {
        $html = $updatedCss
    } else {
        $styleIdx = $html.IndexOf('</style>')
        if ($styleIdx -lt 0) { throw "Missing </style> in $standalonePath" }
        $html = $html.Substring(0, $styleIdx) + "`n$mpbCss`n" + $html.Substring($styleIdx)
    }

    $pxStr = Format-Money -Value ([double]$q.price) -Currency $q.currency
    $chgAbsStr = Format-Money -Value ([double]$q.changeAbs) -Currency $q.currency -Signed
    $chgPctStr = Format-SignedPct -Value ([double]$q.changePct)
    $chgCls = if ([double]$q.changePct -ge 0) { 'pos' } else { 'neg' }
    $dotCls = if ($q.sessionCode -eq 'REGULAR') { 'live' } else { '' }
    $prevStr = Format-Money -Value ([double]$q.prevClose) -Currency $q.currency
    $w52LowStr = Format-Money -Value ([double]$q.week52Low) -Currency $q.currency
    $w52HighStr = Format-Money -Value ([double]$q.week52High) -Currency $q.currency
    $basePxStr = Format-Money -Value ([double]$q.basePrice) -Currency $q.currency
    $vsBaseStr = Format-SignedPct -Value ([double]$q.vsBasePct) -Decimals 1

    if ($q.exchange -eq 'Nasdaq Stockholm') {
        $sessionLine = "$($q.sessionStatus) $($q.exchange)"
    } else {
        $sessionLine = "$($q.quoteHourLocal) · $($q.sessionStatus) $($q.exchange)"
    }

    $cell1Sub = "Đóng cửa phiên trước: $prevStr"
    if ($k -eq 'goog' -and $null -ne $priceData.quotes.googl) {
        $qg = $priceData.quotes.googl
        $glPx = Format-Money -Value ([double]$qg.price) -Currency $qg.currency
        $glChg = Format-SignedPct -Value ([double]$qg.changePct)
        $cell1Sub = "GOOGL: $glPx ($glChg) · Trước: $prevStr"
    }
    if ($k -eq 'abb' -and $null -ne $priceData.quotes.abbn) {
        $qa = $priceData.quotes.abbn
        $abPx = Format-Money -Value ([double]$qa.price) -Currency $qa.currency
        $abChg = Format-SignedPct -Value ([double]$qa.changePct)
        $cell1Sub = "ABBN (SIX): $abPx ($abChg) · Trước: $prevStr"
    }

    $mpbHtml = @(
        "<!-- MARKET_PRICE_BAR_START -->"
        "<div class=`"market-price-bar`" id=`"market-price-bar`" data-price-key=`"$k`">"
        "  <div class=`"mpb-grid`">"
        "    <div class=`"mpb-cell`">"
        "      <div class=`"mpb-k`">Thị giá mới nhất ($(Escape-Html $q.exchange): $(Escape-Html $q.ticker))</div>"
        "      <div class=`"mpb-v`"><span id=`"mpb-price`">$pxStr</span><span id=`"mpb-chg`" class=`"mpb-pill $chgCls`">$chgAbsStr / $chgPctStr</span></div>"
        "      <div class=`"mpb-sub`" id=`"mpb-prev`">$(Escape-Html $cell1Sub)</div>"
        "    </div>"
        "    <div class=`"mpb-cell`">"
        "      <div class=`"mpb-k`">Ngày &amp; Giờ chốt giá</div>"
        "      <div class=`"mpb-v`"><span class=`"mpb-dot $dotCls`" id=`"mpb-dot`"></span><span id=`"mpb-time-cet`">$(Escape-Html $q.quoteTimeCET)</span></div>"
        "      <div class=`"mpb-sub`" id=`"mpb-session`">$(Escape-Html $sessionLine)</div>"
        "    </div>"
        "    <div class=`"mpb-cell`">"
        "      <div class=`"mpb-k`">Biên độ 52 tuần &amp; Đồng bộ</div>"
        "      <div class=`"mpb-v`" id=`"mpb-52w`">$w52LowStr - $w52HighStr</div>"
        "      <div class=`"mpb-sub`" id=`"mpb-sync`">Đồng bộ: $(Escape-Html $fetchedAtCET) · $(Escape-Html $priceData.source)</div>"
        "    </div>"
        "    <div class=`"mpb-cell`">"
        "      <div class=`"mpb-k`">Mốc giá nền lập BCTC</div>"
        "      <div class=`"mpb-v`" id=`"mpb-base`">$basePxStr ($($q.baseDate))</div>"
        "      <div class=`"mpb-sub`" id=`"mpb-vs-base`">Biến động từ ngày lập: $vsBaseStr (bảng định giá neo giá nền)</div>"
        "    </div>"
        "  </div>"
        "</div>"
        "<!-- MARKET_PRICE_BAR_END -->"
    ) -join "`n"

    $updatedBar = Replace-MarkedBlock -Content $html -StartMarker '<!-- MARKET_PRICE_BAR_START -->' -EndMarker '<!-- MARKET_PRICE_BAR_END -->' -NewBlock $mpbHtml
    if ($null -ne $updatedBar) {
        $html = $updatedBar
    } else {
        $chipsIdx = $html.IndexOf('<div class="kpi-chips">')
        if ($chipsIdx -lt 0) {
            $chipsIdx = $html.IndexOf('<div class="meta-chips">')
        }
        if ($chipsIdx -lt 0) {
            throw "Missing kpi-chips or meta-chips in $standalonePath"
        }
        $html = $html.Substring(0, $chipsIdx) + "$mpbHtml`n" + $html.Substring($chipsIdx)
    }

    # Build JS hydration block (offline fallback embedded + HTTP ../data/prices.json refresh)
    $fallbackObj = [ordered]@{
        key = $k
        fetchedAtCET = $fetchedAtCET
        source = [string]$priceData.source
        quote = $q
        googl = if ($k -eq 'goog') { $priceData.quotes.googl } else { $null }
        abbn  = if ($k -eq 'abb')  { $priceData.quotes.abbn  } else { $null }
    }
    $fallbackJson = ($fallbackObj | ConvertTo-Json -Depth 6 -Compress).Replace('</', '<\/')

    $mpbJs = @(
        "<!-- MARKET_PRICE_JS_START -->"
        "<script>"
        "(function () {"
        "  var fallback = $fallbackJson;"
        "  function fmtVi(num, dec) {"
        "    return Number(num).toLocaleString('vi-VN', { minimumFractionDigits: dec, maximumFractionDigits: dec });"
        "  }"
        "  function fmtMoney(val, cur, signed) {"
        "    var n = Number(val);"
        "    var absStr = fmtVi(Math.abs(n), 2);"
        "    var sign = '';"
        "    if (signed) { sign = n > 0 ? '+' : (n < 0 ? '-' : ''); } else if (n < 0) { sign = '-'; }"
        "    return cur === 'USD' ? (sign + '$' + absStr) : (sign + absStr + ' ' + cur);"
        "  }"
        "  function fmtPct(val, dec) {"
        "    var n = Number(val);"
        "    var absStr = fmtVi(Math.abs(n), dec);"
        "    return (n > 0 ? '+' : (n < 0 ? '-' : '')) + absStr + '%';"
        "  }"
        "  function applyQuote(q, fetchedAt, source, googlQ, abbnQ) {"
        "    if (!q) return;"
        "    var elPrice = document.getElementById('mpb-price');"
        "    var elChg = document.getElementById('mpb-chg');"
        "    var elPrev = document.getElementById('mpb-prev');"
        "    var elDot = document.getElementById('mpb-dot');"
        "    var elTime = document.getElementById('mpb-time-cet');"
        "    var elSess = document.getElementById('mpb-session');"
        "    var el52w = document.getElementById('mpb-52w');"
        "    var elSync = document.getElementById('mpb-sync');"
        "    var elBase = document.getElementById('mpb-base');"
        "    var elVsBase = document.getElementById('mpb-vs-base');"
        "    if (elPrice) elPrice.textContent = fmtMoney(q.price, q.currency, false);"
        "    if (elChg) {"
        "      elChg.textContent = fmtMoney(q.changeAbs, q.currency, true) + ' / ' + fmtPct(q.changePct, 2);"
        "      elChg.className = 'mpb-pill ' + (Number(q.changePct) >= 0 ? 'pos' : 'neg');"
        "    }"
        "    if (elPrev) {"
        "      var prevStr = fmtMoney(q.prevClose, q.currency, false);"
        "      if (q.key === 'goog' && googlQ) {"
        "        elPrev.textContent = 'GOOGL: ' + fmtMoney(googlQ.price, googlQ.currency, false) + ' (' + fmtPct(googlQ.changePct, 2) + ') · Trước: ' + prevStr;"
        "      } else if (q.key === 'abb' && abbnQ) {"
        "        elPrev.textContent = 'ABBN (SIX): ' + fmtMoney(abbnQ.price, abbnQ.currency, false) + ' (' + fmtPct(abbnQ.changePct, 2) + ') · Trước: ' + prevStr;"
        "      } else {"
        "        elPrev.textContent = 'Đóng cửa phiên trước: ' + prevStr;"
        "      }"
        "    }"
        "    if (elDot) {"
        "      elDot.className = 'mpb-dot' + (q.sessionCode === 'REGULAR' ? ' live' : '');"
        "    }"
        "    if (elTime) elTime.textContent = q.quoteTimeCET;"
        "    if (elSess) {"
        "      elSess.textContent = q.exchange === 'Nasdaq Stockholm' ? (q.sessionStatus + ' ' + q.exchange) : (q.quoteHourLocal + ' · ' + q.sessionStatus + ' ' + q.exchange);"
        "    }"
        "    if (el52w) el52w.textContent = fmtMoney(q.week52Low, q.currency, false) + ' - ' + fmtMoney(q.week52High, q.currency, false);"
        "    if (elSync) elSync.textContent = 'Đồng bộ: ' + fetchedAt + ' · ' + (source || 'Yahoo Finance');"
        "    if (elBase) elBase.textContent = fmtMoney(q.basePrice, q.currency, false) + ' (' + q.baseDate + ')';"
        "    if (elVsBase) elVsBase.textContent = 'Biến động từ ngày lập: ' + fmtPct(q.vsBasePct, 1) + ' (bảng định giá neo giá nền)';"
        "  }"
        "  applyQuote(fallback.quote, fallback.fetchedAtCET, fallback.source, fallback.googl, fallback.abbn);"
        "  if (window.location.protocol === 'http:' || window.location.protocol === 'https:') {"
        "    fetch('../data/prices.json?t=' + Date.now(), { cache: 'no-store' })"
        "      .then(function (res) { return res.ok ? res.json() : null; })"
        "      .then(function (data) {"
        "        if (data && data.quotes && data.quotes[fallback.key]) {"
        "          applyQuote(data.quotes[fallback.key], data.fetchedAtCET, data.source, data.quotes.googl || null, data.quotes.abbn || null);"
        "        }"
        "      })"
        "      .catch(function () {});"
        "  }"
        "})();"
        "</script>"
        "<!-- MARKET_PRICE_JS_END -->"
    ) -join "`n"

    $updatedJs = Replace-MarkedBlock -Content $html -StartMarker '<!-- MARKET_PRICE_JS_START -->' -EndMarker '<!-- MARKET_PRICE_JS_END -->' -NewBlock $mpbJs
    if ($null -ne $updatedJs) {
        $html = $updatedJs
    } else {
        $bodyIdx = $html.LastIndexOf('</body>')
        if ($bodyIdx -lt 0) { throw "Missing </body> in $standalonePath" }
        $html = $html.Substring(0, $bodyIdx) + "`n$mpbJs`n" + $html.Substring($bodyIdx)
    }

    # Write standalone file (must NOT have hub-back-link)
    [System.IO.File]::WriteAllText($standalonePath, $html, $utf8NoBom)

    # Ensure repo slug directory exists before writing repo copy
    $repoSlugDir = Split-Path -Parent $repoSlugPath
    if (-not (Test-Path $repoSlugDir)) {
        New-Item -ItemType Directory -Path $repoSlugDir -Force | Out-Null
    }

    # Write GitHub Pages repo copy (must preserve #hub-back-link before </body>)
    $backLinkSnippet = "<style>@media print{#hub-back-link{display:none!important;}}</style>`n<a id=`"hub-back-link`" href=`"../index.html`" style=`"position:fixed;bottom:16px;left:16px;z-index:999;padding:8px 14px;border-radius:999px;background:#0f172a;color:#f8fafc;border:1px solid #334155;font:600 12.5px/1 system-ui,sans-serif;text-decoration:none;box-shadow:0 4px 12px rgba(0,0,0,0.22);`">&lt;- Thu vien Co phieu</a>"
    $repoBodyIdx = $html.LastIndexOf('</body>')
    $repoHtml = $html.Substring(0, $repoBodyIdx) + "`n$backLinkSnippet`n" + $html.Substring($repoBodyIdx)
    [System.IO.File]::WriteAllText($repoSlugPath, $repoHtml, $utf8NoBom)
    Write-Output "UPDATED $slug (standalone + repo)"
}
