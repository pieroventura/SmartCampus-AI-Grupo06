<?php

namespace App\Http\Middleware;

use Closure;
use Illuminate\Http\Request;

class CampusSession
{
    public function handle(Request $request, Closure $next)
    {
        // Compatibilidad con el nombre de campo de los formularios originales.
        if ($request->isMethod('POST') && ! $request->has('_token')) {
            $request->merge(['_token' => $request->input('csrf')]);
        }
        $response = $next($request);
        $response->headers->set('X-Frame-Options', 'DENY');
        $response->headers->set('X-Content-Type-Options', 'nosniff');
        $response->headers->set('Referrer-Policy', 'same-origin');
        $response->headers->set('Cache-Control', 'private, no-store');
        $response->headers->set('Content-Security-Policy', "default-src 'self'; img-src 'self' blob:; object-src 'none'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'");

        return $response;
    }
}
