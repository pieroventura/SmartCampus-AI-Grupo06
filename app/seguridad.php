<?php
declare(strict_types=1);

/** Control persistente por IP y cuenta+IP; no almacena credenciales ni IPs en claro.
 * Se usa REMOTE_ADDR, nunca un X-Forwarded-For enviado por el cliente.
 * Si hay un proxy confiable, configurarlo en el servidor web para que REMOTE_ADDR sea correcto.
 */
function controlarIntentoAcceso(string $correo):void {
    $dir=rtrim((string)config()['storage'],'/\\').'/.seguridad';
    if(!is_dir($dir)&&!@mkdir($dir,0700,true)&&!is_dir($dir))
        throw new Fallo('No se pudo iniciar el control de acceso. Contacta al administrador.',503);
    $ip=(string)($_SERVER['REMOTE_ADDR']??'desconocida');
    $key=hash('sha256',$ip); $cuenta=hash('sha256',strtolower($correo));
    $path=$dir.'/'.$key.'.json';
    if(is_link($path))throw new Fallo('No se pudo iniciar el control de acceso.',503);
    $fp=@fopen($path,'c+');
    if(!$fp)throw new Fallo('No se pudo iniciar el control de acceso.',503);
    @chmod($path,0600);
    try{
        if(!flock($fp,LOCK_EX))throw new Fallo('No se pudo iniciar el control de acceso.',503);
        rewind($fp);$raw=stream_get_contents($fp,32768);
        $registro=$raw!==false&&$raw!==''?json_decode($raw,true):[];
        if(!is_array($registro))$registro=[];
        $now=time();$inicio=$now-60;
        $intentos=array_values(array_filter($registro,fn($r)=>is_array($r)&&is_int($r['t']??null)&&$r['t']>$inicio&&$r['t']<=$now&&is_string($r['c']??null)));
        $nCuenta=count(array_filter($intentos,fn($r)=>hash_equals($cuenta,$r['c'])));
        if(count($intentos)>=30||$nCuenta>=5)throw new Fallo('Demasiados intentos. Espera un minuto antes de reintentar.',429);
        $intentos[]=['t'=>$now,'c'=>$cuenta];
        $data=json_encode($intentos,JSON_THROW_ON_ERROR);
        rewind($fp);if(!ftruncate($fp,0)||fwrite($fp,$data)!==strlen($data)||!fflush($fp))
            throw new Fallo('No se pudo registrar el control de acceso.',503);
    }finally{@flock($fp,LOCK_UN);fclose($fp);}
}
function esHttps():bool {
    return !empty($_SERVER['HTTPS'])&&strtolower((string)$_SERVER['HTTPS'])!=='off';
}
function cerrarSesionSegura():void {
    $_SESSION=[];
    if(session_status()===PHP_SESSION_ACTIVE){
        $p=session_get_cookie_params();
        setcookie(session_name(),'', ['expires'=>time()-3600,'path'=>$p['path']?:'/',
            'secure'=>$p['secure'],'httponly'=>true,'samesite'=>'Lax']);
        session_destroy();
    }
}
function rutaCookieSesion():string {
    $dir=str_replace('\\','/',dirname((string)($_SERVER['SCRIPT_NAME']??'/index.php')));
    return $dir==='/'||$dir==='.'?'/':rtrim($dir,'/').'/';
}
