<?php

declare(strict_types=1);
use App\Models\Incidencia;

function acciones(?array $u): never
{
    $a = post('accion');
    $panel = 'index.php?p=incidencias';
    $admin = 'index.php?p=admin';
    if ($a === 'registro') {
        if (empty(config('campus')['registro_abierto'])) {
            throw new Fallo('Registro público deshabilitado. Contacta al administrador.', 403);
        }
        if ($u) {
            throw new Fallo('Cierra sesión antes de crear otra cuenta.', 403);
        }
        $n = texto('nombre', 3, 120);
        $c = strtolower(texto('correo', 5, 160));
        $pw = $_POST['contrasena'] ?? '';
        if (! filter_var($c, FILTER_VALIDATE_EMAIL) || ! is_string($pw) || strlen($pw) < 8 || strlen($pw) > 72) {
            throw new Fallo('Correo válido y contraseña de 8 a 72 bytes obligatorios.');
        }
        if (one('SELECT id FROM usuarios WHERE correo=?', [$c])) {
            throw new Fallo('Ese correo ya está registrado.', 409);
        }
        transaccion(function () use ($n, $c, $pw) {
            $s = q("INSERT INTO usuarios(rol_id,nombre,correo,contrasena) SELECT id,?,?,? FROM roles WHERE nombre='estudiante'", [$n, $c, password_hash($pw, PASSWORD_DEFAULT)]);
            if ($s->rowCount() !== 1) {
                throw new Fallo('Falta configurar el rol estudiante.', 503);
            }$id = (int) db()->lastInsertId();
            auditoria($id, 'registro', 'usuarios', $id);
        });
        resultado('¡Cuenta creada! Ya puedes entrar.', 'index.php?p=acceso');
    }
    if ($a === 'acceso') {
        if ($u) {
            throw new Fallo('Ya tienes una sesión activa.', 403);
        }
        $correo = strtolower(post('correo'));
        $pw = $_POST['contrasena'] ?? '';
        if (len($correo) > 160 || ! is_string($pw) || strlen($pw) > 72) {
            throw new Fallo('Correo o contraseña incorrectos.', 401);
        }
        controlarIntentoAcceso($correo);
        $f = one('SELECT id,contrasena FROM usuarios WHERE correo=? AND activo=1', [$correo]);
        // Hash de demostración utilizado solo para igualar el trabajo de verificación ante cuentas inexistentes.
        $hash = $f['contrasena'] ?? '$2y$12$8Q6Am/SfjLk.86jxJDZKluPcUhbUZdWYd6iLeultc/UMttX22o8DC';
        $valida = password_verify($pw, $hash);
        if (! $f || ! $valida) {
            throw new Fallo('Correo o contraseña incorrectos.', 401);
        }
        session()->regenerate(true);
        session()->put(['usuario_id' => (int) $f['id'], 'login_inicio' => time()]);
        resultado('¡Qué bueno verte de nuevo!', $panel);
    }
    requiere($u);
    if (in_array($a, ['analizar', 'revisar'], true)) {
        evaluarReporte($u, $a);
    }
    if ($a === 'salir') {
        cerrarSesionSegura();
        if (quiereJSON()) {
            jsonRespuesta(['ok' => true, 'mensaje' => 'Sesión cerrada.', 'redirect' => 'index.php']);
        }redirigir('index.php');
    }
    if (in_array($a, ['crear', 'editar'], true)) {
        requiere($u, REPORTANTES);
        $datos = datosIncidencia();
        $id = $a === 'editar' ? idvalor(post('id')) : 0;
        $foto = cargarFoto();
        try {
            $id = transaccion(function () use ($a, $id, $u, $datos, $foto) {
                if ($a === 'crear') {
                    $modelo = new Incidencia;
                    $modelo->usuario_id = $u['id'];
                    $modelo->forceFill(array_combine(['ubicacion_id', 'categoria_id', 'subcategoria_id', 'titulo', 'descripcion', 'area_afectada', 'urgencia'], $datos));
                    $modelo->save();
                    $id = $modelo->id;

                    historial($id, (int) $u['id'], null, 'registrada');
                    auditoria((int) $u['id'], 'crear', 'incidencias', $id);
                } else {
                    $i = incidencia($id, $u, true);
                    if (! editable($u, $i)) {
                        throw new Fallo('Solo puedes editar reportes propios registrados.', 403);
                    }q('UPDATE incidencias SET ubicacion_id=?,categoria_id=?,subcategoria_id=?,titulo=?,descripcion=?,area_afectada=?,urgencia=? WHERE id=?', [...$datos, $id]);
                    auditoria((int) $u['id'], 'editar', 'incidencias', $id);
                }
                if ($foto) {
                    q('INSERT INTO evidencias(incidencia_id,ruta_archivo,tipo_archivo) VALUES(?,?,?)', [$id, $foto[0], $foto[1]]);
                }

return $id;
            });
        } catch (Throwable $ex) {
            if ($foto) {
                borrarArchivo($foto[0]);
            }throw $ex;
        }
        resultado($a === 'crear' ? '¡Reporte enviado! Puedes seguir su estado.' : 'Reporte actualizado.', 'index.php?p=detalle&id='.$id);
    }
    if ($a === 'eliminar') {
        $id = idvalor(post('id'));
        $archivos = transaccion(function () use ($u, $id) {
            $i = incidencia($id, $u, true);
            if (! editable($u, $i)) {
                throw new Fallo('Solo se eliminan reportes propios aún registrados.', 403);
            }$f = rows('SELECT ruta_archivo FROM evidencias WHERE incidencia_id=?', [$id]);
            q('DELETE FROM evidencias WHERE incidencia_id=?', [$id]);
            q('DELETE FROM historial_estados WHERE incidencia_id=?', [$id]);
            q('DELETE FROM incidencias WHERE id=?', [$id]);
            auditoria((int) $u['id'], 'eliminar', 'incidencias', $id);

            return $f;
        });
        foreach ($archivos as $f) {
            borrarArchivo($f['ruta_archivo']);
        }resultado('Reporte eliminado.', $panel);
    }
    if ($a === 'estado') {
        $id = idvalor(post('id'));
        transaccion(function () use ($u, $id) {
            $i = incidencia($id, $u, true);
            $nuevo = siguiente($i['estado'], $u['rol']);
            if (! $nuevo || $nuevo !== post('estado')) {
                throw new Fallo('El estado cambió o la transición no está permitida.', 409);
            }$comentario = post('comentario');
            if (len($comentario) > 500) {
                throw new Fallo('Comentario de máximo 500 caracteres.');
            }
            if ($nuevo === 'asignada') {
                if (revisionPendienteIA($id)) {
                    throw new Fallo('Revisa o descarta la propuesta antes de asignar.', 409);
                }
                $tec = idvalor(post('tecnico_id'));
                $prioridad = opcion(post('prioridad'), NIVELES);
                if (! one("SELECT u.id FROM usuarios u JOIN roles r ON r.id=u.rol_id WHERE u.id=? AND u.activo=1 AND r.nombre='tecnico' FOR UPDATE", [$tec])) {
                    throw new Fallo('Selecciona un técnico activo.');
                }q('UPDATE incidencias SET tecnico_id=?,prioridad=?,estado=? WHERE id=?', [$tec, $prioridad, $nuevo, $id]);
                auditoria((int) $u['id'], 'asignar', 'incidencias', $id, ['tecnico_id' => $tec, 'prioridad' => $prioridad]);
            } elseif ($nuevo === 'resuelta') {
                q('UPDATE incidencias SET solucion=?,estado=? WHERE id=?', [texto('solucion', 10, 4000), $nuevo, $id]);
            } else {
                q('UPDATE incidencias SET estado=? WHERE id=?', [$nuevo, $id]);
            }historial($id, (int) $u['id'], $i['estado'], $nuevo, $comentario ?: null);
        });
        resultado('Estado actualizado.', 'index.php?p=detalle&id='.$id);
    }
    if ($a === 'usuario') {
        requiere($u, ['administrador']);
        $id = idvalor(post('id'));
        $rol = idvalor(post('rol_id'));
        $activo = opcion(post('activo'), ['0', '1']);
        $nombre = texto('nombre', 3, 120);
        transaccion(function () use ($u, $id, $rol, $activo, $nombre) {
            $f = one('SELECT * FROM usuarios WHERE id=? FOR UPDATE', [$id]);
            $r = one('SELECT nombre FROM roles WHERE id=?', [$rol]);
            if (! $f || ! $r) {
                throw new Fallo('Usuario o rol inválido.');
            }if ($id === $u['id'] || $id === (int) $u['id']) {
                throw new Fallo('No puedes modificar tu propia cuenta desde este panel.', 403);
            }if (((int) $f['rol_id'] !== $rol || $activo === '0') && one("SELECT id FROM incidencias WHERE tecnico_id=? AND estado IN ('asignada','en_atencion','resuelta') LIMIT 1", [$id])) {
                throw new Fallo('El usuario tiene incidencias activas asignadas.', 409);
            }q('UPDATE usuarios SET nombre=?,rol_id=?,activo=? WHERE id=?', [$nombre, $rol, (int) $activo, $id]);
            auditoria((int) $u['id'], 'editar', 'usuarios', $id, ['rol_id' => $rol, 'activo' => (int) $activo]);
        });
        resultado('Usuario actualizado.', $admin);
    }
    if ($a === 'catalogo') {
        requiere($u, ['administrador']);
        $t = opcion(post('tabla'), ['ubicaciones', 'categorias', 'subcategorias']);
        $op = opcion(post('op'), ['guardar', 'eliminar']);
        $id = post('id') !== '' ? idvalor(post('id')) : 0;
        transaccion(function () use ($u, $t, $op, $id) {
            if ($op === 'eliminar') {
                if (! $id || ! one("SELECT id FROM $t WHERE id=? FOR UPDATE", [$id])) {
                    throw new Fallo('Registro no encontrado.', 404);
                }q("DELETE FROM $t WHERE id=?", [$id]);
                $rid = $id;
            } else {
                $n = texto('nombre', 3, $t === 'ubicaciones' ? 120 : 80);
                $cols = ['nombre'];
                $vals = [$n];
                if ($t === 'ubicaciones') {
                    $cols[] = 'descripcion';
                    $vals[] = post('descripcion') === '' ? null : texto('descripcion', 1, 250);
                }if ($t === 'subcategorias') {
                    $c = idvalor(post('categoria_id'));
                    if (! one('SELECT id FROM categorias WHERE id=?', [$c])) {
                        throw new Fallo('Categoría inválida.');
                    }$cols[] = 'categoria_id';
                    $vals[] = $c;
                }if ($id) {
                    if (! one("SELECT id FROM $t WHERE id=? FOR UPDATE", [$id])) {
                        throw new Fallo('Registro no encontrado.', 404);
                    }q("UPDATE $t SET ".implode('=?,', $cols).'=? WHERE id=?', [...$vals, $id]);
                    $rid = $id;
                } else {
                    q("INSERT INTO $t(".implode(',',$cols).') VALUES('.implode(',',array_fill(0,count($cols),'?')).')',$vals);
                    $rid = (int) db()->lastInsertId();
                }
            }auditoria((int) $u['id'],$op,$t,$rid);
        });
        resultado('Catálogo actualizado.',$admin.'#'.$t);
    }
    throw new Fallo('Acción no reconocida.',400);
}
