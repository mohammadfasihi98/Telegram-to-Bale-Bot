<?php
final class Bale implements Destination {
 private Http $api;
 public function __construct(string $token, private string $channel) { $this->api = new Http('https://tapi.bale.ai/bot'.$token); }
 private function text(string $text): void {
  while ($text !== '') {
   $part = mb_substr($text,0,4000);
   $this->api->call('sendMessage',['chat_id'=>$this->channel,'text'=>$part]);
   $text = mb_substr($text,4000);
  }
 }
 public function publish(array $post,string $text,Source $source): void {
  foreach (['photo'=>'sendPhoto','video'=>'sendVideo','document'=>'sendDocument','audio'=>'sendAudio','voice'=>'sendVoice','animation'=>'sendAnimation','sticker'=>'sendSticker','video_note'=>'sendVideoNote'] as $kind=>$method) {
   if (!isset($post[$kind])) continue;
   $file = $kind==='photo' ? end($post[$kind]) : $post[$kind];
   $tmp = $source->download($file);
   try {
    $ext = ['photo'=>'jpg','video'=>'mp4','audio'=>'mp3','voice'=>'ogg','animation'=>'mp4','sticker'=>'webp','video_note'=>'mp4'][$kind] ?? 'bin';
    $data = ['chat_id'=>$this->channel,$kind=>new CURLFile($tmp,'application/octet-stream',basename($file['file_name'] ?? "media.$ext"))];
    $captionable = !in_array($kind,['sticker','video_note'],true);
    if ($captionable && mb_strlen($text)<=1024 && $text!=='') $data['caption']=$text;
    $this->api->call($method,$data);
    if (!$captionable || mb_strlen($text)>1024) $this->text($text);
   } finally { unlink($tmp); }
   return;
  }
  if (isset($post['text'])) $this->text($text);
  elseif (isset($post['location'])) {
   $this->api->call('sendLocation',['chat_id'=>$this->channel,'latitude'=>$post['location']['latitude'],'longitude'=>$post['location']['longitude']]);
   $this->text($text);
  } else throw new RuntimeException('Unsupported message type');
 }
}
