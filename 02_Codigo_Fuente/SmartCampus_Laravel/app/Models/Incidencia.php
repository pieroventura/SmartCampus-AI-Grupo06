<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;

class Incidencia extends Model
{
    protected $table = 'incidencias';

    public $timestamps = false;

    public function autor()
    {
        return $this->belongsTo(Usuario::class, 'usuario_id');
    }

    public function evidencias()
    {
        return $this->hasMany(Evidencia::class, 'incidencia_id');
    }

    public function historial()
    {
        return $this->hasMany(Historial::class, 'incidencia_id');
    }
}
