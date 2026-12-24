<?php

namespace App\Http\Controllers;

use App\Models\Categoria;
use App\Models\Subcategoria;
use Fallo;
use Illuminate\Http\Exceptions\HttpResponseException;
use Illuminate\Http\Request;
use PDOException;
use Throwable;

class CampusController
{
    public function mostrar(Request $request)
    {
        return $this->procesar($request->route('pagina') ?: (get('p') ?: 'inicio'));
    }

    public function guardar(Request $request)
    {
        return $this->procesar(get('p') ?: 'inicio');
    }

    private function procesar(string $p)
    {
        $u = null;
        $data = [];
        $error = '';
        $status = 200;
        if (time() - session('login_inicio', time()) > 43200) {
            cerrarSesionSegura();
        }
        try {
            $u = usuarioActual();
            if ($_SERVER['REQUEST_METHOD'] === 'POST') {
                acciones($u);
            }
            if ($_SERVER['REQUEST_METHOD'] !== 'GET' && $_SERVER['REQUEST_METHOD'] !== 'HEAD') {
                throw new Fallo('Método no permitido.', 405);
            }
            if ($p === 'api_subcategorias') {
                requiere($u);
                $id = idvalor(get('categoria'));
                jsonRespuesta(['ok' => true, 'datos' => Subcategoria::where('categoria_id', $id)->orderBy('nombre')->get(['id', 'nombre'])->toArray()]);
            }
            if ($p === 'evidencia') {
                requiere($u);
                $f = one('SELECT * FROM evidencias WHERE id=?', [idvalor(get('id'))]);
                if (! $f) {
                    throw new Fallo('Evidencia no encontrada.', 404);
                }incidencia((int) $f['incidencia_id'], $u);
                $n = $f['ruta_archivo'];
                if (! preg_match('/^[a-f0-9]{32,40}\.(jpg|png)$/D', $n) || ! in_array($f['tipo_archivo'], ['image/jpeg', 'image/png'], true) || ! is_file($path = config('campus')['storage'].'/'.$n) || is_link($path)) {
                    throw new Fallo('Evidencia no disponible.', 404);
                }$size = filesize($path);
                if ($size === false) {
                    throw new Fallo('Evidencia no disponible.', 404);
                }try {
                    if (imagenValida($path, $size) !== $f['tipo_archivo']) {
                        throw new RuntimeException;
                    }
                } catch (Throwable $ex) {
                    throw new Fallo('Evidencia no disponible.', 404);
                }

return response()->file($path, ['Content-Type' => $f['tipo_archivo'], 'Content-Disposition' => 'inline']);
            }
            if (in_array($p, ['incidencias', 'nuevo', 'editar', 'detalle', 'admin', 'estadisticas'], true) && ! $u) {
                redirigir('index.php?p=acceso');
            }
            switch ($p) {
                case 'inicio':case 'acceso':case 'registro':if ($p === 'registro' && empty(config('campus')['registro_abierto'])) {
                    throw new Fallo('Registro público deshabilitado.', 403);
                }if ($u && $p !== 'inicio') {
                    redirigir('index.php?p=incidencias');
                }break;
                case 'incidencias':
                    [$scope,$args] = alcance($u);
                    $data['resumen'] = rows("SELECT estado,COUNT(*) total FROM incidencias i WHERE $scope GROUP BY estado", $args);
                    $where = $scope;
                    $estado = get('estado');
                    $buscar = get('buscar');
                    $cat = get('categoria');
                    if ($estado !== '') {
                        $where .= ' AND i.estado=?';
                        $args[] = opcion($estado, ESTADOS);
                    }if ($buscar !== '') {
                        if (len($buscar) > 100) {
                            throw new Fallo('Búsqueda demasiado larga.');
                        }$where .= ' AND (i.titulo LIKE ? OR i.descripcion LIKE ?)';
                        $args[] = '%'.$buscar.'%';
                        $args[] = '%'.$buscar.'%';
                    }if ($cat !== '') {
                        $where .= ' AND i.categoria_id=?';
                        $args[] = idvalor($cat);
                    }
                    $total = (int) q("SELECT COUNT(*) FROM incidencias i WHERE $where", $args)->fetchColumn();
                    $page = max(1, min((int) ceil($total / 12) ?: 1, (int) (get('pag') ?: 1)));
                    $offset = ($page - 1) * 12;
                    $data['items'] = rows("SELECT i.*,c.nombre categoria,b.nombre ubicacion FROM incidencias i JOIN categorias c ON c.id=i.categoria_id JOIN ubicaciones b ON b.id=i.ubicacion_id WHERE $where ORDER BY i.id DESC LIMIT 12 OFFSET $offset", $args);
                    $data['categorias'] = Categoria::orderBy('nombre')->get(['id', 'nombre'])->toArray();
                    $data['total'] = $total;
                    $data['page'] = $page;
                    break;
                case 'nuevo':case 'editar':requiere($u, REPORTANTES);
                    if ($p === 'editar') {
                        $data['i'] = incidencia(idvalor(get('id')), $u);
                        if (! editable($u, $data['i'])) {
                            throw new Fallo('Este reporte ya no se puede editar.', 403);
                        }
                    } else {
                        $data['i'] = [];
                    }$data += catalogos();
                    break;
                case 'detalle':$id = idvalor(get('id'));
                    incidencia($id, $u);
                    $data['i'] = one('SELECT i.*,u.nombre reportante,b.nombre ubicacion,c.nombre categoria,s.nombre subcategoria,t.nombre tecnico FROM incidencias i JOIN usuarios u ON u.id=i.usuario_id JOIN ubicaciones b ON b.id=i.ubicacion_id JOIN categorias c ON c.id=i.categoria_id LEFT JOIN subcategorias s ON s.id=i.subcategoria_id LEFT JOIN usuarios t ON t.id=i.tecnico_id WHERE i.id=?', [$id]);
                    $data['fotos'] = rows('SELECT id,fecha_creacion FROM evidencias WHERE incidencia_id=? ORDER BY id', [$id]);
                    $data['historial'] = rows('SELECT h.*,u.nombre FROM historial_estados h JOIN usuarios u ON u.id=h.usuario_id WHERE incidencia_id=? ORDER BY h.id DESC', [$id]);
                    $data['tecnicos'] = gestor($u) ? rows("SELECT u.id,u.nombre FROM usuarios u JOIN roles r ON r.id=u.rol_id WHERE u.activo=1 AND r.nombre='tecnico' ORDER BY u.nombre") : [];
                    break;
                case 'admin':requiere($u, ['administrador']);
                    $data = catalogos();
                    $data['usuarios'] = rows('SELECT u.id,u.nombre,u.correo,u.rol_id,u.activo,r.nombre rol FROM usuarios u JOIN roles r ON r.id=u.rol_id ORDER BY u.id');
                    $data['roles'] = rows('SELECT * FROM roles ORDER BY id');
                    $data['auditorias'] = rows('SELECT a.*,u.nombre FROM auditorias a JOIN usuarios u ON u.id=a.usuario_id ORDER BY a.id DESC LIMIT 50');
                    break;
                case 'estadisticas':requiere($u, GESTORES);
                    foreach (['categorias' => 'categoria_id', 'ubicaciones' => 'ubicacion_id'] as $t => $col) {
                        $data[$t] = rows("SELECT c.nombre,COUNT(i.id) total FROM $t c LEFT JOIN incidencias i ON i.$col=c.id GROUP BY c.id,c.nombre ORDER BY total DESC,c.nombre");
                    }break;
                default:throw new Fallo('Página no encontrada.', 404);
            }
        } catch (HttpResponseException $response) {
            return $response->getResponse();
        } catch (Fallo $ex) {
            $error = $ex->getMessage();
            $status = $ex->status;
        } catch (PDOException $ex) {
            error_log('SmartCampus: error PDO SQLSTATE '.$ex->getCode());
            $status = $ex->getCode() === '23000' ? 409 : 503;
            $error = $status === 409 ? 'El dato ya existe o tiene registros relacionados. No se aplicó el cambio.' : 'No podemos conectar o guardar los datos en este momento. Comprueba MySQL y la configuración.';
        } catch (Throwable $ex) {
            report($ex);
            error_log('SmartCampus: '.get_class($ex).' en '.basename($ex->getFile()).':'.$ex->getLine());
            $error = 'Ocurrió un problema inesperado. No se pudo completar la solicitud.';
            $status = 500;
        }
        if ($error) {
            if (quiereJSON() || $p === 'api_subcategorias') {
                jsonRespuesta(['ok' => false, 'mensaje' => $error], $status);
            }if ($_SERVER['REQUEST_METHOD'] === 'POST') {
                session()->flash('flash_error', $error);
                $dest = match (post('accion')) {
                    'acceso' => 'index.php?p=acceso','registro' => 'index.php?p=registro','crear' => 'index.php?p=nuevo','editar' => 'index.php?p=editar&id='.(int) post('id'),'analizar','revisar','estado','eliminar' => 'index.php?p=detalle&id='.(int) post('id'),'usuario','catalogo' => 'index.php?p=admin',default => 'index.php'
                };
                redirigir($dest);
            } $p = 'error';
        }

        $vista = match ($p) {
            'incidencias' => 'panel','nuevo','editar' => 'formIncidencia',
            'registro' => 'acceso','admin' => 'administracion',default => $p
        };
        $d = $data;

        return response()->view('campus',compact('vista','p','u','d','error'),$status);
    }
}
