<?php
/*
 * BAM Core MCP-Server
 * Copyright (c) 2026 Dr. Holger Reibold / Brain-Media.de
 * Code: AGPLv3, Daten: CC BY-SA 4.0
 * Quelle: https://github.com/BrainMediaDe/brain-media-audit-model
 *
 * Schreibgeschützter MCP-Server für den Kanon von BAM Core.
 * Transport: Streamable HTTP, zustandslos, Antworten als JSON (kein SSE).
 * Endpunkt: https://bam.brain-media.de/mcp
 */

declare(strict_types=1);

const SERVER_NAME    = 'bam-core';
const SERVER_TITLE   = 'BAM Core (Brain-Media Audit Model)';
const SERVER_VERSION = '1.1.1';
const BASE_URL       = 'https://bam.brain-media.de';
const PROTOCOLS      = ['2025-11-25', '2025-06-18', '2025-03-26', '2024-11-05']; // Legacy: mit initialize
const MODERN         = ['2026-07-28'];                                      // Modern: Version je Anfrage in _meta
const MAX_BODY       = 65536;

/* ------------------------------------------------------------------ */
/* HTTP                                                                */
/* ------------------------------------------------------------------ */

header('Access-Control-Allow-Origin: *');
header('Access-Control-Allow-Methods: POST, GET, OPTIONS');
header('Access-Control-Allow-Headers: Content-Type, Accept, Mcp-Session-Id, Mcp-Protocol-Version, Mcp-Method, Mcp-Name, Authorization');
header('Access-Control-Expose-Headers: Mcp-Session-Id');
header('X-Content-Type-Options: nosniff');

$method = $_SERVER['REQUEST_METHOD'] ?? 'GET';

if ($method === 'OPTIONS') {
    http_response_code(204);
    exit;
}

if ($method === 'GET') {
    $accept = $_SERVER['HTTP_ACCEPT'] ?? '';
    // Laut MCP-Spezifikation liefert ein GET entweder einen SSE-Stream oder 405.
    // Die Infoseite gibt es nur für Browser (Accept enthält text/html).
    if (stripos($accept, 'text/html') === false) {
        // Kein serverseitiger Stream: zustandsloser Server.
        http_response_code(405);
        header('Allow: POST, OPTIONS');
        exit;
    }
    header('Content-Type: text/plain; charset=utf-8');
    echo "BAM Core MCP-Server " . SERVER_VERSION . "\n"
       . "Endpunkt für MCP-Clients (Streamable HTTP): " . BASE_URL . "/mcp\n"
       . "Schreibgeschützt, ohne Anmeldung. Modellversion " . latestVersion() . ".\n"
       . "Doku: " . BASE_URL . "/mcp/README.md\n";
    exit;
}

if ($method !== 'POST') {
    http_response_code(405);
    header('Allow: POST, GET, OPTIONS');
    exit;
}

$raw = file_get_contents('php://input', false, null, 0, MAX_BODY + 1);
if ($raw === false || strlen($raw) > MAX_BODY) {
    reply(rpcError(null, -32600, 'Anfrage zu groß'), 413);
}
$msg = json_decode($raw, true);
if (!is_array($msg)) {
    reply(rpcError(null, -32700, 'Ungültiges JSON'), 400);
}

// Moderne Anfrage (ab 2026-07-28): Version steht in params._meta, kein initialize.
$metaKey = 'io.modelcontextprotocol/protocolVersion';
$hdrVer  = $_SERVER['HTTP_MCP_PROTOCOL_VERSION'] ?? null;
$isList  = array_is_list($msg) && $msg !== [];
$bodyVer = (!$isList && isset($msg['params']['_meta'][$metaKey]) && is_string($msg['params']['_meta'][$metaKey]))
    ? $msg['params']['_meta'][$metaKey] : null;
if (!$isList && ($bodyVer !== null || ($hdrVer !== null && strcmp($hdrVer, '2026') > 0))) {
    [$status, $payload] = handleModern($msg, $bodyVer, $hdrVer);
    if ($payload === null) {
        http_response_code(202);
        exit;
    }
    reply($payload, $status);
}

// Legacy: einzelne Nachricht oder (ältere Clients) ein Stapel.
$isBatch = array_is_list($msg) && $msg !== [];
$batch   = $isBatch ? $msg : [$msg];
$out     = [];
foreach ($batch as $m) {
    $r = handle(is_array($m) ? $m : []);
    if ($r !== null) {
        $out[] = $r;
    }
}
if ($out === []) {
    // Nur Benachrichtigungen oder Antworten: 202 ohne Inhalt.
    http_response_code(202);
    exit;
}
reply($isBatch ? $out : $out[0]);

/* ------------------------------------------------------------------ */
/* JSON-RPC                                                            */
/* ------------------------------------------------------------------ */

function reply(array $payload, int $status = 200): never
{
    http_response_code($status);
    header('Content-Type: application/json; charset=utf-8');
    echo json_encode($payload, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES);
    exit;
}

function rpcResult($id, $result): array
{
    return ['jsonrpc' => '2.0', 'id' => $id, 'result' => $result];
}

function rpcError($id, int $code, string $message): array
{
    return ['jsonrpc' => '2.0', 'id' => $id, 'error' => ['code' => $code, 'message' => $message]];
}

function handle(array $m): ?array
{
    $hasId  = array_key_exists('id', $m);
    $id     = $m['id'] ?? null;
    $method = $m['method'] ?? null;

    if (!is_string($method)) {
        // Antwort eines Clients oder kaputte Nachricht.
        return $hasId && !isset($m['result']) && !isset($m['error'])
            ? rpcError($id, -32600, 'Ungültige Anfrage') : null;
    }
    if (!$hasId) {
        return null; // Benachrichtigung, etwa notifications/initialized
    }
    $params = is_array($m['params'] ?? null) ? $m['params'] : [];

    try {
        switch ($method) {
            case 'initialize':
                $wanted = (string)($params['protocolVersion'] ?? '');
                $proto  = in_array($wanted, PROTOCOLS, true) ? $wanted : PROTOCOLS[0];
                return rpcResult($id, [
                    'protocolVersion' => $proto,
                    'capabilities'    => ['tools' => ['listChanged' => false], 'resources' => ['listChanged' => false]],
                    'serverInfo'      => ['name' => SERVER_NAME, 'title' => SERVER_TITLE, 'version' => SERVER_VERSION],
                    'instructions'    => instructions(),
                ]);
            case 'ping':
                return rpcResult($id, (object)[]);
            case 'tools/list':
                return rpcResult($id, ['tools' => toolDefs()]);
            case 'tools/call':
                return rpcResult($id, callTool((string)($params['name'] ?? ''), (array)($params['arguments'] ?? [])));
            case 'resources/list':
                return rpcResult($id, ['resources' => [[
                    'uri' => BASE_URL . '/mcp/data/bam-' . latestVersion() . '.json',
                    'name' => 'bam-core-' . latestVersion(),
                    'title' => 'BAM Core ' . latestVersion() . ', vollständiger Kanon',
                    'description' => 'Das vollständige Datenmodell als JSON (CC BY-SA 4.0).',
                    'mimeType' => 'application/json',
                ]]]);
            case 'resources/templates/list':
                return rpcResult($id, ['resourceTemplates' => []]);
            case 'resources/read':
                $uri = (string)($params['uri'] ?? '');
                if ($uri !== BASE_URL . '/mcp/data/bam-' . latestVersion() . '.json') {
                    return rpcError($id, -32002, 'Ressource nicht gefunden');
                }
                return rpcResult($id, ['contents' => [[
                    'uri' => $uri, 'mimeType' => 'application/json',
                    'text' => file_get_contents(__DIR__ . '/data/bam-' . latestVersion() . '.json'),
                ]]]);
            case 'prompts/list':
                return rpcResult($id, ['prompts' => []]);
            default:
                return rpcError($id, -32601, 'Methode nicht unterstützt: ' . $method);
        }
    } catch (Throwable $e) {
        return rpcError($id, -32603, 'Interner Fehler');
    }
}

/* ------------------------------------------------------------------ */
/* Moderne Protokollversion (2026-07-28)                               */
/* ------------------------------------------------------------------ */

function decodeHeader(?string $v): ?string
{
    if ($v !== null && preg_match('/^=\?base64\?(.*)\?=$/', $v, $mm)) {
        $d = base64_decode($mm[1], true);
        return $d === false ? null : $d;
    }
    return $v;
}

function handleModern(array $m, ?string $bodyVer, ?string $hdrVer): array
{
    $id     = $m['id'] ?? null;
    $method = $m['method'] ?? null;
    $params = is_array($m['params'] ?? null) ? $m['params'] : [];
    $hasId  = array_key_exists('id', $m);

    if (!is_string($method)) {
        return [400, rpcError($id, -32600, 'Ungültige Anfrage')];
    }
    if (!$hasId) {
        return [202, null]; // Benachrichtigung
    }
    // Kopfzeilen und Inhalt müssen übereinstimmen.
    if ($bodyVer === null || $hdrVer === null || $hdrVer !== $bodyVer) {
        return [400, rpcError($id, -32020, 'Header mismatch: MCP-Protocol-Version fehlt oder weicht von _meta ab')];
    }
    if (!in_array($bodyVer, MODERN, true)) {
        return [400, ['jsonrpc' => '2.0', 'id' => $id, 'error' => [
            'code' => -32022, 'message' => 'Unsupported protocol version',
            'data' => ['supported' => array_merge(MODERN, PROTOCOLS), 'requested' => $bodyVer]]]];
    }
    $hMethod = $_SERVER['HTTP_MCP_METHOD'] ?? null;
    if ($hMethod !== $method) {
        return [400, rpcError($id, -32020, 'Header mismatch: Mcp-Method fehlt oder weicht vom Inhalt ab')];
    }
    if (in_array($method, ['tools/call', 'resources/read', 'prompts/get'], true)) {
        $want = (string)($params['name'] ?? $params['uri'] ?? '');
        if (decodeHeader($_SERVER['HTTP_MCP_NAME'] ?? null) !== $want) {
            return [400, rpcError($id, -32020, 'Header mismatch: Mcp-Name fehlt oder weicht vom Inhalt ab')];
        }
    }
    $done  = fn(array $r) => [200, rpcResult($id, ['resultType' => 'complete'] + $r)];
    $cache = ['ttlMs' => 3600000, 'cacheScope' => 'public']; // Listen ändern sich nur mit neuer Modellversion
    try {
        switch ($method) {
            case 'server/discover':
                return $done([
                    'supportedVersions' => array_merge(MODERN, PROTOCOLS),
                    'capabilities' => ['tools' => (object)[], 'resources' => (object)[]],
                    '_meta' => ['io.modelcontextprotocol/serverInfo' => ['name' => SERVER_NAME, 'title' => SERVER_TITLE, 'version' => SERVER_VERSION]],
                    'instructions' => instructions(),
                    'ttlMs' => 3600000,
                    'cacheScope' => 'public',
                ]);
            case 'ping':
                return $done([]);
            case 'tools/list':
                return $done(['tools' => toolDefs()] + $cache);
            case 'tools/call':
                return $done(callTool((string)($params['name'] ?? ''), (array)($params['arguments'] ?? [])));
            case 'resources/list':
            case 'resources/templates/list':
            case 'resources/read':
            case 'prompts/list':
                $r = handle(['jsonrpc' => '2.0', 'id' => $id, 'method' => $method, 'params' => $params]);
                if (isset($r['error'])) {
                    return [404, $r];
                }
                return $done($r['result'] + ($method === 'resources/read' ? [] : $cache));
            default:
                return [404, rpcError($id, -32601, 'Method not found: ' . $method)];
        }
    } catch (Throwable $e) {
        return [500, rpcError($id, -32603, 'Interner Fehler')];
    }
}

function instructions(): string
{
    return 'BAM Core ist ein offenes Compliance-Datenmodell für NIS-2, DORA, CRA, EU AI Act und DSGVO. '
         . 'Jede Anforderung hat eine stabile BAM-ID (zum Beispiel NIS2-023-MELDUNG) mit Anforderungstext, Prüffrage, '
         . 'Maßnahmen, Risiko, Control, Nachweis und ISO-27001-Zuordnung. Fristen haben eigene IDs (FRIST-...). '
         . 'Beginne mit bam_search oder bam_list, lies Details mit bam_get. Zitiere Ergebnisse als BAM:<ID>@<Version> '
         . 'und nenne die Quelle (Brain-Media Audit Model, CC BY-SA 4.0). Das Modell ist keine Rechtsberatung; '
         . 'maßgeblich ist der Rechtsakt.';
}

/* ------------------------------------------------------------------ */
/* Daten                                                               */
/* ------------------------------------------------------------------ */

function db(?string $version = null): array
{
    static $cache = [];
    $version ??= latestVersion();
    if (!isset($cache[$version])) {
        if (!preg_match('/^\d+\.\d+(\.\d+)?$/', $version)) {
            throw new InvalidArgumentException('Ungültige Version');
        }
        $f = __DIR__ . '/data/bam-' . $version . '.json';
        if (!is_file($f)) {
            throw new InvalidArgumentException('Modellversion ' . $version . ' ist nicht verfügbar. Verfügbar: ' . implode(', ', versions()));
        }
        $cache[$version] = json_decode((string)file_get_contents($f), true, 512, JSON_THROW_ON_ERROR);
    }
    return $cache[$version];
}

function latestVersion(): string
{
    // Aktuelle Version = höchste Datei in data/. Neue Version: Datei ablegen, fertig.
    $v = versions();
    return $v ? end($v) : '0.0';
}

function versions(): array
{
    $v = [];
    foreach (glob(__DIR__ . '/data/bam-*.json') ?: [] as $f) {
        if (preg_match('/bam-(\d+\.\d+(?:\.\d+)?)\.json$/', $f, $mm)) {
            $v[] = $mm[1];
        }
    }
    usort($v, 'version_compare');
    return $v;
}

function modelVersion(array $d): string
{
    return (string)($d['version'] ?? latestVersion());
}

function deadlines(array $d): array
{
    return $d['deadlines']['items'] ?? [];
}

function regMatch(string $have, ?string $want): bool
{
    if ($want === null || $want === '') {
        return true;
    }
    $n = fn($s) => strtolower(preg_replace('/[^a-z0-9]/i', '', $s));
    return $n($have) === $n($want);
}

function norm(string $s): string
{
    $s = mb_strtolower($s, 'UTF-8');
    return strtr($s, ['ä' => 'ae', 'ö' => 'oe', 'ü' => 'ue', 'ß' => 'ss', '-' => ' ', '_' => ' ', '.' => ' ']);
}

function uri(string $id): string
{
    return BASE_URL . '/id/' . rawurlencode($id) . '/';
}

function summary(array $o, string $v): array
{
    return [
        'bam_id'     => $o['bam_id'],
        'regulation' => $o['regulation'],
        'article'    => $o['article'] ?? null,
        'priority'   => $o['requirement']['priority'] ?? null,
        'requirement'=> $o['requirement']['text'] ?? null,
        'risk_score' => $o['risk']['score'] ?? null,
        'tags'       => $o['tags'] ?? [],
        'uri'        => uri($o['bam_id']),
        'citation'   => 'BAM:' . $o['bam_id'] . '@' . $v,
    ];
}

/* ------------------------------------------------------------------ */
/* Werkzeuge                                                           */
/* ------------------------------------------------------------------ */

function toolDefs(): array
{
    $ro  = ['readOnlyHint' => true, 'destructiveHint' => false, 'idempotentHint' => true, 'openWorldHint' => false];
    $reg = ['type' => 'string', 'description' => 'Rechtsakt: NIS-2, DORA, CRA, EU AI Act, DSGVO oder CROSS (rechtsaktübergreifend).'];
    $ver = ['type' => 'string', 'description' => 'Modellversion, zum Beispiel 3.0. Ohne Angabe die aktuelle.'];
    return [
        [
            'name' => 'bam_info',
            'title' => 'Über BAM Core',
            'description' => 'Modellversion, Veröffentlichungsdatum, Anzahl der Objekte und Fristen je Rechtsakt, Lizenz und Zitierweise. Gut als erster Aufruf.',
            'inputSchema' => ['type' => 'object', 'properties' => (object)[], 'additionalProperties' => false],
            'annotations' => $ro + ['title' => 'Über BAM Core'],
        ],
        [
            'name' => 'bam_search',
            'title' => 'Anforderungen suchen',
            'description' => 'Volltextsuche über BAM-Objekte und Fristen: ID, Artikel, Anforderungstext, Prüffrage, Maßnahmen, Tags und Querverweise. Liefert eine Kurzliste mit BAM-IDs. Beispiele: "Meldepflicht Sicherheitsvorfall", "Lieferkette", "Schulung Geschäftsleitung".',
            'inputSchema' => ['type' => 'object', 'properties' => [
                'query' => ['type' => 'string', 'description' => 'Suchbegriffe auf Deutsch oder als ID-Bestandteil.'],
                'regulation' => $reg,
                'limit' => ['type' => 'integer', 'minimum' => 1, 'maximum' => 30, 'default' => 10],
            ], 'required' => ['query'], 'additionalProperties' => false],
            'annotations' => $ro + ['title' => 'Anforderungen suchen'],
        ],
        [
            'name' => 'bam_get',
            'title' => 'Objekt oder Frist abrufen',
            'description' => 'Vollständiges BAM-Objekt (Anforderung, Prüffrage, Maßnahmen, Aufwand, Risiko und Bußgeldrahmen, Control, Nachweisvorlage, ISO-27001-Zuordnung) oder eine Frist (FRIST-...) mit Auslöser, Dauer, Adressat und Kette. Zu Objekten werden die zugehörigen Fristen mitgeliefert.',
            'inputSchema' => ['type' => 'object', 'properties' => [
                'id' => ['type' => 'string', 'description' => 'BAM-ID oder Frist-ID, zum Beispiel NIS2-023-MELDUNG oder FRIST-DORA-019a-ERSTMELDUNG.'],
                'version' => $ver,
            ], 'required' => ['id'], 'additionalProperties' => false],
            'annotations' => $ro + ['title' => 'Objekt oder Frist abrufen'],
        ],
        [
            'name' => 'bam_list',
            'title' => 'Anforderungen auflisten',
            'description' => 'Liste der BAM-Objekte, optional gefiltert nach Rechtsakt, Priorität oder Tag, sortiert nach Risikowert.',
            'inputSchema' => ['type' => 'object', 'properties' => [
                'regulation' => $reg,
                'priority' => ['type' => 'string', 'description' => 'Priorität der Anforderung, zum Beispiel hoch, mittel, niedrig.'],
                'tag' => ['type' => 'string', 'description' => 'Schlagwort, zum Beispiel governance, meldung, lieferkette.'],
                'version' => $ver,
            ], 'additionalProperties' => false],
            'annotations' => $ro + ['title' => 'Anforderungen auflisten'],
        ],
        [
            'name' => 'bam_crosswalk',
            'title' => 'Querverweise und ISO 27001',
            'description' => 'Findet BAM-Objekte zu einer Fundstelle in einem anderen Regelwerk, etwa "ISO 27001 5.24", "A.5.1", "DORA Art. 19" oder "CRA Art. 14". Bei ISO-27001:2022-Controls kommen Titel, Abdeckung und Anmerkung des Modells dazu.',
            'inputSchema' => ['type' => 'object', 'properties' => [
                'reference' => ['type' => 'string', 'description' => 'Fundstelle, zum Beispiel "ISO 27001 5.24" oder "DORA Art. 19".'],
            ], 'required' => ['reference'], 'additionalProperties' => false],
            'annotations' => $ro + ['title' => 'Querverweise und ISO 27001'],
        ],
        [
            'name' => 'bam_deadlines',
            'title' => 'Fristen und Meldeketten',
            'description' => 'Fristen des Kanons: Stichtage, wiederkehrende Pflichten und ereignisgesteuerte Meldefristen mit Auslöser und Dauer, dazu die Meldeketten (KETTE-...). Filter nach Rechtsakt, BAM-ID oder Kette.',
            'inputSchema' => ['type' => 'object', 'properties' => [
                'regulation' => $reg,
                'bam_id' => ['type' => 'string', 'description' => 'Nur Fristen, die zu diesem Objekt gehören.'],
                'chain_id' => ['type' => 'string', 'description' => 'Nur eine Meldekette, zum Beispiel KETTE-NIS2-023.'],
            ], 'additionalProperties' => false],
            'annotations' => $ro + ['title' => 'Fristen und Meldeketten'],
        ],
        [
            'name' => 'bam_changes',
            'title' => 'Regulatorische Änderungen',
            'description' => 'Laufende und abgeschlossene Änderungsverfahren (Regulatory Change Management) mit Status, Rechtsgrundlage, Wirksamkeit und betroffenen BAM-IDs. Unentschiedene Verfahren erzeugen bewusst keine neuen Anforderungen.',
            'inputSchema' => ['type' => 'object', 'properties' => [
                'regulation' => $reg,
                'bam_id' => ['type' => 'string', 'description' => 'Nur Änderungen, die dieses Objekt betreffen.'],
            ], 'additionalProperties' => false],
            'annotations' => $ro + ['title' => 'Regulatorische Änderungen'],
        ],
    ];
}

function callTool(string $name, array $a): array
{
    try {
        $data = match ($name) {
            'bam_info'      => toolInfo(),
            'bam_search'    => toolSearch($a),
            'bam_get'       => toolGet($a),
            'bam_list'      => toolList($a),
            'bam_crosswalk' => toolCrosswalk($a),
            'bam_deadlines' => toolDeadlines($a),
            'bam_changes'   => toolChanges($a),
            default         => throw new InvalidArgumentException('Unbekanntes Werkzeug: ' . $name),
        };
        $data['_source'] = 'Brain-Media Audit Model (BAM), Dr. Holger Reibold, brain-media.de, CC BY-SA 4.0';
        return [
            'content' => [['type' => 'text', 'text' => json_encode($data, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES | JSON_PRETTY_PRINT)]],
            'structuredContent' => $data,
            'isError' => false,
        ];
    } catch (InvalidArgumentException $e) {
        return ['content' => [['type' => 'text', 'text' => $e->getMessage()]], 'isError' => true];
    }
}

function str(array $a, string $k, bool $req = false): ?string
{
    $v = $a[$k] ?? null;
    if ($v === null || $v === '') {
        if ($req) {
            throw new InvalidArgumentException('Parameter fehlt: ' . $k);
        }
        return null;
    }
    if (!is_string($v) || mb_strlen($v) > 200) {
        throw new InvalidArgumentException('Ungültiger Parameter: ' . $k);
    }
    return trim($v);
}

function toolInfo(): array
{
    $d = db();
    $per = [];
    foreach ($d['objects'] as $o) {
        $per[$o['regulation']] = ($per[$o['regulation']] ?? 0) + 1;
    }
    return [
        'model' => 'BAM Core',
        'model_version' => modelVersion($d),
        'released' => $d['released'] ?? null,
        'available_versions' => versions(),
        'objects' => count($d['objects']),
        'objects_per_regulation' => $per,
        'deadlines' => count(deadlines($d)),
        'chains' => array_column($d['deadlines']['chains'] ?? [], 'chain_id'),
        'iso27001_2022' => [
            'controls' => $d['iso27001_2022']['total_controls'] ?? null,
            'coverage' => $d['iso27001_2022']['coverage_quote'] ?? null,
        ],
        'citation_format' => 'BAM:<ID>@<Version>, zum Beispiel BAM:NIS2-023-MELDUNG@' . modelVersion($d),
        'resolver' => BASE_URL . '/id/<ID>/',
        'license' => 'Daten CC BY-SA 4.0, Code AGPLv3',
        'repository' => 'https://github.com/BrainMediaDe/brain-media-audit-model',
        'note' => 'Ein Datenmodell, keine Rechtsberatung. Maßgeblich ist der Rechtsakt.',
    ];
}

function toolSearch(array $a): array
{
    $q   = str($a, 'query', true);
    $reg = str($a, 'regulation');
    $lim = max(1, min(30, (int)($a['limit'] ?? 10)));
    $d   = db();
    $v   = modelVersion($d);
    // Grobe Stammbildung, damit "Sicherheitsvorfall" auch "Sicherheitsvorfälle" findet.
    $terms = array_values(array_filter(preg_split('/\s+/u', norm($q)), fn($t) => mb_strlen($t) >= 2));
    $terms = array_map(fn($t) => mb_strlen($t) > 6 ? mb_substr($t, 0, mb_strlen($t) - 2) : $t, $terms);
    if ($terms === []) {
        throw new InvalidArgumentException('Suchbegriff zu kurz');
    }
    $hits = [];
    foreach ($d['objects'] as $o) {
        if (!regMatch($o['regulation'], $reg)) {
            continue;
        }
        $fields = [
            [norm($o['bam_id'] . ' ' . ($o['article'] ?? '') . ' ' . implode(' ', $o['tags'] ?? [])), 3],
            [norm($o['requirement']['text'] ?? ''), 2],
            [norm(($o['gap_check']['question'] ?? '') . ' ' . ($o['remediation']['summary'] ?? '') . ' ' . ($o['control']['measure'] ?? '')), 1.5],
            [norm(implode(' ', $o['remediation']['steps'] ?? []) . ' ' . implode(' ', $o['cross_refs'] ?? []) . ' ' . ($o['risk']['description'] ?? '') . ' ' . ($o['evidence']['type'] ?? '')), 1],
        ];
        $score = score($terms, $fields);
        if ($score > 0) {
            $hits[] = ['score' => $score, 'kind' => 'object'] + summary($o, $v);
        }
    }
    foreach (deadlines($d) as $f) {
        if (!regMatch($f['regulation'] ?? '', $reg)) {
            continue;
        }
        $fields = [
            [norm($f['deadline_id'] . ' ' . ($f['article'] ?? '') . ' ' . ($f['national_basis'] ?? '')), 3],
            [norm(($f['title'] ?? '') . ' ' . ($f['obligation'] ?? '')), 2],
            [norm(($f['description'] ?? '') . ' ' . ($f['recipient'] ?? '')), 1],
        ];
        $score = score($terms, $fields);
        if ($score > 0) {
            $hits[] = ['score' => $score, 'kind' => 'deadline', 'deadline_id' => $f['deadline_id'],
                'regulation' => $f['regulation'] ?? null, 'title' => $f['title'] ?? null,
                'type' => $f['type'] ?? null, 'uri' => uri($f['deadline_id']),
                'citation' => 'BAM:' . $f['deadline_id'] . '@' . $v];
        }
    }
    usort($hits, fn($x, $y) => $y['score'] <=> $x['score']);
    $hits = array_slice($hits, 0, $lim);
    foreach ($hits as &$h) {
        $h['score'] = round($h['score'], 2);
    }
    return ['query' => $q, 'model_version' => $v, 'count' => count($hits), 'results' => $hits,
        'hint' => $hits === [] ? 'Keine Treffer. Andere Begriffe versuchen oder bam_list nutzen.' : 'Details mit bam_get.'];
}

function score(array $terms, array $fields): float
{
    $s = 0.0;
    $matched = 0;
    foreach ($terms as $t) {
        $hit = false;
        foreach ($fields as [$text, $w]) {
            if ($text !== '' && str_contains($text, $t)) {
                $s += $w;
                $hit = true;
            }
        }
        $matched += $hit ? 1 : 0;
    }
    // Treffer auf alle Begriffe deutlich bevorzugen.
    return $matched === 0 ? 0.0 : $s * ($matched / count($terms)) ** 2;
}

function toolGet(array $a): array
{
    $id = strtoupper(str($a, 'id', true));
    $id = preg_replace('/^BAM:/', '', $id);
    $id = preg_replace('/@.*$/', '', $id);
    $d  = db(str($a, 'version'));
    $v  = modelVersion($d);
    foreach ($d['objects'] as $o) {
        if (strtoupper($o['bam_id']) === $id) {
            $rel = array_values(array_filter(deadlines($d), fn($f) => in_array($o['bam_id'], $f['applies_to'] ?? [], true)));
            return ['kind' => 'object', 'model_version' => $v, 'uri' => uri($o['bam_id']),
                'citation' => 'BAM:' . $o['bam_id'] . '@' . $v, 'object' => $o,
                'deadlines' => array_map(fn($f) => ['deadline_id' => $f['deadline_id'], 'title' => $f['title'] ?? null,
                    'type' => $f['type'] ?? null, 'uri' => uri($f['deadline_id'])], $rel)];
        }
    }
    foreach (deadlines($d) as $f) {
        if (strtoupper($f['deadline_id']) === $id) {
            $chain = null;
            foreach ($d['deadlines']['chains'] ?? [] as $c) {
                if (($c['chain_id'] ?? '') === ($f['chain_id'] ?? '')) {
                    $chain = $c;
                }
            }
            $ev = $f['trigger']['event'] ?? null;
            return ['kind' => 'deadline', 'model_version' => $v, 'uri' => uri($f['deadline_id']),
                'citation' => 'BAM:' . $f['deadline_id'] . '@' . $v, 'deadline' => $f,
                'trigger_event' => $ev ? ($d['deadlines']['events'][$ev] ?? null) : null, 'chain' => $chain];
        }
    }
    foreach ($d['deadlines']['chains'] ?? [] as $c) {
        if (strtoupper($c['chain_id']) === $id) {
            return ['kind' => 'chain', 'model_version' => $v, 'chain' => $c];
        }
    }
    // Vorschläge für Tippfehler
    $all = array_merge(array_column($d['objects'], 'bam_id'), array_column(deadlines($d), 'deadline_id'));
    $sug = array_values(array_filter($all, fn($x) => str_contains($x, explode('-', $id)[0] . '-' . (explode('-', $id)[1] ?? ''))));
    throw new InvalidArgumentException('ID ' . $id . ' gibt es in Modellversion ' . $v . ' nicht.'
        . ($sug ? ' Ähnliche IDs: ' . implode(', ', array_slice($sug, 0, 8)) : ' Mit bam_search suchen.'));
}

function toolList(array $a): array
{
    $reg = str($a, 'regulation');
    $pri = str($a, 'priority');
    $tag = str($a, 'tag');
    $d   = db(str($a, 'version'));
    $v   = modelVersion($d);
    $rows = [];
    foreach ($d['objects'] as $o) {
        if (!regMatch($o['regulation'], $reg)) continue;
        if ($pri && mb_strtolower($o['requirement']['priority'] ?? '') !== mb_strtolower($pri)) continue;
        if ($tag && !in_array(mb_strtolower($tag), array_map('mb_strtolower', $o['tags'] ?? []), true)) continue;
        $rows[] = summary($o, $v);
    }
    usort($rows, fn($x, $y) => ($y['risk_score'] ?? 0) <=> ($x['risk_score'] ?? 0));
    return ['model_version' => $v, 'count' => count($rows), 'objects' => $rows];
}

function toolCrosswalk(array $a): array
{
    $ref = str($a, 'reference', true);
    $d   = db();
    $v   = modelVersion($d);
    $res = ['reference' => $ref, 'model_version' => $v];

    // ISO 27001:2022 Control, z. B. "5.24", "A.5.24", "ISO 27001 5.24"
    if (preg_match('/(?:^|[^\d.])(?:A\.)?([5-8])\.(\d{1,2})(?![\d.])/i', $ref, $mm)
        && preg_match('/iso|^\s*a?\.?\s*[5-8]\.\d/i', $ref)) {
        $ctl = $mm[1] . '.' . $mm[2];
        $c = $d['iso27001_2022']['controls'][$ctl] ?? null;
        if ($c) {
            $res['iso27001_2022'] = ['control' => $ctl] + $c;
            $res['objects'] = array_map(fn($id) => summary(objectById($d, $id), $v),
                array_values(array_filter($c['bam_ids'] ?? [], fn($id) => objectById($d, $id) !== null)));
            $res['count'] = count($res['objects']);
            return $res;
        }
    }
    $needle = norm($ref);
    $needle = preg_replace('/\s+/', ' ', trim($needle));
    $out = [];
    foreach ($d['objects'] as $o) {
        $refs = array_merge($o['cross_refs'] ?? [], $o['iso27001_mapping']['controls'] ?? [],
            array_map(fn($c) => 'ISO 27001 ' . $c, $o['iso27001_2022_controls'] ?? []), [$o['regulation'] . ' ' . ($o['article'] ?? '')]);
        foreach ($refs as $r) {
            $nr = preg_replace('/\s+/', ' ', trim(norm((string)$r)));
            if ($nr === $needle || str_starts_with($nr, $needle . ' ') || (mb_strlen($needle) >= 6 && str_contains($nr, $needle))) {
                $out[$o['bam_id']] = summary($o, $v) + ['matched_reference' => $r];
                break;
            }
        }
    }
    $res['objects'] = array_values($out);
    $res['count'] = count($out);
    if (!$out) {
        $res['hint'] = 'Keine Zuordnung gefunden. Schreibweise wie "DORA Art. 19", "CRA Art. 14" oder "ISO 27001 5.24" verwenden.';
    }
    return $res;
}

function objectById(array $d, string $id): ?array
{
    foreach ($d['objects'] as $o) {
        if ($o['bam_id'] === $id) return $o;
    }
    return null;
}

function toolDeadlines(array $a): array
{
    $reg   = str($a, 'regulation');
    $bid   = str($a, 'bam_id');
    $chain = str($a, 'chain_id');
    $d = db();
    $items = array_values(array_filter(deadlines($d), function ($f) use ($reg, $bid, $chain) {
        if (!regMatch($f['regulation'] ?? '', $reg)) return false;
        if ($bid && !in_array(strtoupper($bid), array_map('strtoupper', $f['applies_to'] ?? []), true)) return false;
        if ($chain && strtoupper($f['chain_id'] ?? '') !== strtoupper($chain)) return false;
        return true;
    }));
    foreach ($items as &$f) {
        $f['uri'] = uri($f['deadline_id']);
    }
    $chains = array_values(array_filter($d['deadlines']['chains'] ?? [], fn($c) =>
        regMatch($c['regulation'] ?? '', $reg) && (!$chain || strtoupper($c['chain_id']) === strtoupper($chain))));
    return ['model_version' => modelVersion($d), 'count' => count($items), 'deadlines' => $items,
        'chains' => $chains, 'events' => $d['deadlines']['events'] ?? [],
        'note' => $d['deadlines']['_kanon_note'] ?? null, 'cross_note' => $d['deadlines']['_cross_note'] ?? null];
}

function toolChanges(array $a): array
{
    $reg = str($a, 'regulation');
    $bid = str($a, 'bam_id');
    $d = db();
    $rc = $d['regulatory_change_management'] ?? [];
    $list = array_values(array_filter($rc['tracked_initiatives'] ?? [], function ($c) use ($reg, $bid) {
        if (!regMatch($c['framework_affected'] ?? '', $reg)) return false;
        if ($bid && !in_array(strtoupper($bid), array_map('strtoupper', $c['affected_bam_ids'] ?? []), true)) return false;
        return true;
    }));
    return ['model_version' => modelVersion($d), 'last_update' => $rc['last_update'] ?? null,
        'policy' => $rc['_note'] ?? null, 'status_lifecycle' => $rc['status_lifecycle'] ?? null,
        'count' => count($list), 'changes' => $list];
}
