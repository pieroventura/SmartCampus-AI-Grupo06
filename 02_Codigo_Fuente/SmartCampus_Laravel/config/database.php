<?php

$defaults = require base_path('vendor/laravel/framework/config/database.php');
$defaults['connections']['mysql']['timezone'] = '-05:00';

return $defaults;
