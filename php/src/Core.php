<?php
final class Core {
 public function __construct(private Source $source, private Destination $destination, private string $configPath, private string $statePath) {}
 private function save(int $offset): void {
  $tmp = $this->statePath.'.tmp';
  if (file_put_contents($tmp,json_encode(['offset'=>$offset]))===false || !rename($tmp,$this->statePath)) throw new RuntimeException('State write failed');
 }
 public function run(): void {
  $cfg = require $this->configPath;
  $exists = is_file($this->statePath);
  $offset = $exists ? (int)json_decode(file_get_contents($this->statePath),true,512,JSON_THROW_ON_ERROR)['offset'] : 0;
  $this->source->initialize(!$exists && ($cfg['drop_old_on_first_run'] ?? true));
  $this->save($offset);
  while (true) {
   try { $updates = $this->source->poll($offset); }
   catch (Throwable $e) { fwrite(STDERR,"Polling failed; retrying\n"); sleep(5); continue; }
   foreach ($updates as $update) {
    $post = $update['channel_post'] ?? [];
    $cfg = require $this->configPath;
    $chat = $post['chat'] ?? [];
    $matches = strcasecmp((string)$cfg['telegram_channel'],'@'.($chat['username'] ?? ''))===0 || (string)$cfg['telegram_channel']===(string)($chat['id'] ?? '');
    if ($matches) {
     $text = Processor::text($post['text'] ?? $post['caption'] ?? '',$cfg);
     for ($attempt=1;$attempt<=5;$attempt++) {
      try { $this->destination->publish($post,$text,$this->source); break; }
      catch (Throwable $e) {
       fwrite(STDERR,"Delivery failed, attempt $attempt\n");
       if ($attempt===5) {
        if (file_put_contents(dirname($this->statePath).'/failed.jsonl',json_encode(['update_id'=>$update['update_id'],'error'=>$e->getMessage()]).PHP_EOL,FILE_APPEND)===false) throw new RuntimeException('Failure log write failed');
       } else sleep($attempt*3);
      }
     }
    }
    $offset = $update['update_id']+1;
    $this->save($offset);
   }
  }
 }
}
