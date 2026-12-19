<?php
declare(strict_types=1);
if(PHP_SAPI!=='cli'||getenv('SMARTCAMPUS_PRUEBAS')!=='1'){http_response_code(404);exit(1);}
require __DIR__.'/../app/funciones.php';
if(!preg_match('/^smartcampus_prueba_[a-zA-Z0-9_]+$/D',(string)config()['base_datos']))
    throw new RuntimeException('Utilizar una BD desechable smartcampus_prueba_*, nunca la BD del docente.');
$x=json_decode(stream_get_contents(STDIN),true,8,JSON_THROW_ON_ERROR);
$s=$x['sql']??'';
if(!is_string($s)||!preg_match('/^SELECT\s/i',$s)||preg_match('/[;]|--|\/\*|\bINTO\b|\bOUTFILE\b|\bDUMPFILE\b/i',$s))
    throw new RuntimeException('Solo SELECT de comprobación.');
echo json_encode(rows($s,$x['params']??[]),JSON_UNESCAPED_UNICODE|JSON_THROW_ON_ERROR);
