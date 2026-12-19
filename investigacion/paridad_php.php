<?php
declare(strict_types=1);
if(PHP_SAPI!=='cli')exit;
require __DIR__.'/../app/clasificador.php';
require __DIR__.'/../app/multimodal.php';
$m2=entrenar(false);$m3=entrenar();
$f=fopen(__DIR__.'/dataset/casos.csv','r');
$cab=fgetcsv($f,0,';','"','');$cab[0]=preg_replace('/^\xEF\xBB\xBF/','',$cab[0]);
while(($r=fgetcsv($f,0,';','"',''))!==false){
    $x=array_combine($cab,$r);
    if($x['particion']==='entrenamiento')continue;
    $text=$x['titulo'].' '.$x['descripcion'];
    echo json_encode(['id'=>$x['id'],'reglas'=>sugerir($m2,$text,'reglas'),
        'bayes_u2'=>sugerir($m2,$text,'ia'),'bayes_u3'=>sugerir($m3,$text,'ia')],JSON_UNESCAPED_UNICODE|JSON_THROW_ON_ERROR).PHP_EOL;
}
fclose($f);
