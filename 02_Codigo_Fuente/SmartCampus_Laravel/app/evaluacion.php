<?php
declare(strict_types=1);

/** Agrupa comparaciones nuevas, y conserva la lectura de ejecuciones de U2. */
function loteActualIA(int $id):array {
    $ultimo=one('SELECT id,lote FROM clasificaciones WHERE incidencia_id=? ORDER BY id DESC LIMIT 1',[$id]);
    if(!$ultimo)return [];
    if($ultimo['lote']!==null)return rows('SELECT * FROM clasificaciones WHERE incidencia_id=? AND lote=? ORDER BY id',[$id,$ultimo['lote']]);
    return array_reverse(rows('SELECT * FROM clasificaciones WHERE incidencia_id=? AND lote IS NULL ORDER BY id DESC LIMIT 2',[$id]));
}
function propuestaRevisadaIA(array $filas):?array {
    foreach($filas as $fila)if($fila['decision']!==null)return $fila;
    return null;
}
function propuestasIA(array $filas):array {
    return array_values(array_filter($filas,fn($r)=>$r['metodo']==='ia'&&$r['salida']!==null&&$r['error']===null));
}
function revisionPendienteIA(int $id):bool {
    $f=loteActualIA($id);return !propuestaRevisadaIA($f)&&count(propuestasIA($f))>0;
}
function registrarIA(int $id,string $lote,string $tipo,string $modelo,array $entrada,?array $salida,array $cfg,int $ms,?string $error):void {
    q('INSERT INTO clasificaciones(incidencia_id,metodo,modalidad,lote,modelo,entrada,salida,configuracion,tiempo_ms,error) VALUES(?,?,?,?,?,?,?,?,?,?)',
        [$id,$tipo==='reglas'?'reglas':'ia',$tipo,$lote,$modelo,jsonIA($entrada),$salida===null?null:jsonIA($salida),jsonIA($cfg),$ms,$error]);
}
function msIA(int $inicio):int{return (int)ceil((hrtime(true)-$inicio)/1e6);}

/** Actualización U3: cuatro condiciones por lote. Se conserva la decisión humana. */
function evaluarReporte(array $u,string $accion):never {
    requiere($u,GESTORES);$id=idvalor(post('id'));
    $mensaje=transaccion(function()use($u,$accion,$id){
        $i=incidencia($id,$u,true);
        if($i['estado']!=='en_evaluacion')throw new Fallo('El reporte ya no está en evaluación.',409);
        $filas=loteActualIA($id);
        if(propuestaRevisadaIA($filas))throw new Fallo('La comparación ya fue revisada.',409);
        if($accion==='analizar'){
            @set_time_limit(120);
            // La misma fotografía y el mismo texto se utilizan para el lote.
            $seleccion=post('evidencia_id')===''?null:idvalor(post('evidencia_id'));
            $entrada=['titulo'=>$i['titulo'],'descripcion'=>$i['descripcion']];
            $texto=implode(' ',$entrada);
            $lote=bin2hex(random_bytes(16));$foto=null;$errorFoto=null;
            try{$foto=evidenciaParaIA($id,$seleccion);}catch(Fallo $e){throw $e;}catch(Throwable $e){$errorFoto='No se pudo leer la evidencia adjunta.';}
            $entradaFoto=$foto?['evidencia_id'=>$foto['id'],'sha256'=>$foto['sha256'],'tipo'=>$foto['tipo']]:['evidencia_id'=>$seleccion];
            $cfgBase=['piloto_sha256'=>is_file(__DIR__.'/piloto.csv')?hash_file('sha256',__DIR__.'/piloto.csv'):null,'entrenamiento_sha256'=>is_file(__DIR__.'/entrenamiento_u3.csv')?hash_file('sha256',__DIR__.'/entrenamiento_u3.csv'):null,
                'bayes_version'=>versionBayes(),'bayes_huella'=>huellaBayes(),'costo_api'=>0];
            $modeloVision=modeloVisualEsperado();
            $m=null;$scoresTexto=null;$scoresVision=null;$cfgVision=[];$msTexto=0;$msVision=0;$resultados=0;
            $inicio=hrtime(true);$salida=null;$err=null;
            try{$m=entrenar();$salida=sugerir($m,$texto,'reglas');}catch(Throwable $e){$err='No se pudo ejecutar el diccionario de reglas.';}
            registrarIA($id,$lote,'reglas','Palabras v1',$entrada,$salida,$cfgBase,msIA($inicio),$err);
            $inicio=hrtime(true);$salida=null;$err=null;
            $http=(bool)(config('campus')['ia_http']??false);
            try{
                $m??=entrenar();$scoresTexto=distribucionesTexto($m,$texto);
                $salida=$http?consultarModelo($m,$texto):sugerir($m,$texto,'ia');
                $salida['scores']=$scoresTexto;$resultados++;
            }catch(Throwable $e){$scoresTexto=null;$err='No se pudo ejecutar Bayes. Revisa el servicio textual y los archivos de entrenamiento.';}
            $msTexto=msIA($inicio);
            $cfgTexto=$cfgBase+['alfa'=>1,'transporte'=>$http?'http_local':'local','scores'=>'bayes_multinomial_normalizado'];
            registrarIA($id,$lote,'texto',(versionBayes()==='bayes-2'?'Bayes multinomial v2 (U3)':'Bayes multinomial v1'),$entrada,$salida,$cfgTexto,$msTexto,$err);
            // CLIP analiza los píxeles de la foto, sin recibir título ni descripción.
            $inicio=hrtime(true);$salida=null;$err=null;
            try{
                if(!$foto)throw new RuntimeException($errorFoto??'No aplica: la incidencia no tiene una fotografía utilizable.');
                $m??=entrenar();$r=consultarVision($m,$foto,post('consentimiento_imagen')==='1');$scoresVision=$r['scores'];$cfgVision=$r['config'];
                $salida=prediccionScores($m,$scoresVision);$resultados++;
            }catch(Throwable $e){
                $scoresVision=null;
                $err=!$foto?($errorFoto??'No aplica: la incidencia no tiene una fotografía utilizable.'):
                    (str_contains($e->getMessage(),'autorizó el envío')?'Envío remoto de la evidencia no autorizado.':'No se pudo ejecutar el modelo visual. Comprueba el servicio y la configuración.');
            }
            $msVision=msIA($inicio);
            registrarIA($id,$lote,'imagen',$modeloVision['nombre'],$entradaFoto,$salida,
                $cfgBase+$cfgVision+['modelo'=>$modeloVision['id'],'enfoque'=>$modeloVision['enfoque']],$msVision,$err);
            // Fusión tardía: mezcla las dos distribuciones normalizadas por tarea.
            $inicio=hrtime(true);$salida=null;$err=null;$peso=(float)(config('campus')['ia_peso_texto']??0.5);
            try{
                if($scoresTexto===null||$scoresVision===null)throw new RuntimeException('Modalidad faltante.');
                $salida=prediccionScores($m,fusionarScores($scoresTexto,$scoresVision,$peso));$resultados++;
            }catch(Throwable $e){$err='No aplica: se requieren análisis de texto e imagen válidos.';}
            registrarIA($id,$lote,'multimodal',(versionBayes()==='bayes-2'?'Bayes v2 + ':'Bayes + ').$modeloVision['fusion'].' (fusion v1)',$entrada+['evidencia'=>$entradaFoto],$salida,
                $cfgBase+['texto'=>$cfgTexto,'imagen'=>$cfgVision,'peso_texto'=>$peso,'peso_imagen'=>1-$peso,
                    'metodo'=>'fusion_tardia','tiempos_componentes_ms'=>['texto'=>$msTexto,'imagen'=>$msVision]],
                $msTexto+$msVision+msIA($inicio),$err);
            auditoria((int)$u['id'],'analizar','incidencias',$id,['lote'=>$lote,'evidencia_id'=>$foto['id']??null,'modalidades_ia_validas'=>$resultados]);
            return $resultados===3?'Comparación de cuatro métodos lista. Revisa las sugerencias.':
                'Comparación registrada. Revisa los resultados disponibles y los motivos de las modalidades no ejecutadas.';
        }
        if($accion!=='revisar')throw new Fallo('Acción no permitida.',400);
        $ejecucion=idvalor(post('ejecucion'));$elegida=null;
        foreach(propuestasIA($filas) as $f)if((int)$f['id']===$ejecucion){$elegida=$f;break;}
        if(!$elegida)throw new Fallo('La propuesta no está disponible para revisión.',409);
        $decision=opcion(post('decision'),['aceptada','corregida','descartada']);
        $datos=['decision'=>$decision,'incidencia'=>$id,'lote'=>$elegida['lote'],'modalidad'=>$elegida['modalidad']??'texto'];
        if($decision!=='descartada'){
            $s=json_decode($elegida['salida'],true,512,JSON_THROW_ON_ERROR);
            $sql='SELECT c.id categoria,s.id subcategoria FROM subcategorias s JOIN categorias c ON c.id=s.categoria_id WHERE ';
            if($decision==='aceptada'){
                $par=one($sql.'c.nombre=? AND s.nombre=?',[$s['categoria'],$s['subcategoria']]);
                $nivel=opcion((string)$s['prioridad'],NIVELES);
            }else{
                $par=one($sql.'s.id=?',[idvalor(post('subcategoria_id'))]);$nivel=opcion(post('prioridad'),NIVELES);
            }
            if(!$par)throw new Fallo('El catálogo cambió. Corrige la propuesta manualmente.');
            q('UPDATE incidencias SET categoria_id=?,subcategoria_id=?,prioridad=? WHERE id=?',[$par['categoria'],$par['subcategoria'],$nivel,$id]);
            $datos+=['final'=>$par,'prioridad'=>$nivel,'anterior'=>[$i['categoria_id'],$i['subcategoria_id'],$i['prioridad']]];
        }
        q('UPDATE clasificaciones SET supervisor_id=?,decision=?,fecha_revision=NOW() WHERE id=?',[$u['id'],$decision,$ejecucion]);
        auditoria((int)$u['id'],'revisar','clasificaciones',$ejecucion,$datos);
        return 'Revisión registrada.';
    });
    resultado($mensaje,'index.php?p=detalle&id='.$id);
}
function nombreModalidadIA(array $fila):string {
    $labels=['reglas'=>'Reglas por palabras clave','texto'=>'IA textual','imagen'=>'IA visual','multimodal'=>'IA multimodal'];
    return $labels[$fila['modalidad']??($fila['metodo']==='reglas'?'reglas':'texto')]??'Clasificación';
}
function bloqueAnalisis(array $i):void {
    $id=(int)$i['id'];$filas=loteActualIA($id);$actual=$i['estado']==='en_evaluacion';
    if(!$actual&&!$filas)return;
    $revisada=propuestaRevisadaIA($filas);$opciones=propuestasIA($filas);
    $fotos=rows('SELECT id,fecha_creacion FROM evidencias WHERE incidencia_id=? ORDER BY id DESC',[$id]);
    ?>
    <section class="card spaced">
    <h2>Clasificación inteligente de la incidencia</h2>
    <?php if((config('campus')['ia_visual_modelo']??'clip')==='auxiliar'):?><p class="ia-error">Modo experimental auxiliar (Regresión logística entrenada con ilustraciones sintéticas). No es CLIP ni debe utilizarse para decisiones reales.</p><?php endif;?>
    <p class="muted">Compara texto, fotografía y su combinación. Las sugerencias son experimentales; la prioridad real debe confirmarse considerando el impacto y el contexto.</p>
    <?php if($filas):?>
    <div class="ia-resultados">
    <?php foreach($filas as $fila):
        $s=json_decode($fila['salida']??'null',true);$tipo=$fila['modalidad']??($fila['metodo']==='reglas'?'reglas':'texto');?>
        <article class="ia-resultado">
        <h3><?=e(nombreModalidadIA($fila))?></h3>
        <p class="muted"><?=e($fila['modelo'])?> · <?=(int)$fila['tiempo_ms']?> ms</p>
        <?php if($fila['error']!==null):?><p class="ia-error"><?=e($fila['error'])?></p>
        <?php else:?><dl><dt>Categoría</dt><dd><?=e($s['categoria']??'Sin sugerencia')?></dd>
        <dt>Subcategoría</dt><dd><?=e($s['subcategoria']??'Sin sugerencia')?></dd>
        <dt>Prioridad sugerida</dt><dd><?=e($s['prioridad']??'Sin determinar')?></dd></dl>
        <?php if(is_array($s['scores']??null)):?>
        <details><summary>Scores relativos del modelo</summary>
        <?php foreach(['sub'=>'Subcategoría','nivel'=>'Prioridad'] as $key=>$label):
          $scores=$s['scores'][$key]??[];arsort($scores,SORT_NUMERIC);?>
          <p><strong><?=e($label)?></strong></p>
          <?php foreach(array_slice($scores,0,3,true) as $k=>$v):?><p class="muted"><?=e($k)?>: <?=e(number_format($v*100,1))?> %</p><?php endforeach;?>
        <?php endforeach;?>
        </details>
        <?php endif;?>
        <?php endif;?>
        <?php if($tipo==='imagen'||$tipo==='multimodal'):
           $ent=json_decode($fila['entrada'],true);$eid=$ent['evidencia_id']??$ent['evidencia']['evidencia_id']??null;
           if($eid):?><p class="muted">Fotografía #<?=(int)$eid?></p><?php endif;
        endif;?>
        </article>
    <?php endforeach;?>
    </div>
    <?php endif;?>
    <?php if($revisada):?>
        <p><strong>Propuesta <?=e($revisada['decision'])?></strong> · <?=e(nombreModalidadIA($revisada))?> · <?=e($revisada['fecha_revision'])?></p>
    <?php elseif($actual):?>
        <form method="post" data-ajax><?php hidden('analizar',$id);?>
        <?php if($fotos):?><label>Fotografía para comparar<select name="evidencia_id">
            <?php foreach($fotos as $f):?><option value="<?=(int)$f['id']?>">Evidencia #<?=(int)$f['id']?> · <?=e($f['fecha_creacion'])?></option><?php endforeach;?>
        </select></label><?php else:?><p class="muted">Sin fotografía: solo se ejecutan las condiciones de texto.</p><?php endif;?>
        <?php if(!empty(config('campus')['ia_visual_remota_autorizada'])&&(config('campus')['ia_visual_url']??'')!=='http://127.0.0.1:8092/clasificar-imagen'):?>
        <label><input type="checkbox" name="consentimiento_imagen" value="1"> Confirmo que la evidencia está autorizada para procesarse en el servicio externo configurado.</label>
        <?php endif;?>
        <button class="btn"><?=$filas?'Volver a comparar':'Comparar reglas e IA'?></button>
        <div class="form-error" role="alert" hidden></div>
        </form>
        <?php if($opciones):?><h3>Revisión del supervisor</h3>
        <p class="muted">Elige una propuesta para aceptar o corregir. Descartar conserva la clasificación original. Solo se registra una decisión por comparación.</p>
        <?php foreach($opciones as $fila):$s=json_decode($fila['salida'],true);?>
        <details class="ia-revision"><summary><?=e(nombreModalidadIA($fila))?></summary>
          <?php foreach(['aceptada'=>'Aceptar sugerencia','corregida'=>'Guardar corrección','descartada'=>'Descartar comparación'] as $v=>$nombre):
            if($v==='aceptada'&&(empty($s['subcategoria'])||empty($s['prioridad'])))continue;?>
            <form method="post" data-ajax class="revision-ia"><?php hidden('revisar',$id);?>
            <input type="hidden" name="ejecucion" value="<?=(int)$fila['id']?>"><input type="hidden" name="decision" value="<?=e($v)?>">
            <?php if($v==='corregida'):?>
              <label>Categoría y subcategoría<select required name="subcategoria_id"><?php opciones(rows("SELECT s.id,CONCAT(c.nombre,' / ',s.nombre) nombre FROM subcategorias s JOIN categorias c ON c.id=s.categoria_id ORDER BY c.nombre,s.nombre"));?></select></label>
              <label>Prioridad<select name="prioridad"><?php niveles($s['prioridad']??$i['urgencia']);?></select></label>
            <?php endif;?><button class="btn secondary"><?=e($nombre)?></button><div class="form-error" hidden role="alert"></div></form>
          <?php endforeach;?>
        </details>
        <?php endforeach;?>
        <?php endif;?>
    <?php endif;?>
    </section><?php
}
function avisos(array $u):void {
    [$scope,$args]=alcance($u);
    $eventos=gestor($u)?"'registrada','resuelta'":(reportante($u)?"'asignada','en_atencion','resuelta','cerrada'":"'asignada'");
    $lista=rows("SELECT i.id,i.titulo,h.fecha,h.estado_nuevo FROM historial_estados h JOIN incidencias i ON i.id=h.incidencia_id WHERE ($scope) AND h.estado_nuevo IN ($eventos) ORDER BY h.id DESC LIMIT 6",$args);
    if(!$lista)return;?>
    <details class="card novedades"><summary>Actividad reciente · <?=count($lista)?> avisos</summary>
    <?php foreach($lista as $r):?><p><a href="index.php?p=detalle&amp;id=<?=(int)$r['id']?>"><?=e($r['titulo'])?></a> · <?=e(etiqueta($r['estado_nuevo']))?> · <?=e($r['fecha'])?></p><?php endforeach;?></details>
    <?php
}
