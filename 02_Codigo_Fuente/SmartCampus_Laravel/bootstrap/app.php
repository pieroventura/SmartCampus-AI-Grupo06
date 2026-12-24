<?php
use Illuminate\Foundation\Application;
use Illuminate\Foundation\Configuration\Middleware;
use App\Http\Middleware\CampusSession;

foreach (['funciones','clasificador','multimodal','evaluacion','acciones','vistas'] as $archivo) {
    require_once __DIR__.'/../app/'.$archivo.'.php';
}
return Application::configure(basePath: dirname(__DIR__))
    ->withRouting(web: __DIR__.'/../routes/web.php')
    ->withMiddleware(function (Middleware $middleware) {
        $middleware->web(prepend: [CampusSession::class]);
    })
    ->withExceptions(function ($exceptions) {
        $exceptions->render(function (Illuminate\Session\TokenMismatchException $e) {
            return response()->json(['ok'=>false,'mensaje'=>'Recarga el formulario.'],403);
        });
    })->create();
