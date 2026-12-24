<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;

class Usuario extends Model
{
    protected $table = 'usuarios';

    public $timestamps = false;

    protected $hidden = ['contrasena'];

    public function rol()
    {
        return $this->belongsTo(Rol::class, 'rol_id');
    }
}
