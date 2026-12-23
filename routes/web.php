<?php

use App\Http\Controllers\CampusController;
use Illuminate\Support\Facades\Route;

Route::get('/', [CampusController::class, 'mostrar'])->name('inicio');
Route::get('/index.php', [CampusController::class, 'mostrar']);
Route::post('/index.php', [CampusController::class, 'guardar']);
Route::post('/', [CampusController::class, 'guardar'])->name('acciones');
foreach (['acceso', 'registro', 'incidencias', 'nuevo', 'editar', 'detalle', 'admin', 'estadisticas', 'evidencia', 'api_subcategorias'] as $pagina) {
    Route::get('/'.$pagina, [CampusController::class, 'mostrar'])->defaults('pagina', $pagina)->name($pagina);
    Route::post('/'.$pagina, [CampusController::class, 'guardar']);
}
