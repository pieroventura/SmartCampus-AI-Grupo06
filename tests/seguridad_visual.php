<?php
declare(strict_types=1);
if(PHP_SAPI!=='cli'){http_response_code(404);exit;}
require __DIR__.'/../app/funciones.php';
require __DIR__.'/../app/multimodal.php';
$n=0;
function ok(bool $v,string $s):void{global $n;if(!$v)throw new RuntimeException($s);echo "OK | $s\n";$n++;}
function rechazo(callable $f,string $s):void{try{$f();}catch(RuntimeException $e){ok(true,$s);return;}throw new RuntimeException($s);}
$t=str_repeat('x',32);
ok(destinoVision('http://127.0.0.1:8092/clasificar-imagen','',false)['transporte']==='http_local','Loopback fijo');
ok(destinoVision('https://vision.example.org/clasificar-imagen',$t,true)['transporte']==='https_remoto','HTTPS explícito con token');
rechazo(fn()=>destinoVision('https://vision.example.org/clasificar-imagen',$t,false),'Sin habilitación remota');
rechazo(fn()=>destinoVision('https://vision.example.org/clasificar-imagen','',true),'Sin token');
rechazo(fn()=>destinoVision('http://vision.example.org/clasificar-imagen',$t,true),'No HTTP remoto');
rechazo(fn()=>destinoVision('http://127.0.0.1:8888/clasificar-imagen',$t,true),'No otro puerto HTTP local');
rechazo(fn()=>destinoVision('https://vision.example.org/clasificar-imagen?next=x',$t,true),'No parámetros');
rechazo(fn()=>destinoVision('https://usuario:clave@vision.example.org/clasificar-imagen',$t,true),'No credenciales en URL');
rechazo(fn()=>destinoVision('https://vision.example.org/otro',$t,true),'Ruta no válida');
rechazo(fn()=>destinoVision('http://127.0.0.1:8092/clasificar-imagen',"a\r\nb",false),'No token con saltos de línea');
echo "Total: $n pruebas de política de destino (no HTTPS remoto en vivo).\n";
