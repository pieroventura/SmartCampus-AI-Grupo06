<?php
declare(strict_types=1);

/** Scores normalizados de Bayes multinomial, conservando el modelo de U2. */
function distribucionBayes(array $m,string $tipo,array $tokens):array {
    $log=[];
    foreach($m[$tipo] as $clase=>$n){
        $den=array_sum($n)+count($m['v']);$s=0.0;
        foreach($tokens as $p)if(isset($m['v'][$p]))$s+=log((1+($n[$p]??0))/$den);
        $log[$clase]=$s;
    }
    $max=max($log);$scores=array_map(fn($v)=>exp($v-$max),$log);
    $sum=array_sum($scores);return array_map(fn($v)=>$v/$sum,$scores);
}
function distribucionesTexto(array $m,string $texto):array {
    $t=palabras($texto);
    return ['sub'=>distribucionBayes($m,'sub',$t),'nivel'=>distribucionBayes($m,'nivel',$t)];
}
function ganadorScore(array $scores):?string {
    arsort($scores,SORT_NUMERIC);$v=array_values($scores);
    return count($v)<2||abs($v[0]-$v[1])<1e-12?null:(string)array_key_first($scores);
}
function prediccionScores(array $m,array $scores):array {
    $sub=ganadorScore($scores['sub']);$nivel=ganadorScore($scores['nivel']);
    return ['categoria'=>$m['padre'][$sub]??null,'subcategoria'=>$sub,'prioridad'=>$nivel,'scores'=>$scores];
}
/** Validar scores completos, finitos y correspondientes exactamente al catálogo de entrenamiento. */
function validarScores(array $scores,array $m):array {
    $out=[];
    foreach(['sub','nivel'] as $t){
        $r=$scores[$t]??null;$keys=array_keys($m[$t]);
        if(!is_array($r)||count($r)!==count($keys)||array_diff($keys,array_keys($r)))throw new RuntimeException('Clases visuales incompatibles.');
        $s=0.0;
        foreach($keys as $k){
            $v=$r[$k];
            if((!is_float($v)&&!is_int($v))||!is_finite((float)$v)||$v<0||$v>1)throw new RuntimeException('Score visual inválido.');
            $s+=$v;
        }
        if(abs($s-1)>0.01||$s<=0)throw new RuntimeException('Distribución visual inválida.');
        foreach($keys as $k)$out[$t][$k]=$r[$k]/$s;
    }
    return $out;
}
function fusionarScores(array $texto,array $imagen,float $peso):array {
    if(!is_finite($peso)||$peso<0||$peso>1)throw new InvalidArgumentException('Peso de fusión inválido.');
    $r=[];
    foreach(['sub','nivel'] as $tipo){
        if(count($texto[$tipo])!==count($imagen[$tipo])||array_diff_key($texto[$tipo],$imagen[$tipo]))throw new RuntimeException('Clases distintas.');
        foreach($texto[$tipo] as $k=>$p)$r[$tipo][$k]=$peso*$p+(1-$peso)*$imagen[$tipo][$k];
    }
    return $r;
}
function jsonIA(mixed $x):string {return json_encode($x,JSON_UNESCAPED_UNICODE|JSON_THROW_ON_ERROR);}

/** Seleccionar solo evidencias vinculadas a la incidencia; nunca aceptar rutas del navegador. */
function evidenciaParaIA(int $id,?int $evidenciaId):?array {
    $f=$evidenciaId===null?
        one('SELECT id,ruta_archivo,tipo_archivo FROM evidencias WHERE incidencia_id=? ORDER BY id DESC LIMIT 1',[$id]):
        one('SELECT id,ruta_archivo,tipo_archivo FROM evidencias WHERE incidencia_id=? AND id=?',[$id,$evidenciaId]);
    if($evidenciaId!==null&&!$f)throw new Fallo('La fotografía no pertenece a esta incidencia.',422);
    if(!$f)return null;
    $n=$f['ruta_archivo'];
    if(!preg_match('/^[a-f0-9]{32,40}\.(jpg|png)$/D',$n))throw new RuntimeException('Referencia de archivo no válida.');
    $ruta=config()['storage'].'/'.$n;
    if(!is_file($ruta)||is_link($ruta))throw new RuntimeException('Evidencia no disponible.');
    $size=filesize($ruta);
    if($size===false||imagenValida($ruta,$size)!==$f['tipo_archivo'])throw new RuntimeException('Evidencia inválida.');
    $data=file_get_contents($ruta);
    if($data===false||strlen($data)!==$size)throw new RuntimeException('No se pudo leer la evidencia.');
    return ['id'=>(int)$f['id'],'tipo'=>$f['tipo_archivo'],'sha256'=>hash('sha256',$data),'data'=>$data];
}
function consultarVision(array $m,array $foto):array {
    $cfg=config();$token=(string)($cfg['ia_visual_token']??getenv('SMARTCAMPUS_VISION_TOKEN')?:'');
    if(preg_match('/[\r\n]/',$token))throw new RuntimeException('Token de visión inválido.');
    $timeout=max(5,min(90,(int)($cfg['ia_visual_timeout']??45)));
    $headers="Content-Type: application/json\r\nConnection: close\r\n";
    if($token!=='')$headers.="Authorization: Bearer ".$token."\r\n";
    $ctx=stream_context_create(['http'=>['method'=>'POST','timeout'=>$timeout,'follow_location'=>0,'header'=>$headers,
        'content'=>jsonIA(['imagen_base64'=>base64_encode($foto['data'])])]]);
    // La fotografía solo se envía a un proceso de la misma máquina.
    $raw=@file_get_contents('http://127.0.0.1:8092/clasificar-imagen',false,$ctx,0,65536);
    if($raw===false)throw new RuntimeException('Servicio visual no disponible. Inicia ia_visual/servidor.py.');
    $r=json_decode($raw,true,16,JSON_THROW_ON_ERROR);
    $labels=__DIR__.'/../ia_visual/etiquetas.json';
    if(($r['version']??null)!=='smartcampus-clip-zeroshot-v1'||($r['model']??null)!=='openai/clip-vit-base-patch32'
        ||($r['revision']??null)!=='3d74acf9a28c67741b2f4f2ea7635f0aaf6f0268'
        ||($r['image_sha256']??null)!==$foto['sha256']||($r['label_sha256']??null)!==hash_file('sha256',$labels)
        ||!is_array($r['scores']??null))throw new RuntimeException('Respuesta visual inválida o versión incompatible.');
    return ['scores'=>validarScores($r['scores'],$m),
        'config'=>['servicio'=>$r['version'],'modelo'=>$r['model'],'revision'=>$r['revision']??null,
            'etiquetas_sha256'=>$r['label_sha256'],'transformers'=>$r['transformers']??null,'dispositivo'=>$r['device']??null,
            'enfoque'=>'zero-shot','transporte'=>'http_local','costo_api'=>0]];
}
