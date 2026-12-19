<?php
declare(strict_types=1);
// En desarrollo se inicia en otro proceso PHP que escucha solo en loopback.
if(PHP_SAPI!=='cli-server'||($_SERVER['REMOTE_ADDR']??'')!=='127.0.0.1'){http_response_code(404);exit;}
require __DIR__.'/clasificador.php';
header('Content-Type: application/json');
header('Cache-Control: no-store');
if($_SERVER['REQUEST_METHOD']!=='POST'||$_SERVER['REQUEST_URI']!=='/clasificar'
    ||($_SERVER['CONTENT_TYPE']??'')!=='application/json'){http_response_code(400);exit;}
try{
    $datos=json_decode(file_get_contents('php://input',false,null,0,32000),true,8,JSON_THROW_ON_ERROR);
    if(!is_string($datos['texto']??null)||strlen($datos['texto'])>17000)throw new InvalidArgumentException();
    echo json_encode(['version'=>versionBayes(),'huella'=>huellaBayes(),
        'prediccion'=>sugerir(entrenar(),$datos['texto'],'ia')],JSON_THROW_ON_ERROR);
}catch(Throwable $e){http_response_code(422);echo '{"error":"Entrada o modelo no disponible"}';}
