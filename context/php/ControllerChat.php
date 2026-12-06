<?php

use App\modelos\ModeloBitacora;

//redirige al inicio los enlaces antiguos del chat.
function chat()
{
	header("location: /Inicio/inicio");
	exit;
}

/**
 * Exige sesión activa y token CSRF (ControllerChat está exento del router).
 */
function validarSesionYCsrf(): void
{
	if (empty($_SESSION['id_usuario'])) {
		http_response_code(401);
		echo json_encode(['ok' => false, 'error' => 'Sesión no válida o expirada. Vuelva a iniciar sesión.']);
		exit;
	}

	$headers = function_exists('getallheaders') ? getallheaders() : [];
	$headers = array_change_key_case($headers, CASE_LOWER);
	$csrf = $_SERVER['HTTP_X_CSRF_TOKEN'] ?? ($_POST['csrf_token'] ?? null);

	if (empty($_SESSION['csrf_token']) || empty($csrf) || !hash_equals($_SESSION['csrf_token'], $csrf)) {
		http_response_code(403);
		echo json_encode(['ok' => false, 'error' => 'Token CSRF inválido.']);
		exit;
	}
}

// Headers de identidad para FastAPI. Si IDENTITY_SECRET está definido, se
// agrega una firma HMAC (H-03) para que el componente no confíe en headers
// que cualquiera podría falsificar.
function identidadHeadersIA(): array
{
	$id     = (string)($_SESSION['id_usuario'] ?? '');
	$rol    = (string)($_SESSION['id_rol'] ?? '');
	$nombre = trim(($_SESSION['nombre'] ?? '') . ' ' . ($_SESSION['apellido'] ?? ''));

	$headers = [
		'X-Usuario-Id: ' . $id,
		'X-Usuario-Rol: ' . $rol,
		'X-Usuario-Nombre: ' . $nombre,
	];

	$secreto = trim((string)($_ENV['IDENTITY_SECRET'] ?? ''));
	if ($secreto !== '') {
		$ts    = (string)time();
		$firma = hash_hmac('sha256', $id . '|' . $rol . '|' . $ts, $secreto);
		$headers[] = 'X-Usuario-Ts: ' . $ts;
		$headers[] = 'X-Usuario-Firma: ' . $firma;
	}

	return $headers;
}

//procesa consultas del modal y las envía al componente IA.
function preguntar()
{
	if (ob_get_length()) ob_clean();
	header('Content-Type: application/json; charset=utf-8');

	validarSesionYCsrf();

	// 2) Cuerpo de la petición: { consulta, session_id }.
	$cuerpo = json_decode(file_get_contents('php://input'), true);
	if (!is_array($cuerpo)) {
		http_response_code(400);
		echo json_encode(['ok' => false, 'error' => 'Petición malformada.']);
		exit;
	}

	$consulta  = trim((string)($cuerpo['consulta'] ?? ''));
	$sessionId = $cuerpo['session_id'] ?? null;

	if (mb_strlen($consulta) < 1 || mb_strlen($consulta) > 2000) {
		http_response_code(422);
		echo json_encode(['ok' => false, 'error' => 'La consulta debe tener entre 1 y 2000 caracteres.']);
		exit;
	}

	$url    = $_ENV['IA_API_URL'] ?? '';
	$apiKey = $_ENV['API_KEY_IA'] ?? '';

	if ($url === '' || $apiKey === '') {
		http_response_code(503);
		echo json_encode(['ok' => false, 'error' => 'El asistente no está configurado en el servidor.']);
		exit;
	}

	$payload = json_encode([
		'consulta'   => $consulta,
		'session_id' => $sessionId,
		// Clave de idempotencia del turno: un reintento no crea dos casos.
		'peticion_id' => uuidV4(),
	], JSON_UNESCAPED_UNICODE);

	// Los headers X-Usuario-* permiten al componente saber quién consulta;
	// si hay IDENTITY_SECRET, van firmados con HMAC.
	$headersEnvio = array_merge(
		['Content-Type: application/json', 'X-API-Key: ' . $apiKey],
		identidadHeadersIA()
	);

	$respuesta = enviarConsultaIA($url, $payload, $headersEnvio);

	if ($respuesta === null) {
		http_response_code(503);
		echo json_encode(['ok' => false, 'error' => 'El servicio de orientación no está disponible en este momento.']);
		exit;
	}

	// 4) Auditoría: dejar constancia de quién consultó (no rompe el chat si falla).
	try {
		$bitacora = new ModeloBitacora();
		$bitacora->setId_usuario($_SESSION['id_usuario']);
		$bitacora->setTabla('asistente_ia');
		$bitacora->setActividad('Ha consultado al asistente IA');
		$bitacora->insertarBitacora();
	} catch (\Throwable $e) {
		error_log('Asistente IA: no se pudo registrar en bitácora: ' . $e->getMessage());
	}

	echo $respuesta;
	exit;
}

//envía la consulta al componente FastAPI y devuelve su respuesta.
function uuidV4(): string
{
	$datos = random_bytes(16);
	$datos[6] = chr((ord($datos[6]) & 0x0f) | 0x40);
	$datos[8] = chr((ord($datos[8]) & 0x3f) | 0x80);
	return vsprintf('%s%s-%s-%s-%s-%s%s%s', str_split(bin2hex($datos), 4));
}

function enviarConsultaIA(string $url, string $payload, array $headers): ?string
{
	$timeout = 60; // Gemini puede tardar (o probar modelos de respaldo); no cortar antes.

	if (function_exists('curl_init')) {
		$ch = curl_init($url);
		curl_setopt_array($ch, [
			CURLOPT_RETURNTRANSFER => true,
			CURLOPT_POST           => true,
			CURLOPT_POSTFIELDS     => $payload,
			CURLOPT_HTTPHEADER     => $headers,
			CURLOPT_TIMEOUT        => $timeout,
			CURLOPT_CONNECTTIMEOUT => 5,
			CURLOPT_SSL_VERIFYPEER => true,
		]);

		$cuerpo = curl_exec($ch);
		$codigo = curl_getinfo($ch, CURLINFO_HTTP_CODE);
		$error  = curl_error($ch);
		curl_close($ch);

		if ($cuerpo === false || $codigo < 200 || $codigo >= 400) {
			error_log("Asistente IA: fallo HTTP $codigo ($error) al llamar $url");
			return null;
		}

		return $cuerpo;
	}

	// Alternativa sin cURL, por si el servidor no lo tiene habilitado.
	$contexto = stream_context_create([
		'http' => [
			'method'        => 'POST',
			'header'        => implode("\r\n", $headers),
			'content'       => $payload,
			'timeout'       => $timeout,
			'ignore_errors' => true,
		],
	]);

	$cuerpo = @file_get_contents($url, false, $contexto);
	if ($cuerpo === false) {
		error_log("Asistente IA: no se pudo conectar a $url");
		return null;
	}

	return $cuerpo;
}

/**
 * Borra la memoria del usuario en el componente IA (proxy a DELETE /memoria).
 */
function borrarMemoria()
{
	if (ob_get_length()) ob_clean();
	header('Content-Type: application/json; charset=utf-8');

	validarSesionYCsrf();

	$url    = $_ENV['IA_API_URL'] ?? '';
	$apiKey = $_ENV['API_KEY_IA'] ?? '';

	if ($url === '' || $apiKey === '') {
		http_response_code(503);
		echo json_encode(['ok' => false, 'error' => 'El asistente no está configurado.']);
		exit;
	}

	$base = preg_replace('#/orientar/?$#', '', $url);
	$memoriaUrl = rtrim($base, '/') . '/memoria';
	$headers = array_merge(['X-API-Key: ' . $apiKey], identidadHeadersIA());

	if (function_exists('curl_init')) {
		$ch = curl_init($memoriaUrl);
		curl_setopt_array($ch, [
			CURLOPT_RETURNTRANSFER => true,
			CURLOPT_CUSTOMREQUEST  => 'DELETE',
			CURLOPT_HTTPHEADER     => $headers,
			CURLOPT_TIMEOUT        => 10,
			CURLOPT_CONNECTTIMEOUT => 5,
		]);
		$cuerpo = curl_exec($ch);
		$codigo = curl_getinfo($ch, CURLINFO_HTTP_CODE);
		curl_close($ch);
	} else {
		$contexto = stream_context_create([
			'http' => [
				'method'        => 'DELETE',
				'header'        => implode("\r\n", $headers),
				'timeout'       => 10,
				'ignore_errors' => true,
			],
		]);
		$cuerpo = @file_get_contents($memoriaUrl, false, $contexto);
		$codigo = $cuerpo === false ? 0 : 200;
	}

	if ($cuerpo === false || $codigo < 200 || $codigo >= 300) {
		error_log("Asistente IA: no se pudo borrar la memoria (HTTP $codigo)");
		http_response_code(503);
		echo json_encode(['ok' => false, 'error' => 'No se pudo borrar la memoria.']);
		exit;
	}

	echo json_encode(['ok' => true]);
	exit;
}
