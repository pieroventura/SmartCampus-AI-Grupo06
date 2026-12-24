@include('encabezado')
@if(session('flash'))
    <div class="aviso exito" role="status">{{ session('flash') }}</div>
@endif
@if(session('flash_error'))
    <div class="aviso error" role="alert">{{ session('flash_error') }}</div>
@endif
@if($p === 'error')
    <section class="card empty"><h1>Algo no salió bien</h1><p>{{ $error }}</p><a href="{{ route('inicio') }}">Volver al inicio</a></section>
@else
    @include($vista)
@endif
@include('pie')
