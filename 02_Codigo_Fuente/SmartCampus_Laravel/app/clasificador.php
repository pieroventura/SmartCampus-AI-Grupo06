<?php
declare(strict_types=1);

// Modelo multinomial con suavizado de Laplace. U3 usa solo el conjunto de entrenamiento etiquetado.
function palabras(string $texto):array {
    $texto=strtolower(strtr($texto,['Á'=>'á','É'=>'é','Í'=>'í','Ó'=>'ó','Ú'=>'ú','Ñ'=>'ñ']));
    return preg_split('/[^a-záéíóúñü0-9]+/u',$texto,-1,PREG_SPLIT_NO_EMPTY);
}
function versionBayes(bool $usarU3=true):string {
    return $usarU3&&is_file(__DIR__.'/entrenamiento_u3.csv')?'bayes-2':'bayes-1';
}
function huellaBayes(bool $usarU3=true):string {
    $piloto=hash_file('sha256',__DIR__.'/piloto.csv');
    return versionBayes($usarU3)==='bayes-2'?hash('sha256',$piloto.':'.hash_file('sha256',__DIR__.'/entrenamiento_u3.csv')):$piloto;
}
function entrenar(bool $usarU3=true):array {
    $f=fopen(__DIR__.'/piloto.csv','r');
    if(!$f)throw new RuntimeException('Sin datos');
    $leer=fn()=>fgetcsv($f,0,';','"','');
    $leer(); $m=[];
    while(($r=$leer())!==false){
        if(count($r)!==8)throw new RuntimeException('Fila inválida');
        [$cat,$sub,$claves]=$r;
        $m['padre'][$sub]=$cat;
        $m['reglas'][$sub]=palabras($claves);
        foreach(['baja','media','alta'] as $k=>$nivel){
            foreach(['sub'=>$sub,'nivel'=>$nivel] as $tipo=>$clase){
                foreach(palabras($r[3+$k]) as $p){
                    $m['v'][$p]=true;
                    $m[$tipo][$clase][$p]=($m[$tipo][$clase][$p]??0)+1;
                }
            }
        }
    }
    fclose($f);
    if(count($m['padre']??[])!==15)throw new RuntimeException('Piloto incompleto');
    if(versionBayes($usarU3)==='bayes-2'){
        // Se conserva únicamente el catálogo y el diccionario U2; ajuste de 210 textos U3.
        $m['sub']=$m['nivel']=$m['v']=[];
        $f=fopen(__DIR__.'/entrenamiento_u3.csv','r');
        if(!$f)throw new RuntimeException('No se pudo leer entrenamiento U3.');
        $leer=fn()=>fgetcsv($f,0,';','"','');
        $cab=$leer();$ids=[];
        if($cab!==['id','categoria','subcategoria','prioridad','texto'])throw new RuntimeException('Cabecera de entrenamiento inválida.');
        while(($r=$leer())!==false){
            if(count($r)!==5)throw new RuntimeException('Fila de entrenamiento U3 inválida.');
            [$id,$cat,$sub,$nivel,$texto]=$r;
            if(!preg_match('/^INC-[0-9]{3}$/D',$id)||isset($ids[$id])||($m['padre'][$sub]??null)!==$cat||
                !in_array($nivel,['baja','media','alta'],true)||trim($texto)==='')throw new RuntimeException('Datos de entrenamiento inválidos.');
            $ids[$id]=true;
            foreach(palabras($texto) as $p){
                $m['v'][$p]=true;
                foreach(['sub'=>$sub,'nivel'=>$nivel] as $tipo=>$clase)$m[$tipo][$clase][$p]=($m[$tipo][$clase][$p]??0)+1;
            }
        }
        fclose($f);
        if(count($ids)!==210||count($m['sub'])!==15||count($m['nivel'])!==3)throw new RuntimeException('Entrenamiento U3 incompleto.');
    }
    return $m;
}
function predecir(array $m,string $tipo,array $tokens):?string {
    $scores=[];
    foreach($m[$tipo] as $clase=>$n){
        $den=array_sum($n)+count($m['v']);
        $s=0.0;
        foreach($tokens as $p)if(isset($m['v'][$p]))$s+=log((1+($n[$p]??0))/$den);
        $scores[$clase]=$s;
    }
    arsort($scores);
    $valores=array_values($scores);
    return $valores[0]-$valores[1]<1e-9?null:array_key_first($scores);
}
function sugerir(array $m,string $texto,string $metodo):array {
    $t=palabras($texto);
    if($metodo==='reglas'){
        $sub=null;
        foreach($m['reglas'] as $nombre=>$lista)if(array_intersect($lista,$t)){$sub=$nombre;break;}
        $nivel=array_intersect($t,['riesgo','inunda','paraliza','emergencia'])?'alta':
            (array_intersect($t,['leve','superficial','rayón'])?'baja':'media');
    }else{
        $sub=predecir($m,'sub',$t);
        $nivel=predecir($m,'nivel',$t);
    }
    return ['categoria'=>$m['padre'][$sub]??null,'subcategoria'=>$sub,'prioridad'=>$nivel];
}

// Transporte opcional para demostrar la separación cliente-servidor en la misma PC.
function consultarModelo(array $m,string $texto):array {
    $ctx=stream_context_create(['http'=>['method'=>'POST','timeout'=>3.0,'follow_location'=>0,
        'header'=>"Content-Type: application/json\r\nConnection: close\r\n",
        'content'=>json_encode(['texto'=>$texto],JSON_THROW_ON_ERROR)]]);
    $raw=@file_get_contents('http://127.0.0.1:8091/clasificar',false,$ctx,0,4096);
    if($raw===false)throw new RuntimeException('Servicio no disponible');
    $r=json_decode($raw,true,8,JSON_THROW_ON_ERROR);
    $s=$r['prediccion']??null;
    if(($r['version']??null)!==versionBayes()||($r['huella']??null)!==huellaBayes()
        ||!is_array($s)||array_diff(['categoria','subcategoria','prioridad'],array_keys($s))
        ||!in_array($s['prioridad'],[null,'alta','media','baja'],true)
        ||($s['subcategoria']!==null&&!isset($m['padre'][$s['subcategoria']]))
        ||($m['padre'][$s['subcategoria']]??null)!==$s['categoria'])throw new RuntimeException('Respuesta inválida');
    return $s;
}
