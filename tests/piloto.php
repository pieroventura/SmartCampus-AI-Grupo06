<?php
declare(strict_types=1);
if(PHP_SAPI!=='cli')exit;
require __DIR__.'/../app/clasificador.php';
$m=entrenar(false); // conserva experimento de U2
$f=fopen(__DIR__.'/../app/piloto.csv','r');
fgetcsv($f,0,';','"','');
while($r=fgetcsv($f,0,';','"','')){
    foreach(['reglas','ia'] as $metodo){
        $s=sugerir($m,$r[6],$metodo);
        echo json_encode([$metodo,$r[6],$s],JSON_THROW_ON_ERROR).PHP_EOL;
    }
}
