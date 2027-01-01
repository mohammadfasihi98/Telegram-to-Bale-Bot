<?php
require __DIR__.'/../src/Processor.php';
$result = Processor::text("hello OLD",['remove_phrases'=>['OLD'],'footer'=>'NEW']);
if ($result !== "hello\n\nNEW") exit(1);
echo "Processor test passed\n";
