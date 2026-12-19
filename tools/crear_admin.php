<?php
declare(strict_types=1);
if(PHP_SAPI!=='cli'){http_response_code(404);exit;}
require __DIR__.'/../app/funciones.php';
$o=getopt('', ['correo:','nombre:','confirmar']);
$correo=strtolower(trim((string)($o['correo']??'')));$nombre=trim((string)($o['nombre']??''));
$pass=getenv('SMARTCAMPUS_ADMIN_PASSWORD')?:'';
if(!isset($o['confirmar'])||!filter_var($correo,FILTER_VALIDATE_EMAIL)||strlen($correo)>160||len($nombre)<3||len($nombre)>120||strlen($pass)<12||strlen($pass)>72){
 fwrite(STDERR,"Uso: php tools/crear_admin.php --correo=CORREO --nombre=NOMBRE --confirmar\nDefine SMARTCAMPUS_ADMIN_PASSWORD en el entorno (12–72 bytes); no se muestra ni recibe por URL.\n");exit(1);
}
try{
 $rol=one("SELECT id FROM roles WHERE nombre='administrador'");
 if(!$rol||one('SELECT id FROM usuarios WHERE correo=?',[$correo]))throw new RuntimeException('No disponible');
 q('INSERT INTO usuarios(rol_id,nombre,correo,contrasena,activo) VALUES(?,?,?,?,1)',[$rol['id'],$nombre,$correo,password_hash($pass,PASSWORD_DEFAULT)]);
 echo "Administrador inicial creado. Retira la variable temporal de contraseña.\n";
}catch(Throwable $e){fwrite(STDERR,"No se creó el administrador (comprueba catálogo, correo único y conexión).\n");exit(1);}
