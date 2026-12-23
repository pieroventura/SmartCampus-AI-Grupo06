
<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="theme-color" content="#99052d"><title>SmartCampus AI · Tu campus, tu comunidad</title><link rel="stylesheet" href="assets/style.css"><script src="assets/app.js" defer></script></head>
<body class="<?=$u?'signed-in':($p==='inicio'?'guest landing-page':'guest')?>"><a class="skip" href="#main">Ir al contenido</a>
<?php if($u):?>
<aside class="sidebar"><a class="brand" href="index.php"><span class="logo"><?=ico('cap')?></span><span>SmartCampus AI</span></a>
<nav aria-label="Navegación principal"><div class="nav-label">Menú principal</div>
<a class="nav-item <?=$p==='inicio'?'active':''?>" href="index.php"><?=ico('home')?> Inicio</a>
<a class="nav-item <?=in_array($p,['incidencias','detalle'])?'active':''?>" href="{{ route('incidencias') }}"><?=ico('list')?> <?=gestor($u)?'Incidencias del campus':($u['rol']==='tecnico'?'Mis asignaciones':'Mis incidencias')?></a>
<?php if(reportante($u)):?><a class="nav-item <?=in_array($p,['nuevo','editar'])?'active':''?>" href="{{ route('nuevo') }}"><?=ico('plus')?> Registrar incidencia</a><?php endif;?>
<a class="nav-item" href="{{ route('incidencias') }}#listado"><?=ico('activity')?> Seguimiento</a>
<?php if(gestor($u)):?><a class="nav-item <?=$p==='estadisticas'?'active':''?>" href="{{ route('estadisticas') }}"><?=ico('chart')?> Estadísticas</a><?php endif;?>
<?php if($u['rol']==='administrador'):?><div class="nav-label nav-divider">Gestión</div>
<a class="nav-item <?=$p==='admin'?'active':''?>" href="{{ route('admin') }}#usuarios"><?=ico('users')?> Usuarios</a>
<a class="nav-item" href="{{ route('admin') }}#categorias"><?=ico('layers')?> Categorías</a>
<a class="nav-item" href="{{ route('admin') }}#ubicaciones"><?=ico('pin')?> Ubicaciones</a>
<a class="nav-item" href="{{ route('admin') }}#auditorias"><?=ico('shield')?> Auditoría</a><?php endif;?>
<div class="nav-divider signout"><form method="post" data-ajax><?php hidden('salir');?><button class="nav-item logout"><?=ico('logout')?> Cerrar sesión</button></form></div></nav></aside>
<div class="workspace"><header class="topbar"><form class="top-search" method="get" action="index.php"><input type="hidden" name="p" value="incidencias"><label class="sr-only" for="global-search">Buscar incidencias</label><?=ico('search')?><input id="global-search" name="buscar" maxlength="100" value="<?=$p==='incidencias'?e(get('buscar')):''?>" placeholder="Buscar incidencia por título o descripción…"><button class="sr-only" type="submit">Buscar</button></form><div class="profile"><span class="avatar"><?=ico('user')?></span><div><strong>{{ $u['nombre'] }}</strong><small>{{ etiqueta($u['rol']) }}</small></div></div></header>
<?php else:?><header class="guest-header"><div class="wrap nav"><a class="brand" href="index.php"><span class="logo"><?=ico('cap')?></span><span>SmartCampus AI</span></a><nav aria-label="Navegación principal"><a class="<?=$p==='inicio'?'active':''?>" href="index.php"><?=ico('home')?> Inicio</a><?php if($p==='inicio'):?><a href="#servicios">Servicios</a><a href="#como-funciona">Cómo funciona</a><a href="#comunidad">Comunidad</a><?php else:?><a class="<?=$p==='registro'?'active':''?>" href="{{ route('registro') }}">Crear cuenta</a><?php endif;?><a class="btn" href="{{ route('acceso') }}"><?=ico('user')?> Iniciar sesión</a></nav></div></header><div class="workspace">
<?php endif;?><main id="main" class="wrap main"><div id="global-error" class="aviso error" role="alert" hidden></div>
