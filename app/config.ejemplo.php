<?php
declare(strict_types=1);
return [
    'host' => getenv('SMARTCAMPUS_DB_HOST') ?: 'localhost',
    'puerto' => getenv('SMARTCAMPUS_DB_PORT') ?: '3306',
    'base_datos' => getenv('SMARTCAMPUS_DB_NAME') ?: 'smartcampus_ai_avance2',
    'usuario' => getenv('SMARTCAMPUS_DB_USER') ?: 'root',
    'contrasena' => getenv('SMARTCAMPUS_DB_PASSWORD') ?: '',
    'storage' => __DIR__.'/../storage',
    'ia_http' => false,
    'ia_visual_timeout' => 45,
    'ia_visual_token' => getenv('SMARTCAMPUS_VISION_TOKEN') ?: '',
    'ia_peso_texto' => 0.5, // Inicial; debe validarse experimentalmente en U3.
];
