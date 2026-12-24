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
    $ruta=config('campus')['storage'].'/'.$n;
    if(!is_file($ruta)||is_link($ruta))throw new RuntimeException('Evidencia no disponible.');
    $size=filesize($ruta);
    if($size===false||imagenValida($ruta,$size)!==$f['tipo_archivo'])throw new RuntimeException('Evidencia inválida.');
    $data=file_get_contents($ruta);
    if($data===false||strlen($data)!==$size)throw new RuntimeException('No se pudo leer la evidencia.');
    return ['id'=>(int)$f['id'],'tipo'=>$f['tipo_archivo'],'sha256'=>hash('sha256',$data),'data'=>$data];
}
function modeloVisualEsperado():array {
    $modo=(string)(config('campus')['ia_visual_modelo']??'clip');
    if($modo==='clip')return ['id'=>'openai/clip-vit-base-patch32','version'=>'smartcampus-clip-zeroshot-v1',
        'revision'=>'3d74acf9a28c67741b2f4f2ea7635f0aaf6f0268','nombre'=>'CLIP ViT-B/32 zero-shot v1','fusion'=>'CLIP','enfoque'=>'zero-shot'];
    if($modo==='auxiliar'){
        $archivos=[__DIR__.'/../investigacion/dataset/casos.csv',__DIR__.'/../investigacion/evaluar_experimento.py',__DIR__.'/../ia_visual/auxiliar.py'];
        $hashes=[];foreach($archivos as $a){if(!is_file($a))throw new RuntimeException('Falta investigación auxiliar.');$hashes[]=hash_file('sha256',$a);}
        return ['id'=>'smartcampus/vision-auxiliar-logreg','version'=>'smartcampus-auxiliar-logreg-v1',
            'revision'=>hash('sha256',implode(':',$hashes)),'nombre'=>'Visión auxiliar LogReg (sintética)','fusion'=>'LogReg auxiliar','enfoque'=>'auxiliar_sintetico'];
    }
    throw new RuntimeException('Modelo de visión no permitido.');
}
function destinoVision(string $url,string $token,bool $permitirRemoto):array {
    if($token!==''&&(!preg_match('/^[A-Za-z0-9._~\-]{32,256}$/D',$token)))throw new RuntimeException('Token de visión inválido.');
    if($url==='http://127.0.0.1:8092/clasificar-imagen')return ['url'=>$url,'transporte'=>'http_local'];
    if(!$permitirRemoto||strlen($token)<32||!filter_var($url,FILTER_VALIDATE_URL))throw new RuntimeException('Servicio remoto no autorizado o sin token.');
    $u=parse_url($url);
    if(!$u||strtolower($u['scheme']??'')!=='https'||empty($u['host'])||isset($u['user'])||isset($u['pass'])||
        isset($u['query'])||isset($u['fragment'])||!str_ends_with($u['path']??'','/clasificar-imagen'))throw new RuntimeException('Se requiere una URL HTTPS de clasificación autorizada.');
    return ['url'=>$url,'transporte'=>'https_remoto'];
}
function consultarVision(array $m,array $foto,bool $consentimientoRemoto=false):array {
    $cfg=config('campus');$token=(string)($cfg['ia_visual_token']??'');
    $dest=destinoVision((string)($cfg['ia_visual_url']??'http://127.0.0.1:8092/clasificar-imagen'),$token,!empty($cfg['ia_visual_remota_autorizada']));
    if($dest['transporte']!=='http_local'&&!$consentimientoRemoto)throw new RuntimeException('No se autorizó el envío de la foto al servicio remoto.');
    $esperado=modeloVisualEsperado();
    $timeout=max(5,min(90,(int)($cfg['ia_visual_timeout']??45)));
    $headers="Content-Type: application/json\r\nConnection: close\r\n";
    if($token!=='')$headers.="Authorization: Bearer ".$token."\r\n";
    $ctx=stream_context_create(['http'=>['method'=>'POST','timeout'=>$timeout,'follow_location'=>0,'max_redirects'=>0,'header'=>$headers,
        'content'=>jsonIA(['imagen_base64'=>base64_encode($foto['data'])])],
        'ssl'=>['verify_peer'=>true,'verify_peer_name'=>true,'allow_self_signed'=>false]]);
    // Solo destino fijo del administrador; no se toma la URL de solicitudes del usuario.
    $raw=@file_get_contents($dest['url'],false,$ctx,0,65536);
    if($raw===false)throw new RuntimeException('Servicio visual no disponible.');
    $r=json_decode($raw,true,16,JSON_THROW_ON_ERROR);
    $labels=__DIR__.'/../ia_visual/etiquetas.json';
    if(($r['version']??null)!==$esperado['version']||($r['model']??null)!==$esperado['id']
        ||($r['revision']??null)!==$esperado['revision']||($r['image_sha256']??null)!==$foto['sha256']
        ||($r['label_sha256']??null)!==hash_file('sha256',$labels)||!is_array($r['scores']??null))
      throw new RuntimeException('Respuesta visual inválida o versión incompatible.');
    return ['scores'=>validarScores($r['scores'],$m),
        'config'=>['servicio'=>$r['version'],'modelo'=>$r['model'],'revision'=>$r['revision'],
            'etiquetas_sha256'=>$r['label_sha256'],'transformers'=>$r['transformers']??null,'sklearn'=>$r['sklearn']??null,
            'dispositivo'=>$r['device']??null,'enfoque'=>$esperado['enfoque'],'transporte'=>$dest['transporte'],
            'consentimiento_remoto'=>$dest['transporte']==='https_remoto'?$consentimientoRemoto:null,'costo_api'=>0]];
}
