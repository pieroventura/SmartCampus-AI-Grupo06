<?php
require __DIR__.'/../app/funciones.php';
$ok=0;$fail=0;
function prueba(string $nombre,callable $f):void{global $ok,$fail;try{if(!$f())throw new Exception('resultado incorrecto');echo "OK | $nombre\n";$ok++;}catch(Throwable $e){echo "FALLO | $nombre | ".$e->getMessage()."\n";$fail++;}}
function rechaza(callable $f,int $status=422):bool{try{$f();return false;}catch(Fallo $e){return $e->status===$status;}}
$est=['id'=>1,'rol'=>'estudiante'];$tec=['id'=>4,'rol'=>'tecnico'];$sup=['id'=>6,'rol'=>'supervisor'];$i=['usuario_id'=>1,'tecnico_id'=>4,'estado'=>'registrada'];
prueba('U01: dueño puede consultar',fn()=>puedeVer($est,$i));
prueba('U02: otro estudiante no puede consultar',fn()=>!puedeVer(['id'=>2,'rol'=>'estudiante'],$i));
prueba('U03: técnico asignado puede consultar',fn()=>puedeVer($tec,$i));
prueba('U04: técnico distinto no puede consultar',fn()=>!puedeVer(['id'=>5,'rol'=>'tecnico'],$i));
prueba('U05: supervisor puede consultar',fn()=>puedeVer($sup,$i));
prueba('U06: edición propia registrada',fn()=>editable($est,$i));
prueba('U07: edición después de evaluar prohibida',fn()=>!editable($est,array_replace($i,['estado'=>'en_evaluacion'])));
prueba('U08: las cinco transiciones autorizadas',fn()=>siguiente('registrada','supervisor')==='en_evaluacion'&&siguiente('en_evaluacion','supervisor')==='asignada'&&siguiente('asignada','tecnico')==='en_atencion'&&siguiente('en_atencion','tecnico')==='resuelta'&&siguiente('resuelta','supervisor')==='cerrada');
prueba('U09: estudiante no puede cambiar estado',fn()=>siguiente('registrada','estudiante')===null);
prueba('U10: técnico no puede cerrar',fn()=>siguiente('resuelta','tecnico')===null);
prueba('U11: estado cerrado no admite transición',fn()=>siguiente('cerrada','administrador')===null);
prueba('U12: rol no autorizado devuelve 403',fn()=>rechaza(fn()=>requiere($est,['administrador']),403));
prueba('U13: sin sesión devuelve 401',fn()=>rechaza(fn()=>requiere(null),401));
prueba('U14: ID no numérico rechazado',fn()=>rechaza(fn()=>idvalor('1 OR 1=1')));
prueba('U15: ID cero rechazado',fn()=>rechaza(fn()=>idvalor('0')));
prueba('U16: enum inválido rechazado',fn()=>rechaza(fn()=>opcion('urgente',NIVELES)));
prueba('U17: escape XSS',fn()=>e('<script>alert(1)</script>')==='&lt;script&gt;alert(1)&lt;/script&gt;');
prueba('U18: longitud Unicode',fn()=>len('áéí')===3);
prueba('U19: token CSRF incorrecto rechazado',function(){$_SESSION=['csrf'=>'abc'];$_POST=['csrf'=>'xyz'];return rechaza(fn()=>verificarToken(),403);});
prueba('U20: token CSRF válido aceptado',function(){$_SESSION=['csrf'=>'abc'];$_POST=['csrf'=>'abc'];verificarToken();return true;});
prueba('U21: JPEG real aceptado',fn()=>imagenValida(__DIR__.'/../public/assets/campus.jpg',filesize(__DIR__.'/../public/assets/campus.jpg'))==='image/jpeg');
prueba('U22: archivo no gráfico rechazado',fn()=>rechaza(fn()=>imagenValida(__FILE__,filesize(__FILE__))));
prueba('U23: foto superior a 4 MB rechazada',fn()=>rechaza(fn()=>imagenValida(__DIR__.'/../public/assets/campus.jpg',4194305)));
prueba('U24: contraseña seed bcrypt válida',fn()=>password_verify('Campus12345','$2y$12$8Q6Am/SfjLk.86jxJDZKluPcUhbUZdWYd6iLeultc/UMttX22o8DC'));
prueba('U25: contraseña incorrecta rechazada',fn()=>!password_verify('incorrecta','$2y$12$8Q6Am/SfjLk.86jxJDZKluPcUhbUZdWYd6iLeultc/UMttX22o8DC'));
prueba('U26: texto corto rechazado',function(){$_POST=['titulo'=>'abc'];return rechaza(fn()=>texto('titulo',5,160));});
echo "Total: $ok correctas, $fail fallidas\n";exit($fail?1:0);
