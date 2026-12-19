<?php
declare(strict_types=1);
return [
    'host' => getenv('SMARTCAMPUS_DB_HOST') ?: 'localhost',
    'puerto' => getenv('SMARTCAMPUS_DB_PORT') ?: '3306',
    'base_datos' => getenv('SMARTCAMPUS_DB_NAME') ?: 'smartcampus_ai_avance2',
    'usuario' => getenv('SMARTCAMPUS_DB_USER') ?: 'root',
    'contrasena' => getenv('SMARTCAMPUS_DB_PASSWORD') ?: '',
    'storage' => getenv('SMARTCAMPUS_STORAGE') ?: __DIR__.'/../storage',
    'registro_abierto' => getenv('SMARTCAMPUS_REGISTRO_ABIERTO') !== '0',
    'cookie_segura' => getenv('SMARTCAMPUS_COOKIE_SEGURA') === '1',
    'sesion_inactividad_seg' => 1800,
    'sesion_maxima_seg' => 43200,
    'ia_visual_modelo' => getenv('SMARTCAMPUS_VISION_MODELO') ?: 'clip',
    'ia_visual_url' => getenv('SMARTCAMPUS_VISION_URL') ?: 'http://127.0.0.1:8092/clasificar-imagen',
    'ia_visual_remota_autorizada' => getenv('SMARTCAMPUS_VISION_REMOTA') === '1',
    'ia_http' => getenv('SMARTCAMPUS_IA_HTTP') === '1',
    'ia_visual_timeout' => 45,
    'ia_visual_token' => getenv('SMARTCAMPUS_VISION_TOKEN') ?: '',
    'ia_peso_texto' => 0.5, // Inicial; debe validarse experimentalmente en U3.
];
