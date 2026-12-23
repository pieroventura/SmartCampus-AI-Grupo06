<?php

declare(strict_types=1);
use App\Models\Incidencia;
use App\Models\Usuario;
use Illuminate\Http\Exceptions\HttpResponseException;
use Illuminate\Support\Facades\DB;

require_once __DIR__.'/seguridad.php';
const ESTADOS = ['registrada', 'en_evaluacion', 'asignada', 'en_atencion', 'resuelta', 'cerrada'];
const NIVELES = ['baja', 'media', 'alta'];
const REPORTANTES = ['estudiante', 'docente', 'administrativo'];
const GESTORES = ['supervisor', 'administrador'];
class Fallo extends RuntimeException
{
    public function __construct(string $m, public int $status = 422)
    {
        parent::__construct($m);
    }
}
function db(): PDO
{
    $pdo = DB::connection()->getPdo();
    $pdo->setAttribute(PDO::ATTR_DEFAULT_FETCH_MODE, PDO::FETCH_ASSOC);

    return $pdo;
}
function q(string $sql, array $args = []): PDOStatement
{
    $s = db()->prepare($sql);
    $s->execute($args);

    return $s;
}
function rows(string $sql, array $args = []): array
{
    return q($sql, $args)->fetchAll();
}
function one(string $sql, array $args = []): ?array
{
    return q($sql, $args)->fetch() ?: null;
}

function post(string $k): string
{
    return is_string($_POST[$k] ?? null) ? trim($_POST[$k]) : '';
}
function get(string $k): string
{
    return is_string($_GET[$k] ?? null) ? trim($_GET[$k]) : '';
}
function len(string $s): int
{
    return preg_match_all('/./us', $s) ?: 0;
}
function texto(string $k, int $min, int $max): string
{
    $s = post($k);
    if (len($s) < $min || len($s) > $max) {
        throw new Fallo("Revisa $k ($min a $max caracteres).");
    }

return $s;
}
function idvalor(string $s): int
{
    $id = filter_var($s, FILTER_VALIDATE_INT, ['options' => ['min_range' => 1]]);
    if (! $id) {
        throw new Fallo('Identificador inválido.');
    }

return $id;
}
function opcion(string $v, array $permitidas): string
{
    if (! in_array($v, $permitidas, true)) {
        throw new Fallo('Selecciona una opción válida.');
    }

return $v;
}
function token(): string
{
    return csrf_token();
}
function usuarioActual(): ?array
{
    if (! session()->has('usuario_id')) {
        return null;
    }
    $user = Usuario::with('rol')->where('activo', 1)->find(session('usuario_id'));
    if (! $user) {
        return null;
    }

    return ['id' => $user->id, 'nombre' => $user->nombre, 'correo' => $user->correo, 'rol' => $user->rol->nombre];
}
function requiere(?array $u, array $roles = []): array
{
    if (! $u) {
        throw new Fallo('Inicia sesión para continuar.', 401);
    }if ($roles && ! in_array($u['rol'], $roles, true)) {
        throw new Fallo('No tienes permiso para esta acción.', 403);
    }

return $u;
}
function gestor(array $u): bool
{
    return in_array($u['rol'], GESTORES, true);
}
function reportante(array $u): bool
{
    return in_array($u['rol'], REPORTANTES, true);
}
function alcance(array $u, string $a = 'i'): array
{
    if (gestor($u)) {
        return ['1=1', []];
    }if ($u['rol'] === 'tecnico') {
        return ["$a.tecnico_id=?", [$u['id']]];
    }

return ["$a.usuario_id=?", [$u['id']]];
}
function puedeVer(array $u, array $i): bool
{
    return gestor($u) || ($u['rol'] === 'tecnico' ? (int) $i['tecnico_id'] === (int) $u['id'] : (int) $i['usuario_id'] === (int) $u['id']);
}
function editable(array $u, array $i): bool
{
    return reportante($u) && (int) $i['usuario_id'] === (int) $u['id'] && $i['estado'] === 'registrada';
}
function siguiente(string $estado, string $rol): ?string
{
    return match ($rol) {
        'supervisor','administrador' => match ($estado) {
            'registrada' => 'en_evaluacion','en_evaluacion' => 'asignada','resuelta' => 'cerrada',default => null
        },'tecnico' => match ($estado) {
            'asignada' => 'en_atencion','en_atencion' => 'resuelta',default => null
        },default => null
    };
}
function incidencia(int $id, array $u, bool $lock = false): array
{
    $query = Incidencia::query();
    if ($lock) {
        $query->lockForUpdate();
    }
    $i = $query->find($id)?->toArray();
    if (! $i || ! puedeVer($u, $i)) {
        throw new Fallo('Incidencia no encontrada.', 404);
    }

    return $i;
}
function transaccion(callable $f): mixed
{
    $p = db();
    $p->beginTransaction();
    try {
        $r = $f();
        $p->commit();

        return $r;
    } catch (Throwable $e) {
        if ($p->inTransaction()) {
            $p->rollBack();
        }throw $e;
    }
}
function historial(int $id, int $uid, ?string $antes, string $despues, ?string $comentario = null): void
{
    q('INSERT INTO historial_estados(incidencia_id,usuario_id,estado_anterior,estado_nuevo,comentario) VALUES(?,?,?,?,?)', [$id, $uid, $antes, $despues, $comentario]);
}
function auditoria(int $uid, string $accion, string $tabla, int $id, array $detalle = []): void
{
    q('INSERT INTO auditorias(usuario_id,accion,tabla,registro_id,detalle) VALUES(?,?,?,?,?)', [$uid, $accion, $tabla, $id, json_encode($detalle, JSON_UNESCAPED_UNICODE | JSON_THROW_ON_ERROR)]);
}
function datosIncidencia(): array
{
    $titulo = texto('titulo', 5, 160);
    $desc = texto('descripcion', 10, 4000);
    $area = texto('area_afectada', 3, 120);
    $ub = idvalor(post('ubicacion_id'));
    $cat = idvalor(post('categoria_id'));
    $sub = post('subcategoria_id') === '' ? null : idvalor(post('subcategoria_id'));
    $urg = opcion(post('urgencia'), NIVELES);
    if (! one('SELECT id FROM ubicaciones WHERE id=?', [$ub]) || ! one('SELECT id FROM categorias WHERE id=?', [$cat]) || ($sub !== null && ! one('SELECT id FROM subcategorias WHERE id=? AND categoria_id=?', [$sub, $cat]))) {
        throw new Fallo('Ubicación, categoría o subcategoría inválida.');
    }

return [$ub, $cat, $sub, $titulo, $desc, $area, $urg];
}
function imagenValida(string $ruta, int $size): string
{
    if ($size <= 0 || $size > 4 * 1024 * 1024 || ! is_file($ruta) || is_link($ruta)) {
        throw new Fallo('La foto debe pesar entre 1 byte y 4 MB.');
    }$mime = (new finfo(FILEINFO_MIME_TYPE))->file($ruta);
    $dim = @getimagesize($ruta);
    if (! in_array($mime, ['image/jpeg', 'image/png'], true) || ! $dim || ($dim['mime'] ?? '') !== $mime || $dim[0] * $dim[1] > 24000000) {
        throw new Fallo('Adjunta una imagen JPG o PNG válida (máximo 24 megapíxeles).');
    }

return $mime;
}
function cargarFoto(): ?array
{
    $f = $_FILES['foto'] ?? null;
    if (! $f || ($f['error'] ?? null) === UPLOAD_ERR_NO_FILE) {
        return null;
    }
    if (! is_array($f) || ! is_int($f['error'] ?? null) || $f['error'] !== UPLOAD_ERR_OK || ! is_string($f['tmp_name'] ?? null) || ! is_uploaded_file($f['tmp_name'])) {
        throw new Fallo('No se pudo recibir la foto. Comprueba su tamaño (máximo 4 MB).');
    }
    $size = filesize($f['tmp_name']);
    if ($size === false) {
        throw new Fallo('No se pudo leer la fotografía.');
    }
    $mime = imagenValida($f['tmp_name'], $size);
    $n = bin2hex(random_bytes(20)).($mime === 'image/png' ? '.png' : '.jpg');
    $dir = rtrim((string) config('campus')['storage'], '/\\');
    if (! is_dir($dir) && ! @mkdir($dir, 0750, true) && ! is_dir($dir)) {
        throw new Fallo('No se pudo preparar el almacenamiento.', 500);
    }
    $ruta = $dir.'/'.$n;
    if (! move_uploaded_file($f['tmp_name'], $ruta)) {
        throw new Fallo('No se pudo guardar la imagen.', 500);
    }
    @chmod($ruta, 0640);

    return [$n, $mime, $ruta];
}
function borrarArchivo(string $n): void
{
    if (preg_match('/^[a-f0-9]{32,40}\.(jpg|png)$/D', $n)) {
        $p = config('campus')['storage'].'/'.$n;
        if (is_file($p) && ! is_link($p) && ! unlink($p)) {
            error_log('No se pudo limpiar archivo de evidencia');
        }
    }
}
function etiqueta(string $s): string
{
    return ucfirst(str_replace('_', ' ', $s));
}
function jsonRespuesta(array $v, int $status = 200): never
{
    throw new HttpResponseException(response()->json($v, $status));
}
function quiereJSON(): bool
{
    return request()->expectsJson();
}
function redirigir(string $url): never
{
    throw new HttpResponseException(redirect()->to($url, 303));
}
function resultado(string $m,string $url): never
{
    if (quiereJSON()) {
        jsonRespuesta(['ok' => true, 'mensaje' => $m, 'redirect' => $url]);
    }
    session()->flash('flash',$m);
    redirigir($url);
}
