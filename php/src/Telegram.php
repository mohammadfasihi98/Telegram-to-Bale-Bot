<?php
final class Telegram implements Source {
 private Http $api;
 public function __construct(private string $token) { $this->api = new Http('https://api.telegram.org/bot'.$token); }
 public function initialize(bool $drop): void { $this->api->call('deleteWebhook', ['drop_pending_updates' => $drop ? 'true' : 'false']); }
 public function poll(int $offset): array { return $this->api->call('getUpdates', ['offset'=>$offset,'timeout'=>25,'allowed_updates'=>json_encode(['channel_post'])]) ?? []; }
 public function download(array $file): string {
  $info = $this->api->call('getFile',['file_id'=>$file['file_id']]);
  if (($info['file_size'] ?? 0) > 20971520) throw new RuntimeException('Telegram download limit exceeded');
  $tmp = tempnam(sys_get_temp_dir(),'relay_');
  $fp = fopen($tmp,'wb');
  $ch = curl_init('https://api.telegram.org/file/bot'.$this->token.'/'.$info['file_path']);
  curl_setopt_array($ch,[CURLOPT_FILE=>$fp,CURLOPT_CONNECTTIMEOUT=>15,CURLOPT_TIMEOUT=>180,CURLOPT_FAILONERROR=>true]);
  try { if (!curl_exec($ch)) throw new RuntimeException('Media download failed'); }
  catch (Throwable $e) { fclose($fp); unlink($tmp); throw $e; }
  finally { curl_close($ch); }
  fclose($fp);
  return $tmp;
 }
}
