<?php

return [
    'storage' => env('SMARTCAMPUS_STORAGE', storage_path()),
    'registro_abierto' => (bool) env('SMARTCAMPUS_REGISTRO_ABIERTO', true),
    'ia_visual_modelo' => env('SMARTCAMPUS_VISION_MODELO', 'auxiliar'),
    'ia_visual_url' => env('SMARTCAMPUS_VISION_URL', 'http://127.0.0.1:8092/clasificar-imagen'),
    'ia_visual_remota_autorizada' => (bool) env('SMARTCAMPUS_VISION_REMOTA', false),
    'ia_visual_token' => env('SMARTCAMPUS_VISION_TOKEN', ''),
    'ia_visual_timeout' => 45,
    'ia_http' => (bool) env('SMARTCAMPUS_IA_HTTP', false),
    'ia_peso_texto' => 0.5,
];
