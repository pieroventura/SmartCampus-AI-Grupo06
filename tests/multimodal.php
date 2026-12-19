<?php
declare(strict_types=1);
// Pruebas técnicas. No reportan exactitud ni fingen predicciones reales.
require __DIR__.'/../app/funciones.php';
require __DIR__.'/../app/clasificador.php';
require __DIR__.'/../app/multimodal.php';
$pruebas=0;
function verificar(bool $ok,string $nombre):void{
    global $pruebas;
    if(!$ok)throw new RuntimeException('FALLO: '.$nombre);
    echo "OK | $nombre\n";$pruebas++;
}
$m=entrenar();
$t=distribucionesTexto($m,'El proyector no muestra imagen');
verificar(count($t['sub'])===15&&count($t['nivel'])===3,'Clases textuales completas');
verificar(abs(array_sum($t['sub'])-1)<1e-10&&abs(array_sum($t['nivel'])-1)<1e-10,'Distribuciones normalizadas');
verificar(validarScores($t,$m)!==[],'Validación acepta distribuciones completas');
$f=fusionarScores($t,$t,0.5);
verificar(abs(array_sum($f['sub'])-1)<1e-10&&abs(array_sum($f['nivel'])-1)<1e-10,'Fusión preserva suma uno');
verificar(ganadorScore(['a'=>0.5,'b'=>0.5])===null,'Empate produce abstención');
verificar(fusionarScores($t,$t,1.0)===$t,'Peso uno conserva texto');
try{validarScores(['sub'=>[],'nivel'=>[]],$m);verificar(false,'Clases incompletas');}
catch(RuntimeException $e){verificar($e->getMessage()==='Clases visuales incompatibles.','Rechaza clases incompletas');}
try{fusionarScores($t,$t,1.2);verificar(false,'Peso inválido');}
catch(InvalidArgumentException $e){verificar(true,'Rechaza peso inválido');}
echo "Total: $pruebas pruebas técnicas.\n";
