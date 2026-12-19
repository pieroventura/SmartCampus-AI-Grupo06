<?php
declare(strict_types=1);
if(PHP_SAPI!=='cli'){http_response_code(404);exit;}
require __DIR__.'/../app/funciones.php';
$errores=0;
function comprobar(bool $ok,string $m):void{global $errores;echo ($ok?'OK':'ERROR').' | '.$m.PHP_EOL;if(!$ok)$errores++;}
comprobar(PHP_VERSION_ID>=80100,'PHP '.PHP_VERSION.' (>=8.1)');
foreach(['pdo_mysql','fileinfo','session','openssl','json'] as $ext)comprobar(extension_loaded($ext),'Extensión '.$ext);
comprobar((bool)ini_get('allow_url_fopen'),'allow_url_fopen para IA HTTP');
try{
  echo 'Motor SQL: '.db()->query('SELECT VERSION()')->fetchColumn().PHP_EOL;
  $tablas=['roles','usuarios','ubicaciones','categorias','subcategorias','incidencias','evidencias','clasificaciones','historial_estados','auditorias'];
  $reales=rows('SELECT TABLE_NAME,ENGINE FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE()');
  $m=array_column($reales,'ENGINE','TABLE_NAME');
  foreach($tablas as $t)comprobar(($m[$t]??null)==='InnoDB','Tabla InnoDB: '.$t);
  $c=rows("SELECT COLUMN_NAME FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='clasificaciones'");
  foreach(['modalidad','lote'] as $col)comprobar(in_array($col,array_column($c,'COLUMN_NAME'),true),'clasificaciones.'.$col);
  $idx=rows("SELECT COLUMN_NAME FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='clasificaciones' AND INDEX_NAME='idx_clasificaciones_lote' ORDER BY SEQ_IN_INDEX");
  comprobar(array_column($idx,'COLUMN_NAME')===['incidencia_id','lote','id'],'Índice lote IA correcto');
  $roles=array_column(rows('SELECT nombre FROM roles'),'nombre');
  comprobar(!array_diff(['estudiante','docente','administrativo','tecnico','supervisor','administrador'],$roles),'Seis roles');
  comprobar((int)one('SELECT COUNT(*) n FROM subcategorias')['n']>=15,'Catálogo de subcategorías');
}catch(Throwable $e){comprobar(false,'Conexión o estructura SQL: revisar configuración y registros privados.');}
$s=(string)config()['storage'];comprobar(is_dir($s)&&is_writable($s),'Almacenamiento existente y escribible');
try{
 require __DIR__.'/../app/multimodal.php';
 $m=modeloVisualEsperado();$d=destinoVision((string)config()['ia_visual_url'],(string)config()['ia_visual_token'],!empty(config()['ia_visual_remota_autorizada']));
 echo 'Visión configurada: '.$m['nombre'].' / '.$d['transporte'].' (sin contactar servicio)'.PHP_EOL;
}catch(Throwable $e){comprobar(false,'Configuración visual inválida.');}
echo $errores?'Revisar '.$errores.' comprobaciones.':'Comprobación local conforme; no sustituye pruebas de HTTP/IA.';
echo PHP_EOL;exit($errores?1:0);
