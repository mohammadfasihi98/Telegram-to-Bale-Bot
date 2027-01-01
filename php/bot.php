<?php
declare(strict_types=1);
foreach (['curl','mbstring'] as $ext) if (!extension_loaded($ext)) exit("Enable PHP extension: $ext\n");
foreach (['Contracts','Processor','Http','Telegram','Bale','Core'] as $file) require __DIR__.'/src/'.$file.'.php';
$config = __DIR__.'/config.php';
if (!is_file($config)) exit("Copy config.example.php to config.php first.\n");
$c = require $config;
if (!$c['telegram_token'] || !$c['bale_token']) exit("Set both bot tokens.\n");
$dir = __DIR__.'/storage';
if (!is_dir($dir)) mkdir($dir,0700,true);
$lock = fopen($dir.'/relay.lock','c');
if (!flock($lock,LOCK_EX|LOCK_NB)) exit("Already running.\n");
echo "Relay started.\n";
(new Core(new Telegram($c['telegram_token']),new Bale($c['bale_token'],$c['bale_channel']),$config,$dir.'/state.json'))->run();
